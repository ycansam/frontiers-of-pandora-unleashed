"""El original Dunia (.mab) del mismo fotograma que reproduce el nucleo: los flujos y pesos que informa rda_motor_core.c (traza) y su FK."""
from __future__ import annotations
import json, math, os, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import dunia_retarget as DR  # noqa: E402
import mab  # noqa: E402
import cuerpo as CU  # noqa: E402
CAT = json.loads((Path(os.environ.get("RDA_SALIDA") or ROOT / "work") / "rda_motor_catalogo.json").read_text(encoding="utf8"))["flujos"]
ARRIBA = np.array([DR._hijo_de_spine(i) for i in range(len(DR.DN))])
_clips = {}


def clip(nombre: str):
    """-> (fps, n, bucle, fase, quats n x huesos x 4) del .mab original, con las mismas correcciones de rumbo que el flujo convertido
    (incluido rumbo_extra del catalogo): la comparacion mide el retarget; el giro del cuerpo lo mide la medida "rumbo"."""
    if nombre in _clips: return _clips[nombre]
    f = CAT[nombre]; m = mab.leer_mab((DR.STAND / f["ruta"]).read_bytes())
    if "giro" in f:                                      # transiciones: marco personaje y giro por muestra
        rotd = DR.muestrear(f["ruta"], None, False, False)[2]; C = DR.modelo()["C"]
        for s, g in enumerate(f["giro"]):
            a = math.radians(DR.MUNDO_A_PERSONAJE + g); c, sn = math.cos(a), math.sin(a)
            rotd[0][s] = DR.m2q(C.T @ np.array([[c, 0, sn], [0, 1, 0], [-sn, 0, c]]) @ C @ DR.q2m(rotd[0][s]))
    elif m["fc"] == 0:
        rotd = [[tuple(m["const"].get(i, DR.LKS[i][2]))] * 2 for i in range(len(DR.DN))]
        psi = DR.rumbo(rotd[0]); c, s = math.cos(-psi), math.sin(-psi); Rz = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
        rotd[0] = [DR.m2q(Rz @ DR.q2m(q)) for q in rotd[0]]
    else:
        rotd = DR.muestrear(f["ruta"], None, f["bucle"])[2]
    if f.get("rumbo_extra"):
        C = DR.modelo()["C"]; a = math.radians(f["rumbo_extra"]); c, s = math.cos(a), math.sin(a)
        Rz = C.T @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]) @ C
        rotd[0] = [DR.m2q(Rz @ DR.q2m(q)) for q in rotd[0]]
    q = np.array(rotd, float).transpose(1, 0, 2); k = f.get("sub", 1)
    if k > 1:                                                    # el flujo tiene fotogramas intermedios: mismo muestreo en el original
        a = q[:-1]; b = q[1:] * np.where((q[:-1] * q[1:]).sum(-1) < 0, -1, 1)[..., None]; t = (np.arange(k) / k)[None, :, None, None]
        m = (a[:, None] * (1 - t) + b[:, None] * t).reshape(-1, *q.shape[1:]); q = np.concatenate([m / np.linalg.norm(m, axis=-1)[..., None], q[-1:]])
    r = (f["fps"], f["n"], f["bucle"], f["fase"], q)
    _clips[nombre] = r; return r


def _mezclar(partes):
    acc = np.zeros((len(DR.DN), 4))
    for nombre, u, w, que in partes:
        _, n, _, _, q = clip(nombre); i = min(max(int(u), 0), n - 2); fr = min(max(u - i, 0), 1)
        a, b = q[i], q[i + 1]; b = b * np.where((a * b).sum(1) < 0, -1, 1)[:, None]; x = a + (b - a) * fr; x /= np.linalg.norm(x, axis=1)[:, None]
        sel = np.ones(len(DR.DN), bool) if que == "all" else (ARRIBA if que == "up" else ~ARRIBA)
        s = np.where((acc * x).sum(1) < 0, -1, 1)[:, None]; acc[sel] += (w * x * s)[sel]
    nz = np.linalg.norm(acc, axis=1) < 1e-9
    acc[nz] = np.array([DR.LKS[i][2] for i in range(len(DR.DN))])[nz]
    return acc / np.linalg.norm(acc, axis=1)[:, None]


