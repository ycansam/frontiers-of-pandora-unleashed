"""Busca en el volcado tablas virtuales parecidas a la del personaje jugador (clases hermanas: NPC).

  python -I tools/clases_personaje.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
VOLCADO = ROOT / "work" / "afop_mem.bin"
BASE = 0x7FF76A000000
VT_JUGADOR = 0x6193A80
RANURAS = 64


def main() -> None:
    datos = np.memmap(VOLCADO, dtype=np.uint64, mode="r", shape=(VOLCADO.stat().st_size // 8,))
    ini = VT_JUGADOR // 8
    jugador = np.array(datos[ini:ini + RANURAS])
    comunes: dict[int, int] = {}
    for n in range(2, RANURAS):                      # las dos primeras suelen ser destructor y RTTI propios
        for i in np.flatnonzero(datos == jugador[n]):
            vt = int(i) - n
            if vt >= 0 and vt != ini:
                comunes[vt] = comunes.get(vt, 0) + 1
    mejores = sorted(comunes.items(), key=lambda kv: -kv[1])[:12]
    print("ranuras del jugador:", RANURAS)
    for vt, n in mejores:
        propias = [k for k in range(RANURAS) if datos[vt + k] != jugador[k]]
        print(f"vtable 0x{vt * 8:x}: {n} ranuras iguales, distintas p.ej. {propias[:8]}")
    # funciones que comparte el jugador con sus hermanas: candidatas a enganchar
    hermanas = [vt for vt, n in mejores if n >= 20]
    if hermanas:
        iguales = [k for k in range(RANURAS) if all(datos[vt + k] == jugador[k] for vt in hermanas[:4])]
        print("ranuras comunes a las primeras hermanas:", {k: hex(int(jugador[k]) - BASE) for k in iguales if int(jugador[k]) > BASE})


if __name__ == "__main__":
    main()
