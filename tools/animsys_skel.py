"""Lector del bloque de esqueleto (transforms) de un animsys cocinado (.manimsysbin, BV2).
Formato (descifrado en work/anim_skel_dump.txt): estructuras con cabecera de 1 byte (n_claves << 2), n referencias de clave de 4 bytes
((indice_cadena << 5) | 0x0a), los valores y un 0x00 final. Por hueso: K10 `localTransform`, K10 `objectTransform` (espacio de modelo) y K2 con
dos referencias. Valores numericos: 0x03 + 4 B (rotl32(bits,2) ^ 0xC0000001), compacto de 4 B (solo negativos |f| < 2:
rotl32(bits,2) ^ 0xC0000000), 0x04 = cero, referencia de 2 B ((id << 4) | 0x0d) a un valor compartido."""
from __future__ import annotations
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from creationkit import bv2  # noqa: E402

KEYS = ("RW", "RX", "RY", "RZ", "SX", "SY", "SZ", "TX", "TY", "TZ")


def rotl(v: int, n: int) -> int:
    return ((v << n) | (v >> (32 - n))) & 0xFFFFFFFF


def f2b(f: float) -> int:
    return struct.unpack("<I", struct.pack("<f", f))[0]


def b2f(b: int) -> float:
    return struct.unpack("<f", struct.pack("<I", b))[0]


def keyref(i: int) -> bytes:
    return struct.pack("<I", (i << 5) | 0x0A)


class Tok:
    """Un valor numerico del archivo: posicion en la cola, tamano y forma."""
    __slots__ = ("at", "size", "kind", "value", "ref")

    def __init__(self, at, size, kind, value=None, ref=None):
        self.at, self.size, self.kind, self.value, self.ref = at, size, kind, value, ref


def read_tok(t: bytes, p: int) -> Tok:
    b = t[p]
    if b == 0x03:
        return Tok(p, 5, "f5", dec_f5(struct.unpack_from("<I", t, p + 1)[0]))
    if b == 0x04:
        return Tok(p, 1, "zero", 0.0)
    low = b & 3
    if low == 1:
        return Tok(p, 2, "ref", ref=struct.unpack_from("<H", t, p)[0] >> 4)
    if low == 2:
        v = struct.unpack_from("<I", t, p)[0] ^ 0xC0000000
        return Tok(p, 4, "f4", b2f(rotl(v, 30)))
    return Tok(p, 1 if low == 0 else 8, "otro", None)


def dec_f5(v: int) -> float:
    """03 + 4 B: positivos rotl32(bits,2)^0xC0000001 (bit alto 0); negativos rotl32(bits,2)^0x40000003 (bit alto 1)."""
    return b2f(rotl(v ^ (0x40000003 if ((v >> 31) ^ (v >> 30)) & 1 else 0xC0000001), 30))


def write_f5(f: float) -> bytes:
    neg = f < 0 or (f == 0 and str(f).startswith("-"))
    return b"" + struct.pack("<I", rotl(f2b(f), 2) ^ (0x40000003 if neg else 0xC0000001))


def write_f4(f: float) -> bytes | None:
    if not (f < 0 and abs(f) < 2.0):
        return None
    return struct.pack("<I", rotl(f2b(f), 2) ^ 0xC0000000)


class Skel:
    def __init__(self, data: bytes):
        doc = bv2.parse(data)
        self.tail, self.base = bytearray(doc.tail), len(data) - len(doc.tail)
        S = bv2.strings(data)
        self.key = {n: S.index(n) for n in KEYS}
        self.k10 = b"\x28" + b"".join(keyref(self.key[n]) for n in KEYS)
        self.structs = self._scan()

    def _scan(self):
        """Recorre las estructuras desde la primera K10 hasta la primera que no sea K10 ni K2."""
        t = bytes(self.tail)
        p = t.find(self.k10)
        out = []
        while p < len(t):
            h = t[p]
            if h == 0x28 and t.startswith(self.k10, p):
                q = p + 41
                toks = []
                for _ in range(10):
                    tk = read_tok(t, q)
                    toks.append(tk)
                    q += tk.size
                extras = []
                while t[q] != 0x00 and len(extras) < 12:
                    tk = read_tok(t, q)
                    extras.append(tk)
                    q += tk.size
                if t[q] != 0x00:
                    break
                out.append(("K10", p, toks, extras))
                p = q + 1
            elif h == 0x08:
                q = p + 9
                refs = []
                for _ in range(2):
                    tk = read_tok(t, q)
                    if tk.kind != "ref":
                        return out
                    refs.append(tk)
                    q += tk.size
                extras = []
                while t[q] != 0x00 and t[q] not in (0x08, 0x28):
                    tk = read_tok(t, q)
                    extras.append(tk)
                    q += tk.size
                    if len(extras) > 12:
                        return out
                if t[q] == 0x00:
                    q += 1
                out.append(("K2", p, refs, extras))
                p = q
            else:
                break
        return out


