"""Retarget de animaciones Dunia (.mab, Avatar: The Game) al esqueleto humano de Snowdrop (hmn_body_01_m.mmb).
  python -I tools/dunia_retarget.py prueba [--sin-alinear]     autopruebas numericas (convenciones, matriz C, reposo)
  fuente(lowbody, upbody=None, huesos="piernas,torso") -> dict para rda_trasplante.transplantar()
Convenciones medidas (ver prueba()):
  Dunia  : quat xyzw = matriz columna R(q); G_hijo = G_padre @ R_hijo; P_hijo = P_padre + G_padre @ pos. Mundo X delante, Y izquierda, Z arriba.
  Snowdrop: la matriz 4x4 del .mmb va en orden de fila; el quat de las pistas const de los .anim nativos iguala m2q(M3^T) (932 pistas contra 0 de m2q(M3)).
            Rotacion local columna = M3^T; mundo X derecha, Y arriba, Z delante (mano izquierda: C es una reflexion, R' = C R C^T sigue siendo rotacion)."""
from __future__ import annotations
import math, struct, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import mab  # noqa: E402
STAND = mab.CORP / "locomotion" / "stand"
MMB_HUMANO = ROOT / "work" / "originals" / "blue" / "baked" / "characterart" / "npc" / "human" / "body" / "male" / "hmn_body_01_m" / "hmn_body_01_m.mmb"
SIN_ALINEAR = "--sin-alinear" in sys.argv
SIN_GIRO = "--sin-giro" in sys.argv
unit_ = lambda v: v / np.linalg.norm(v)


# ---------------------------------------------------------------- matrices y cuaterniones
def q2m(q) -> np.ndarray:
    x, y, z, w = q; n = math.sqrt(x * x + y * y + z * z + w * w) or 1.0; x, y, z, w = x / n, y / n, z / n, w / n
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def m2q(R) -> tuple:
    t = R[0, 0] + R[1, 1] + R[2, 2]
    if t > 0:
        s = math.sqrt(t + 1) * 2; q = ((R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s, s / 4)
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = math.sqrt(1 + R[0, 0] - R[1, 1] - R[2, 2]) * 2; q = (s / 4, (R[0, 1] + R[1, 0]) / s, (R[0, 2] + R[2, 0]) / s, (R[2, 1] - R[1, 2]) / s)
    elif R[1, 1] > R[2, 2]:
        s = math.sqrt(1 + R[1, 1] - R[0, 0] - R[2, 2]) * 2; q = ((R[0, 1] + R[1, 0]) / s, s / 4, (R[1, 2] + R[2, 1]) / s, (R[0, 2] - R[2, 0]) / s)
    else:
        s = math.sqrt(1 + R[2, 2] - R[0, 0] - R[1, 1]) * 2; q = ((R[0, 2] + R[2, 0]) / s, (R[1, 2] + R[2, 1]) / s, s / 4, (R[1, 0] - R[0, 1]) / s)
    n = math.sqrt(sum(c * c for c in q)); q = tuple(c / n for c in q)
    return tuple(-c for c in q) if q[3] < 0 else q


def ang_m(A, B) -> float:
    """Angulo (grados) entre dos rotaciones."""
    c = (np.trace(A.T @ B) - 1) / 2
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def min_rot(a, b) -> np.ndarray:
    """Giro minimo que lleva el vector a sobre b (Rodrigues)."""
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); c = float(a @ b)
    if np.linalg.norm(v) < 1e-12:
        if c > 0: return np.eye(3)
        e = np.eye(3)[int(np.argmin(np.abs(a)))]; k = np.cross(a, e); k /= np.linalg.norm(k)
        return 2 * np.outer(k, k) - np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


def slerp(a, b, u):
    c = sum(x * y for x, y in zip(a, b))
    if c < 0: b = tuple(-x for x in b)
    q = tuple(x + (y - x) * u for x, y in zip(a, b)); n = math.sqrt(sum(x * x for x in q)) or 1.0
    return tuple(x / n for x in q)


# ---------------------------------------------------------------- esqueletos
def leer_mmb(path=MMB_HUMANO):
    """-> lista de nodos (nombre, R local columna = M3^T, traslacion local, indice padre)."""
    d = Path(path).read_bytes(); count = struct.unpack_from("<I", d, 12)[0]; pos = 16; out = []
    for _ in range(count):
        n = struct.unpack_from("<H", d, pos)[0]; name = d[pos + 2:pos + 2 + n].decode("latin-1")
        m = np.array(struct.unpack_from("<16f", d, pos + 2 + n)).reshape(4, 4); par = struct.unpack_from("<h", d, pos + 2 + n + 64)[0]
        u, _, vt = np.linalg.svd(m[:3, :3]); out.append((name, (u @ vt).T.copy(), m[3, :3].copy(), par)); pos += 2 + n + 66   # ortonormaliza (float32)
    return out


