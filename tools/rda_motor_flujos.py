"""Flujos del motor de pose RDA (Fase 1): cada .mab de Avatar: The Game se convierte POR SEPARADO a cuaterniones locales Snowdrop.
  python -I tools/rda_motor_flujos.py      -> work/rda_motor_flujos.bin ("RDM2") + work/rda_motor_catalogo.json
RDM2 (little endian): "RDM2", u32 version=2, u32 nh + nh x (u16 len + nombre) [= work/rda_motor_huesos.txt, mismo orden], u32 nflujos;
por flujo (alineado a 4 B antes de cada flujo): u16 len + nombre, u8 pad hasta 4 B, float fps, u32 n, u8 bucle, u8 tipo, u8 parte, u8 arma,
i16 angulo (grados, del nombre; 187,5 -> 180), u8 variante, u8 0, float zancada_m, float fase_L (fraccion de ciclo del talon izquierdo),
n x nh x 4 float (xyzw, w>=0; w=0 sin dato), n x 3 float traslacion de pelvis (X=Z=0, Y por FK o reposo).
tipo: 0 idle 1 walk 2 run 3 sprint 4 tr_start 5 tr_stop 6 turn 7 jump_antic 8 jump_mid 9 jump_fall 10 jump_land 11 roll.
parte: 0 low 1 up 2 full. arma: 0 nowep 1 stdissue 2 medwep 3 lrgwep. variante: up -> 0 safe 1 aimup 2 aimmid 3 aimdown; tr_start 0 walk 1 run 2 sprint;
tr_stop 0 walkslow 1 run; turn 0 corp_turn 1 idle_tr_turn 2 idle_tr_turnrun 3 cambio +-090 2 4 cruce +-180 (angulo = destino); jump 0 stationary 1 mobile.
tr_start/tr_stop/cambio por direccion (angulo != 0) llevan parte low y arma stdissue; van despues de los +000. RDA_SALIDA=<carpeta> cambia el destino.
Los flujos up llevan ademas C_pelvis (rumbo del pecho: el nucleo gira la columna para igualarlo sobre las piernas del flujo low).
Bloque opcional al final, "RDX3": u32 version=3, u32 nflujos, 8 x 3 float offsets de pierna (L,R x upperLeg lowerLeg foot toeBase), 4 float altura de
reposo (L_foot L_toeBase R_foot R_toeBase); por flujo 52 float: dist_total_m (0 = sin tabla), v_nat m/s, fase_salida (solo tr_start),
33 float tabla inversa (fraccion de distancia k/32 desde el talon izquierdo -> fotograma sin envolver, monotona),
16 float fotograma de entrada al tr_stop por fase j/16 del ciclo (solo tr_stop)."""
from __future__ import annotations
import json, math, os, struct, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import dunia_retarget as DR  # noqa: E402
import mab  # noqa: E402
import rda_pelvis_fk as PF  # noqa: E402
SALIDA = Path(os.environ.get("RDA_SALIDA") or ROOT / "work")
OUT_BIN = SALIDA / "rda_motor_flujos.bin"; OUT_JSON = SALIDA / "rda_motor_catalogo.json"
TIPOS = ["idle", "walk", "run", "sprint", "tr_start", "tr_stop", "turn", "jump_antic", "jump_mid", "jump_fall", "jump_land", "roll"]
PARTES = ["low", "up", "full"]; ARMAS = ["nowep", "stdissue", "medwep", "lrgwep"]
BUCLE = {"idle", "walk", "run", "sprint", "jump_fall"}
SUELO = {"idle", "walk", "run", "sprint", "tr_start", "tr_stop", "turn", "jump_antic", "jump_land"}      # pelvis Y por FK; jump_mid/fall/roll -> reposo
HUESOS = [l.strip() for l in (ROOT / "work" / "rda_motor_huesos.txt").read_text(encoding="utf8").splitlines() if l.strip()]
SI = DR.SI
UP = set(DR.ARRIBA) | set(DR.RELLENO_TORSO) | set(DR.RELLENO_BRAZOS)
PIES = ("L_foot", "L_toeBase", "R_foot", "R_toeBase")
_P0 = DR._fk(DR.S_REST_R, DR.S_POS, DR.SPAR)[1]; REPOSO_Y = [float(_P0[SI[n]][1]) for n in PIES]
Y_PELVIS = float(DR.S_POS[SI["C_pelvis"]][1])
CONTACTO_M = 0.03                 # un punto del pie apoya si en los dos extremos del intervalo esta a menos de esto de su altura de reposo
DS_LIMITES = (0.6, 1.5)           # avance por intervalo respecto a la media de los apoyos: acota la deformacion del tiempo (saltos angulares)
CADERAS_MAX, TRASPASO_MAX = 20.0, 55.0   # giro de caderas admitido en las piernas; el exceso (hasta TRASPASO_MAX) pasa a los muslos, sin moverlos en el mundo
K_TABLA, K_PARADA = 32, 16
SUBMUESTRAS, VUELO_M = 4, 0.06    # piernas de correr y esprintar: fotogramas intermedios para dibujar el vuelo (la pelvis sube hasta VUELO_M)


def ang_name(s):
    return {"+000": 0, "+090": 90, "-090": -90, "+180": 180, "-180": -180, "+187_5": 180, "-187_5": -180}[s]


