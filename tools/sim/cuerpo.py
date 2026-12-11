"""Esqueleto humano de Frontiers: lo que la DLL deja escrito en cada hueso y su cinematica directa.
Reglas copiadas de runtime/dll/rda_motor.c y rda_motor_pack.py: w<=0 no se escribe (queda el valor anterior; al principio el reposo del paquete),
de la pelvis solo se escribe Y (si 0,3<y<3), y anular/base del pulgar no tienen pista (mandan las constantes del maestro vh_master.anim)."""
from __future__ import annotations
import json, re, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import dunia_retarget as DR  # noqa: E402
import animclip as A  # noqa: E402
import rda_manos as H  # noqa: E402
import rda_portadores as RP  # noqa: E402
import rda_poses as P  # noqa: E402
import rda_motor_pack as PACK  # noqa: E402
MAESTRO = ROOT / "mods" / "rda_animsys" / "files" / "vh_master.anim"
SIN_PISTA = re.compile(r"^[LR]_(fingerThumbBase_01|fingerRingBase_01|fingerRing_0[1-3])$")
DEDOS = ("Index", "Middle", "Ring", "Pinky")
# huesos auxiliares sin pista en ningun clip (en el juego los mueve el animsys): aqui siguen el giro de su hueso principal (SUPUESTO, solo afecta a la malla)
SEGUIDORES = {f"{l}_{n}_bend01": f"{l}_{n}" for l in "LR" for n in ("upperLeg", "upperArm")} | {"C_neck_bend01": "C_neck_01"}
JUNTAS = ["C_pelvis", "C_spine_01", "C_spine_03", "C_spine_04", "C_neck_01", "C_head"]
for _s in "LR":
    JUNTAS += [f"{_s}_{n}" for n in ("shoulder", "upperArm", "lowerArm", "hand", "upperLeg", "lowerLeg", "foot", "toeBase", "fingerThumb_01", "fingerThumb_02", "fingerThumb_target")]
    JUNTAS += [f"{_s}_finger{f}_0{k}" for f in DEDOS for k in (1, 2, 3)] + [f"{_s}_finger{f}_tip" for f in DEDOS]
J = {n: i for i, n in enumerate(JUNTAS)}


def _segmentos():
    """(junta a, junta b, radio de la capsula en metros)."""
    s = [("C_pelvis", "C_spine_01", .11), ("C_spine_01", "C_spine_03", .115), ("C_spine_03", "C_spine_04", .125), ("C_spine_04", "C_neck_01", .075),
         ("C_neck_01", "C_head", .05), ("C_head", "C_head", .095)]
    for l in "LR":
        s += [("C_spine_04", f"{l}_shoulder", .055), (f"{l}_shoulder", f"{l}_upperArm", .055), (f"{l}_upperArm", f"{l}_lowerArm", .047), (f"{l}_lowerArm", f"{l}_hand", .035),
              ("C_pelvis", f"{l}_upperLeg", .09), (f"{l}_upperLeg", f"{l}_lowerLeg", .075), (f"{l}_lowerLeg", f"{l}_foot", .052), (f"{l}_foot", f"{l}_toeBase", .042),
              (f"{l}_hand", f"{l}_fingerThumb_01", .018), (f"{l}_fingerThumb_01", f"{l}_fingerThumb_02", .012), (f"{l}_fingerThumb_02", f"{l}_fingerThumb_target", .010)]
        for f in DEDOS:
            s += [(f"{l}_hand", f"{l}_finger{f}_01", .016), (f"{l}_finger{f}_01", f"{l}_finger{f}_02", .0105), (f"{l}_finger{f}_02", f"{l}_finger{f}_03", .0095),
                  (f"{l}_finger{f}_03", f"{l}_finger{f}_tip", .0085)]
    return [(J[a], J[b], r) for a, b, r in s]


SEGMENTOS = _segmentos()


def con_puntas(pos: dict) -> np.ndarray:
    """pos nombre -> (n, 3); anade las puntas de los 4 dedos (prolongacion del ultimo segmento) y ordena como JUNTAS."""
    for l in "LR":
        for f in DEDOS: pos[f"{l}_finger{f}_tip"] = pos[f"{l}_finger{f}_03"] * 1.8 - pos[f"{l}_finger{f}_02"] * 0.8
    return np.stack([pos[n] for n in JUNTAS], axis=-2)


