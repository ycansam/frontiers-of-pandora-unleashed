"""Lectura y escritura de paquetes de textos (.locpackbin) del juego.

Formato: u32 versión, u32 nº de líneas, y por línea:
  u64 + u64 (GUID de 128 bits, little-endian), u32 a, u32 b, u16 longitud, texto UTF-8.
"""
import struct
from dataclasses import dataclass

_HEADER = struct.Struct("<II")
_LINE = struct.Struct("<QQIIH")


@dataclass
class Line:
    guid: str
    a: int
    b: int
    text: str


def _guid_to_str(high: int, low: int) -> str:
    return f"{high:016X}{low:016X}"


def _guid_from_str(guid: str) -> tuple[int, int]:
    return int(guid[:16], 16), int(guid[16:], 16)


def parse(data: bytes) -> tuple[int, list[Line]]:
    version, count = _HEADER.unpack_from(data, 0)
    pos = _HEADER.size
    lines = []
    for _ in range(count):
        high, low, a, b, length = _LINE.unpack_from(data, pos)
        pos += _LINE.size
        text = data[pos:pos + length].decode("utf-8")
        pos += length
        lines.append(Line(_guid_to_str(high, low), a, b, text))
    if pos != len(data):
        raise ValueError(f"datos sobrantes tras las líneas: {len(data) - pos} bytes")
    return version, lines


def serialize(version: int, lines: list[Line]) -> bytes:
    out = bytearray(_HEADER.pack(version, len(lines)))
    for line in lines:
        raw = line.text.encode("utf-8")
        high, low = _guid_from_str(line.guid)
        out += _LINE.pack(high, low, line.a, line.b, len(raw)) + raw
    return bytes(out)