def catalogo():
    """-> lista de dicts {nombre, ruta, tipo, angulo, arma, parte, variante}"""
    C = []
    def add(nombre, ruta, tipo, parte, arma, ang=0, var=0): C.append(dict(nombre=nombre, ruta=ruta, tipo=tipo, parte=parte, arma=arma, angulo=ang, variante=var))
    # idle
    for arma, f in (("nowep", "idle/corp_idle_+000_lowbody_nowep.mab"), ("stdissue", "idle/corp_idle_+000_lowbody_stdissue_safe.mab"), ("medwep", "idle/corp_idle_+000_lowbody_medwep.mab")):
        add(f"idle_low_{arma}", f, "idle", "low", arma)
    for arma, d, suf in (("stdissue", "idle", "stdissue"), ("medwep", "idle/medwep", "cbtshotgun")):
        for var, pose in enumerate(("safemid", "aimup", "aimmid", "aimdown")):
            f = f"{d}/corp_idle_+000_upbody_{pose}_{suf}.mab"
            if (DR.STAND / f).exists(): add(f"idle_up_{arma}_{pose}", f, "idle", "up", arma, 0, var)
    # walk / run / sprint
    for tipo in ("walk", "run"):
        # piernas de la familia stdissue: las del .mab upbody de seguridad (solo existe +000; los demas angulos los presta lrgwep en el nucleo)
        add(f"{tipo}_low_stdissue_+000", f"{tipo}/corp_{tipo}_+000_upbody_safemid_stdissue.mab", tipo, "low", "stdissue", 0)
        for arma, d, low, up in (("lrgwep", f"{tipo}/lrgwep", "lrgwep", "lrgwep"), ("medwep", f"{tipo}/medwep", "medwep", "cbtshotgun"), ("nowep", tipo, "nowep", None), ("stdissue", tipo, None, "stdissue")):
            if low:
                for a in ("+000", "+090", "-090", "+180", "-180", "+187_5", "-187_5"):
                    if "187" in a and (DR.STAND / f"{d}/corp_{tipo}_{a[0]}180_lowbody_{low}.mab").exists(): continue
                    f = f"{d}/corp_{tipo}_{a}_lowbody_{low}.mab" if arma != "nowep" else f"{tipo}/corp_{tipo}_{a}_lowbody_nowep.mab"
                    if (DR.STAND / f).exists(): add(f"{tipo}_low_{arma}_{a}", f, tipo, "low", arma, ang_name(a))
            if up:
                for a in ("+000", "+090", "-090", "+180", "-180", "+187_5", "-187_5"):
                    for var, pose in enumerate(("safemid", "aimup", "aimmid", "aimdown")):
                        f = f"{d}/corp_{tipo}_{a}_upbody_{pose}_{up}.mab"
                        if (DR.STAND / f).exists(): add(f"{tipo}_up_{arma}_{pose}_{a}", f, tipo, "up", arma, ang_name(a), var)
    for arma, low, pref in (("stdissue", "stdissue", "stdissue"), ("nowep", "nowep", None), ("medwep", "medwep", "medwep"), ("lrgwep", "lrgwep", "lrgwep")):
        f = f"sprint/corp_sprint_+000_{low}.mab"
        add(f"sprint_low_{arma}", f, "sprint", "low", arma)
        if arma == "stdissue": add("sprint_up_stdissue_safemid", f, "sprint", "up", arma, 0, 0)
        if pref is None: continue
        for a in ("+000", "+090", "-090"):
            for var, pose in ((1, "aimup"), (2, "aimmid"), (3, "aimdown")):
                f = f"sprint/corp_sprint_{a}_upbody_{pref}_{pose}.mab"
                if (DR.STAND / f).exists(): add(f"sprint_up_{arma}_{pose}_{a}", f, "sprint", "up", arma, ang_name(a), var)
    # transiciones y giro
    for var, k in enumerate(("walk", "run", "sprint")): add(f"tr_start_{k}", f"idle/corp_idle_tr_{k}_+000_stdissue_safe.mab", "tr_start", "full", "stdissue", 0, var)
    add("tr_stop_walkslow", "idle/corp_walkslow_tr_idle_+000_stdissue_safe.mab", "tr_stop", "full", "stdissue", 0, 0)
    add("tr_stop_run", "idle/corp_run_tr_idle_+000_stdissue_safe.mab", "tr_stop", "full", "stdissue", 0, 1)
    add("turn_corp", "idle/corp_turn_stdissue_safe.mab", "turn", "full", "stdissue", 0, 0)
    add("turn_tr", "idle/corp_idle_tr_turn_+000_stdissue_safe.mab", "turn", "full", "stdissue", 0, 1)
    add("turn_trrun", "idle/corp_idle_tr_turnrun_+000_stdissue_safe.mab", "turn", "full", "stdissue", 0, 2)
    # salto
    for var, k in enumerate(("stationary", "mobile")):
        for tipo, fa, fm in (("jump_antic", f"jump/corp_jump_{k}_antic_stdissue.mab", f"jump/medwep/corp_jump_{k}_antic_cbtshotgun.mab"),
                             ("jump_mid", f"jump/corp_jump_middle_{k}_stdissue.mab", f"jump/medwep/corp_jump_{k}_middle_cbtshotgun.mab"),
                             ("jump_land", f"jump/corp_jump_land_{k}_stdissue.mab", f"jump/medwep/corp_jump_{k}_land_cbtshotgun.mab")):
            add(f"{tipo}_{k}_stdissue", fa, tipo, "full", "stdissue", 0, var); add(f"{tipo}_{k}_medwep", fm, tipo, "full", "medwep", 0, var)
    add("jump_fall_stdissue", "jump/corp_jump_freefall_stdissue.mab", "jump_fall", "full", "stdissue"); add("jump_fall_medwep", "jump/medwep/corp_freefall_cbtshotgun.mab", "jump_fall", "full", "medwep")
    for a in ("+000", "+090", "-090", "+180"):
        add(f"roll_stdissue_{a}", f"roll/corp_roll_{a}_stdissue.mab", "roll", "full", "stdissue", ang_name(a))
        add(f"roll_medwep_{a}", f"roll/medwep/corp_roll_{a}_cbtshotgun.mab", "roll", "full", "medwep", ang_name(a))
    # sin arma: juego completo de Avatar: The Game (los .mab nowep son de cuerpo entero; las direcciones que faltan las presta otra familia)
    add("idle_up_nowep_safemid", "idle/corp_idle_+000_lowbody_nowep.mab", "idle", "up", "nowep", 0, 0)
    for tipo in ("walk", "run"): add(f"{tipo}_up_nowep_safemid_+000", f"{tipo}/corp_{tipo}_+000_lowbody_nowep.mab", tipo, "up", "nowep", 0, 0)
    add("sprint_up_nowep_safemid", "sprint/corp_sprint_+000_nowep.mab", "sprint", "up", "nowep", 0, 0)
    for var, k in enumerate(("walk", "run", "sprint")): add(f"tr_start_{k}_nowep", f"idle/corp_idle_tr_{k}_+000_nowep.mab", "tr_start", "full", "nowep", 0, var)
    add("tr_stop_walkslow_nowep", "idle/corp_walkslow_tr_idle_+000_nowep.mab", "tr_stop", "full", "nowep", 0, 0)
    add("tr_stop_run_nowep", "idle/corp_run_tr_idle_+000_nowep.mab", "tr_stop", "full", "nowep", 0, 1)
    add("turn_corp_nowep", "idle/corp_turn_nowep.mab", "turn", "full", "nowep", 0, 0)
    for var, k in enumerate(("stationary", "mobile")):
        add(f"jump_antic_{k}_nowep", f"jump/corp_jump_{k}_antic.mab", "jump_antic", "full", "nowep", 0, var)
        add(f"jump_mid_{k}_nowep", f"jump/corp_jump_middle_{k}.mab", "jump_mid", "full", "nowep", 0, var)
        add(f"jump_land_{k}_nowep", f"jump/corp_jump_land_{k}.mab", "jump_land", "full", "nowep", 0, var)
    add("jump_fall_nowep", "jump/corp_jump_freefall.mab", "jump_fall", "full", "nowep")
    for c in C:
        if not (DR.STAND / c["ruta"]).exists(): raise FileNotFoundError(c["ruta"])
    return C


