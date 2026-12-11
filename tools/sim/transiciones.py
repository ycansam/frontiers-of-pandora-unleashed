"""Medidas de las transiciones: contra el ORIGINAL (original.py), pruebas bruscas y ventanas de la traza real del juego."""
from __future__ import annotations
from pathlib import Path
import numpy as np
import cuerpo, escenarios, medidas, motor, original, simulacion  # noqa: E401
from motor_sim import MUESTRA
ROOT = Path(__file__).resolve().parents[2]
TRAZA = ROOT / "work" / "rda_entrada.rde"
HZ = escenarios.HZ
UMBRAL = {"err_ref": 4.0, "jerk_ang": 8.0, "congelado": 0, "parpadeo": 0, "pop_180": 6.0}
CLAVES = ["err_ref", "jerk_ang", "congelado", "t_obj", "parpadeo", "pop_180", "desliz"]
HUESOS_J = ["C_pelvis", "C_spine_01", "C_spine_03", "C_spine_04"] + [f"{s}_{n}" for s in "LR" for n in ("upperLeg", "lowerLeg", "foot", "toeBase")]
PIERNAS = [n for n in HUESOS_J if n[0] in "LR"]


def _mul(a, b):
    ax, ay, az, aw = np.moveaxis(a, -1, 0); bx, by, bz, bw = np.moveaxis(b, -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], -1)


def velocidad_ang(q, dt=None):
    """q: n x huesos x 4 -> (n x huesos x 3) velocidad angular local en grados por fotograma de 60 Hz."""
    q = q / np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-9)
    d = _mul(q[1:], q[:-1] * np.array([-1.0, -1, -1, 1])); d = d * np.where(d[..., 3] < 0, -1, 1)[..., None]
    s = np.linalg.norm(d[..., :3], axis=-1); ang = 2 * np.arctan2(s, d[..., 3])
    w = np.degrees(d[..., :3] * (ang / np.maximum(s, 1e-9))[..., None])
    if dt is not None: w /= np.maximum(dt[1:], 1 / 240)[:, None, None] * HZ
    return np.concatenate([w[:1], w])


def jerk(q, mascara, dt=None) -> float:
    w = velocidad_ang(q, dt); j = np.linalg.norm(np.diff(w, axis=0), axis=-1).max(1)
    if dt is not None: j /= np.maximum(dt[1:], 1 / 60) * HZ
    j = np.concatenate([[0], j]); m = mascara.copy(); m[:2] = False
    return float(j[m].max()) if m.any() else 0.0


def congelados(q, v, mascara, dt=None) -> int:
    """Fotogramas en marcha (v>1) en que las piernas frenan de golpe a menos del 20 % de la velocidad angular anterior."""
    s = np.linalg.norm(velocidad_ang(q, dt), axis=-1).mean(1)
    mal = np.zeros(len(s), bool); mal[2:] = (s[2:] < 0.2 * s[1:-1]) & (s[1:-1] > 1.0) & (v[2:] > 1.0)
    return int((mal & mascara).sum())


def tramos(est, t):
    """-> [(estado, inicio s, duracion s)]"""
    ini = [0] + [i for i in range(1, len(est)) if est[i] != est[i - 1]] + [len(est)]
    return [(int(est[a]), float(t[a]), float(t[min(b, len(t) - 1)] - t[a])) for a, b in zip(ini, ini[1:])]


def parpadeos(est, t) -> int:
    return sum(1 for e, _, d in tramos(est, t)[1:-1] if d < 0.25 - 1e-6)


def _cols(nombres, huesos):
    return [nombres.index(h) for h in huesos]


def _celda(valor, umbral):
    return {"valor": None if valor is None else round(float(valor), 3), "umbral": None if umbral is None else round(float(umbral), 3),
            "pasa": valor is None or umbral is None or float(valor) <= umbral + 1e-9}


def _jerk_original(nombre) -> float:
    """Jerk de la secuencia original (sin los empalmes entre clips). Sin referencia: el de los ciclos y el salto que intervienen."""
    if nombre in original.NOMBRES:
        r = original.referencia(nombre); q = r.q; m = np.ones(len(q), bool)
        for c in r.cortes: m[max(c - 2, 0):c + 3] = False
        return jerk(q[:, _cols(original.HUESOS, HUESOS_J)], m)
    peor = 0.0
    for c in (original.ciclo("run"), original.salto("middle_mobile")):
        n = int(c.dur * HZ); q = np.array([c.pose(i * c.fps / HZ)[0] for i in range(n)])
        peor = max(peor, jerk(q[:, _cols(original.HUESOS, HUESOS_J)], np.ones(n, bool)))
    return peor


def _t_obj(est, t, t0, destino):
    """Segundos desde la orden hasta que el motor entra en el estado destino y se queda."""
    d = motor.ESTADOS.index(destino)
    for e, ini, dur in tramos(est, t):
        if e == d and ini + dur > t0 + 0.25 and (dur >= 0.25 or ini + dur >= t[-1] - 0.02): return max(ini - t0, 0.0)
    return float(t[-1] - t0)


def pop_180(arma) -> float:
    """El rumbo oscila a un lado y otro de +-180 corriendo hacia atras: no debe cambiar la pose frente a un rumbo fijo."""
    a = escenarios.entradas(escenarios.CRUCE); a[:, 5] = 176; b = a.copy(); t = np.arange(len(a)) / HZ
    b[(t >= 2.0) & ((t * 5).astype(int) % 2 == 1), 5] = -176
    x, y = motor.ejecutar(a, arma), motor.ejecutar(b, arma); i = _cols(x["nombres"], PIERNAS + ["C_pelvis"])
    d = np.abs((x["q"][:, i] * y["q"][:, i]).sum(-1)).clip(0, 1)
    return float(np.degrees(2 * np.arccos(d)).mean(1)[int(2 * HZ):].max())


