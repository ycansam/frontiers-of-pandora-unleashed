"""Lector de clips `.anim` de Snowdrop (versiones 18 y 19) y de esqueletos `.mmb`.

El clip guarda las poses comprimidas con ACL 1.x (etiqueta `10 ac 10 ac`). Las pistas constantes y los rangos
de las animadas van como float32 sin comprimir, asi que se pueden leer y reescribir en el mismo sitio.
Formato: docs/formatos/anim.md.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field

ACL_TAG = bytes.fromhex("10ac10ac")


class AnimError(ValueError):
    pass


@dataclass
class Track:
    kind: str            # "default" | "const" | "anim"
    offset: int = -1     # desplazamiento en el archivo: const -> 3 float; anim -> 3 float min + 3 float extension


@dataclass
class Part:
    names: list[str]
    rot: list[Track]
    tra: list[Track]
    acl: int             # desplazamiento del bloque ACL (tras el u32 de tamano)
    samples: int = 0


@dataclass
class Clip:
    data: bytearray
    version: int
    fps: float
    duration: float
    parts: list[Part] = field(default_factory=list)


def _bit(data: bytes, base: int, index: int) -> bool:
    word = struct.unpack_from("<I", data, base + 4 * (index // 32))[0]
    return bool(word & (1 << (31 - index % 32)))


def _part(d: bytes, type_at: int, count: int) -> Part:
    o = type_at + 4 + count
    while d[o:o + 4] in (b"PRNT", b"TRAI", b"ROTI", b"SCAI"):
        o += 4 + 2 * count
    size = struct.unpack_from("<I", d, o)[0]
    if d[o + 12:o + 16] != ACL_TAG:
        raise AnimError("bloque de poses sin etiqueta ACL")
    name_at = o + 4 + size
    if d[name_at:name_at + 4] != b"NAME":
        raise AnimError("NAME no sigue al bloque ACL")
    names = [x.decode("latin-1") for x in d[name_at + 4:].split(b"\0")[:count]]
    h = o + 20                                   # ClipHeader de ACL
    bones, _segs, rot_fmt, _tf, _sf, range_flags, _srr, has_scale = struct.unpack_from("<HHBBBBBB", d, h)
    if bones != count:
        raise AnimError("numero de huesos incoherente")
    samples = struct.unpack_from("<I", d, h + 12)[0]
    _ssi, _sh, default_at, const_at, cdata_at, range_at = struct.unpack_from("<6H", d, h + 20)
    per_bone = 3 if has_scale else 2
    rot_size = 16 if rot_fmt == 0 else 12
    pos, rpos = h + cdata_at, h + range_at
    rot, tra = [], []
    for b in range(count):
        for t, out, csize in ((0, rot, rot_size), (1, tra, 12)):
            i = b * per_bone + t
            if _bit(d, h + default_at, i):
                out.append(Track("default"))
            elif _bit(d, h + const_at, i):
                out.append(Track("const", pos))
                pos += csize
            else:
                reduced = range_flags & (1 << t)
                out.append(Track("anim", rpos if reduced else -1))
                rpos += (csize * 2) if reduced else 0
        if has_scale:
            i = b * per_bone + 2
            if not _bit(d, h + default_at, i):
                if _bit(d, h + const_at, i):
                    pos += 12
                elif range_flags & 4:
                    rpos += 24
    return Part(names, rot, tra, o + 4, samples)


def parse(data: bytes) -> Clip:
    if data[:4] != b"ANIM":
        raise AnimError("no es ANIM")
    version, fps, duration = struct.unpack_from("<Iff", data, 4)
    if version not in (17, 18, 19):
        raise AnimError(f"version {version} no soportada")
    clip = Clip(bytearray(data), version, fps, duration)
    at = data.find(b"TYPE")
    count = struct.unpack_from("<I", data, 36)[0]
    clip.parts.append(_part(data, at, count))
    return clip


def vec(clip: Clip, track: Track) -> tuple[float, float, float]:
    return struct.unpack_from("<3f", clip.data, track.offset)


def set_vec(clip: Clip, offset: int, value) -> None:
    struct.pack_into("<3f", clip.data, offset, *value)


def skeleton(mmb: bytes) -> dict[str, tuple[tuple[float, float, float], int, str]]:
    """Nodos de un `.mmb`: nombre -> (traslacion local, indice, nombre del padre)."""
    count = struct.unpack_from("<I", mmb, 12)[0]
    pos, nodes = 16, []
    for _ in range(count):
        n = struct.unpack_from("<H", mmb, pos)[0]
        name = mmb[pos + 2:pos + 2 + n].decode("latin-1")
        m = struct.unpack_from("<16f", mmb, pos + 2 + n)
        parent = struct.unpack_from("<h", mmb, pos + 2 + n + 64)[0]
        nodes.append((name, (m[12], m[13], m[14]), parent, m))
        pos += 2 + n + 66
    out = {}
    for i, (name, t, parent, _m) in enumerate(nodes):
        out[name] = (t, i, nodes[parent][0] if parent >= 0 else "")
    return out