# ---------------------------------------------------------------- transiciones por direccion
_L, _M = "idle/lrgwep/", "idle/medwep/"


def _candidatos():
    """-> [(nombre, tipo, variante, angulo destino, angulo origen, [ficheros por preferencia])]. Los nombres llevan el angulo de destino."""
    out = []
    for var, m in enumerate(("walk", "run")):
        for a in ((90, -90, -180) if m == "walk" else (180, -180)):
            s = f"{'+' if a > 0 else '-'}{abs(a):03d}"; f = [f"{_L}corp_idle_tr_{m}_{s}_lrgwep.mab"]
            if a == -180:
                med = f"{_M}corp_idle_-187_5_tr_{m}_-187_5_cbtshotgun.mab"; f = [med] + f if m == "walk" else f + [med]
            out.append((f"tr_start_{m}_{s}", "tr_start", var, a, 0, f))
    out.append(("tr_stop_walk_+180", "tr_stop", 0, 180, 180, [f"{_M}corp_walkslow_tr_idle_+115_cbtshotgun.mab", f"{_L}corp_walkslow_tr_idle_+115_lrgwep.mab"]))
    out.append(("tr_stop_walk_-180", "tr_stop", 0, -180, -180, [f"{_M}corp_walkslow_tr_idle_-115_cbtshotgun.mab", f"{_L}corp_walkslow_tr_idle_-115_lrgwep.mab"]))
    out.append(("tr_stop_run_+180", "tr_stop", 1, 180, 180, [f"{_M}corp_run_+187_5_tr_idle_+090_cbtshotgun.mab", f"{_M}corp_run_+187_5_tr_idle_+115_cbtshotgun.mab"]))
    out.append(("tr_stop_run_-180", "tr_stop", 1, -180, -180, [f"{_M}corp_run_-187_5_tr_idle_-090_cbtshotgun.mab", f"{_M}corp_run_-187_5_tr_idle_-115_cbtshotgun.mab"]))
    for a in (90, -90):
        o = f"{'+' if -a > 0 else '-'}090"; d = f"{'+' if a > 0 else '-'}090"
        out.append((f"cambio_run_{d}", "turn", 3, a, -a, [f"run/medwep/corp_run_{o}_tr_run_{d}_cbtshotgun.mab", f"run/lrgwep/corp_run_{o}_tr_run_{d}_lowbody_lrgwep.mab"]))
    for a in (180, -180):
        o = f"{'+' if -a > 0 else '-'}180"; d = f"{'+' if a > 0 else '-'}180"
        out.append((f"cruce_run_{d}", "turn", 4, a, -a, [f"run/{x}corp_tr_lowerbody_run_{o}_tr_run_{d}_{y}.mab" for x, y in (("", "stdissue"), ("lrgwep/", "lrgwep"), ("medwep/", "cbtshotgun"))]))
    return out


