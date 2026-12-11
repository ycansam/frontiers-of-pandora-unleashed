"""Altura de C_pelvis por cinematica directa de las piernas (esqueleto humano): el punto mas bajo de pies/dedos no baja de su altura de reposo.
  alturas_pelvis(nombres, rot, N, ciclo) -> lista de N alturas Y (m) o None si faltan huesos. No toca X/Z."""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dunia_retarget as DR  # noqa: E402

CADENA = [f"{s}_{n}" for s in "LR" for n in ("upperLeg", "lowerLeg", "foot", "toeBase")]
PUNTOS = [f"{s}_{n}" for s in "LR" for n in ("foot", "toeBase")]
MAX_SALTO = 0.04


def _rel(nombres, rot, s, tipos=None):
    """Posiciones (Y) de pies y dedos relativas a la pelvis con las rotaciones de la muestra s."""
    idx = {n: k for k, n in enumerate(nombres)}; R = {}
    def mat(nm):                                                                 # pista default = reposo del esqueleto
        k = idx[nm]; return DR.S_REST_R[DR.SI[nm]] if tipos and tipos[k] == "default" else DR.q2m(rot[k][s])
    R["C_pelvis"] = mat("C_pelvis"); out = {}
    for lado in "LR":
        G = R["C_pelvis"]; p = np.zeros(3)
        for n in ("upperLeg", "lowerLeg", "foot", "toeBase"):
            nm = f"{lado}_{n}"; i = DR.SI[nm]; p = p + G @ DR.S_POS[i]; G = G @ mat(nm)
            if n in ("foot", "toeBase"): out[nm] = p[1]
    return out


def alturas_pelvis(nombres, rot, N, ciclo, tipos=None):
    if any(n not in nombres for n in ["C_pelvis"] + CADENA): return None
    y0 = float(DR.S_POS[DR.SI["C_pelvis"]][1]); _, P = DR._fk(DR.S_REST_R, DR.S_POS, DR.SPAR)
    base = {c: float(P[DR.SI[c]][1]) - y0 for c in PUNTOS}                      # y relativa a la pelvis en reposo
    raw = []
    for s in range(N):
        r = _rel(nombres, rot, s, tipos); raw.append(y0 + max(base[c] - r[c] for c in PUNTOS))   # punto mas bajo = su altura de reposo
    n = N - 1 if ciclo and N > 2 else N                                          # ciclo: la ultima muestra repite la primera
    v = raw[:n]; sm = []
    for i in range(n):
        idxs = [(i + d) % n if ciclo else min(max(i + d, 0), n - 1) for d in (-1, 0, 1)]
        sm.append(sum(v[j] for j in idxs) / 3)
    y = [max(a, b) for a, b in zip(sm, v)]                                       # nunca por debajo del suelo (solo sube)
    for _ in range(2):                                                           # limite de salto: solo se sube, se conserva el suelo
        for i in range(1, n): y[i] = max(y[i], y[i - 1] - MAX_SALTO)
        for i in range(n - 2, -1, -1): y[i] = max(y[i], y[i + 1] - MAX_SALTO)
        if ciclo:
            for i in list(range(n)) * 2: y[i] = max(y[i], y[i - 1] - MAX_SALTO)
    if n < N: y.append(y[0])
    if max(y) - min(y) < 0.01 and abs(sum(y) / len(y) - y0) > 0.01: y = [y0] * N  # reposo: altura de reposo
    return y
