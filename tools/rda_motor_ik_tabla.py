"""Genera runtime/dll/rda_motor_ik_tabla.h: los huesos que usa el IK del motor (runtime/dll/rda_motor_ik.c) con su padre, traslacion del
esqueleto humano de Frontiers, rotacion de reposo y la razon de longitud Dunia/Frontiers (1 = sin hueso Dunia).
  python -I tools/rda_motor_ik_tabla.py"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import dunia_retarget as DR  # noqa: E402

HUESOS = ["C_pelvis", "C_spine_01", "C_spine_02", "C_spine_03", "C_spine_04"]
for _l in "LR": HUESOS += [f"{_l}_{n}" for n in ("shoulder", "upperArm", "lowerArm", "hand")]
for _l in "LR": HUESOS += [f"{_l}_{n}" for n in ("upperLeg", "lowerLeg", "foot", "toeBase")]
BRAZO = [f"{l}_{n}" for l in "LR" for n in ("shoulder", "upperArm", "lowerArm", "hand")]


def main() -> None:
    filas = []
    for h in HUESOS:
        i = DR.SI[h]; p = DR.SPAR[i]
        padre = -1 if h == "C_pelvis" else HUESOS.index(DR.SN[p])
        t = np.array(DR.S_POS[i], float); k = 1.0
        if h in BRAZO and not h.endswith("shoulder"): k = float(np.linalg.norm(DR.D_POS[DR.DI[DR.INV[h]]]) / np.linalg.norm(t))
        q = DR.m2q(DR.S_REST_R[i]); f = lambda v: ", ".join(f"{x:.6f}f" for x in v)
        filas.append(f'    {{"{h}", {padre}, {{{f(t)}}}, {{{f(q)}}}, {k:.4f}f}},')
        if h in BRAZO: print(f"{h:12s} Frontiers {np.linalg.norm(t):.4f}  Dunia/Frontiers {k:.3f}")
    ids = "".join(f"#define MK_{h.upper()} {n}\n" for n, h in enumerate(HUESOS))
    txt = ("/* GENERADO por tools/rda_motor_ik_tabla.py: no editar. */\n"
           f"#define MK_N {len(HUESOS)}\n{ids}"
           "static const struct { const char *nombre; int padre; float t[3], q[4], k; } MK_H[MK_N] = {\n" + "\n".join(filas) + "\n};\n")
    (ROOT / "runtime" / "dll" / "rda_motor_ik_tabla.h").write_text(txt, encoding="utf8")
    print(f"tabla: {len(HUESOS)} huesos")


if __name__ == "__main__":
    main()
