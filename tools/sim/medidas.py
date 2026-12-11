"""Medidas de calidad de una simulacion y sus umbrales. Cada medida es (valor, umbral) y PASA si valor <= umbral."""
from __future__ import annotations
import math, struct
import numpy as np
import cuerpo as CU
import dunia
import escenarios
import motor

# clave -> (titulo de columna, umbral, que mide)
UMBRALES = {
    "desliz": ("desliz m/s", None, "velocidad horizontal media del pie apoyado respecto al suelo (umbral: max(0,15, 15 % de v); quieto 0,05)"),
    "penetra": ("penetra cm", 2.0, "cuanto baja tobillo o puntera de su altura de reposo (en el suelo)"),
    "flota": ("flota cm", 4.0, "separacion del pie mas bajo en reposo asentado"),
    "salto": ("salto deg", 25.0, "mayor giro local de un hueso entre dos fotogramas, fuera de transiciones"),
    "salto_tr": ("salto tr deg", 30.0, "lo mismo durante las transiciones (0,25 s tras un cambio)"),
    "costura": ("costura deg", 3.0, "discontinuidad al cerrar los bucles de los flujos usados"),
    "muneca": ("muneca cm", 5.0, "muneca respecto al hombro frente a Dunia escalado al brazo"),
    "puntas": ("puntas cm", 2.5, "ultima falange respecto a la muneca frente a Dunia escalado a la mano"),
    "manos": ("manos cm", 5.0, "error de la distancia entre manos frente a Dunia escalado"),
    "brazo_torso": ("brazo-torso cm", 4.0, "solape de las capsulas de antebrazo/mano con la del torso (media del peor lado)"),
    "pecho": ("pecho deg", 12.0, "rumbo de la linea de hombros frente al que mandan los flujos de tren superior (con su propia pelvis), asentado"),
    "rumbo": ("rumbo deg", 25.0, "giro medio de la linea de caderas respecto al frente del personaje, asentado"),
    "nan": ("NaN", 0.0, "valores no finitos en la pose o en las posiciones"),
}
SUELO = {"REPOSO", "ARRANQUE", "LOCO", "PARADA", "GIRO", "ATERR", "CAMBIO"}
PIES = ("L_foot", "R_foot", "L_toeBase", "R_toeBase")


def umbral_desliz(v: float) -> float:
    return 0.05 if v < 0.05 else max(0.15, 0.15 * v)


def _deslizamiento(J, vel, mask):
    alto = CU.altura_reposo(); vals = []
    for i in range(1, len(J)):
        if not mask[i] or not mask[i - 1]: continue
        for lado in "LR":
            m = []
            for p in (f"{lado}_foot", f"{lado}_toeBase"):
                a, b = J[i - 1, CU.J[p]], J[i, CU.J[p]]
                if a[1] - alto[p] < 0.025 and b[1] - alto[p] < 0.025:
                    d = (b - a)[[0, 2]] * escenarios.HZ + vel[i]; m.append(math.hypot(*d))
            if m: vals.append(min(m))
    return vals


def _ang_q(a, b):
    d = np.abs((a * b).sum(-1)) / (np.linalg.norm(a, axis=-1) * np.linalg.norm(b, axis=-1))
    return np.degrees(2 * np.arccos(np.clip(d, 0, 1)))


def _costuras() -> dict:
    """Por flujo en bucle de work/rda_motor_flujos.bin: grados de discontinuidad al cerrar (extremos distintos o paso mayor que los interiores).
    Los flujos con fotogramas intermedios (catalogo "sub") se miden en los fotogramas del .mab: si no, los pasos saldrian divididos por "sub"."""
    d = motor.FLUJOS.read_bytes(); nh = struct.unpack_from("<I", d, 8)[0]; p = 12; out = {}
    for _ in range(nh): p += 2 + struct.unpack_from("<H", d, p)[0]
    nf = struct.unpack_from("<I", d, p)[0]; p += 4
    for _ in range(nf):
        ln = struct.unpack_from("<H", d, p)[0]; nom = d[p + 2:p + 2 + ln].decode(); p += 2 + ln; p = (p + 3) & ~3
        n = struct.unpack_from("<I", d, p + 4)[0]; bucle = d[p + 8]; p += 24
        q = np.frombuffer(d, "<f4", n * nh * 4, p).reshape(n, nh, 4); p += n * nh * 16 + n * 12
        k = dunia.CAT[nom].get("sub", 1); q = q[::k]; n = len(q) if k > 1 else n
        if not bucle or n < 4: continue
        ok = (q[:, :, 3] > 0).all(0); a = q[:, ok]
        if not ok.any(): continue
        pasos = _ang_q(a[:-2], a[1:-1])
        out[nom] = float(max(_ang_q(a[-1], a[0]).max(), (_ang_q(a[-2], a[-1]) - pasos.max(0)).max(), 0.0))
    return out