def _firmas(tipo, var, a):
    if abs(a) not in (90, 180): return []
    return DR.firmas_ciclo("run" if tipo == "turn" or var else "walk", a)


def examinar(ruta, tipo, var, destino, origen):
    """-> (valido, giro inicial, giro final, texto): giros que ponen el clip en el rumbo pedido (marco personaje)."""
    _, N, q = DR.clip_personaje(ruta, DR.SN_PIERNAS); d = DR.avance_apoyo(q); h = DR.rumbo_cadera(q["C_pelvis"])
    if tipo == "tr_start":
        ok, g, txt = DR.sentido_valido(q, d, destino, "fin", _firmas(tipo, var, destino)); return ok, DR.envolver(-h[0]), g, txt
    if tipo == "tr_stop":
        ok, g, txt = DR.sentido_valido(q, d, destino, "ini", _firmas(tipo, var, destino)); return ok, g, DR.envolver(-h[-1]), txt
    ok0, g0, t0 = DR.sentido_valido(q, d, origen, "ini", _firmas(tipo, var, origen)); ok1, g1, t1 = DR.sentido_valido(q, d, destino, "fin", _firmas(tipo, var, destino))
    return ok0 and ok1, g0, g1, f"ini: {t0}; fin: {t1}"


# fraccion del clip en la que el giro pasa del inicial al final
TRAMO_GIRO = {"tr_start": (0.0, 0.5), "tr_stop": (0.4, 1.0), "turn": (0.2, 0.8)}


def transiciones_direccion(descartes):
    out = []
    for nombre, tipo, var, destino, origen, ficheros in _candidatos():
        for f in ficheros:
            if not (DR.STAND / f).exists(): descartes.append((nombre, f, "no existe")); continue
            m = mab.leer_mab((DR.STAND / f).read_bytes())
            if DR.DI["Pelvis"] not in set(m["anim"]) | set(m["const"]): descartes.append((nombre, f, "sin pista de pelvis")); continue
            ok, _, _, txt = examinar(f, tipo, var, destino, origen)
            if ok: out.append(dict(nombre=nombre, ruta=f, tipo=tipo, parte="low", arma="stdissue", angulo=destino, variante=var, origen=origen)); break
            descartes.append((nombre, f, txt))
    return out


def es_transicion(c):
    return c["tipo"] in ("tr_start", "tr_stop") or (c["tipo"] == "turn" and c["variante"] >= 3)


def orientar_transicion(c, q, N):
    """Gira muestra a muestra la pelvis (clip entero) al rumbo pedido y limita las caderas como en los ciclos. -> giro por muestra."""
    ok, g0, g1, _ = examinar(c["ruta"], c["tipo"], c["variante"], c["angulo"], c.get("origen", c["angulo"]))
    if not ok: raise ValueError(f"{c['ruta']} no avanza en {c['angulo']}")
    giro = DR.mezcla_rumbo(N, g0, g1, *TRAMO_GIRO[c["tipo"]])
    q["C_pelvis"] = [girar_y(x, g) for x, g in zip(q["C_pelvis"], giro)]
    for s in range(N):
        uno = {n: [q[n][s]] for n in ("C_pelvis", "L_upperLeg", "R_upperLeg")}; limitar_caderas(uno)
        for n in uno: q[n][s] = uno[n][0]
    return giro


_cache = {}
def convertir(ruta, bucle):
    """-> dict con frec, N, q[hueso][muestra] (xyzw w>=0; todos los huesos del motor), mascara (set de huesos con dato en esa .mab)."""
    k = (ruta, bucle)
    if k in _cache: return _cache[k]
    m = mab.leer_mab((DR.STAND / ruta).read_bytes())
    estatico = m["fc"] == 0
    if estatico:                                       # pose estatica (solo constantes): dos muestras iguales
        freq, N = 1.0, 2; rotd = [[tuple(m["const"].get(i, DR.LKS[i][2]))] * N for i in range(len(DR.DN))]
        psi = DR.rumbo(rotd[0]); c, sn = math.cos(-psi), math.sin(-psi); Rz = np.array([[c, -sn, 0], [sn, c, 0], [0, 0, 1.0]])
        rotd[0] = [DR.m2q(Rz @ DR.q2m(q)) for q in rotd[0]]
    else: freq, N, rotd = DR.muestrear(ruta, None, bucle)
    conv = DR._convertir(rotd, N); q = {n: [DR.m2q(conv[s][1][SI[n]]) for s in range(N)] for n in HUESOS}
    con = set(m["anim"]) | set(m["const"]); mask = set()
    for n in HUESOS:
        if n in DR.INV: ok = DR.DI[DR.INV[n]] in con
        else: ok = True                                   # relleno: del reposo, lo pone la parte que lo reclame
        if ok: mask.add(n)
    r = {"frec": freq, "N": N, "q": q, "mask": mask, "estatico": estatico}; _cache[k] = r; return r


def angulo(a, b):
    d = abs(sum(x * y for x, y in zip(a, b))); return math.degrees(2 * math.acos(min(1.0, d)))


def pos_pies(r):
    """posiciones de pies/dedos relativas a la pelvis por muestra (FK) -> lista de dict"""
    fu = {"nombres": HUESOS, "rot": [r["q"][n] for n in HUESOS]}; out = []
    for s in range(r["N"]):
        P = DR.posiciones_snowdrop(fu, s); p0 = P["C_pelvis"]; out.append({n: P[n] - p0 for n in ("L_foot", "R_foot", "L_toeBase", "R_toeBase")})
    return out