def _fk(rots, pos, parent):
    """rots: lista de matrices locales (columna); pos: traslaciones locales -> (G globales, P globales)."""
    n = len(rots); G = [None] * n; P = [None] * n
    def go(i):
        if G[i] is not None: return
        p = parent[i]
        if p < 0: G[i] = rots[i]; P[i] = np.array(pos[i], float); return
        go(p); G[i] = G[p] @ rots[i]; P[i] = P[p] + G[p] @ pos[i]
    for i in range(n): go(i)
    return G, P


LKS = mab.leer_lks(); DN = [s[0] for s in LKS]; DI = {n: i for i, n in enumerate(DN)}; DPAR = [s[1] for s in LKS]
D_REST_R = [q2m(s[2]) for s in LKS]; D_POS = [np.array(s[3], float) for s in LKS]
MMB = leer_mmb(); SN = [n[0] for n in MMB]; SI = {n: i for i, n in enumerate(SN)}; SPAR = [n[3] for n in MMB]
S_REST_R = [n[1] for n in MMB]; S_POS = [n[2] for n in MMB]

# Dunia -> Snowdrop
MAPA = {"Pelvis": "C_pelvis", "Spine": "C_spine_01", "Spine1": "C_spine_03", "Spine2": "C_spine_04", "Neck": "C_neck_01", "Head": "C_head"}
for _l, _s in (("L", "L"), ("R", "R")):
    MAPA.update({f"{_l} Clavicle": f"{_s}_shoulder", f"{_l} UpperArm": f"{_s}_upperArm", f"{_l} Forearm": f"{_s}_lowerArm", f"{_l} Hand": f"{_s}_hand",
                 f"{_l} Thigh": f"{_s}_upperLeg", f"{_l} Calf": f"{_s}_lowerLeg", f"{_l} Foot": f"{_s}_foot", f"{_l} Toe": f"{_s}_toeBase",
                 f"{_l} Thumb02": f"{_s}_fingerThumb_01", f"{_l} Thumb03": f"{_s}_fingerThumb_02"})   # Thumb01 = fingerThumbBase_01 (sin pista: reposo)
    for _f in ("Index", "Middle", "Ring", "Pinky"):
        for _k in (1, 2, 3): MAPA[f"{_l} {_f}0{_k}"] = f"{_s}_finger{_f}_0{_k}"
MAPA = {k: v for k, v in MAPA.items() if k in DI and v in SI}
INV = {v: k for k, v in MAPA.items()}
RELLENO_TORSO = ["C_spine_02", "C_neck_02"]
RELLENO_BRAZOS = [f"{s}_{n}" for s in "LR" for n in ("fingerThumbBase_01", "fingerIndexBase_01", "fingerMiddleBase_01", "fingerRingBase_01", "fingerPinkyBase_01")]
TORSO = {"C_pelvis", "C_spine_01", "C_spine_03", "C_spine_04", "C_neck_01", "C_head"} | {f"{s}_{n}" for s in "LR" for n in ("upperLeg", "lowerLeg", "foot", "toeBase")}
# cadenas de alineacion (hueso, descendiente objetivo): la direccion al objetivo debe coincidir con la de Dunia
CADENAS = []
for _s in "LR":
    CADENAS += [(f"{_s}_shoulder", f"{_s}_upperArm"), (f"{_s}_upperArm", f"{_s}_lowerArm"), (f"{_s}_lowerArm", f"{_s}_hand"), (f"{_s}_hand", f"{_s}_fingerMiddle_01"),
                (f"{_s}_upperLeg", f"{_s}_lowerLeg"), (f"{_s}_lowerLeg", f"{_s}_foot"), (f"{_s}_foot", f"{_s}_toeBase"),
                (f"{_s}_fingerThumb_01", f"{_s}_fingerThumb_02"), (f"{_s}_fingerThumb_02", f"{_s}_fingerThumb_target")]
    for _f in ("Index", "Middle", "Ring", "Pinky"): CADENAS += [(f"{_s}_finger{_f}_01", f"{_s}_finger{_f}_02"), (f"{_s}_finger{_f}_02", f"{_s}_finger{_f}_03"), (f"{_s}_finger{_f}_03", f"{_s}_finger{_f}_target")]