def poses(sim: dict):
    """-> (quats Dunia n x huesos x 4, flujos usados por fotograma): la mezcla y el fundido que informa el nucleo (traza), sobre los .mab."""
    out = []; usados = []; prev = None; fund_ant = 0.0
    for k in range(len(sim["est"])):
        q = _mezclar(sim["mezcla"][k]); wp = float(sim["wp"][k]); fund = float(sim["fund"][k])
        if k and wp > 0 and fund > fund_ant + 1e-6: prev = out[-1]                      # fundido nuevo
        if prev is not None and wp > 0:
            b = prev * np.where((prev * q).sum(1) < 0, -1, 1)[:, None]
            q = q * (1 - wp) + b * wp; q /= np.linalg.norm(q, axis=1)[:, None]
        out.append(q); usados.append([p[0] for p in sim["mezcla"][k]]); fund_ant = fund
    return np.array(out), usados


def pecho(sim: dict) -> np.ndarray:
    """-> (n x 2) direccion horizontal Snowdrop (x, z) del pecho que mandan los flujos up, cada uno con su propia pelvis; 0 sin flujo up."""
    C = DR.modelo()["C"]; out = np.zeros((len(sim["est"]), 2)); hombros = (DR.DI["L UpperArm"], DR.DI["R UpperArm"]); cache = {}
    for k, mezcla in enumerate(sim["mezcla"]):
        for nombre, u, w, que in mezcla:
            if que != "up": continue
            if nombre not in cache:
                q = clip(nombre)[4]; cache[nombre] = [DR.posiciones_dunia(q.transpose(1, 0, 2), s) for s in range(len(q))]
            P = cache[nombre]; i = min(max(int(u), 0), len(P) - 2); fr = min(max(u - i, 0), 1)
            l = sum((P[j][hombros[0]] - P[j][hombros[1]]) * f for j, f in ((i, 1 - fr), (i + 1, fr)))
            v = C @ l; d = np.array([v[2], -v[0]]); out[k] += w * d / np.linalg.norm(d)
    return out


def posiciones(q: np.ndarray):
    """-> (n x juntas x 3) en el marco Snowdrop. El .mab no se lee con traslacion: pelvis en X/Z=0 y el pie mas bajo a su altura de reposo."""
    C = DR.modelo()["C"]; M = CU.q2m(q); n = len(q); G = [None] * len(DR.DN); P = [None] * len(DR.DN)
    for i in range(len(DR.DN)):                                 # el .skeleton va de padre a hijo
        p = DR.DPAR[i]
        if p < 0: G[i] = M[:, i]; P[i] = np.zeros((n, 3))
        else: G[i] = G[p] @ M[:, i]; P[i] = P[p] + G[p] @ DR.D_POS[i]
    pos = lambda d: (P[DR.DI[d]] - P[DR.DI["Pelvis"]]) @ C.T
    out = {j: pos(DR.INV[j]) for j in CU.JUNTAS if j in DR.INV}
    for l in "LR": out[f"{l}_fingerThumb_target"] = pos(f"{l} Thumb03") + (G[DR.DI[f"{l} Thumb03"]] @ np.array([0.030, 0, 0])) @ C.T
    J = CU.con_puntas(out)
    alto = altura_pie_reposo()
    pies = np.stack([J[:, CU.J[n_], 1] - h for n_, h in alto.items()], 1)
    J[:, :, 1] -= pies.min(1)[:, None]
    return J


def altura_pie_reposo() -> dict:
    """Altura de tobillos y dedos Dunia en reposo, con el suelo puesto para que los dedos queden como los humanos."""
    C = DR.modelo()["C"]; _, rest = DR._fk(DR.D_REST_R, DR.D_POS, DR.DPAR)
    y = {n: float((C @ rest[DR.DI[d]])[1]) for n, d in (("L_foot", "L Foot"), ("R_foot", "R Foot"), ("L_toeBase", "L Toe"), ("R_toeBase", "R Toe"))}
    base = min(y.values()) - CU.altura_reposo()["L_toeBase"]
    return {n: v - base for n, v in y.items()}
