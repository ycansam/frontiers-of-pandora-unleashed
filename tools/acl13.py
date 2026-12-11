"""Decodificador/codificador minimo de bloques ACL 1.3 (version de bloque 5) de los .anim de Snowdrop. Formato segun el codigo publico de ACL (MIT).
Bloque (a partir de Part.acl): +0 tamano, +4 hash FNV-1a, +8 etiqueta 0xAC10AC10, +12 u16 version, +14 u8 algoritmo; ClipHeader en +16.
decode(clip) -> dict(huesos, muestras, frecuencia, rot[h][t]=(x,y,z,w), tra[h][t]=(x,y,z), tipo_rot[h], tipo_tra[h]) con tipo 'default'|'const'|'anim'."""
from __future__ import annotations
import math, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import animclip as A  # noqa: E402

NBITS = [0, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 32]


def _bit(d, base, i):
    return bool(struct.unpack_from("<I", d, base + 4 * (i // 32))[0] & (1 << (31 - i % 32)))


def _field(d, base, bitoff, n):
    """n bits MSB-first desde bitoff dentro de d[base:] (ventana u32 big-endian)."""
    byte = base + (bitoff >> 3); sh = bitoff & 7
    if n + sh <= 32:
        w = struct.unpack_from(">I", d, byte)[0]
        return (w >> (32 - n - sh)) & ((1 << n) - 1)
    w = int.from_bytes(d[byte:byte + 8], "big")
    return (w >> (64 - n - sh)) & ((1 << n) - 1)


def decode(clip: A.Clip, rango18: bool = True) -> dict:
    d = bytes(clip.data); p = clip.parts[0]; blk = p.acl; H = blk + 16
    nb, nseg, rfmt, tfmt, _sfmt, crr, srr, has_scale = struct.unpack_from("<HHBBBBBB", d, H)
    N = struct.unpack_from("<I", d, H + 12)[0]; rate = struct.unpack_from("<f", d, H + 16)[0]
    ssi, sh, dflt, cons, cdat, crng = struct.unpack_from("<6H", d, H + 20)
    K = 3 if has_scale else 2
    rot_c, tra_c = (16 if rfmt == 0 else 12), 12
    rot = [[(0.0, 0.0, 0.0, 1.0)] * N for _ in range(nb)]; tra = [[(0.0, 0.0, 0.0)] * N for _ in range(nb)]
    tipo_r, tipo_t = [], []
    cpos, rpos = H + cdat, H + crng
    anim = []                                       # (hueso, 0 rot|1 tra, rango min, ext o None)
    for b in range(nb):
        for t in (0, 1):
            i = b * K + t
            tipo = "default" if _bit(d, H + dflt, i) else ("const" if _bit(d, H + cons, i) else "anim")
            (tipo_r if t == 0 else tipo_t).append(tipo)
            if tipo == "const":
                if t == 0:
                    v = struct.unpack_from("<4f", d, cpos) if rfmt == 0 else struct.unpack_from("<3f", d, cpos) + (None,)
                    if v[3] is None:
                        v = (*v[:3], math.sqrt(max(0.0, 1 - v[0] ** 2 - v[1] ** 2 - v[2] ** 2)))
                    rot[b] = [tuple(v)] * N; cpos += rot_c
                else:
                    tra[b] = [struct.unpack_from("<3f", d, cpos)] * N; cpos += tra_c
            elif tipo == "anim":
                red = (crr & 1) if t == 0 else (crr & 2)
                rg = (struct.unpack_from("<3f", d, rpos), struct.unpack_from("<3f", d, rpos + 12)) if red else None
                if red:
                    rpos += 24
                anim.append((b, t, rg))
        if has_scale:
            i = b * K + 2
            if not _bit(d, H + dflt, i):
                if _bit(d, H + cons, i):
                    cpos += 12
                elif crr & 4:
                    rpos += 24
    # segmentos
    starts = list(struct.unpack_from(f"<{nseg}I", d, H + ssi)) if nseg > 1 and ssi != 0xFFFF else [0] * nseg
    if nseg > 1:
        starts = list(struct.unpack_from(f"<{nseg}I", d, H + ssi))
    for s in range(nseg):
        bits_pose, fmt_off, rng_off, dat_off = struct.unpack_from("<4I", d, H + sh + 16 * s)
        s0 = starts[s]; s1 = starts[s + 1] if s + 1 < nseg else N
        ns = s1 - s0
        fmts = [d[H + fmt_off + k] for k in range(len(anim))]
        rp = H + rng_off; dbase = H + dat_off; boff = 0
        segr = []
        for k, (b, t, rg) in enumerate(anim):
            br = fmts[k]
            red = (srr & 1) if t == 0 else (srr & 2)
            if br == 0:
                segr.append(("c", struct.unpack_from("<3H", d, rp))); rp += 6 if True else 0
            elif red and (br != 18 or rango18):
                segr.append(("r", struct.unpack_from("<6B", d, rp))); rp += 6
            else:
                segr.append((None, None))
        for si in range(ns):
            bo = si * bits_pose
            for k, (b, t, rg) in enumerate(anim):
                br = fmts[k]; n = NBITS[br]
                kind, sr = segr[k]
                if br == 0:
                    comp = [x / 65535.0 for x in sr]
                    v = [comp[j] * rg[1][j] + rg[0][j] if rg else comp[j] for j in range(3)] if rg else comp
                elif br == 18:
                    v = [struct.unpack(">f", _field(d, dbase, bo + 32 * j, 32).to_bytes(4, "big"))[0] for j in range(3)]; bo += 96
                    vv = v
                    if t == 0:
                        rot[b] = list(rot[b]); rot[b][s0 + si] = (*vv, math.sqrt(max(0.0, 1 - sum(x * x for x in vv))))
                    else:
                        tra[b] = list(tra[b]); tra[b][s0 + si] = tuple(vv)
                    continue
                else:
                    mx = (1 << n) - 1
                    raw = [_field(d, dbase, bo + j * n, n) / mx for j in range(3)]; bo += 3 * n
                    if kind == "r":
                        mn = [sr[j] / 255.0 for j in range(3)]; ex = [sr[3 + j] / 255.0 for j in range(3)]
                        raw = [raw[j] * ex[j] + mn[j] for j in range(3)]
                    v = [raw[j] * rg[1][j] + rg[0][j] for j in range(3)] if rg else [2 * raw[j] - 1 for j in range(3)]
                if t == 0:
                    rot[b] = list(rot[b]); rot[b][s0 + si] = (*v, math.sqrt(max(0.0, 1 - sum(x * x for x in v))))
                else:
                    tra[b] = list(tra[b]); tra[b][s0 + si] = tuple(v)
    return {"huesos": nb, "muestras": N, "frecuencia": rate, "segmentos": nseg, "rot_fmt": rfmt, "tra_fmt": tfmt, "crr": crr, "srr": srr,
            "rot": rot, "tra": tra, "tipo_rot": tipo_r, "tipo_tra": tipo_t, "nombres": p.names}


def ang(q1, q2):
    d = abs(sum(a * b for a, b in zip(q1, q2))); return 2 * math.degrees(math.acos(min(1.0, d)))


if __name__ == "__main__":
    f = Path(sys.argv[1]); c = A.parse(f.read_bytes()); r = decode(c)
    print({k: v for k, v in r.items() if k not in ("rot", "tra", "tipo_rot", "tipo_tra", "nombres")}, "dur", c.duration)
    mx = 0.0
    for b in range(r["huesos"]):
        for i in range(1, r["muestras"]):
            mx = max(mx, ang(r["rot"][b][i - 1], r["rot"][b][i]))
    print("salto maximo entre muestras (grados):", round(mx, 1))


def fnv1a(b: bytes) -> int:
    h = 0x811C9DC5
    for x in b:
        h = ((h ^ x) * 0x01000193) & 0xFFFFFFFF
    return h


def encode_raw(clip: A.Clip, dec: dict, rot=None, tra=None, tipo_rot=None, tipo_tra=None) -> bytes:
    """Bloque ACL 1.3 sin compresion para `clip` (plantilla: bitsets, huesos, formatos). rot/tra: muestras nuevas [hueso][muestra] (por defecto dec).
    Todas las pistas animadas en br 18 (3 floats big-endian por muestra), 1 segmento, sin reduccion de rango."""
    d = bytes(clip.data); blk = clip.parts[0].acl; H = blk + 16
    nb, _ns, rfmt, tfmt, sfmt, crr, srr, has_scale, dscale = struct.unpack_from("<HHBBBBBBB", d, H)
    N = dec["muestras"]; rate = dec["frecuencia"]
    ssi, sh, dflt, cons, cdat, crng = struct.unpack_from("<6H", d, H + 20)
    K = 3 if has_scale else 2; W = (nb * K + 31) // 32
    rot = rot or dec["rot"]; tra = tra or dec["tra"]
    bit_d = bytearray(d[H + dflt:H + dflt + 4 * W]); bit_c = bytearray(d[H + cons:H + cons + 4 * W])
    tr_, tt_ = tipo_rot or dec["tipo_rot"], tipo_tra or dec["tipo_tra"]
    for b in range(nb):
        for t, tp in ((0, tr_[b]), (1, tt_[b])):
            i = b * K + t; w, m = 4 * (i // 32), 1 << (31 - i % 32)
            for arr, on in ((bit_d, tp == "default"), (bit_c, tp == "const")):
                v = struct.unpack_from("<I", arr, w)[0]; v = (v | m) if on else (v & ~m); struct.pack_into("<I", arr, w, v)
    const = bytearray(); anim = []
    for b in range(nb):
        for t in (0, 1):
            tipo = (tr_ if t == 0 else tt_)[b]
            if tipo == "const":
                if t == 0:
                    q = rot[b][0]; q = tuple(-x for x in q) if q[3] < 0 else q
                    n2 = sum(x * x for x in q[:3])
                    if n2 > 0.999998:
                        f = math.sqrt(0.999998 / n2); q = (q[0] * f, q[1] * f, q[2] * f, q[3])
                    const += struct.pack("<4f", *q) if rfmt == 0 else struct.pack("<3f", *q[:3])
                else:
                    const += struct.pack("<3f", *tra[b][0])
            elif tipo == "anim":
                anim.append((b, t))
        if has_scale:
            i = b * K + 2
            if not _bit(d, H + dflt, i) and _bit(d, H + cons, i):
                const += struct.pack("<3f", 1.0, 1.0, 1.0)
    # distribucion: ClipHeader(32) + segmento(16) + bitsets + constantes + rangos de clip + [formatos + rangos de segmento + datos]
    o = 32; seg_h = o; o += 16
    def al(x, a): return (x + a - 1) // a * a
    o_d = al(o, 4); o = o_d + 4 * W
    o_c = o; o += 4 * W
    o_k = al(o, 4); o = o_k + len(const)
    o_g = al(o, 4)                                           # rangos de clip: 24 B por pista animada de tipo con reduccion (min3+ext3; sin uso en pistas raw)
    cr = bytearray()
    for b, t in anim:
        if (crr & 1) if t == 0 else (crr & 2):
            cr += struct.pack("<6f", 0.0, 0.0, 0.0, 1.0, 1.0, 1.0)       # rango identidad: si el motor lo aplicase a pistas raw, el valor no cambia
    o = o_g + len(cr)
    o_f = al(o, 4); o = o_f + len(anim)                      # formato por pista (1 B)
    o_r = al(o, 2)                                           # rangos de segmento: 6 B por pista animada de tipo con reduccion
    sr = bytearray()
    for b, t in anim:
        if (srr & 1) if t == 0 else (srr & 2):
            sr += bytes([0, 0, 0, 255, 255, 255])
    o_dat = al(o_r + len(sr), 4)
    bits_pose = 96 * len(anim)
    body = bytearray(o_dat)
    struct.pack_into("<HHBBBBBBBB", body, 0, nb, 1, rfmt, tfmt, sfmt, crr, srr, has_scale, dscale, 0)
    struct.pack_into("<If", body, 12, N, rate)
    struct.pack_into("<6H", body, 20, 0xFFFF, seg_h, o_d, o_c, o_k, o_g if cr else 0xFFFF)
    struct.pack_into("<4I", body, seg_h, bits_pose, o_f, o_r, o_dat)
    body[o_d:o_d + 4 * W] = bit_d; body[o_c:o_c + 4 * W] = bit_c; body[o_k:o_k + len(const)] = const
    body[o_g:o_g + len(cr)] = cr; body[o_r:o_r + len(sr)] = sr
    for k in range(len(anim)):
        body[o_f + k] = 18
    data = bytearray()
    for i in range(N):
        for b, t in anim:
            v = rot[b][i][:3] if t == 0 else tra[b][i]
            if t == 0:
                if rot[b][i][3] < 0:
                    v = tuple(-x for x in v)
                n2 = sum(x * x for x in v)
                if n2 > 0.999998:                                 # el motor calcula w = sqrt(1 - x2 - y2 - z2): sin margen saldria NaN
                    f = math.sqrt(0.999998 / n2); v = tuple(x * f for x in v)
            data += struct.pack(">3f", *v)
    blob = bytearray(16) + body + data + bytes(16)
    struct.pack_into("<I", blob, 0, len(blob))
    struct.pack_into("<I", blob, 8, 0xAC10AC10)
    struct.pack_into("<HBB", blob, 12, struct.unpack_from("<H", d, blk + 12)[0], d[blk + 14], d[blk + 15])
    struct.pack_into("<I", blob, 4, struct.unpack_from("<I", d, blk + 4)[0])      # hash ORIGINAL del clip: el motor lo usa como clave (clips distintos con contenido igual no deben compartirlo)
    return bytes(blob)


def redecode(clip: A.Clip, block: bytes) -> dict:
    """Decodifica un bloque ACL suelto reutilizando la plantilla de `clip` (nombres de hueso)."""
    cc = A.Clip(bytearray(b"\0" * 8 + block), clip.version, clip.fps, clip.duration)
    cc.parts = [A.Part(clip.parts[0].names, [], [], 8, clip.parts[0].samples)]
    return decode(cc)
