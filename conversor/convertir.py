"""Conversor de animaciones de Avatar: The Game a Snowdrop.

  python -I conversor/convertir.py verificar                 convierte los .mab del soldado y mide el error
  python -I conversor/convertir.py clip <ruta.mab> <salida.npz>
"""
from __future__ import annotations

import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import numpy as np  # noqa: E402

from lectura import esqueleto, mab  # noqa: E402
from retarget.algebra import matriz_a_quat  # noqa: E402
from retarget.conversor import Conversor  # noqa: E402
from verificacion.exactitud import error_de_direccion, error_de_posicion  # noqa: E402

WORK = AQUI.parent / "work"
DATOS = WORK / "avatar_pak" / "data"
ANIMACIONES = DATOS / "animations" / "corporation"
ORIGEN = DATOS / "graphics" / "av_characters" / "corp" / "original_template" / "pelvis_ref.skeleton"
DESTINO = (WORK / "originals" / "blue" / "baked" / "characterart" / "npc" / "human" / "body" / "male"
           / "hmn_body_01_m" / "hmn_body_01_m.mmb")


def crear_conversor() -> Conversor:
    return Conversor(esqueleto.leer_dunia(ORIGEN), esqueleto.leer_snowdrop(DESTINO))


def verificar(conv: Conversor) -> None:
    peor, donde, bien, fallos = 0.0, "", 0, []
    angulos = []
    ficheros = sorted(ANIMACIONES.rglob("*.mab"))
    for ruta in ficheros:
        try:
            anim = mab.leer(ruta.read_bytes())
            salida = conv.convertir(anim)
            error, hueso = error_de_posicion(conv, anim, salida)
            angulos.append((*error_de_direccion(conv, anim, salida), ruta.name))
        except ValueError as e:
            fallos.append((ruta.name, str(e)))
            continue
        bien += error < 1e-4
        if error > peor:
            peor, donde = error, f"{ruta.name} / {hueso}"
    print(f"huesos emparejados: {len(conv.pares)}")
    print(f"clips: {len(ficheros)} | exactos (<0,1 mm): {bien} | no leidos: {len(fallos)}")
    print(f"peor error: {peor * 1000:.4f} mm  {donde}")
    grados = sorted(a[0] for a in angulos)
    print(f"solo rotaciones: error de direccion mediano {grados[len(grados) // 2]:.2f} grados, peor %.2f (%s en %s)" % max(angulos))
    for nombre, motivo in fallos[:5]:
        print("  ", nombre, motivo)


def convertir_clip(conv: Conversor, ruta: Path, salida: Path) -> None:
    anim = mab.leer(ruta.read_bytes())
    r = conv.convertir(anim)
    quats = np.array([[matriz_a_quat(m) for m in muestra] for muestra in r.giros])
    np.savez_compressed(salida, nombres=conv.destino.nombres, rotaciones=quats,
                        traslaciones=r.traslaciones, duracion=anim.duracion)
    print(f"{anim.fotogramas} muestras, {anim.duracion:.3f} s -> {salida}")


def main(args: list[str]) -> None:
    if args[:1] == ["verificar"]:
        verificar(crear_conversor())
    elif args[:1] == ["clip"] and len(args) == 3:
        convertir_clip(crear_conversor(), Path(args[1]), Path(args[2]))
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