def q2m(q: np.ndarray) -> np.ndarray:
    q = q / np.linalg.norm(q, axis=-1, keepdims=True); x, y, z, w = np.moveaxis(q, -1, 0)
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w),
                     2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(q.shape[:-1] + (3, 3))


def _reposo_paquete() -> dict:
    hs, fl = RP.leer_poses(); f = json.loads(P.OUT_JSON.read_text(encoding="utf8"))["clips"][PACK.REPOSO]
    return {h: P.q_pos(fl[f][2][k * 4:k * 4 + 4]) for k, h in enumerate(hs) if fl[f][2][k * 4 + 3] > 0}


def _maestro() -> dict:
    clip = A.parse(MAESTRO.read_bytes()); p = clip.parts[0]
    return {n: H.quat(clip, t) for n, t in zip(p.names, p.rot) if SIN_PISTA.match(n)}


def valores_dll(nombres, q: np.ndarray, pelvis: np.ndarray):
    """-> (q_final n x nh x 4, y_pelvis n): lo que queda escrito en el paquete en cada fotograma."""
    rep, mae = _reposo_paquete(), _maestro()
    cur = np.array([mae.get(h) or rep.get(h) or DR.m2q(DR.S_REST_R[DR.SI[h]]) for h in nombres], float)
    fijo = np.array([h in mae for h in nombres]); y = float(DR.S_POS[DR.SI["C_pelvis"]][1]); out = np.empty(q.shape); ys = np.empty(len(q))
    for k in range(len(q)):
        w = (q[k, :, 3] > 0) & ~fijo
        cur[w] = q[k][w]; out[k] = cur
        if 0.3 < pelvis[k, 1] < 3.0: y = float(pelvis[k, 1])
        ys[k] = y
    return out, ys


class Esqueleto:
    """Esqueleto del .mmb humano, ampliable con huesos propios de una malla (cuelgan de su padre en reposo)."""

    def __init__(self, extra=()):
        self.nombres = list(DR.SN); self.padre = list(DR.SPAR); self.R = list(DR.S_REST_R); self.T = list(DR.S_POS); self.indice = dict(DR.SI)
        for nombre, R, T, padre in extra:                     # extra en orden padre -> hijo
            if nombre in self.indice: continue
            self.indice[nombre] = len(self.nombres); self.nombres.append(nombre); self.padre.append(self.indice.get(padre, 0)); self.R.append(R); self.T.append(T)

    def fk(self, nombres, q: np.ndarray, y_pelvis: np.ndarray):
        """-> (G n x huesos x 3 x 3, P n x huesos x 3) para cada fotograma."""
        n = len(q); col = {h: i for i, h in enumerate(nombres)}; N = len(self.nombres)
        G = np.empty((n, N, 3, 3)); Pm = np.empty((n, N, 3)); M = q2m(q); hecho = [False] * N; G0 = self.reposo()[0]

        def ir(i):
            if hecho[i]: return
            nom = self.nombres[i]; p = self.padre[i]
            R = M[:, col[nom]] if nom in col else np.broadcast_to(self.R[i], (n, 3, 3))
            T = np.tile(np.asarray(self.T[i], float), (n, 1))
            if nom == "C_pelvis": T[:, 1] = y_pelvis
            if p < 0: G[:, i] = R; Pm[:, i] = T
            else:
                ir(p); G[:, i] = G[:, p] @ R; Pm[:, i] = Pm[:, p] + np.einsum("nij,nj->ni", G[:, p], T)
                m = self.indice.get(SEGUIDORES.get(nom))
                if m is not None:
                    ir(m); G[:, i] = G[:, m] @ (G0[m].T @ G0[i])
            hecho[i] = True

        for i in range(N): ir(i)
        return G, Pm

    def reposo(self):
        return DR._fk(self.R, self.T, self.padre)


def juntas(esq: Esqueleto, Pm: np.ndarray) -> np.ndarray:
    return con_puntas({n: Pm[:, esq.indice[n]] for n in JUNTAS if n in esq.indice})


def altura_reposo() -> dict:
    _, Pm = DR._fk(DR.S_REST_R, DR.S_POS, DR.SPAR)
    return {n: float(Pm[DR.SI[n]][1]) for n in ("L_foot", "R_foot", "L_toeBase", "R_toeBase")}
