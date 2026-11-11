"""Binario BV2 (`ff 42 56 32`): misiones, secuencias, scripts, objetos gráficos, sistemas de animación...

Estructura: magic, byte 0x10, prefijo de 5 enteros (nº de cadenas y cuatro recuentos de la estructura, que no
dependen del texto), una descripción por cadena, las cadenas terminadas en NUL y una cola binaria con la
estructura (se conserva tal cual).

Enteros: los 2 bits bajos del primer byte dan el tamaño (0 = 1 byte, 1 = 2, 2 = 4, 3 = 8; little-endian) y el
valor es el resto (`>> 2`). Descripción de cadena = `(longitud << 1) | es_clave`.
Se pueden cambiar cadenas (también de longitud) sin tocar la cola: la cola las referencia por índice.
"""
from dataclasses import dataclass

MAGIC = b"\xffBV2"
KEY = 4  # marca de «nombre de campo» (0 = valor)


class Bv2Error(ValueError):
    pass


def is_bv2(data: bytes) -> bool:
    return data.startswith(MAGIC)


def _read_int(d: bytes, pos: int) -> tuple[int, int]:
    size = 1 << (d[pos] & 3)
    return int.from_bytes(d[pos:pos + size], "little") >> 2, pos + size


def _write_int(value: int) -> bytes:
    for tag, size in ((0, 1), (1, 2), (2, 4), (3, 8)):
        if value < 1 << (size * 8 - 2):
            return ((value << 2) | tag).to_bytes(size, "little")
    raise Bv2Error("entero demasiado grande")


@dataclass
class Bv2:
    counts: list[int]               # los 4 recuentos del prefijo tras el nº de cadenas (se conservan)
    strings: list[tuple[str, int]]  # (texto, marca): KEY = nombre de campo, 0 = valor
    tail: bytes
    version: int = 0x10
    raw_prefix: bytes = b""         # prefijo original (algunos archivos no usan la codificación más corta)
    raw_descs: tuple = ()           # (longitud, bytes originales) de cada descripción, por la misma razón


def parse(data: bytes) -> Bv2:
    if not is_bv2(data):
        raise Bv2Error("no es BV2")
    pos, prefix = 5, []
    for _ in range(5):
        value, pos = _read_int(data, pos)
        prefix.append(value)
    raw_prefix, descs, raw_descs = data[5:pos], [], []
    for _ in range(prefix[0]):
        start = pos
        value, pos = _read_int(data, pos)
        descs.append((value >> 1, KEY if value & 1 else 0))
        raw_descs.append((value >> 1, data[start:pos]))
    strings = []
    for length, flag in descs:
        end = pos + length
        if end >= len(data) or data[end] != 0:
            raise Bv2Error("tabla de cadenas incoherente")
        strings.append((data[pos:end].decode("latin-1"), flag))
        pos = end + 1
    return Bv2(prefix[1:], strings, data[pos:], data[4], raw_prefix, tuple(raw_descs))


def serialize(doc: Bv2) -> bytes:
    out = bytearray(MAGIC + bytes([doc.version]))
    same = len(doc.raw_descs) == len(doc.strings)
    if same and doc.raw_prefix:
        out += doc.raw_prefix
    else:
        for value in [len(doc.strings), *doc.counts]:
            out += _write_int(value)
    encoded = [(text.encode("latin-1"), flag) for text, flag in doc.strings]
    for i, (raw, flag) in enumerate(encoded):
        if same and doc.raw_descs[i][0] == len(raw):
            out += doc.raw_descs[i][1]
        else:
            out += _write_int((len(raw) << 1) | (1 if flag else 0))
    for raw, _ in encoded:
        out += raw + b"\0"
    return bytes(out + doc.tail)


def strings(data: bytes) -> list[str]:
    return [s for s, _ in parse(data).strings]


def apply_ops(data: bytes, ops: list[dict]) -> bytes:
    """Ops de mod sobre BV2: `replace_string` (cadena entera `old` -> `new`) y `replace_in_strings`
    (subcadena `old` -> `new` en todas las cadenas de valor). Fallan si no cambian nada."""
    doc = parse(data)
    for op in ops:
        kind, old, new = op.get("op"), op["old"], op["new"]
        if kind not in ("replace_string", "replace_in_strings"):
            raise Bv2Error(f"operación no válida para BV2: {kind}")
        hits = 0
        for i, (text, flag) in enumerate(doc.strings):
            if kind == "replace_string" and text.lower() == old.lower():
                doc.strings[i], hits = (new, flag), hits + 1
            elif kind == "replace_in_strings" and not flag and old.lower() in text.lower():
                start = text.lower().index(old.lower())
                doc.strings[i], hits = (text[:start] + new + text[start + len(old):], flag), hits + 1
        if not hits:
            raise Bv2Error(f"cadena no encontrada en BV2: {old}")
    return serialize(doc)
