"""Paquete de clips para la DLL con bloques ACL REESCRITOS por acl13.encode_raw. Formato RDAC como rda_clips_humanos.bin (ruta, desplazamiento ACL, datos)
pero con el bloque alineado a 16 B respecto al inicio del archivo y tamano libre.
  python -I tools/rda_trasplante.py --identidad     -> work/rda_clips_trasplante.bin: los clips V1 (humanizados) decodificados y reescritos tal cual
(La prueba de identidad valida el codificador y la DLL: el juego debe verse igual que con el paquete V1.)"""
from __future__ import annotations
import struct, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import animclip as A, acl13  # noqa: E402
import rda_v1_chequeo as C  # noqa: E402
OUT = ROOT / "work" / "rda_clips_trasplante.bin"


import csv, json, math  # noqa: E402
FAMILIAS = {"andar", "correr", "esprintar"} | (set(sys.argv[sys.argv.index("--familias") + 1].split(",")) if "--familias" in sys.argv else set())
RDA_DIR = "blue/baked/snowdrop/animation/"
REGLAS = "--reglas" in sys.argv                                     # seleccion por reglas (work/rda_mab_reglas.csv): familia, patron, modo, huesos, giro
SALTOS = "--saltos" in sys.argv                                     # con --reglas: incluye salto/caida y aterrizaje (desactivado por defecto)
SOLO_ROT = "--solo-rot" in sys.argv or "--sin-pelvis" in sys.argv or "--fuente-mab" in sys.argv or REGLAS   # no tocar la traslacion de la pelvis (movimiento y fisica Na'vi); --fuente-mab no escribe animDatas
SIN_PELVIS = "--sin-pelvis" in sys.argv
FRONTAL = "--frontal" in sys.argv                                   # solo clips hacia delante (los direccionales no tienen clip RDA equivalente)
ARMA = {"C_weaponMain", "L_weaponAttachmentHand", "R_weaponAttachmentHand", "L_handWeapon", "R_handWeapon"}   # el IK de manos sigue al arma: su posicion manda
CON_ARMA = "--arma" in sys.argv
FUENTE_MAB = "--fuente-mab" in sys.argv or REGLAS                             # fuente = animaciones Dunia (.mab) retargeteadas (tools/dunia_retarget.py) segun work/rda_mab_tabla.csv
MAB_HUESOS = sys.argv[sys.argv.index("--mab-huesos") + 1] if "--mab-huesos" in sys.argv else "piernas,torso"   # piernas,torso | todo
PELVIS_FK = ("--pelvis-fk" in sys.argv or REGLAS) and "--sin-pelvis-fk" not in sys.argv   # altura de la pelvis por FK de las piernas (tools/rda_pelvis_fk.py); X/Z se quedan Na'vi
SEG = "--seg" in sys.argv                                            # bloques por acl13_trans (conserva segmentos): imprescindible en locomocion; salida work/rda_total.bin
BASE = Path(sys.argv[sys.argv.index("--base") + 1]) if "--base" in sys.argv else None   # paquete base (rda_portadores.bin): sus portadores y clips no trasplantados se copian tal cual
OUT_TOTAL = ROOT / "work" / "rda_total.bin"
FOP_CICLO = "--fop-ciclo" in sys.argv                              # fuente FOP en fase con la pisada del clip Na'vi (talon izquierdo)
HUESOS_FOP = {"C_pelvis", "L_upperLeg", "R_upperLeg", "L_lowerLeg", "R_lowerLeg", "L_foot", "R_foot", "L_toeBase", "R_toeBase"} if "--huesos-fop" in sys.argv else None
if HUESOS_FOP and "--brazos" in sys.argv:                            # tambien brazos del soldado; cabeza y torso se quedan Na'vi
    HUESOS_FOP |= {f"{l}_{h}" for l in "LR" for h in ("shoulder", "upperArm", "lowerArm", "hand")}
if "--salida" in sys.argv:
    OUT_TOTAL = ROOT / "work" / sys.argv[sys.argv.index("--salida") + 1]
NO_FRONTAL = ("bw", "bwd", "h-90", "h90", "fw90", "injured")