def zancada(pp, bucle):
    """-> (zancada_m, direccion_grados Snowdrop atan2(x,z)): desplazamiento horizontal del pie de apoyo (el mas bajo) por ciclo."""
    n = len(pp) - 1 if bucle else len(pp); d = np.zeros(2); usados = 0; tot = 0
    low = lambda p, l: min(p[f"{l}_foot"][1], p[f"{l}_toeBase"][1])
    for i in range(n):
        j = (i + 1) % n if bucle else i + 1
        if j >= len(pp): break
        a, b = pp[i], pp[j]; tot += 1
        sa = "L" if low(a, "L") < low(a, "R") else "R"; sb = "L" if low(b, "L") < low(b, "R") else "R"
        if sa != sb: continue
        usados += 1; d += -np.array([b[f"{sa}_foot"][0] - a[f"{sa}_foot"][0], b[f"{sa}_foot"][2] - a[f"{sa}_foot"][2]])
    if not usados: return 0.0, 0.0
    d *= tot / usados
    return float(np.linalg.norm(d)), math.degrees(math.atan2(d[0], d[1]))


def girar_y(q, grados):
    a = math.radians(grados) / 2; return DR.qmul((0.0, math.sin(a), 0.0, math.cos(a)), q)


def media_angular(v):
    return math.degrees(math.atan2(sum(math.sin(math.radians(a)) for a in v), sum(math.cos(math.radians(a)) for a in v)))


def rumbo_pecho(q):
    """Rumbo medio (grados Snowdrop, + = derecha) del pecho (C_spine_04) con la pelvis del flujo."""
    out = []
    for s in range(len(q["C_pelvis"])):
        G = DR.q2m(q["C_pelvis"][s])
        for n in ("C_spine_01", "C_spine_02", "C_spine_03", "C_spine_04"): G = G @ DR.q2m(q[n][s])
        out.append(math.degrees(math.atan2(G[0, 2], G[2, 2])))
    return media_angular(out)


def rumbo_caderas(q):
    o = DR.S_POS[SI["R_upperLeg"]] - DR.S_POS[SI["L_upperLeg"]]
    v = [DR.q2m(x) @ o for x in q["C_pelvis"]]
    return media_angular([math.degrees(math.atan2(-a[2], a[0])) for a in v])


def limitar_caderas(q):
    """Deja la linea de caderas a CADERAS_MAX como mucho: gira la pelvis y compensa en los muslos (su orientacion en el mundo no cambia)."""
    h = rumbo_caderas(q); exceso = h - max(-CADERAS_MAX, min(CADERAS_MAX, h)); exceso = max(-TRASPASO_MAX, min(TRASPASO_MAX, exceso))
    if abs(exceso) < 0.5: return 0.0
    nueva = [girar_y(x, -exceso) for x in q["C_pelvis"]]
    for n in ("L_upperLeg", "R_upperLeg"):
        q[n] = [DR.qmul((-p[0], -p[1], -p[2], p[3]), DR.qmul(v, l)) for p, v, l in zip(nueva, q["C_pelvis"], q[n])]
    q["C_pelvis"] = nueva; return exceso


def submuestrear(q, k):
    return {n: [DR.slerp(v[i], v[i + 1], j / k) for i in range(len(v) - 1) for j in range(k)] + [v[-1]] for n, v in q.items()}


def vuelo(y, lado, k):
    """El .mab no trae traslacion de pelvis y la altura por FK clava siempre el pie mas bajo: en los tramos sin apoyo (lado None, en los
    fotogramas originales) el cuerpo esta en el aire, asi que la pelvis sube en arco y el pie que avanza no roza el suelo."""
    n = len(lado); y = list(y[:-1]); m = len(y)
    if all(l is None for l in lado) or all(l is not None for l in lado): return y + [y[0]]
    ini = next(i for i in range(n) if lado[i] is None and lado[i - 1] is not None)
    i = 0
    while i < n:
        a = (ini + i) % n
        if lado[a] is not None: i += 1; continue
        largo = 1
        while lado[(a + largo) % n] is None: largo += 1
        for s in range(largo * k + 1): y[(a * k + s) % m] += VUELO_M * math.sin(math.pi * s / (largo * k))
        i += largo
    return y + [y[0]]


def avances(pp, y, angulo_g, bucle):
    """Por intervalo entre fotogramas: metros que retrocede el punto de apoyo (None sin apoyo) y que pie es."""
    a = math.radians(angulo_g); dx, dz = math.sin(a), math.cos(a); ds, lado = [], []
    for i in range(len(pp) - 1):
        mejor = None
        for k, n in enumerate(PIES):
            h0 = y[i] + pp[i][n][1] - REPOSO_Y[k]; h1 = y[i + 1] + pp[i + 1][n][1] - REPOSO_Y[k]
            d = -((pp[i + 1][n][0] - pp[i][n][0]) * dx + (pp[i + 1][n][2] - pp[i][n][2]) * dz)
            if h0 < CONTACTO_M and h1 < CONTACTO_M and d > 0 and (mejor is None or h0 + h1 < mejor[0]): mejor = (h0 + h1, d, n[0])
        ds.append(mejor[1] if mejor else None); lado.append(mejor[2] if mejor else None)
    return ds, lado


