"""Lector parcial de movemgrnamed.bin (maquina de movimientos de Dunia).

Descifrado: objetos marcados con etiquetas de 4 letras al reves, tabla de variables, nombres de estado y rutas
de animacion. Sin descifrar: el anidamiento real y los operandos de las condiciones; por eso cada animacion y
condicion se asigna al ultimo estado que aparece antes en el archivo.
"""
from __future__ import annotations

import re
import struct
from collections import Counter
from dataclasses import dataclass, field

_ETIQUETA = re.compile(rb"([A-Za-z]{2}(?:vM|cM|nA))\xb1\x68\xde\x3a")
_RUTA = re.compile(rb"animations\\[ -~]+", re.IGNORECASE)
_NOMBRE = re.compile(rb"\xb1\x68\xde\x3a\x01\x00\x00\x00(.{4})", re.DOTALL)
_ENUM = 5


@dataclass
class Variable:
    nombre: str
    tipo: int
    valores: list[str]


@dataclass
class Estado:
    nombre: str
    animaciones: list[str] = field(default_factory=list)
    condiciones: Counter = field(default_factory=Counter)


def _cadena(d: bytes, p: int) -> tuple[str, int]:
    largo = struct.unpack_from("<I", d, p)[0]
    if not 0 <= largo < 256:
        raise ValueError(f"cadena imposible en {p:#x}")
    return d[p + 4:p + 4 + largo].decode("latin-1"), p + 4 + largo


def variables(d: bytes) -> list[Variable]:
    total = struct.unpack_from("<I", d, d.index(b"CVvM") + 4)[0]
    p = d.index(struct.pack("<I", 12) + b"HeadingAngle") - 5
    salida = []
    for _ in range(total):
        tipo = struct.unpack_from("<I", d, p)[0]
        nombre, p = _cadena(d, p + 5)
        valores = []
        if tipo == _ENUM:
            n = struct.unpack_from("<I", d, p + 4)[0]
            p += 8
            for _k in range(n):
                valor, p = _cadena(d, p)
                valores.append(valor)
        salida.append(Variable(nombre, tipo, valores))
    return salida


def _nombre_tras(d: bytes, inicio: int) -> str:
    m = _NOMBRE.search(d, inicio, inicio + 96)
    if not m:
        return "?"
    largo = struct.unpack("<I", m.group(1))[0]
    return d[m.end():m.end() + largo].decode("latin-1") if 0 < largo < 128 else "?"


def estados(d: bytes) -> list[Estado]:
    eventos = [(m.start(), m.group(1)[::-1].decode()) for m in _ETIQUETA.finditer(d)]
    eventos += [(m.start(), "ruta") for m in _RUTA.finditer(d)]
    salida: list[Estado] = []
    for pos, clase in sorted(eventos):
        if clase == "MvST":
            salida.append(Estado(_nombre_tras(d, pos)))
        elif not salida:
            continue
        elif clase == "ruta":
            largo = struct.unpack_from("<I", d, pos - 4)[0]
            if 0 < largo < 260:                       # el resto son menciones sin longitud delante
                salida[-1].animaciones.append(d[pos:pos + largo].decode("latin-1"))
        elif clase.startswith("Mc"):
            salida[-1].condiciones[clase] += 1
    return salida


_REF = re.compile(rb"\xb1\x68\xde\x3a\x04\x00\x00\x00(.)\xb1\x68\xde\x3a\x01\x00\x00\x00", re.DOTALL)


@dataclass
class Condicion:
    posicion: int
    clase: str                  # McIF intervalo, McIA intervalo de angulo (rad), McII entero, McEB bool, McEI valor de lista
    variable: str
    valor: object


def condiciones(d: bytes, tabla: list[Variable]) -> list[Condicion]:
    """Condiciones cuya variable (indice y nombre) coincide con la tabla; las demas se descartan."""
    salida = []
    for m in re.finditer(rb"(AIcM|BEcM|IEcM|IIcM|FIcM)", d):
        clase, p = m.group()[::-1].decode(), m.start() + 4
        ref = _REF.search(d, p, p + 48)
        if not ref:
            continue
        indice = ref.group(1)[0]
        nombre, _ = _cadena(d, ref.end())
        if indice >= len(tabla) or tabla[indice].nombre != nombre:
            continue
        if clase == "McIA":
            valor = struct.unpack_from("<2f", d, p)
        elif clase == "McIF":
            valor = struct.unpack_from("<2f", d, p + 8)
        elif clase == "McII":
            valor = struct.unpack_from("<2i", d, p + 8)
        elif clase == "McEB":
            valor = bool(d[p])
        else:
            n = struct.unpack_from("<I", d, p)[0]
            lista = tabla[indice].valores
            valor = lista[n] if n < len(lista) else n
        salida.append(Condicion(m.start(), clase, nombre, valor))
    return salida
