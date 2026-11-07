"""Binario BV2 (`ff 42 56 32`): misiones, diálogos, scripts, objetos gráficos...

Estructura conocida: magic, byte 0x10, prefijo de 5 enteros (n<<2, X, 0, Y, Z), n descripciones de cadena
((longitud<<3)|marca; 2 bytes little-endian si el bit 0 vale 1), las n cadenas terminadas en NUL y una cola
binaria con la estructura (sin decodificar; se conserva tal cual). Por ahora solo se leen y reescriben las cadenas.
"""
from dataclasses import dataclass

MAGIC = b"\xffBV2"


def is_bv2(data: bytes) -> bool:
    return data.startswith(MAGIC)


def _read_int(d: bytes, pos: int) -> tuple[int, int]:
    """Entero de 1 byte, o de 2 (little-endian) si el bit 0 del primer byte vale 1."""
    b = d[pos]
    return (b | (d[pos + 1] << 8), pos + 2) if b & 1 else (b, pos + 1)


def _write_int(v: int) -> bytes:
    return v.to_bytes(2, "little") if v & 1 else bytes([v])


@dataclass
class Bv2:
    head: bytes          # magic + 0x10 + prefijo (se conserva idéntico)
    strings: list[tuple[str, int]]  # (texto, marca): 4 = nombre de campo, 0/1 = valor
    tail: bytes


def parse(data: bytes) -> Bv2:
    if not is_bv2(data):
        raise ValueError("no es BV2")
    pos = 5
    fields = []
    for _ in range(5):
        v, pos = _read_int(data, pos)
        fields.append(v)
    n = fields[0] >> 2
    head = data[:pos]
    descs = []
    for _ in range(n):
        b = data[pos]
        if b & 1:
            v = b | (data[pos + 1] << 8)
            pos += 2
        else:
            v, pos = b, pos + 1
        descs.append((v >> 3, v & 7))
    strings = []
    for length, flag in descs:
        end = pos + length
        if data[end] != 0:
            raise ValueError("tabla de cadenas incoherente")
        strings.append((data[pos:end].decode("utf-8", "replace"), flag))
        pos = end + 1
    return Bv2(head, strings, data[pos:])


def serialize(doc: Bv2) -> bytes:
    out = bytearray(doc.head)
    encoded = [(s.encode("utf-8"), flag) for s, flag in doc.strings]
    for raw, flag in encoded:
        value = (len(raw) << 3) | flag
        out += _write_int(value if value & 1 else value)
    for raw, _ in encoded:
        out += raw + b"\0"
    return bytes(out + doc.tail)


def strings(data: bytes) -> list[str]:
    return [s for s, _ in parse(data).strings]