# falange distal: Dunia no tiene punta; el hueso Dunia apunta a +X
EJE_D = {f"{_s}_finger{_f}" for _s in "LR" for _f in ("Thumb_02", "Index_03", "Middle_03", "Ring_03", "Pinky_03")}
# giro de la palma: tras alinear mano->Middle_01, se gira alrededor de ese eje hasta que Index_01 - Pinky_01 coincida con Dunia
GIRO = {f"{_s}_hand": (f"{_s}_fingerIndex_01", f"{_s}_fingerPinky_01") for _s in "LR"}


def _offset(R, pos, parent, names_idx, b, t):
    """Vector del hueso b a su descendiente t, expresado en el marco local de b, con la pose de reposo dada."""
    path = []; i = t
    while i != b:
        path.append(i); i = parent[i]
    o = np.zeros(3); A = np.eye(3)
    for i in reversed(path):
        o = o + A @ pos[i]; A = A @ R[i]
    return o


# ---------------------------------------------------------------- modelo: matriz C y reposo alineado
def _marco(P, ln, rn, h, pel, toe, foot):
    izq = P[ln] - P[rn]; izq = izq / np.linalg.norm(izq)
    arr = P[h] - P[pel]; arr = arr - (arr @ izq) * izq; arr /= np.linalg.norm(arr)
    cr = np.cross(izq, arr); pie = (P[toe[0]] - P[foot[0]]) + (P[toe[1]] - P[foot[1]])
    f = cr if cr @ pie > 0 else -cr
    return np.stack([f / np.linalg.norm(f), izq, arr], axis=1), (1 if cr @ pie > 0 else -1)


def _modelo():
    gd, pd = _fk(D_REST_R, D_POS, DPAR); gs, ps = _fk(S_REST_R, S_POS, SPAR)
    Fd, sd = _marco(pd, DI["L Thigh"], DI["R Thigh"], DI["Head"], DI["Pelvis"], (DI["L Toe"], DI["R Toe"]), (DI["L Foot"], DI["R Foot"]))
    Fs, ss = _marco(ps, SI["L_upperLeg"], SI["R_upperLeg"], SI["C_head"], SI["C_pelvis"], (SI["L_toeBase"], SI["R_toeBase"]), (SI["L_foot"], SI["R_foot"]))
    C = Fs @ Fd.T
    # reposo alineado de Snowdrop
    gal = [None] * len(SN); ral = [None] * len(SN); inicio = {a: b for a, b in CADENAS}
    err_antes = {}; err_despues = {}; err_giro = {}
    def go(i):
        if gal[i] is not None: return
        p = SPAR[i]
        if p >= 0: go(p)
        G = (gal[p] @ S_REST_R[i]) if p >= 0 else S_REST_R[i].copy()
        nm = SN[i]
        if nm in inicio and not SIN_ALINEAR:
            t = SI[inicio[nm]]; v = G @ _offset(S_REST_R, S_POS, SPAR, SI, i, t)
            bd = DI[INV[nm]]; w = C @ (gd[bd] @ (np.array([1.0, 0, 0]) if nm in EJE_D else _offset(D_REST_R, D_POS, DPAR, DI, bd, DI[INV[inicio[nm]]])))
            err_antes[nm] = math.degrees(math.acos(max(-1, min(1, float(v @ w) / np.linalg.norm(v) / np.linalg.norm(w)))))
            G = min_rot(v, w) @ G; v = G @ _offset(S_REST_R, S_POS, SPAR, SI, i, t)
            if nm in GIRO and not SIN_GIRO:
                a, b = GIRO[nm]; ia, ib = SI[a], SI[b]; da, db = DI[INV[a]], DI[INV[b]]
                u = unit_(w); vs = G @ (_offset(S_REST_R, S_POS, SPAR, SI, i, ia) - _offset(S_REST_R, S_POS, SPAR, SI, i, ib))
                ws = C @ (gd[bd] @ (_offset(D_REST_R, D_POS, DPAR, DI, bd, da) - _offset(D_REST_R, D_POS, DPAR, DI, bd, db)))
                p1 = vs - (vs @ u) * u; p2 = ws - (ws @ u) * u
                th = math.atan2(float(u @ np.cross(p1, p2)), float(p1 @ p2)); K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]])
                G = (np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K) @ G
                err_giro[nm] = (math.degrees(abs(th)), )
            err_despues[nm] = math.degrees(math.acos(max(-1, min(1, float(v @ w) / np.linalg.norm(v) / np.linalg.norm(w)))))
        gal[i] = G; ral[i] = (gal[p].T @ G) if p >= 0 else G
    for i in range(len(SN)): go(i)
    return {"C": C, "gd": gd, "pd": pd, "gs": gs, "ps": ps, "gal": gal, "ral": ral, "signos": (sd, ss), "err_antes": err_antes, "err_despues": err_despues, "err_giro": err_giro}


