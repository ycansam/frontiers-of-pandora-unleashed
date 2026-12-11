"""Relee un paquete construido y compara cada segmento de extremidad con la pose Dunia en la misma fase.

  python -I conversor/verificacion/paquete.py <recetas.json> <paquete.bin>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

CONVERSOR = Path(__file__).resolve().parents[1]
ROOT = CONVERSOR.parent
sys.path[:0] = [str(CONVERSOR), str(ROOT / "tools")]

import numpy as np  # noqa: E402

import convertir  # noqa: E402
from config.huesos import HUESOS  # noqa: E402
from lectura import mab  # noqa: E402
from retarget.algebra import quat_a_matriz, unitario  # noqa: E402
from retarget.conversor import cinematica  # noqa: E402

PIERNAS = [(s + a, s + b) for s in ("L_", "R_") for a, b in (("upperLeg", "lowerLeg"), ("lowerLeg", "foot"))]
BRAZOS = [(s + a, s + b) for s in ("L_", "R_") for a, b in (("upperArm", "lowerArm"), ("lowerArm", "hand"))]


def comparar(conv, dec: dict, anim, segmentos, marco: str, duracion: float) -> list[float]:
    """Angulos entre segmentos, expresados en el marco del hueso `marco` (pelvis o tronco)."""
    des = conv.destino
    ciclos = max(1, round(duracion / anim.duracion))
    angulos = []
    for i in range(dec["muestras"]):
        locales = des.giros.copy()
        for b, hueso in enumerate(dec["nombres"]):
            if hueso in des.nombres and dec["tipo_rot"][b] != "default":
                locales[des.indice(hueso)] = quat_a_matriz(dec["rot"][b][i])
        g, p = cinematica(des, locales, des.posiciones)
        u = (ciclos * i / (dec["muestras"] - 1)) % 1.0 * (anim.fotogramas - 1)
        k = min(int(u), anim.fotogramas - 2)
        antes, despues = conv.pose_origen(anim, k), conv.pose_origen(anim, k + 1)
        m, mo = des.indice(marco), conv.origen.indice(HUESOS[marco][0])
        for a, b in segmentos:
            ia, ib = des.indice(a), des.indice(b)
            oa, ob = conv.origen.indice(HUESOS[a][0]), conv.origen.indice(HUESOS[b][0])
            mio = g[m].T @ unitario(p[ib] - p[ia])
            refs = [(conv.base @ go[mo] @ conv._m[m]).T @ conv.base @ unitario(po[ob] - po[oa]) for go, po in (antes, despues)]
            suyo = unitario(refs[0] + (refs[1] - refs[0]) * (u - k))
            angulos.append(float(np.degrees(np.arccos(np.clip(mio @ suyo, -1, 1)))))
    return angulos


def main(recetas: Path, paquete: Path) -> None:
    import acl13
    import animclip
    import rda_v1_chequeo

    conv = convertir.crear_conversor()
    datos = {r.rsplit("/", 1)[-1].lower(): (d, o) for r, o, d in rda_v1_chequeo.paquete(paquete)}
    plantillas = {r.rsplit("/", 1)[-1].lower(): d for r, _o, d in rda_v1_chequeo.paquete(ROOT / "work" / "rda_clips_humanos.bin")}
    for receta in json.loads(recetas.read_text(encoding="utf-8")):
        nombre = receta["clip"].lower()
        clip = animclip.parse(plantillas[nombre])
        bloque, desplazamiento = datos[nombre]
        dec = acl13.redecode(clip, bloque[desplazamiento:])
        dec["nombres"] = acl13.decode(clip)["nombres"]
        duracion = (dec["muestras"] - 1) / clip.fps
        for titulo, rel, segmentos, marco in (("piernas", receta["inferior"], PIERNAS, "C_pelvis"),
                                              ("brazos", receta.get("superior") or receta["inferior"], BRAZOS, "C_spine_01")):
            anim = mab.leer((convertir.ANIMACIONES / rel).read_bytes())
            a = sorted(comparar(conv, dec, anim, segmentos, marco, duracion))
            print(f"{nombre} {titulo}: mediana {a[len(a) // 2]:.1f} grados, p95 {a[int(len(a) * .95)]:.1f}, peor {a[-1]:.1f}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