def slerp(q1, q2, u):
    d = sum(a * b for a, b in zip(q1, q2))
    if d < 0:
        q2 = tuple(-x for x in q2); d = -d
    q = tuple(a + (b - a) * u for a, b in zip(q1, q2)); n = math.sqrt(sum(x * x for x in q)) or 1.0
    return tuple(x / n for x in q)


def _qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def _twist_y(q):
    n = math.hypot(q[1], q[3])
    return (0.0, q[1] / n, 0.0, q[3] / n)                      # n = 0 -> ZeroDivisionError (el llamador deja la rotacion Na'vi)


def _pelvis_navi_swing(q_navi, q_dunia):
    """q = twist_Y(qNavi) * swing(qDunia), swing = q * conj(twist_Y(q)). None si da NaN o no se puede calcular."""
    try:
        td = _twist_y(q_dunia); sw = _qmul(q_dunia, (0.0, -td[1], 0.0, td[3])); q = _qmul(_twist_y(q_navi), sw)
        n = math.sqrt(sum(c * c for c in q))
        q = tuple(c / n for c in q)
        return None if any(math.isnan(c) for c in q) else q
    except (ZeroDivisionError, ValueError):
        return None


def _pasos_navi(dec, fps_n):
    """(k, t0): contactos del talon izquierdo (maximo local del muslo izquierdo hacia delante) en el clip Na'vi y tiempo del primero; (1, 0.0) si no hay pasos."""
    import dunia_retarget as DR
    nm = dec["nombres"]
    if "C_pelvis" not in nm or "L_upperLeg" not in nm: return 1, 0.0
    n = dec["muestras"] - 1; sig = DR.senal_pierna(dec["rot"][nm.index("C_pelvis")][:n], dec["rot"][nm.index("L_upperLeg")][:n]); pk = DR.picos_circulares(sig)
    return (max(1, len(pk)), pk[0] / fps_n) if pk else (1, 0.0)


def transplantar(dec: dict, src: dict, fps_n: float, modo=None, giro="rumbo"):
    """Sin `modo`: ciclo RDA repetido k veces (comportamiento original). Con `modo` (fuentes .mab): ciclo | una | pose:ini | pose:fin; solo rotaciones."""
    if modo is None:
        return _transplantar_ciclo_k(dec, src, fps_n)
    import dunia_retarget as DR
    N = dec["muestras"]; dn = (N - 1) / fps_n; Ns = src["muestras"]; fr = src["frecuencia"]; ns = {n: i for i, n in enumerate(src["nombres"])}
    rot = [list(r) for r in dec["rot"]]; tra = [list(t) for t in dec["tra"]]; tr_, tt_ = list(dec["tipo_rot"]), list(dec["tipo_tra"])
    if modo == "ciclo":
        cs = (Ns - 1) / fr; k, tn0 = _pasos_navi(dec, fps_n) if DR.hay_pasos(src) else (1, 0.0); tn = dn / k; phi = DR.fase_L(src)   # fuente sin pasos (reposo): un solo ciclo estirado
        u0 = ((phi + ((0 - tn0) / tn) * cs) % cs) * fr
    def muestra(i):
        if modo == "ciclo":
            if i == N - 1: return u0
            return min(((phi + (((i / fps_n) - tn0) / tn) * cs) % cs) * fr, Ns - 1 - 1e-9)
        if modo == "una": return i / (N - 1) * (Ns - 1) if N > 1 else 0.0
        return 0.0 if modo == "pose:ini" else float(Ns - 1)
    us = [muestra(i) for i in range(N)]
    for b, name in enumerate(dec["nombres"]):
        j = ns.get(name)
        if j is None or (SIN_PELVIS and name == "C_pelvis") or (HUESOS_FOP and name not in HUESOS_FOP): continue
        if src["tipo_rot"][j] == "default" or dec["tipo_rot"][b] == "default": continue
        for i in range(N):
            u = us[i]; i0 = min(int(u), Ns - 2) if Ns > 1 else 0; f = u - i0
            qd = slerp(src["rot"][j][i0], src["rot"][j][min(i0 + 1, Ns - 1)], f) if f > 1e-9 else src["rot"][j][i0]
            if dec["tipo_rot"][b] != "anim": qd = src["rot"][j][0] if modo != "pose:fin" else src["rot"][j][Ns - 1]
            if name == "C_pelvis" and giro in ("navi", "angulo"):
                qn = _pelvis_navi_swing(rot[b][i], qd)
                if qn is None: continue
                qd = qn
            rot[b][i] = qd
    pb = dec["nombres"].index("C_pelvis")
    if PELVIS_FK:
        if tt_[pb] != "anim": print("AVISO: traslacion de la pelvis const, sin ajuste de altura")
        else:
            import rda_pelvis_fk as PF
            ys = PF.alturas_pelvis(dec["nombres"], rot, N, modo == "ciclo", tr_)
            if ys: tra[pb] = [(t[0], y, t[2]) for t, y in zip(tra[pb], ys)]
    p0, p1 = tra[pb][0], tra[pb][N - 1]; dist = math.hypot(p1[0] - p0[0], p1[2] - p0[2])
    return rot, tra, tr_, tt_, (dist, dist / dn if dn else 0.0)