def _seg_seg(p1, q1, p2, q2) -> float:
    """Distancia minima entre dos segmentos (muestreo de uno y proyeccion sobre el otro)."""
    t = np.linspace(0, 1, 21)[:, None]; a = p1 + (q1 - p1) * t; d = q2 - p2
    u = np.clip(((a - p2) @ d) / max(float(d @ d), 1e-12), 0, 1)
    return float(np.linalg.norm(a - (p2 + u[:, None] * d), axis=1).min())


def _brazo_torso(J) -> float:
    g = lambda n: J[CU.J[n]]; peor = 0.0
    for l in "LR":
        codo = (g(f"{l}_upperArm") + g(f"{l}_lowerArm")) / 2
        for a, b, r in ((codo, g(f"{l}_lowerArm"), .045), (g(f"{l}_lowerArm"), g(f"{l}_hand"), .038), (g(f"{l}_hand"), g(f"{l}_fingerMiddle_01"), .032)):
            peor = max(peor, 0.115 + r - _seg_seg(a, b, g("C_spine_01"), g("C_spine_04")))
    return peor * 100


def _al_pecho(J):
    """Gira cada fotograma alrededor de Y para dejar la linea de hombros en el eje X: las manos se comparan respecto al pecho; hacia donde
    mira el pecho lo mide la medida "pecho"."""
    h = J[:, CU.J["R_upperArm"]] - J[:, CU.J["L_upperArm"]]; a = np.arctan2(-h[:, 2], h[:, 0]); c, s = np.cos(a)[:, None], np.sin(a)[:, None]
    x, y, z = J[..., 0], J[..., 1], J[..., 2]
    return np.stack([c * x - s * z, y, s * x + c * z], -1)


def _manos(J, Jd):
    """-> (error muneca, error puntas, error distancia entre manos) en cm, medios por fotograma."""
    J, Jd = _al_pecho(J), _al_pecho(Jd)
    n = lambda a, b: np.linalg.norm(a - b, axis=-1)
    largo = lambda X, a, b: float(n(X[0, CU.J[a]], X[0, CU.J[b]]))
    mu, pu = [], []; k_brazo = 1.0
    for l in "LR":
        brazo = lambda X: largo(X, f"{l}_upperArm", f"{l}_lowerArm") + largo(X, f"{l}_lowerArm", f"{l}_hand")
        k_brazo = brazo(J) / brazo(Jd); k_mano = largo(J, f"{l}_hand", f"{l}_fingerMiddle_01") / largo(Jd, f"{l}_hand", f"{l}_fingerMiddle_01")
        rel = lambda X, a, b: X[:, CU.J[a]] - X[:, CU.J[b]]
        mu.append(n(rel(J, f"{l}_hand", f"{l}_upperArm"), rel(Jd, f"{l}_hand", f"{l}_upperArm") * k_brazo))
        for t in [f"{l}_finger{f}_03" for f in CU.DEDOS] + [f"{l}_fingerThumb_02"]:
            pu.append(n(rel(J, t, f"{l}_hand"), rel(Jd, t, f"{l}_hand") * k_mano))
    dist = lambda X: n(X[:, CU.J["L_hand"]], X[:, CU.J["R_hand"]])
    return float(np.mean(mu)) * 100, float(np.mean(pu)) * 100, float(np.mean(np.abs(dist(J) - dist(Jd) * k_brazo))) * 100