def rellenar(ds, bucle):
    """Sin apoyo (vuelo) el cuerpo sigue: en bucle la media de los apoyos; fuera de bucle, interpolado. En bucle ademas se acota."""
    ok = [i for i, d in enumerate(ds) if d is not None]
    if not ok: return None
    if bucle:
        m = sum(ds[i] for i in ok) / len(ok)
        return [min(max(m if d is None else d, DS_LIMITES[0] * m), DS_LIMITES[1] * m) for d in ds]
    return [float(x) for x in np.interp(range(len(ds)), ok, [ds[i] for i in ok])]


def talon_izquierdo(lado):
    """Fotograma en que empieza el apoyo izquierdo (el anterior apoyo era el derecho); con varios, el de apoyo mas largo."""
    n = len(lado); mejor = None
    for i in range(n):
        if lado[i] != "L": continue
        j = 1
        while j < n and lado[(i - j) % n] is None: j += 1
        if lado[(i - j) % n] != "R": continue
        largo = 0
        while largo < n and lado[(i + largo) % n] in ("L", None): largo += 1
        if mejor is None or largo > mejor[0]: mejor = (largo, i)
    return mejor[1] if mejor else None


def tabla_inversa(ds, i0):
    n = len(ds); S = [0.0]
    for k in range(n): S.append(S[-1] + ds[(i0 + k) % n])
    return [float(x) for x in np.interp(np.linspace(0, S[-1], K_TABLA + 1), S, [i0 + k for k in range(n + 1)])]


def en_tabla(c, fase):
    """Posiciones de los pies del ciclo c en la fase (0..1 desde el talon izquierdo)."""
    x = (fase % 1.0) * K_TABLA; k = min(int(x), K_TABLA - 1); T = c["_tabla"]; u = (T[k] + (T[k + 1] - T[k]) * (x - k)) % (c["n"] - 1)
    return pies_en(c["_pp"], u)


def pies_en(pp, u):
    i = min(int(u), len(pp) - 2); f = u - i
    return np.concatenate([pp[i][n] * (1 - f) + pp[i + 1][n] * f for n in PIES])


def emparejar(C):
    """fase_salida de cada tr_start y fotograma de entrada de cada tr_stop por fase, comparando pies (posicion y direccion) con el ciclo."""
    por = {c["nombre"]: c for c in C}
    ciclos = [por["walk_low_stdissue_+000"], por["run_low_stdissue_+000"], por["sprint_low_stdissue"]]
    for c in C:
        if c["tipo"] == "tr_start" and c.get("_dist") and c["angulo"] == 0:
            L = ciclos[c["variante"]]; n = c["n"]; a, b = pies_en(c["_pp"], n - 1), pies_en(c["_pp"], n - 2)
            paso = (L["_dist"] / (L["n"] - 1)) / L["_dist"]
            c["_salida"] = min((np.sum((a - en_tabla(L, j / 64)) ** 2) + np.sum((b - en_tabla(L, j / 64 - paso)) ** 2), j / 64) for j in range(64))[1]
        if c["tipo"] == "tr_stop" and c["angulo"] == 0:
            L = ciclos[c["variante"]]; tope = 0.6 * (c["n"] - 1); us = np.arange(0, tope, 0.25); paso = 1.0 / (L["n"] - 1)
            c["_entrada"] = [float(min((np.sum((pies_en(c["_pp"], u + 1) - en_tabla(L, j / K_PARADA)) ** 2)
                                        + np.sum((pies_en(c["_pp"], u) - en_tabla(L, j / K_PARADA - paso)) ** 2), u) for u in us)[1]) for j in range(K_PARADA)]


def bloque_rdx3(C):
    out = bytearray(b"RDX3" + struct.pack("<II", 3, len(C)))
    for lado in "LR":
        for n in ("upperLeg", "lowerLeg", "foot", "toeBase"): out += struct.pack("<3f", *DR.S_POS[SI[f"{lado}_{n}"]])
    out += struct.pack("<4f", *REPOSO_Y)
    for c in C:
        d = c.get("_dist", 0.0); v = d / ((c["n"] - 1) / c["fps"]) if d else 0.0
        out += struct.pack("<3f33f16f", d, v, c.get("_salida", 0.0), *c.get("_tabla", [0.0] * 33), *c.get("_entrada", [0.0] * 16))
    return out