def _transplantar_ciclo_k(dec: dict, src: dict, fps_n: float):
    """Rellena las pistas de `dec` (clip Na'vi humanizado V1) con el ciclo del clip RDA `src`, repetido k veces y reescalado en el tiempo para
    ocupar la duracion Na'vi. Devuelve rot, tra, tipo_rot, tipo_tra, (distancia, velocidad) del clip nuevo."""
    N = dec["muestras"]; dn = (N - 1) / fps_n
    Ns = src["muestras"]; cs = (Ns - 1) / src["frecuencia"]                    # duracion del ciclo RDA
    k = max(1, round(dn / cs)); esc = k * cs / dn                               # tiempo fuente por tiempo Na'vi
    ns = {n: i for i, n in enumerate(src["nombres"])}
    pel = ns["C_pelvis"]; T = tuple(a - b for a, b in zip(src["tra"][pel][Ns - 1], src["tra"][pel][0])); T = (T[0], 0.0, T[2])
    rot = [list(r) for r in dec["rot"]]; tra = [list(t) for t in dec["tra"]]
    tr_, tt_ = list(dec["tipo_rot"]), list(dec["tipo_tra"])
    for i in range(N):
        tau = (i / fps_n) * esc; c = int(tau // cs) if i < N - 1 else k - 1
        u = (tau - c * cs) * src["frecuencia"] if i < N - 1 else float(Ns - 1)
        i0 = min(int(u), Ns - 2); f = u - i0
        for b, name in enumerate(dec["nombres"]):
            j = ns.get(name)
            if j is None or (SIN_PELVIS and name == "C_pelvis"):
                continue
            if src["tipo_rot"][j] != "default" and dec["tipo_rot"][b] != "default":
                # el .anim conserva su mapa de tipos de pista (ROTI/TRAI): se respeta el del clip Na'vi (anim sigue anim, const sigue const)
                rot[b][i] = slerp(src["rot"][j][i0], src["rot"][j][i0 + 1], f) if dec["tipo_rot"][b] == "anim" else slerp(src["rot"][j][0], src["rot"][j][0], 0.0)
            if CON_ARMA and name in ARMA and src["tipo_tra"][j] != "default" and dec["tipo_tra"][b] != "default":
                tra[b][i] = tuple(src["tra"][j][i0][x] + (src["tra"][j][i0 + 1][x] - src["tra"][j][i0][x]) * f for x in range(3)) if dec["tipo_tra"][b] == "anim" else src["tra"][j][0]
            if not SOLO_ROT and name == "C_pelvis" and src["tipo_tra"][j] != "default" and dec["tipo_tra"][b] == "anim":
                a, bb = src["tra"][j][i0], src["tra"][j][i0 + 1]
                tra[b][i] = tuple(a[x] + (bb[x] - a[x]) * f + c * T[x] for x in range(3))
    pb = dec["nombres"].index("C_pelvis"); p0, p1 = tra[pb][0], tra[pb][N - 1]
    dist = math.hypot(p1[0] - p0[0], p1[2] - p0[2])
    return rot, tra, tr_, tt_, (dist, dist / dn)


FAMILIAS_EXCLUIDAS = {"aditivo", "maestro", "parcial navi"}
FAMILIAS_SALTO = {"salto/caida", "aterrizaje"}
_THETA = {}
_AVISADAS = set()


def _theta_dist(ruta, base):
    """(theta, dist) del clip Na'vi: work/rda_anim_medidas.csv o rda_anim_medidas.medir(ruta); (0, 0) si no se puede medir."""
    if not _THETA:
        for r in csv.DictReader(open(ROOT / "work" / "rda_anim_medidas.csv", encoding="utf8")):
            if r["navi_theta"] and r["navi_dist"]: _THETA[r["clip_navi"].lower()] = (float(r["navi_theta"]), float(r["navi_dist"]))
    if base in _THETA: return _THETA[base]
    import rda_anim_medidas as M
    m = M.medir(ruta)
    return (m["theta"], m["dist"]) if m else (0.0, 0.0)


def _ang(ruta, base):
    th, d = _theta_dist(ruta, base)
    if d < 0.3 or abs(th) < 30: return "+000"
    k = max(-2, min(2, round(-th / 90)))
    return "+000" if k == 0 else f"{k * 90:+04d}"


def _existe(rel):
    import dunia_retarget as DR
    if rel and not DR._ruta(rel).exists():
        if rel not in _AVISADAS: _AVISADAS.add(rel); print("AVISO: no existe", rel, "-> regla saltada")
        return False
    return True


def leer_reglas():
    import re
    reglas = {}
    for r in csv.DictReader(open(ROOT / "work" / "rda_mab_reglas.csv", encoding="utf8")):
        if r["familia"] in FAMILIAS_EXCLUIDAS or (r["familia"] in FAMILIAS_SALTO and not SALTOS): continue
        r["_re"] = re.compile(r["patron"]) if r["patron"] else None
        reglas.setdefault(r["familia"], []).append(r)
    return reglas


def elegir(reglas, familia, nombre, ruta):
    """Primera regla de la familia cuyo patron coincide y cuyas rutas existen -> (low, up, huesos, modo, giro); None = no tocar el clip."""
    if "_add" in nombre or familia in FAMILIAS_EXCLUIDAS: return None
    for r in reglas.get(familia, []):
        if r["_re"] is not None and not r["_re"].search(nombre): continue
        if r["lowbody"] == "-": return None
        ang = _ang(ruta, nombre + ".anim") if "{ang}" in r["lowbody"] or "{ang}" in r["upbody"] else "+000"
        lw = r["lowbody"].split("||"); lw = lw[0] if (ang == "+000" or len(lw) == 1) else lw[1]
        low = lw.replace("{ang}", ang); up = r["upbody"].replace("{ang}", ang)
        if not (_existe(low) and (not up or _existe(up))): continue
        return low, up, r["huesos"] or "todo", r["modo"] or "ciclo", r["giro"] or "rumbo"
    return None


def _bloque_orig(clip):
    d = bytes(clip.data); b = clip.parts[0].acl
    return d[b:b + struct.unpack_from("<I", d, b)[0]]


def bloque_seg(clip, dec, rot, tra):
    """Bloque trasplantado conservando segmentos (acl13_trans) -> (bloque, [(hueso, t, 'raw'|'const')], pistas de rotacion cambiadas, pistas de traslacion cambiadas).
    Pista anim -> a_raw; const -> fijar_consts; default no se toca."""
    import acl13_trans as TR
    D = TR.parse(_bloque_orig(clip), clip); raw = []; fij = {}; cr = set(); ct = set()
    for b in range(dec["huesos"]):
        for t, nuevo, viejo, tipo in ((0, rot, dec["rot"], dec["tipo_rot"]), (1, tra, dec["tra"], dec["tipo_tra"])):
            if list(nuevo[b]) == list(viejo[b]) or tipo[b] == "default": continue
            (cr if t == 0 else ct).add(b)
            if tipo[b] == "anim": raw.append((b, t))
            else: fij[(b, t)] = nuevo[b][0]
    if fij: TR.fijar_consts(D, fij)
    if raw: TR.a_raw(D, raw, {"rot": rot, "tra": tra})
    return TR.build(D), cr, ct


def valida_seg(clip, dec, blk, rot, tra, cr, ct):
    """Fallos (lista de textos): rotacion <= 0.05 grados (esperado saneado en las pistas cambiadas), traslacion <= 1e-5, sin NaN, |xyz|^2 <= 0.999998 en las pistas cambiadas."""
    import acl13_trans as TR
    r = acl13.redecode(clip, blk); mal = []
    if r["muestras"] != dec["muestras"] or r["huesos"] != dec["huesos"] or r["tipo_rot"] != dec["tipo_rot"] or r["tipo_tra"] != dec["tipo_tra"]:
        return ["estructura"]
    for b in range(dec["huesos"]):
        for i in range(dec["muestras"]):
            q = r["rot"][b][i]
            if any(math.isnan(x) for x in q): mal.append(f"NaN rot {b}"); break
            if b in cr:
                if sum(x * x for x in q[:3]) > 0.999998 + 1e-7: mal.append(f"norma {b}"); break
                v = TR._saneado(rot[b][i]); e = (*v, math.sqrt(max(0.0, 1 - sum(x * x for x in v))))
            else: e = dec["rot"][b][i]
            if acl13.ang(q, e) > 0.05: mal.append(f"rot {b}"); break
            tr = r["tra"][b][i]; et = tra[b][i] if b in ct else dec["tra"][b][i]
            if any(math.isnan(x) for x in tr) or max(abs(x - y) for x, y in zip(tr, et)) > 1e-5: mal.append(f"tra {b}"); break
    return mal


def main_loco() -> None:
    filas = {r["clip_navi"].lower(): r for r in csv.DictReader(open(ROOT / "work" / "rda_anim_tabla.csv", encoding="utf8"))}
    t0 = time.time(); blob = bytearray(); n = 0; hechos = {}; fallos = []; datos = {}; cache = {}
    tabla_mab = {}; reglas = {}
    if FUENTE_MAB:
        import dunia_retarget as DR
        if REGLAS: reglas = leer_reglas()
        else: tabla_mab = {r["familia"]: r for r in csv.DictReader(open(ROOT / "work" / "rda_mab_tabla_simple.csv", encoding="utf8"))}
    base_blq = portad = None; invalidos = []
    if BASE:
        base_blq = [(r, d[o:]) for r, o, d in C.paquete(BASE)]
        portad = set(json.loads((ROOT / "work" / "rda_poses_clips.json").read_text(encoding="utf8"))["clips"])
        idx = (ROOT / "work" / "rda_portadores.idx").read_bytes(); assert idx[:4] == b"RDPY"
        orden = [r for r, _o, _d in C.paquete(ROOT / "work" / "rda_clips_humanos.bin")]
        assert struct.unpack_from("<I", idx, 4)[0] == len(base_blq) == len(orden), "nº de clips distinto del .idx"
        assert [r for r, _ in base_blq] == orden, "orden de clips distinto del paquete V1 / .idx"
    for ic, (ruta, off, data) in enumerate(C.paquete(ROOT / "work" / "rda_clips_humanos.bin")):
        clip = A.parse(data); dec = acl13.decode(clip); fila = filas.get(ruta.lower())
        blk = None
        nombre = ruta.rsplit("/", 1)[-1].lower()
        if BASE and ruta.lower() in portad: fila = None                 # portador dinamico: se copia tal cual
        if FRONTAL and any(x in nombre for x in NO_FRONTAL):
            fila = None
        if fila and ("_add" in nombre or "injured" in nombre): fila = None
        if REGLAS: sel = elegir(reglas, fila["familia"], nombre.rsplit(".", 1)[0], ruta) if fila else None
        else:
            if FUENTE_MAB and fila and fila["familia"] in FAMILIAS and fila["familia"] not in tabla_mab:
                fila = None
            sel = fila and fila["familia"] in FAMILIAS and (fila["clip_rda"] or FUENTE_MAB)
        if sel:
            try:
                if REGLAS:
                    low, up, hu, modo, giro = sel; sp = (low, up, hu, modo, giro)
                    if sp not in cache:
                        cache[sp] = DR.fuente(low, up or None, hu, bucle=(modo == "ciclo"), rumbo=(giro != "angulo"))
                    rot, tra, tr_, tt_, dv = transplantar(dec, cache[sp], clip.fps, modo, giro)
                else:
                    if FUENTE_MAB:
                        tm = tabla_mab[fila["familia"]]; sp = ("mab", tm["lowbody"], tm["upbody"], MAB_HUESOS)
                        if sp not in cache:
                            cache[sp] = DR.fuente(tm["lowbody"], tm["upbody"] or None, MAB_HUESOS)
                    else:
                        sp = fila["clip_rda"]
                        if sp not in cache:
                            cache[sp] = acl13.decode(A.parse((ROOT / "work" / "originals" / sp).read_bytes()))
                    rot, tra, tr_, tt_, dv = transplantar(dec, cache[sp], clip.fps, "ciclo", "navi") if FOP_CICLO else transplantar(dec, cache[sp], clip.fps)
                if SEG:
                    blk, cr, ct = bloque_seg(clip, dec, rot, tra); mal = valida_seg(clip, dec, blk, rot, tra, cr, ct)
                    if mal:
                        invalidos.append((nombre, mal[:3])); print("clip invalido, conserva el original", nombre, mal[:3]); blk = None
                        raise ValueError("validacion")
                else: blk = acl13.encode_raw(clip, dec, rot, tra, tr_, tt_)
                hechos[fila["familia"]] = hechos.get(fila["familia"], 0) + 1
                if not SOLO_ROT:
                    datos[ruta.lower()] = [round(dv[0], 4), round(dv[1], 4)]
            except Exception as e:
                fallos.append(nombre); blk = None
                if str(e) != "validacion": print("fallo trasplante", ruta.rsplit("/", 1)[-1], e)
        if blk is None:
            if SEG: blk = base_blq[ic][1] if BASE else data[off:]          # --seg: nunca encode_raw; lo no trasplantado conserva su bloque (base o V1)
            else: blk = data[off:] if "--originales" in sys.argv else acl13.encode_raw(clip, dec)   # --originales: lo no trasplantado conserva su bloque V1 intacto
        pb = ruta.encode("latin-1"); base = 8 + len(blob) + 2 + len(pb) + 8; pad = (-base) % 16; payload = bytes(pad) + blk
        blob += struct.pack("<H", len(pb)) + pb + struct.pack("<II", pad, len(payload)) + payload; n += 1
    if SEG:
        OUT_TOTAL.write_bytes(b"RDAC" + struct.pack("<I", n) + bytes(blob))
    else:
        OUT.write_bytes(b"RDAC" + struct.pack("<I", n) + bytes(blob))
        (ROOT / "work" / "rda_trasplante_datos.json").write_text(json.dumps(datos), encoding="utf8")
    print(f"{n} clips ({sum(hechos.values())} trasplantados), {len(blob) / 1e6:.1f} MB, {time.time() - t0:.0f} s -> {OUT_TOTAL if SEG else OUT}")
    print("por familia:", ", ".join(f"{k}={v}" for k, v in sorted(hechos.items())), "| fallos:", len(fallos), fallos[:20], "| invalidos:", len(invalidos))


def main_prueba_rot() -> None:
    """Prueba decisiva: rota 90 grados L/R_upperArm y C_head en todos los clips (si el juego lo muestra, las rotaciones del bloque se aplican)."""
    HUESOS = ("L_upperArm", "R_upperArm", "C_head"); q = (0.0, 0.0, 0.7071068, 0.7071068); blob = bytearray(); n = 0; cont = {}
    for ruta, off, data in C.paquete(ROOT / "work" / "rda_clips_humanos.bin"):
        clip = A.parse(data); dec = acl13.decode(clip); rot = [list(r) for r in dec["rot"]]
        for h in HUESOS:
            if h in dec["nombres"]:
                b = dec["nombres"].index(h); t = dec["tipo_rot"][b]; cont[t] = cont.get(t, 0) + 1
                if t != "default":
                    rot[b] = [q] * len(rot[b])
        blk = acl13.encode_raw(clip, dec, rot)
        pb = ruta.encode("latin-1"); base = 8 + len(blob) + 2 + len(pb) + 8; pad = (-base) % 16; payload = bytes(pad) + blk
        blob += struct.pack("<H", len(pb)) + pb + struct.pack("<II", pad, len(payload)) + payload; n += 1
    OUT.write_bytes(b"RDAC" + struct.pack("<I", n) + bytes(blob)); print(n, "clips; tipos de pista", cont)


def main_prueba_fam() -> None:
    """Identifica que familia de clips se reproduce en cada estado: cada familia tuerce 90 grados un hueso distinto; el resto de clips queda intacto."""
    MAPA = {"reposo": "R_upperArm", "reposo arma": "C_spine_02", "fidget": "C_spine_02", "desarmado": "R_lowerLeg", "apuntar": "C_head",
            "andar": "L_upperLeg", "correr": "L_upperLeg", "esprintar": "L_upperLeg", "locomocion arma": "L_upperLeg", "direccional": "L_upperLeg", "lateral": "L_upperLeg",
            "arco": "R_lowerLeg", "equipar": "C_neck_01", "otros": "C_neck_01", "salto/caida": "L_lowerLeg", "arranque": "L_lowerLeg", "parada": "L_lowerLeg", "giro": "L_lowerLeg",
            "agachado": "L_lowerLeg", "postura": "R_upperLeg"}
    filas = {r["clip_navi"].lower(): r for r in csv.DictReader(open(ROOT / "work" / "rda_anim_tabla.csv", encoding="utf8"))}
    q = (0.0, 0.0, 0.7071068, 0.7071068); blob = bytearray(); n = 0; hechos = {}
    for ruta, off, data in C.paquete(ROOT / "work" / "rda_clips_humanos.bin"):
        fila = filas.get(ruta.lower()); h = MAPA.get(fila["familia"]) if fila else None; blk = data[off:]
        if h:
            try:
                clip = A.parse(data); dec = acl13.decode(clip)
                if h in dec["nombres"]:
                    b = dec["nombres"].index(h)
                    if dec["tipo_rot"][b] != "default":
                        rot = [list(r) for r in dec["rot"]]; rot[b] = [q] * len(rot[b]); blk = acl13.encode_raw(clip, dec, rot); hechos[fila["familia"]] = hechos.get(fila["familia"], 0) + 1
            except Exception as e:
                print('fallo', ruta.rsplit('/', 1)[-1], e)
        pb = ruta.encode("latin-1"); base = 8 + len(blob) + 2 + len(pb) + 8; pad = (-base) % 16; payload = bytes(pad) + blk
        blob += struct.pack("<H", len(pb)) + pb + struct.pack("<II", pad, len(payload)) + payload; n += 1
    OUT.write_bytes(b"RDAC" + struct.pack("<I", n) + bytes(blob)); print(n, "clips", hechos)


def main() -> None:
    if "--prueba-fam" in sys.argv:
        return main_prueba_fam()
    if "--prueba-rot" in sys.argv:
        return main_prueba_rot()
    if "--locomocion" in sys.argv or REGLAS or "--fuente-mab" in sys.argv:
        return main_loco()
    t0 = time.time(); blob = bytearray(); n = 0; fallos = 0
    for ruta, off, data in C.paquete(ROOT / "work" / "rda_clips_humanos.bin"):
        try:
            clip = A.parse(data); dec = acl13.decode(clip); blk = acl13.encode_raw(clip, dec)
        except Exception as e:
            fallos += 1; print("fallo", ruta.rsplit("/", 1)[-1], e); continue
        pb = ruta.encode("latin-1")
        base = 8 + len(blob) + 2 + len(pb) + 8                   # posicion de `data` en el archivo
        pad = (-base) % 16
        payload = bytes(pad) + blk
        blob += struct.pack("<H", len(pb)) + pb + struct.pack("<II", pad, len(payload)) + payload; n += 1
    OUT.write_bytes(b"RDAC" + struct.pack("<I", n) + bytes(blob))
    print(f"{n} clips, {len(blob) / 1e6:.1f} MB, {fallos} fallos, {time.time() - t0:.0f} s -> {OUT}")


if __name__ == "__main__":
    main()