def medir(r: dict) -> dict:
    """r: resultado de simulacion.simular. -> {clave: {valor, umbral, pasa}} (valor None = no aplica)."""
    s = r["sim"]; n = r["n"]; t = np.arange(n) / escenarios.HZ; est = r["estados"]; J = r["J"]; fund = r["fundido"]
    suelo = np.array([e in SUELO for e in est])
    estable = np.array([e in ("REPOSO", "LOCO") for e in est]) & ~fund
    if r["nombre"] not in ("salto", "giro", "ciclo"): estable &= t >= escenarios.ESTABLE_DESDE
    v = float(np.median(s["ent"][estable, 0])) if estable.any() else 0.0
    desl = _deslizamiento(J, r["vel"], estable)
    alto = CU.altura_reposo(); hp = np.stack([J[:, CU.J[p], 1] - alto[p] for p in PIES], 1)
    vivos = (s["q"][1:, :, 3] > 0) & (s["q"][:-1, :, 3] > 0)
    saltos = np.where(vivos, _ang_q(r["q"][1:], r["q"][:-1]), 0.0).max(1); tr = fund[1:]
    cost = _costuras(); usados = {f for fr in r["flujos"] for f in fr}
    idx = np.where(estable)[0]
    mu, pu, ma = _manos(J[idx], r["Jd"][idx]) if len(idx) else (None, None, None)
    bt = float(np.mean([_brazo_torso(J[i]) for i in idx[::4]])) if len(idx) else None
    reposo = np.array([e == "REPOSO" for e in est]) & estable
    cad = J[idx, CU.J["R_upperLeg"]] - J[idx, CU.J["L_upperLeg"]]
    rumbo = float(abs(np.degrees(np.arctan2(-cad[:, 2], cad[:, 0])).mean())) if len(idx) else None
    h = J[idx, CU.J["R_upperArm"]] - J[idx, CU.J["L_upperArm"]]; d = np.stack([h[:, 2] * -1, h[:, 0]], 1)    # frente del pecho (x, z)
    ref = r["pecho_ref"][idx]; ok = np.linalg.norm(ref, axis=1) > 1e-6
    dif = np.degrees(np.arctan2(d[:, 0], d[:, 1]) - np.arctan2(ref[:, 0], ref[:, 1]))
    val = {
        "pecho": float(np.abs((dif[ok] + 180) % 360 - 180).mean()) if ok.any() else None,
        "rumbo": rumbo,
        "desliz": float(np.mean(desl)) if desl else None,
        "penetra": float(max(0.0, -hp[suelo].min()) * 100) if suelo.any() else None,
        "flota": float(max(0.0, hp[reposo].min(1).max()) * 100) if reposo.any() else None,
        "salto": float(saltos[~tr].max()) if (~tr).any() else None,
        "salto_tr": float(saltos[tr].max()) if tr.any() else None,
        "costura": max((cost.get(f, 0.0) for f in usados), default=None),
        "muneca": mu, "puntas": pu, "manos": ma, "brazo_torso": bt,
        "nan": float(np.sum(~np.isfinite(s["q"])) + np.sum(~np.isfinite(s["pelvis"])) + np.sum(~np.isfinite(J)) + np.sum(~np.isfinite(r["Jd"]))),
    }
    out = {}
    for k, (_, u, _) in UMBRALES.items():
        u = umbral_desliz(v) if k == "desliz" else u
        x = val[k]
        if k == "desliz" and x is None and estable.any():           # asentado y sin ningun apoyo: tambien es un fallo
            out[k] = {"valor": None, "umbral": u, "pasa": False, "nota": "sin apoyo"}; continue
        out[k] = {"valor": None if x is None else round(float(x), 3), "umbral": round(u, 3), "pasa": x is None or float(x) <= u + 1e-9}
    out["_info"] = {"v": round(v, 2), "fotogramas": n, "estables": int(estable.sum()), "flujos": len(usados)}
    return out


def dunia_referencia(r: dict) -> dict:
    """Las mismas medidas de pies y torso sobre el original Dunia, para separar fallo de retarget de fallo del clip."""
    est = r["estados"]; t = np.arange(r["n"]) / escenarios.HZ
    estable = np.array([e in ("REPOSO", "LOCO") for e in est]) & ~r["fundido"]
    if r["nombre"] not in ("salto", "giro", "ciclo"): estable &= t >= escenarios.ESTABLE_DESDE
    Jd = r["Jd"]; idx = np.where(estable)[0]
    pies = dunia.altura_pie_reposo(); alto = CU.altura_reposo(); J = Jd.copy()
    for p in PIES: J[:, CU.J[p], 1] += alto[p] - pies[p]
    desl = _deslizamiento(J, r["vel"], estable)
    return {"desliz": round(float(np.mean(desl)), 3) if desl else None,
            "brazo_torso": round(float(np.mean([_brazo_torso(Jd[i]) for i in idx[::4]])), 3) if len(idx) else None}