_M = None
def modelo():
    global _M
    if _M is None: _M = _modelo()
    return _M


# ---------------------------------------------------------------- lectura y composicion de .mab
def _ruta(p):
    p = Path(p); return p if p.is_absolute() or p.exists() else STAND / p


def _hijo_de_spine(i):
    while i >= 0:
        if i == DI["Spine"]: return True
        i = DPAR[i]
    return False


def rumbo(rot_pelvis) -> float:
    """Rumbo (rad) del clip: media circular de la direccion 'delante' = (izq_y, -izq_x) de la linea de caderas en el mundo Dunia (la pelvis es la raiz).
    Los .mab no comparten rumbo (idle ~47, andar ~50, correr/esprintar ~87 grados respecto al reposo del LKS)."""
    izq = D_POS[DI["L Thigh"]] - D_POS[DI["R Thigh"]]; v = np.zeros(2)
    for q in rot_pelvis:
        l = q2m(q) @ izq; v += np.array([l[1], -l[0]]) / math.hypot(l[0], l[1])
    return 0.0 if "--sin-rumbo" in sys.argv else math.atan2(v[1], v[0])


def leer_mab(d: bytes) -> dict:
    """Lectura de .mab: ver mab.leer_mab (fc+1 fotogramas por pista animada; el fc cierra el bucle)."""
    return mab.leer_mab(d)


def qmul(a, b) -> tuple:
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def cerrar_bucle(q) -> list:
    """Reparte el error de cierre (ultimo fotograma frente al primero) linealmente, en local: q'_s = slerp(I, e, s/(N-1)) q_s."""
    n = len(q); u = q[-1]; e = qmul(q[0], (-u[0], -u[1], -u[2], u[3]))
    if e[3] < 0: e = tuple(-x for x in e)
    return [qmul(slerp((0.0, 0.0, 0.0, 1.0), e, s / (n - 1)), x) for s, x in enumerate(q)]


def muestrear(lowbody, upbody=None, bucle=True, rumbo_corr=True):
    """-> (frecuencia, N, rotd) con rotd[i][s] = quat xyzw local de cada hueso Dunia. N = fc + 1.
    bucle=True: la ultima muestra repite la primera (error de cierre repartido). bucle=False: u = min(t*fc/animlen, fc) sin modulo.
    rumbo_corr=False salta la correccion de rumbo de la pelvis."""
    def leer(r):
        m = leer_mab(_ruta(r).read_bytes())
        if bucle and m["fc"]: m["anim"] = {h: cerrar_bucle(q) for h, q in m["anim"].items()}
        return m
    lo = leer(lowbody); up = leer(upbody) if upbody else None
    fc = lo["fc"]; freq = fc / lo["animlen"]; N = fc + 1; rotd = []
    def anim(m, i, t):                                    # t en segundos; bucle sobre la duracion de m, o fijado al ultimo fotograma
        q = m["anim"][i]; u = t * m["fc"] / m["animlen"]
        u = u % m["fc"] if bucle else min(u, m["fc"]); i0 = min(int(u), m["fc"] - 1); f = u - i0
        return slerp(q[i0], q[i0 + 1], f) if f > 1e-9 else q[i0]
    for i in range(len(DN)):
        arriba = _hijo_de_spine(i); fuentes = [up, lo] if (arriba and up) else [lo, up]
        src = next((m for m in fuentes if m and i in m["anim"]), None)
        if src is not None:
            rotd.append([anim(src, i, s / freq) for s in range(N)]); continue
        cte = next((m["const"][i] for m in fuentes if m and i in m["const"]), LKS[i][2])
        rotd.append([tuple(cte)] * N)
    if rumbo_corr:
        psi = rumbo(rotd[0]); c, sn = math.cos(-psi), math.sin(-psi); Rz = np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1.0]])
        rotd[0] = [m2q(Rz @ q2m(q)) for q in rotd[0]]                                   # el clip se orienta con la cadera hacia delante (+X Dunia)
    return freq, N, rotd


