"""Modelo de esqueleto comun y lectores de .skeleton (Dunia) y .mmb (Snowdrop)."""
from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from retarget.algebra import quat_a_matriz


@dataclass(frozen=True)
class Esqueleto:
    nombres: list[str]
    padres: list[int]
    giros: np.ndarray        # (n, 3, 3) rotacion local de reposo, convencion columna
    posiciones: np.ndarray   # (n, 3) traslacion local de reposo
    orden: list[int]         # indices con cada padre antes que sus hijos

    def indice(self, nombre: str) -> int:
        return self.nombres.index(nombre)


def _orden(padres: list[int]) -> list[int]:
    orden: list[int] = []
    vistos: set[int] = set()

    def visitar(i: int) -> None:
        if i in vistos:
            return
        if padres[i] >= 0:
            visitar(padres[i])
        vistos.add(i)
        orden.append(i)

    for i in range(len(padres)):
        visitar(i)
    return orden


def _crear(huesos: list[tuple[str, int, np.ndarray, tuple]]) -> Esqueleto:
    padres = [h[1] for h in huesos]
    return Esqueleto([h[0] for h in huesos], padres, np.array([h[2] for h in huesos]),
                     np.array([h[3] for h in huesos], float), _orden(padres))


def leer_dunia(ruta: Path) -> Esqueleto:
    d = ruta.read_bytes()
    total = struct.unpack_from("<H", d, 16)[0]
    largo = struct.unpack_from("<I", d, 74)[0]
    huesos = [(d[78:78 + largo].decode("latin-1"), -1,
               quat_a_matriz(struct.unpack_from("<4f", d, 28)), struct.unpack_from("<3f", d, 44))]
    p = 78 + largo + 1
    for _ in range(total - 1):
        inicio, largo = p + 63, struct.unpack_from("<I", d, p + 59)[0]
        if largo > 256:                                   # algunos registros llevan 8 bytes de mas
            inicio, largo = p + 71, struct.unpack_from("<I", d, p + 67)[0]
        huesos.append((d[inicio:inicio + largo].decode("latin-1"), struct.unpack_from("<H", d, p + 47)[0],
                       quat_a_matriz(struct.unpack_from("<4f", d, p + 13)), struct.unpack_from("<3f", d, p + 29)))
        p = inicio + largo + 1
    return _crear(huesos)


def leer_snowdrop(ruta: Path) -> Esqueleto:
    d = ruta.read_bytes()
    total = struct.unpack_from("<I", d, 12)[0]
    p, huesos = 16, []
    for _ in range(total):
        largo = struct.unpack_from("<H", d, p)[0]
        nombre = d[p + 2:p + 2 + largo].decode("latin-1")
        m = np.array(struct.unpack_from("<16f", d, p + 2 + largo)).reshape(4, 4)
        padre = struct.unpack_from("<h", d, p + 2 + largo + 64)[0]
        u, _, vt = np.linalg.svd(m[:3, :3])               # la matriz va por filas: columna = traspuesta
        huesos.append((nombre, padre, (u @ vt).T, tuple(m[3, :3])))
        p += 2 + largo + 66
    return _crear(huesos)
