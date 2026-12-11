"""Rotaciones: cuaterniones xyzw y matrices en convencion columna."""
from __future__ import annotations

import math

import numpy as np


def quat_a_matriz(q) -> np.ndarray:
    n = math.sqrt(sum(c * c for c in q)) or 1.0
    x, y, z, w = (c / n for c in q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def matriz_a_quat(m: np.ndarray) -> tuple:
    """Metodo del autovector: estable en cualquier orientacion; w >= 0."""
    k = np.array([[m[0, 0] - m[1, 1] - m[2, 2], 0, 0, 0],
                  [m[0, 1] + m[1, 0], m[1, 1] - m[0, 0] - m[2, 2], 0, 0],
                  [m[0, 2] + m[2, 0], m[1, 2] + m[2, 1], m[2, 2] - m[0, 0] - m[1, 1], 0],
                  [m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1], m[0, 0] + m[1, 1] + m[2, 2]]]) / 3.0
    q = np.linalg.eigh(k)[1][:, -1]
    q = -q if q[3] < 0 else q
    return tuple(float(c) for c in q)


def slerp(a, b, u: float) -> tuple:
    punto = sum(x * y for x, y in zip(a, b))
    if punto < 0:
        b, punto = tuple(-x for x in b), -punto
    if punto > 0.9995:
        q = tuple(x + (y - x) * u for x, y in zip(a, b))
    else:
        t = math.acos(punto)
        q = tuple((math.sin((1 - u) * t) * x + math.sin(u * t) * y) / math.sin(t) for x, y in zip(a, b))
    n = math.sqrt(sum(c * c for c in q))
    return tuple(c / n for c in q)


def unitario(v: np.ndarray) -> np.ndarray:
    return v / np.linalg.norm(v)


def giro_minimo(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Rotacion mas corta que lleva la direccion a sobre la direccion b."""
    a, b = unitario(a), unitario(b)
    v, c = np.cross(a, b), float(a @ b)
    if c < -0.999999:
        eje = unitario(np.cross(a, np.eye(3)[int(np.argmin(np.abs(a)))]))
        return 2 * np.outer(eje, eje) - np.eye(3)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


def giro_sobre_eje(eje: np.ndarray, de: np.ndarray, a: np.ndarray) -> np.ndarray:
    """Rotacion alrededor de `eje` que acerca el vector `de` al vector `a`."""
    e = unitario(eje)
    p, q = de - (de @ e) * e, a - (a @ e) * e
    t = math.atan2(float(e @ np.cross(p, q)), float(p @ q))
    k = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]])
    return np.eye(3) + math.sin(t) * k + (1 - math.cos(t)) * k @ k