# ---------------------------------------------------------------- conversion
def _convertir(rotd, N, ral=None):
    """rotd -> lista por muestra de (Gs, Ls) de Snowdrop (matrices) para todos los nodos del .mmb."""
    M = modelo(); C = M["C"]; ral = ral or M["ral"]; n = len(SN); gal = M["gal"]; out = []
    gdr = M["gd"]; O = {}
    for dn, nm in MAPA.items():
        O[SI[nm]] = (C @ gdr[DI[dn]] @ C.T).T @ gal[SI[nm]]
    for s in range(N):
        Rd = [q2m(rotd[i][s]) for i in range(len(DN))]; Gd, _ = _fk(Rd, D_POS, DPAR)
        G = [None] * n; L = [None] * n
        def go(i):
            if G[i] is not None: return
            p = SPAR[i]
            if p >= 0: go(p)
            if i in O: G[i] = (C @ Gd[DI[INV[SN[i]]]] @ C.T) @ O[i]
            else: G[i] = (G[p] @ S_REST_R[i]) if p >= 0 else S_REST_R[i].copy()
            L[i] = (G[p].T @ G[i]) if p >= 0 else G[i]
        for i in range(n): go(i)
        out.append((G, L))
    return out


ARRIBA = {"C_spine_01", "C_spine_03", "C_spine_04", "C_neck_01", "C_head"} | {v for k, v in MAPA.items() if k.split(" ")[-1] in
          ("Clavicle", "UpperArm", "Forearm", "Hand") or "Thumb" in k or any(f in k for f in ("Index", "Middle", "Ring", "Pinky"))}


def fuente(lowbody, upbody=None, huesos="piernas,torso", bucle=True, rumbo=True) -> dict:
    """Dict con las claves que consume rda_trasplante.transplantar(). huesos: 'piernas,torso' (o 'piernas_torso', por defecto), 'todo' o
    'arriba' (columna, cuello, cabeza, brazos y dedos; sin pelvis ni piernas). bucle=False: sin cierre de bucle (N = fc). rumbo=False: sin correccion de rumbo."""
    freq, N, rotd = muestrear(lowbody, upbody, bucle, rumbo)
    if huesos == "arriba": sel = set(ARRIBA) | set(RELLENO_TORSO) | set(RELLENO_BRAZOS)
    else:
        sel = set(TORSO) | set(RELLENO_TORSO)
        if huesos == "todo": sel |= set(MAPA.values()) | set(RELLENO_BRAZOS) | set(RELLENO_TORSO)
    nombres = [n for n in SN if n in sel]; conv = _convertir(rotd, N)
    rot = []
    for n in nombres:
        i = SI[n]; rot.append([m2q(conv[s][1][i]) for s in range(N)])
    tra = [[tuple(float(x) for x in S_POS[SI[n]])] * N for n in nombres]
    return {"nombres": nombres, "muestras": N, "frecuencia": freq, "rot": rot, "tra": tra, "bucle": bucle,
            "tipo_rot": ["anim"] * len(nombres), "tipo_tra": ["const"] * len(nombres), "huesos": len(nombres)}


def senal_pierna(rot_pelvis, rot_pierna) -> list:
    """Componente 'delante' (Z Snowdrop) del eje del muslo izquierdo en el mundo, por muestra. Maximo local = talon izquierdo adelantado."""
    o = np.array(S_POS[SI["L_lowerLeg"]], float); o = o / np.linalg.norm(o); out = []
    for qp, ql in zip(rot_pelvis, rot_pierna): out.append(float((q2m(qp) @ q2m(ql) @ o)[2]))
    return out


def picos_circulares(sig, minimo=0.1) -> list:
    """Indices de maximos locales de una senal ciclica (con amplitud >= minimo y por encima de la mitad del rango)."""
    n = len(sig); lo, hi = min(sig), max(sig)
    if n < 3 or hi - lo < minimo: return []
    mid = (lo + hi) / 2; pk = []
    for i in range(n):
        a, b, c = sig[i - 1], sig[i], sig[(i + 1) % n]
        if b > mid and b >= a and b > c: pk.append(i)
    return pk


def fase_L(fu) -> float:
    """Tiempo (s) del contacto del talon izquierdo dentro del ciclo de la fuente: maximo (global) de la componente delante del muslo izquierdo; 0 si no hay pasos."""
    t = _fase(fu); return 0.0 if t is None else t


def hay_pasos(fu) -> bool:
    return _fase(fu) is not None


def _fase(fu):
    n = fu["muestras"] - (1 if fu.get("bucle", True) else 0); idx = {k: i for i, k in enumerate(fu["nombres"])}
    if "L_upperLeg" not in idx or "C_pelvis" not in idx: return None
    sig = senal_pierna(fu["rot"][idx["C_pelvis"]][:n], fu["rot"][idx["L_upperLeg"]][:n]); pk = picos_circulares(sig)
    if not pk: return None
    i = max(pk, key=lambda k: sig[k]); a, b, c = sig[i - 1], sig[i], sig[(i + 1) % n]; d = a - 2 * b + c
    off = 0.5 * (a - c) / d if abs(d) > 1e-12 else 0.0
    return ((i + max(-0.5, min(0.5, off))) % n) / fu["frecuencia"]