def medir(nombre, arma=1) -> dict:
    r = simulacion.simular(nombre, arma); s = r["sim"]; n = r["n"]; t = np.arange(n) / HZ; ref = r["ref"]; est = s["est"]
    v = s["ent"][:, 0]; qj = s["q"][:, _cols(s["nombres"], HUESOS_J)].astype(float)
    err = t_obj = lim = None; dentro = None
    if ref:
        win = (t >= ref.t0 - 0.1) & (t <= ref.t0 + ref.dur + 0.25)
        a = original.direcciones(r["q"][:, _cols(s["nombres"], original.HUESOS)]); b = original.direcciones(ref.q)
        e = original.angulo_dir(a, b); err = float((e[win] * ref.seg[win]).sum() / ref.seg[win].sum())
        m = win.copy()                                  # informativo: sin los 0,2 s tras cada empalme de la referencia (corte seco)
        for c in ref.cortes: m[c:c + int(0.2 * HZ)] = False
        dentro = float((e[m] * ref.seg[m]).sum() / max(ref.seg[m].sum(), 1))
        t_obj, lim = _t_obj(est, t, ref.t0, ref.destino), ref.dur + 0.05
    else:
        t0 = 1.0 if nombre == "brusco_0a5" else 3.0; win = t >= t0 - 0.2
        if nombre == "brusco_0a5": t_obj, lim = _t_obj(est, t, t0, "LOCO"), original.transicion("idle/corp_idle_tr_run_+000_stdissue_safe.mab", "tr_start", 1, 0, 0, True).dur + 0.05
        elif nombre in ("dip_v_0.15s", "aire_falso_0.1s"): t_obj, lim = _t_obj(est, t, t0, "LOCO"), 0.35
    jr = _jerk_original(nombre)
    suelo = np.array([motor.ESTADOS[x] == "LOCO" for x in est]) & ~r["fundido"] & win
    desl = medidas._deslizamiento(r["J"], r["vel"], suelo)
    vm = float(np.median(v[suelo])) if suelo.any() else 0.0
    return {"err_ref": _celda(err, UMBRAL["err_ref"]), "jerk_ang": _celda(jerk(qj, win), max(UMBRAL["jerk_ang"], 1.5 * jr)),
            "congelado": _celda(congelados(qj, v, win), UMBRAL["congelado"]), "t_obj": _celda(t_obj, lim), "parpadeo": _celda(parpadeos(est, t), UMBRAL["parpadeo"]),
            "pop_180": _celda(pop_180(arma) if nombre == escenarios.CRUCE else None, UMBRAL["pop_180"]),
            "desliz": _celda(float(np.mean(desl)) if desl else None, medidas.umbral_desliz(vm)),
            "_err_sin_empalmes": None if dentro is None else round(dentro, 2), "_estados": [(motor.ESTADOS[e], round(i, 2)) for e, i, _ in tramos(est, t)]}


# ---------------------------------------------------------------- traza real del juego
def leer_traza():
    """-> (entradas n x 8 con dt, indices donde cambia el estado grabado) o None."""
    if not TRAZA.exists(): return None
    d = TRAZA.read_bytes(); m = np.frombuffer(d, dtype=MUESTRA, offset=8, count=(len(d) - 8) // MUESTRA.itemsize)
    dt = np.diff(m["t"].astype(float), prepend=m["t"][0]); dt[(dt <= 0) | (dt > 0.5)] = 1 / HZ
    a = np.stack([m["v"], m["amb"] & 1, (m["amb"] >> 1) & 1, (m["amb"] >> 2) & 1, m["pitch"], m["angulo"], m["rot"], np.minimum(dt, 0.1)], 1).astype(np.float32)
    return a, np.nonzero(np.diff(m["estado"]))[0] + 1


def medir_traza(arma=1):
    """Ventanas de +-1 s alrededor de cada cambio de estado grabado."""
    tr = leer_traza()
    if tr is None: return None
    ent, cambios = tr; dt = ent[:, 7].astype(float); t = np.cumsum(dt); win = np.zeros(len(ent), bool)
    for c in cambios: win[np.searchsorted(t, t[c] - 1.0):np.searchsorted(t, t[c] + 1.0)] = True
    s = motor.ejecutar(ent, arma); qj = s["q"][:, _cols(s["nombres"], HUESOS_J)].astype(float); est = s["est"]
    dur = float(dt[win].sum())
    ini = [i for i in range(1, len(est)) if est[i] != est[i - 1]]
    cortos = sum(1 for a, b in zip(ini, ini[1:]) if t[b] - t[a] < 0.25 - 1e-6 and win[a])
    w = velocidad_ang(qj, dt); j = np.concatenate([[0], np.linalg.norm(np.diff(w, axis=0), axis=-1).max(1) / np.maximum(dt[1:] * HZ, 1)])
    return {"ventanas_s": round(dur, 1), "jerk_ang": round(float(j[win].max()), 2), "jerk_p99": round(float(np.percentile(j[win], 99)), 2),
            "fotogramas_jerk>8": int((j[win] > 8).sum()), "congelado": congelados(qj, ent[:, 0], win, dt),
            "parpadeo": cortos, "parpadeo_por_10s": round(10 * cortos / dur, 2), "pasa_parpadeo": 10 * cortos / dur <= 1.0}
