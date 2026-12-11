"""Lector de animaciones .mab (Dunia): rotaciones locales por hueso y fotograma."""
from __future__ import annotations

import struct
from dataclasses import dataclass

from retarget.algebra import slerp

_ESCALA, _SESGO = 4.315969e-05, 0.7071068


@dataclass(frozen=True)
class Animacion:
    duracion: float
    fotogramas: int                       # muestras: fc + 1, o 1 si es una pose
    animadas: dict[int, list[tuple]]      # indice de hueso -> un cuaternion xyzw por muestra
    constantes: dict[int, tuple]


def _quat(d: bytes, o: int) -> tuple:
    a, b, c = struct.unpack_from("<HHh", d, o)
    f1, f2, f3 = (a & 0x7FFF) * _ESCALA - _SESGO, (b & 0x7FFF) * _ESCALA - _SESGO, c * _ESCALA - _SESGO
    f4 = max(0.0, 1.0 - f1 * f1 - f2 * f2 - f3 * f3) ** 0.5
    return {(0, 0): (f4, f1, f2, f3), (1, 0): (f1, f4, f2, f3),
            (0, 1): (f1, f2, f4, f3), (1, 1): (f1, f2, f3, f4)}[(a >> 15, b >> 15)]


def _bits(d: bytes, o: int) -> list[int]:
    return [i for i in range(160) if d[o + i // 8] >> (i % 8) & 1]


def _claves(d: bytes, kf: int, pistas: int, fc: int) -> list[list]:
    """Grupos de 8 fotogramas; en la mascara de cada pista, el bit sf-1 marca clave en f0+sf."""
    claves = [[None] * (fc + 1) for _ in range(pistas)]
    grupos = (fc >> 3) + 1
    saltos = struct.unpack_from(f"<{grupos + 1}i", d, kf + 8)
    for g in range(grupos):
        base, f0 = kf + saltos[g], g * 8
        for t in range(pistas):
            claves[t][f0] = _quat(d, base + 6 * t)
        mascaras = base + 6 * pistas
        p = mascaras + ((pistas + 1) & ~1)
        for t in range(pistas):
            for sf in range(1, 8):
                if d[mascaras + t] >> (sf - 1) & 1:
                    claves[t][f0 + sf] = _quat(d, p)
                    p += 6
        if p - kf != saltos[g + 1]:
            raise ValueError("grupo de claves con tamano inesperado")
    return claves


def _rellenar(pista: list) -> list:
    marcadas = [i for i, q in enumerate(pista) if q is not None]
    for a, z in zip(marcadas, marcadas[1:]):
        for i in range(a + 1, z):
            pista[i] = slerp(pista[a], pista[z], (i - a) / (z - a))
    for i in range(marcadas[-1] + 1, len(pista)):
        pista[i] = pista[marcadas[-1]]
    return pista


def leer(d: bytes) -> Animacion:
    if d[0] != 0x4C:
        raise ValueError(f"version {d[0]:#x} no soportada")
    duracion = struct.unpack_from("<f", d, 0x84)[0]
    secciones = [r + 16 if r > 0 else 0 for r in struct.unpack_from("<9i", d, 0x88)]
    fijas, moviles = _bits(d, 0x10), _bits(d, 0x24)
    constantes = {}
    if secciones[2] and fijas:
        n = struct.unpack_from("<i", d, secciones[2])[0]
        constantes = {h: _quat(d, secciones[2] + 8 + 6 * j) for j, h in enumerate(fijas[:n])}
    kf = secciones[3]
    pistas, fc = struct.unpack_from("<HH", d, kf)
    if pistas != len(moviles):
        raise ValueError("numero de pistas distinto de la mascara")
    animadas = {}
    if fc and pistas:
        animadas = {h: _rellenar(c) for h, c in zip(moviles, _claves(d, kf, pistas, fc))}
    return Animacion(duracion, fc + 1 if animadas else 1, animadas, constantes)