# ---------------------------------------------------------------- posiciones (para figuras y pruebas)
def posiciones_dunia(rotd, s):
    """Posiciones Dunia (marco Dunia) de todos los huesos en la muestra s."""
    _, P = _fk([q2m(rotd[i][s]) for i in range(len(DN))], D_POS, DPAR); return P


def posiciones_snowdrop(fu, s):
    """FK en Snowdrop: rotaciones de la fuente donde existan; reposo del .mmb en el resto. -> dict nombre -> posicion."""
    idx = {n: k for k, n in enumerate(fu["nombres"])}
    R = [q2m(fu["rot"][idx[n]][s]) if n in idx else S_REST_R[i] for i, n in enumerate(SN)]
    _, P = _fk(R, S_POS, SPAR); return {n: P[i] for i, n in enumerate(SN)}


# ---------------------------------------------------------------- medidas de los clips de transicion (solo datos del .mab)
# Marco "personaje": el mundo comun de los .mab girado MUNDO_A_PERSONAJE grados sobre Y (delante = +Z Snowdrop).
MUNDO_A_PERSONAJE = 90.0
TOL_SENTIDO = 30.0
PIERNAS_Y_PIES = ("L_foot", "R_foot", "L_toeBase", "R_toeBase")


def envolver(a):
    return (a + 180.0) % 360.0 - 180.0


def girar_y(q, grados):
    a = math.radians(grados) / 2; return qmul((0.0, math.sin(a), 0.0, math.cos(a)), q)


def clip_personaje(ruta, nombres, bucle=False):
    """-> (fps, N, {hueso: [quat]}) Snowdrop en el marco personaje, sin correccion de rumbo por clip."""
    freq, N, rotd = muestrear(ruta, None, bucle, False); conv = _convertir(rotd, N)
    q = {n: [m2q(conv[s][1][SI[n]]) for s in range(N)] for n in nombres}
    q["C_pelvis"] = [girar_y(x, MUNDO_A_PERSONAJE) for x in q["C_pelvis"]]
    return freq, N, q


def rumbo_cadera(qpelvis) -> list:
    """Grados (+ derecha) de la linea de caderas por muestra."""
    o = S_POS[SI["R_upperLeg"]] - S_POS[SI["L_upperLeg"]]
    return [math.degrees(math.atan2(-v[2], v[0])) for v in (q2m(x) @ o for x in qpelvis)]


def avance_apoyo(q) -> np.ndarray:
    """(N-1) x 2 (x, z): lo que retrocede respecto a la pelvis el pie mas bajo en cada intervalo (= avance del cuerpo)."""
    N = len(q["C_pelvis"]); fu = {"nombres": list(q), "rot": [q[n] for n in q]}; P = []
    for s in range(N):
        p = posiciones_snowdrop(fu, s); P.append(np.array([p[n] - p["C_pelvis"] for n in PIERNAS_Y_PIES]))
    out = np.zeros((N - 1, 2))
    for i in range(N - 1):
        k = int(np.argmin(P[i][:, 1] + P[i + 1][:, 1])); out[i] = -(P[i + 1][k] - P[i][k])[[0, 2]]
    return out


def tercio(d, cual) -> float:
    """Rumbo (grados) del avance del primer ("ini") o ultimo ("fin") tercio, o de todo ("todo")."""
    n = max(1, int(round(len(d) / 3)))
    v = (d[:n] if cual == "ini" else d[-n:] if cual == "fin" else d).sum(0); return math.degrees(math.atan2(v[0], v[1]))