def int_tok(t: bytes, q: int):
    n = {0: 1, 1: 2, 2: 4, 3: 8}[t[q] & 3]
    v = int.from_bytes(t[q:q + n], "little") >> 3
    return n, (v >> 1) ^ -(v & 1)


class Bones:
    """Huesos del bloque: nombre -> (local K10, objeto K10) con sus tokens; ids ordinales resueltos."""

    def __init__(self, data: bytes):
        import re
        self.skel = sk = Skel(data)
        t = bytes(sk.tail)
        S = bv2.strings(data)
        kid, kix = keyref(S.index("id")), keyref(S.index("index"))
        idx = {}
        for m in re.finditer(re.escape(kid + kix), t):
            sv = int.from_bytes(t[m.end():m.end() + 4], "little")
            if sv & 0x1F == 0x0A:
                idx[int_tok(t, m.end() + 4)[1]] = S[sv >> 5]
        self.index_name = idx
        # ids ordinales: cada estructura y cada valor extra consumen un id; el primero es el de la primera K2
        first = next(x for x in sk.structs if x[0] == "K2")[2][0].ref
        cur, self.by_id, self.def_tok = first, {}, {}
        for x in sk.structs:
            self.by_id[cur] = x
            cur += 1
            for tk in (x[3] if x[0] == "K2" else x[3]):
                self.def_tok[cur] = tk
                cur += 1
        self.bones = []          # (nombre, local K10, objeto K10)
        j = 0
        for x in sk.structs:
            if x[0] != "K2":
                continue
            loc, obj = self.by_id.get(x[2][0].ref), self.by_id.get(x[2][1].ref)
            self.bones.append((idx.get(j + 4), loc, obj))
            j += 1

    def align(self, ref_skel: dict) -> None:
        """Asigna a cada entrada su nombre real: el desfase ordinal->indice cambia a lo largo del bloque; se decide por los valores
        no compartidos de la traslacion local frente al esqueleto del jugador (ref_skel)."""
        idx, d, out = self.index_name, 0, []

        def evidence(j, dd):
            n = idx.get(j + 4 + dd)
            l = self.bones[j][1]
            if n not in ref_skel or l is None or l[0] != "K10":
                return None
            nz = 0
            for i in range(3):
                tk = l[2][7 + i]
                if tk.kind == "ref":
                    continue
                if abs(tk.value - ref_skel[n][0][i]) > 3e-3:
                    return False
                nz += abs(ref_skel[n][0][i]) > 0.01
            return bool(nz)
        for j in range(len(self.bones)):
            for cand in (d, d + 1, d + 2, d - 1, d + 3):
                if evidence(j, cand):
                    d = cand
                    break
            out.append(idx.get(j + 4 + d))
        self.names = out
        self.bones = [(out[j], l, o) for j, (_, l, o) in enumerate(self.bones)]

    def value(self, tk: Tok) -> float:
        if tk.kind == "ref":
            d = self.def_tok.get(tk.ref)
            return d.value if d is not None and d.value is not None else float("nan")
        return tk.value if tk.value is not None else float("nan")


if __name__ == "__main__":
    f = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "work/originals/baked_animsys/blue/animation/player_third_person_animsystem.manimsysbin"
    s = Skel(f.read_bytes())
    from collections import Counter
    print("estructuras", len(s.structs), Counter(x[0] for x in s.structs), "fin en", s.structs[-1][1] + s.base)
    for x in s.structs[:14]:
        if x[0] == "K10":
            print("K10", x[1] + s.base, [(t.kind, None if t.value is None else round(t.value, 4)) if t.kind != "ref" else ("ref", t.ref) for t in x[2]])
        else:
            print("K2 ", x[1] + s.base, [r.ref for r in x[2]], [(t.kind, None if t.value is None else round(t.value, 4)) for t in x[3]])