def main():
    C = catalogo(); res = []; avisos = []; y_rep = None; descartes = []
    C += transiciones_direccion(descartes)
    for c in C:
        bucle = c["tipo"] in BUCLE; r = convertir(c["ruta"], bucle); N = r["N"]; q = dict(r["q"])      # copia: el mismo .mab sirve a low y up
        if es_transicion(c):                                # sin la correccion de rumbo por clip: orientadas segun su avance
            q = DR.clip_personaje(c["ruta"], HUESOS)[2]; c["giro"] = [round(g, 2) for g in orientar_transicion(c, q, N)]
        part = c["parte"]
        sel = {n for n in HUESOS if (part == "full" or (n in UP) == (part == "up")) and n in r["mask"]}
        if part == "up": sel.add("C_pelvis")
        c.update(bucle=bucle, fps=r["frec"], n=N)
        marcha = c["tipo"] in ("walk", "run", "sprint")
        con_pasos = marcha and not r["estatico"]
        if con_pasos:                                       # rumbo por direccion de avance: todos los .mab avanzan por el mismo eje del mundo
            th0 = zancada(pos_pies({"q": q, "N": N}), bucle)[1]; c["angulo_fk_raw"] = th0
            d = ((c["angulo"] if part == "low" else 0) - th0 + 180) % 360 - 180
            if abs(d) > 20 or part == "up":
                q["C_pelvis"] = [girar_y(x, d) for x in q["C_pelvis"]]; c["rumbo_extra"] = round(d, 1)
        # pelvis Y (con las piernas ya orientadas; el limite de caderas no mueve los pies en altura)
        if marcha and part == "low": c["caderas_extra"] = round(limitar_caderas(q), 1)
        pp = pos_pies({"q": q, "N": N}) if c["tipo"] in SUELO or es_transicion(c) else None
        y = PF.alturas_pelvis(HUESOS, [q[n] for n in HUESOS], N, bucle) if c["tipo"] in SUELO or es_transicion(c) else None
        if c["tipo"] in ("run", "sprint") and part == "low" and con_pasos:
            lado0 = avances(pp, y, c["angulo"], bucle)[1]; k = SUBMUESTRAS
            q = submuestrear(q, k); N = (N - 1) * k + 1; r = {"frec": r["frec"] * k, "estatico": False}; c.update(fps=r["frec"], n=N, sub=k)
            pp = pos_pies({"q": q, "N": N}); y = vuelo(PF.alturas_pelvis(HUESOS, [q[n] for n in HUESOS], N, bucle), lado0, k)
        # fase del talon izquierdo, avance y tabla de distancia
        fu = {"nombres": HUESOS, "rot": [q[n] for n in HUESOS], "muestras": N, "frecuencia": r["frec"], "bucle": bucle}
        c["fase_s"] = DR.fase_L(fu) if marcha else 0.0
        c["fase"] = c["fase_s"] * r["frec"] / (N - 1) if bucle else 0.0                      # fraccion de ciclo
        c["zancada"] = 0.0
        if marcha: c["zancada"], c["angulo_fk"] = zancada(pp, bucle)
        if es_transicion(c):
            modo = {"tr_start": "arranque", "tr_stop": "parada", "turn": "cambio"}[c["tipo"]]
            ds = DR.perfil_avance(DR.avance_apoyo({n: q[n] for n in DR.SN_PIERNAS}), c["angulo"], r["frec"], modo)
            c["_dist"] = sum(ds); c["_tabla"] = tabla_inversa(ds, 0); c["v_nat"] = c["_dist"] * r["frec"] / (N - 1)
        if con_pasos:
            ang = c["angulo"] if part == "low" else 0
            ds, lado = avances(pp, y, ang, bucle); ds = rellenar(ds, bucle)
            if ds:
                c["_dist"] = sum(ds)
                i0 = talon_izquierdo(lado)
                if i0 is None: i0 = int(round(c["fase"] * (N - 1))) % (N - 1)
                c["fase"] = i0 / (N - 1); c["zancada"] = c["_dist"]
                c["v_nat"] = c["_dist"] * r["frec"] / (N - 1)
                c["_tabla"] = tabla_inversa(ds, i0)
        if c["nombre"] == "idle_low_stdissue": y_rep = y[0]
        c["_y"] = y; c["_sel"] = sel; c["_q"] = q; c["_pp"] = pp
    # rumbo del pecho de los flujos up de apuntado: el arma apunta al frente igual que en el aimmid +000 de su marcha y arma
    ref = {(c["tipo"], c["arma"]): rumbo_pecho(c["_q"]) for c in C if c["parte"] == "up" and c["variante"] == 2 and c["angulo"] == 0 and c["tipo"] != "idle"}
    for c in C:
        k = (c["tipo"], c["arma"])
        if c["parte"] != "up" or c["variante"] == 0 or k not in ref: continue
        d = (ref[k] - rumbo_pecho(c["_q"]) + 180) % 360 - 180
        c["_q"]["C_pelvis"] = [girar_y(x, d) for x in c["_q"]["C_pelvis"]]; c["rumbo_extra"] = round((c.get("rumbo_extra", 0.0) + d + 180) % 360 - 180, 1)
    emparejar(C)
    for c in C:
        N = c["n"]; y = c["_y"] if c["_y"] is not None else [y_rep] * N
        if c["parte"] == "up": y = [y_rep] * N
        c["_t"] = y
    # autocomprobaciones
    chk = {"unitarios": 0, "costura_max": 0.0, "costura_mal": [], "suelo_min_cm": 1e9, "direccion": [], "w0_huesos": 0}
    rest = {}
    P0 = DR._fk(DR.S_REST_R, DR.S_POS, DR.SPAR)[1]; y0 = float(DR.S_POS[SI["C_pelvis"]][1])
    base = {c: float(P0[SI[c]][1]) - y0 for c in PF.PUNTOS}; suelo_ref = min(base.values())
    for c in C:
        q = c["_q"]; N = c["n"]
        for n in c["_sel"]:
            for s in range(N): chk["unitarios"] = max(chk["unitarios"], abs(sum(x * x for x in q[n][s]) - 1.0)) if True else 0
        if c["bucle"] and N > 3:
            mx = 0.0                                                  # salto de la costura (N-2 -> 0) menos el mayor paso interior, por hueso
            for n in c["_sel"]:
                pasos = [angulo(q[n][i], q[n][i + 1]) for i in range(N - 2)]; mx = max(mx, angulo(q[n][N - 2], q[n][0]) - max(pasos))
            c["costura"] = mx; chk["costura_max"] = max(chk["costura_max"], mx)
            if mx > 5: chk["costura_mal"].append((c["nombre"], round(mx, 1)))
        if c["tipo"] in SUELO and c["_pp"] is not None and c["parte"] != "up":
            pp = c["_pp"]; m = min(c["_t"][s] + min(pp[s][k][1] for k in pp[s]) - (y0 + suelo_ref) for s in range(N)) if False else None
            lo = 1e9
            for s in range(N):
                for k in ("L_foot", "R_foot", "L_toeBase", "R_toeBase"): lo = min(lo, c["_t"][s] + pp[s][k][1] - (y0 + base[k]))
            c["suelo_cm"] = lo * 100; chk["suelo_min_cm"] = min(chk["suelo_min_cm"], lo * 100)
        if c["tipo"] in ("walk", "run", "sprint") and c["parte"] == "low":
            chk["direccion"].append((c["nombre"], c["angulo"], round(c["angulo_fk"], 1), round(c["zancada"], 3)))
    # signo de +090
    pos90 = [f for f in chk["direccion"] if f[1] == 90]
    signo = 1 if not pos90 or sum(f[2] for f in pos90) > 0 else -1
    mal_dir = [f for f in chk["direccion"] if abs(((signo * f[2] - f[1]) + 180) % 360 - 180) > 20 and f[1] not in (180, -180)
               or (f[1] in (180, -180) and abs(abs(f[2]) - 180) > 20)]
    # escritura
    out = bytearray(b"RDM2" + struct.pack("<II", 2, len(HUESOS)))
    for n in HUESOS: b = n.encode(); out += struct.pack("<H", len(b)) + b
    out += struct.pack("<I", len(C))
    for c in C:
        nom = c["nombre"].encode(); out += struct.pack("<H", len(nom)) + nom
        while len(out) % 4: out += b"\0"
        out += struct.pack("<fIBBBBhBBff", c["fps"], c["n"], int(c["bucle"]), TIPOS.index(c["tipo"]), PARTES.index(c["parte"]), ARMAS.index(c["arma"]),
                           c["angulo"], c["variante"], 0, c["zancada"], c["fase"])
        for s in range(c["n"]):
            for n in HUESOS:
                if n in c["_sel"]: x = c["_q"][n][s]; out += struct.pack("<4f", *([-v for v in x] if x[3] < 0 else x))   # w>=0: con w<0 el nucleo lo da por sin dato
                else: out += struct.pack("<4f", 0, 0, 0, 0)
        for s in range(c["n"]): out += struct.pack("<3f", 0.0, c["_t"][s], 0.0)
    out += bloque_rdx3(C)
    OUT_BIN.write_bytes(bytes(out))
    cat = {"huesos": HUESOS, "signo_mas090": signo, "y_reposo": y_rep, "flujos": {}, "cobertura": {}}
    for c in C:
        cat["flujos"][c["nombre"]] = {k: (round(c[k], 4) if isinstance(c[k], float) else c[k]) for k in ("ruta", "tipo", "angulo", "arma", "parte", "variante", "bucle", "fps", "n", "zancada", "fase", "rumbo_extra", "angulo_fk_raw", "caderas_extra", "v_nat", "sub", "giro", "origen") if k in c}
        cat["flujos"][c["nombre"]]["angulo_fk"] = round(c.get("angulo_fk", 0.0), 1)
        if c["tipo"] in ("walk", "run", "sprint"): cat["cobertura"].setdefault(f"{c['tipo']}/{c['parte']}/{c['arma']}", []).append(c["angulo"])
    for k in cat["cobertura"]: cat["cobertura"][k] = sorted(set(cat["cobertura"][k]))
    cat["descartes"] = descartes
    OUT_JSON.write_text(json.dumps(cat, indent=1), encoding="utf8")
    print("clips descartados:"); [print("  ", d) for d in descartes]
    print(f"{len(C)} flujos, {len(HUESOS)} huesos, {len(out) / 1e6:.2f} MB; pelvis Y reposo {y_rep:.4f}")
    print("cobertura de angulos:"); [print("  ", k, v) for k, v in sorted(cat["cobertura"].items())]
    print("zancadas (m) y direccion FK (grados Snowdrop atan2(x,z)):"); [print("  ", f) for f in chk["direccion"]]
    print(f"signo de +090: FK da {[f[2] for f in pos90]} -> signo {signo:+d}; direcciones fuera de +-20: {mal_dir}")
    print(f"cuaterniones: max | |q|^2-1 | = {chk['unitarios']:.2e}")
    print(f"costura de bucle (salto de la costura menos el mayor paso interior, max por hueso): {chk['costura_max']:.1f} grados; >5: {len(chk['costura_mal'])} flujos {chk['costura_mal'][:12]}")
    cierre = max(angulo(c["_q"][n][-1], c["_q"][n][0]) for c in C if c["bucle"] for n in c["_sel"])
    print(f"cierre de bucle (ultimo fotograma frente al primero, max): {cierre:.3f} grados", "OK" if cierre <= 1 else "FALLA")
    print(f"pie por debajo del suelo (min, cm; positivo = por encima): {chk['suelo_min_cm']:.2f}")
    for c in C:
        if c["tipo"] in ("walk", "run", "sprint") and c["parte"] == "low":
            print(f"  {c['nombre']}: fase {c['fase']:.3f} ciclo, dist {c.get('_dist', 0):.2f} m, v_nat {c.get('v_nat', 0):.2f} m/s, caderas quitadas {c.get('caderas_extra', 0)}")
        if es_transicion(c): print(f"  {c['nombre']}: n={c['n']} dist {c.get('_dist', 0):.2f} m, {c['ruta'].split('/')[-1]}")


if __name__ == "__main__":
    main()