def perfil_avance(d, angulo, fps, tipo) -> list:
    """Metros por intervalo en el rumbo `angulo`: los intervalos sin avance (vuelo o cambio de apoyo) se interpolan y se suaviza 0,15 s.
    tipo "arranque" empieza parado y solo acelera; "parada" solo frena (el .mab no trae traslacion: el avance por pies es ruidoso)."""
    a = math.radians(angulo); p = d[:, 0] * math.sin(a) + d[:, 1] * math.cos(a); n = len(p)
    if tipo == "parada":
        p = np.clip(p, 0.0, None)
    else:
        pos = p[p > 0]; med = float(np.median(pos)) if len(pos) else 0.0
        ok = np.where(p > 0.35 * med)[0]
        if tipo == "arranque": ok = np.union1d(ok, np.where((p >= 0) & (np.arange(n) < n // 4))[0]).astype(int)
        p = np.interp(np.arange(n), ok, p[ok]) if len(ok) else np.full(n, med)
        if tipo == "arranque": p[0] = min(p[0], 0.3 / fps)
        p = np.clip(p, 0.0, 1.6 * med if med else None)
    if tipo == "arranque": p = np.maximum.accumulate(p)
    elif tipo == "parada": p = np.maximum.accumulate(p[::-1])[::-1]
    w = max(1, int(round(0.15 * fps)) | 1)
    if w > 1:
        e = np.concatenate([np.full(w // 2, p[0]), p, np.full(w // 2, p[-1])]); p = np.convolve(e, np.ones(w) / w, "valid")
    return [float(max(x, 0.002 / fps)) for x in p]


def mezcla_rumbo(N, r0, r1, desde, hasta) -> list:
    """Giro por muestra: r0 hasta la fraccion `desde` del clip, r1 desde `hasta`, suave (por el camino corto) entre ambas."""
    out = []; d = envolver(r1 - r0)
    for s in range(N):
        x = min(max((s / max(N - 1, 1) - desde) / max(hasta - desde, 1e-6), 0.0), 1.0); out.append(r0 + d * x * x * (3 - 2 * x))
    return out


def sentido_valido(q, d, angulo, cual, firma_ciclos):
    """El clip sirve para `angulo` si en su tercio `cual` avanza a +-TOL_SENTIDO del nombre, o si esta animado "de frente" (avanza
    hacia delante) con las caderas contragiradas igual que un ciclo del mismo nombre (firma = rumbo cadera - rumbo de avance).
    -> (valido, giro que hay que aplicar para avanzar en `angulo`, texto)."""
    t = tercio(d, cual); n = max(1, int(round(len(d) / 3))); h = rumbo_cadera(q["C_pelvis"])
    hh = h[:n + 1] if cual == "ini" else h[-n - 1:]
    hm = math.degrees(math.atan2(sum(math.sin(math.radians(x)) for x in hh), sum(math.cos(math.radians(x)) for x in hh)))
    if abs(envolver(t - angulo)) <= TOL_SENTIDO: return True, envolver(angulo - t), f"avance {t:+.0f}"
    if abs(t) <= TOL_SENTIDO and firma_ciclos:
        dif = min(abs(envolver(hm - t - f)) for f in firma_ciclos)
        if dif <= TOL_SENTIDO: return True, envolver(angulo - t), f"de frente, firma de cadera a {dif:.0f}"
        return False, 0.0, f"avance {t:+.0f}, firma de cadera a {dif:.0f}"
    return False, 0.0, f"avance {t:+.0f}"


def firmas_ciclo(marcha, angulo) -> list:
    """Firma de cadera de los ciclos de ese angulo (lrgwep y medwep), medida en sus .mab."""
    s = "+" if angulo > 0 else "-"; out = []
    for d, arma, a in (("lrgwep", "lrgwep", f"{abs(angulo):03d}"), ("medwep", "medwep", "187_5" if abs(angulo) == 180 else f"{abs(angulo):03d}")):
        f = f"{marcha}/{d}/corp_{marcha}_{s}{a}_lowbody_{arma}.mab"
        if not (STAND / f).exists(): continue
        _, _, q = clip_personaje(f, SN_PIERNAS, True); h = rumbo_cadera(q["C_pelvis"]); av = avance_apoyo(q).sum(0)
        hm = math.degrees(math.atan2(sum(math.sin(math.radians(x)) for x in h), sum(math.cos(math.radians(x)) for x in h)))
        out.append(envolver(hm - math.degrees(math.atan2(av[0], av[1]))))
    return out


SN_PIERNAS = ["C_pelvis"] + [f"{s}_{n}" for s in "LR" for n in ("upperLeg", "lowerLeg", "foot", "toeBase")]


# ---------------------------------------------------------------- autopruebas
def prueba():
    M = modelo(); C = M["C"]; ok = True
    print("== convencion Dunia (idle lowbody, fotograma 0)")
    lo = mab.leer_mab((STAND / "idle/corp_idle_+000_lowbody_stdissue_safe.mab").read_bytes())
    for conj in (False, True):
        for orden in (0, 1):
            R = []
            for i, (n, p, q, pos) in enumerate(LKS):
                qq = lo["anim"][i][0] if i in lo["anim"] else lo["const"].get(i, q); r = q2m(qq); R.append(r.T if conj else r)
            G = [None] * len(R); P = [None] * len(R)
            for i in range(len(R)):
                p = DPAR[i]
                if p < 0: G[i] = R[i]; P[i] = D_POS[i]
                else:
                    G[i] = G[p] @ R[i] if orden == 0 else R[i] @ G[p]; P[i] = P[p] + G[p] @ D_POS[i]
            pie = min(P[DI["L Toe"]][2], P[DI["R Toe"]][2]); dh = P[DI["Head"]][2] - pie
            dif = abs(P[DI["L Toe"]][2] - P[DI["R Toe"]][2]); tob = P[DI["L Foot"]][2]
            print(f"  q{'*' if conj else ' '} orden={'Gp@R' if orden == 0 else 'R@Gp'}: pies(tobillo L z)={tob:+.3f} dedos z L-R={dif:.3f} altura cabeza-dedos={dh:.3f} cabeza xy=({P[DI['Head']][0]:+.2f},{P[DI['Head']][1]:+.2f})")
    print("== RootRot constantes vs LKS (facial)")
    mx = 0.0; n = 0
    for i, q in lo["const"].items():
        if not 16 <= i <= 40: continue                    # solo huesos faciales (Head Root y descendientes); manos/dedos tienen pose constante propia
        sg = 1 if sum(a * b for a, b in zip(q, LKS[i][2])) >= 0 else -1; mx = max(mx, max(abs(a - sg * b) for a, b in zip(q, LKS[i][2]))); n += 1
    print(f"  {n} constantes, max |q-+-q_lks| por componente = {mx:.2e}", "OK" if mx < 1e-3 else "FALLA"); ok &= mx < 1e-3
    print("== convencion Snowdrop: pistas const de rda_un_*.anim vs reposo del .mmb (sin identidades)")
    import glob, acl13, animclip as A
    cu = {"R=M3^T": 0, "R=M3": 0}
    for f in sorted(glob.glob(str(ROOT / "work/originals/blue/baked/snowdrop/animation/rda_un_*.anim"))):
        try: dd = acl13.decode(A.parse(Path(f).read_bytes()))
        except Exception: continue
        for b, nm in enumerate(dd["nombres"]):
            if dd["tipo_rot"][b] != "const" or nm not in SI or ang_m(S_REST_R[SI[nm]], np.eye(3)) < 0.1: continue
            q = dd["rot"][b][0]
            if abs(sum(a * c for a, c in zip(q, m2q(S_REST_R[SI[nm]])))) > 1 - 1e-4: cu["R=M3^T"] += 1
            elif abs(sum(a * c for a, c in zip(q, m2q(S_REST_R[SI[nm]].T)))) > 1 - 1e-4: cu["R=M3"] += 1
    print(" ", cu)
    print("== matriz C (Dunia -> Snowdrop)  signos delante (dunia, snowdrop):", M["signos"], " det C =", round(float(np.linalg.det(C)), 3))
    print(np.round(C, 4))
    print("== alineacion del reposo (grados de error de direccion antes -> despues)")
    for k in M["err_antes"]: print(f"  {k:16s} {M['err_antes'][k]:6.2f} -> {M['err_despues'][k]:6.3f}")
    print("== giro de la palma aplicado (grados):", {k: round(v[0], 1) for k, v in M["err_giro"].items()})
    print("== autoprueba: reposo Dunia -> reposo alineado")
    rest = [[q] for q in (s[2] for s in LKS)]; conv = _convertir(rest, 1); mx = 0.0; w = ""
    for i in range(len(SN)):
        if SN[i] in INV or SN[i] in RELLENO_TORSO + RELLENO_BRAZOS:
            a = ang_m(conv[0][1][i], M["ral"][i])
            if a > mx: mx, w = a, SN[i]
    print(f"  max {mx:.4f} deg ({w})", "OK" if mx < 0.5 else "FALLA"); ok &= mx < 0.5
    print("== fuente(idle) w>=0 y recuento")
    fu = fuente("idle/corp_idle_+000_lowbody_stdissue_safe.mab", "idle/corp_idle_+000_upbody_safemid_stdissue.mab")
    print(" ", fu["huesos"], "huesos,", fu["muestras"], "muestras a", round(fu["frecuencia"], 3), "Hz; w minimo", min(q[3] for r in fu["rot"] for q in r))
    fu0 = fuente("idle/corp_idle_+000_lowbody_stdissue_safe.mab", "idle/corp_idle_+000_upbody_safemid_stdissue.mab", "todo")
    P = posiciones_snowdrop(fu0, 0); pie = min(P["L_toeBase"][1], P["R_toeBase"][1])
    print(f"  Snowdrop f0: dedos y={pie:.3f} (pelvis {P['C_pelvis'][1]:.3f}), cabeza-dedos {P['C_head'][1] - pie:.3f}")
    print("PRUEBAS", "OK" if ok else "CON FALLOS")


if __name__ == "__main__":
    prueba()
