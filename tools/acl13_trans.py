"""Transcodificador de bloques ACL 1.3 que CONSERVA segmentos y copia bit a bit lo que no se toca.
parse(bloque, clip=None) -> Disposicion; build(disp) -> bytes; a_raw(disp, pistas, dec); a_const(disp, pistas, valor).
`bloque` = bytes del bloque ACL (a partir de Part.acl, tamano en +0). Pista = (hueso, t) con t 0 rotacion, 1 traslacion."""
from __future__ import annotations
import math, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from acl13 import NBITS  # noqa: E402

H = 16


def _al(x, a):
    return (x + a - 1) // a * a


def _bit(d, base, i):
    return bool(struct.unpack_from("<I", d, base + 4 * (i // 32))[0] & (1 << (31 - i % 32)))


class Segmento:
    def __init__(self):
        self.n = 0                 # muestras
        self.bits_pose = 0
        self.fmt = []              # bit rate por pista animada
        self.rng = []              # 6 B (rango de segmento / constante) o None, por pista
        self.bits = []             # bits[k][si] = entero de 3*NBITS[br] bits
        self.pad = []              # relleno por muestra (entero) y su anchura
        self.pad_w = 0
        self.rng_nulo = False      # el original tenia rng_off = 0xFFFFFFFF


class Disposicion:
    pass


def _red(d, t):
    return (d.crr & 1) if t == 0 else (d.crr & 2)


def _sred(d, t):
    return (d.srr & 1) if t == 0 else (d.srr & 2)


def parse(bloque: bytes, clip=None) -> Disposicion:
    d = bytes(bloque); D = Disposicion()
    D.blk_hdr = bytearray(d[:16]); D.hdr = bytearray(d[H:H + 32])
    nb, nseg, rfmt, tfmt, _s, crr, srr, has_scale = struct.unpack_from("<HHBBBBBB", d, H)
    if has_scale:
        raise NotImplementedError("escala")
    N = struct.unpack_from("<I", d, H + 12)[0]
    ssi, sh, dflt, cons, cdat, crng = struct.unpack_from("<6H", d, H + 20)
    D.nb, D.nseg, D.rfmt, D.crr, D.srr, D.N = nb, nseg, rfmt, crr, srr, N
    D.crng_orig = crng
    K = 2; W = (nb * K + 31) // 32; D.W = W
    D.bit_d = bytearray(d[H + dflt:H + dflt + 4 * W]); D.bit_c = bytearray(d[H + cons:H + cons + 4 * W])
    rot_c = 16 if rfmt == 0 else 12
    cpos, rpos = H + cdat, H + crng
    D.consts = {}; D.anim = []; D.crango = {}
    for b in range(nb):
        for t in (0, 1):
            i = b * K + t
            if _bit(d, H + dflt, i):
                continue
            if _bit(d, H + cons, i):
                n = rot_c if t == 0 else 12
                D.consts[(b, t)] = d[cpos:cpos + n]; cpos += n
            else:
                D.anim.append((b, t))
                if _red(D, t):
                    D.crango[(b, t)] = d[rpos:rpos + 24]; rpos += 24
    D.starts = list(struct.unpack_from(f"<{nseg + 1}I", d, H + ssi)) if nseg > 1 else [0, 0xFFFFFFFF]
    assert D.starts[nseg] == 0xFFFFFFFF                                    # centinela final
    D.starts[nseg] = N
    D.segs = []
    end = 0
    for s in range(nseg):
        bp, fo, ro, do = struct.unpack_from("<4I", d, H + sh + 16 * s)
        if not D.anim:                                                     # sin pistas animadas: desplazamientos 0xFFFFFFFF y sin datos
            g = Segmento(); g.n = D.starts[s + 1] - D.starts[s]; g.bits_pose = bp; g.rng_nulo = True; g.vacio = True
            g.fin = rpos if crng != 0xFFFF else cpos
            D.segs.append(g); continue
        g = Segmento(); g.n = D.starts[s + 1] - D.starts[s]; g.bits_pose = bp; g.rng_nulo = ro == 0xFFFFFFFF
        g.fmt = [d[H + fo + k] for k in range(len(D.anim))]
        rp = H + ro
        for k, (b, t) in enumerate(D.anim):
            br = g.fmt[k]
            if br == 0 or _sred(D, t):
                g.rng.append(d[rp:rp + 6]); rp += 6
            else:
                g.rng.append(None)
        used = sum(3 * NBITS[br] for br in g.fmt)
        if used > bp:
            raise ValueError(f"bits por muestra {used} > bits_pose {bp}")
        g.pad_w = bp - used
        nbytes = (g.n * bp + 7) // 8
        db = d[H + do:H + do + nbytes] if bp else b""
        g.bits = [[0] * g.n for _ in g.fmt]; g.pad = [0] * g.n
        for g0 in range(0, g.n, 8):
            cnt = min(8, g.n - g0)
            grp = int.from_bytes(db[g0 * bp // 8:(g0 * bp + cnt * bp + 7) // 8], "big") if bp else 0
            tot = ((cnt * bp + 7) // 8) * 8
            for j in range(cnt):
                bo = j * bp
                for k, br in enumerate(g.fmt):
                    n = 3 * NBITS[br]
                    g.bits[k][g0 + j] = (grp >> (tot - bo - n)) & ((1 << n) - 1); bo += n
                if g.pad_w:
                    g.pad[g0 + j] = (grp >> (tot - bo - g.pad_w)) & ((1 << g.pad_w) - 1)
        g.fin = H + do + nbytes if bp else rp                              # bits_pose 0: sin datos (do = 0xFFFFFFFF)
        D.segs.append(g)
    D.tail = d[D.segs[-1].fin:]                 # relleno final (se conserva)
    return D


def _pack_data(g):
    bp = g.bits_pose; out = bytearray()
    for g0 in range(0, g.n, 8):
        cnt = min(8, g.n - g0); acc = 0
        for j in range(cnt):
            for k, br in enumerate(g.fmt):
                n = 3 * NBITS[br]; acc = (acc << n) | g.bits[k][g0 + j]
            if g.pad_w:
                acc = (acc << g.pad_w) | g.pad[g0 + j]
        nbits = cnt * bp; nby = (nbits + 7) // 8
        acc <<= nby * 8 - nbits
        out += acc.to_bytes(nby, "big")
    return bytes(out)


def build(D: Disposicion) -> bytes:
    nb, nseg, K, W = D.nb, D.nseg, 2, D.W
    const = b"".join(D.consts[k] for k in sorted(D.consts))
    cr = b"".join(D.crango[k] for k in D.anim if k in D.crango)
    o = 32
    ssi = 0xFFFF
    if nseg > 1:
        ssi = o; o += 4 * (nseg + 1)
    sh = o; o += 16 * nseg
    o_d = _al(o, 4); o = o_d + 4 * W
    o_c = o; o += 4 * W
    o_k = _al(o, 4); o = o_k + len(const)
    o_g = _al(o, 4)
    o = o_g + len(cr)
    body = bytearray(o)
    body[:32] = D.hdr
    struct.pack_into("<H", body, 0, nb)
    body[o_d:o_d + 4 * W] = D.bit_d; body[o_c:o_c + 4 * W] = D.bit_c; body[o_k:o_k + len(const)] = const
    body[o_g:o_g + len(cr)] = cr
    crng = o_g if cr else (0xFFFF if D.crng_orig == 0xFFFF or not cr and D.crng_orig else D.crng_orig)
    if not cr:
        crng = 0xFFFF if D.crng_orig == 0xFFFF else D.crng_orig
    struct.pack_into("<6H", body, 20, ssi, sh, o_d, o_c, o_k, o_g if cr else crng)
    if nseg > 1:
        struct.pack_into(f"<{nseg + 1}I", body, 32, *D.starts[:nseg], 0xFFFFFFFF)
    na = len(D.anim)
    cur = _al(o, 4) if False else o
    for s, g in enumerate(D.segs):
        if not na:
            struct.pack_into("<4I", body, sh + 16 * s, g.bits_pose, 0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF); continue
        fo = cur if s else _al(cur, 4)
        cur = fo + na
        rb = b"".join(r for r in g.rng if r is not None)
        ro = _al(cur, 2); cur = ro + len(rb)
        data = _pack_data(g) if g.bits_pose else b""
        do = _al(cur, 4) if data else 0xFFFFFFFF
        if not data:
            do_real = cur
        if data:
            cur = do + len(data)
        body.extend(bytes(max(0, cur - len(body))))
        body[fo:fo + na] = bytes(g.fmt)
        if rb:
            body[ro:ro + len(rb)] = rb
        struct.pack_into("<4I", body, sh + 16 * s, g.bits_pose, fo, ro if rb or not g.rng_nulo else 0xFFFFFFFF, do)
        if data:
            body[do:do + len(data)] = data
    blob = bytearray(D.blk_hdr) + body + D.tail
    struct.pack_into("<I", blob, 0, len(blob))
    return bytes(blob)


# ---------------------------------------------------------------- operaciones
def _bits_raw(v):
    return int.from_bytes(struct.pack(">3f", *v), "big")


def _saneado(q):
    v = q[:3]
    if q[3] < 0:
        v = tuple(-x for x in v)
    n2 = sum(x * x for x in v)
    if n2 > 0.999998:
        f = math.sqrt(0.999998 / n2); v = tuple(x * f for x in v)
    return v


def _recalcula(g):
    used = sum(3 * NBITS[br] for br in g.fmt)
    g.bits_pose = used; g.pad_w = 0; g.pad = [0] * g.n


def a_raw(D: Disposicion, pistas, dec: dict):
    """Fuerza br18 en las pistas animadas indicadas (en todos los segmentos). Valores de `dec` (acl13.decode)."""
    pistas = set(pistas)
    for k, (b, t) in enumerate(D.anim):
        if (b, t) not in pistas:
            continue
        if (b, t) in D.crango:
            D.crango[(b, t)] = struct.pack("<6f", 0.0, 0.0, 0.0, 1.0, 1.0, 1.0)
        s0 = 0
        for g in D.segs:
            if g.fmt[k] == 18 and False:
                pass
            g.fmt[k] = 18
            g.rng[k] = bytes([0, 0, 0, 255, 255, 255]) if _sred(D, t) else None
            vals = []
            for si in range(g.n):
                i = s0 + si
                v = _saneado(dec["rot"][b][i]) if t == 0 else tuple(dec["tra"][b][i])
                vals.append(_bits_raw(v))
            g.bits[k] = vals; s0 += g.n
    for g in D.segs:
        if any(pb in pistas for pb in D.anim) and True:
            _recalcula(g)


def a_const(D: Disposicion, pistas, valor):
    """Convierte pistas animadas en constantes. valor: dict (b,t)->tupla, o una tupla comun (rot 4 floats / tra 3)."""
    pistas = set(pistas)
    for (b, t) in list(D.anim):
        if (b, t) not in pistas:
            continue
        k = D.anim.index((b, t))
        v = valor[(b, t)] if isinstance(valor, dict) else valor
        if t == 0:
            D.consts[(b, t)] = struct.pack("<4f", *v) if D.rfmt == 0 else struct.pack("<3f", *v[:3])
        else:
            D.consts[(b, t)] = struct.pack("<3f", *v)
        i = b * 2 + t; w, m = 4 * (i // 32), 1 << (31 - i % 32)
        x = struct.unpack_from("<I", D.bit_c, w)[0] | m; struct.pack_into("<I", D.bit_c, w, x)
        D.anim.pop(k); D.crango.pop((b, t), None)
        for g in D.segs:
            for arr in (g.fmt, g.rng, g.bits):
                arr.pop(k)
    for g in D.segs:
        _recalcula(g)


def default_a_const(D: Disposicion, pistas, valor):
    """Convierte pistas 'default' en constantes: borra su bit en bit_d, lo pone en bit_c y fija el valor.
    valor: dict (b,t)->tupla, o una tupla comun. Rotacion: 4f si rfmt == 0; si no 3f xyz saneado (w>=0). Traslacion: 3f.
    build() ordena las constantes por (hueso, t)."""
    for (b, t) in sorted(set(pistas)):
        i = b * 2 + t; w, m = 4 * (i // 32), 1 << (31 - i % 32)
        if not struct.unpack_from("<I", D.bit_d, w)[0] & m:
            raise KeyError(f"la pista {(b, t)} no es default")
        v = valor[(b, t)] if isinstance(valor, dict) else valor
        if t == 0:
            D.consts[(b, t)] = struct.pack("<4f", *v[:4]) if D.rfmt == 0 else struct.pack("<3f", *_saneado(tuple(v)))
        else:
            D.consts[(b, t)] = struct.pack("<3f", *v[:3])
        struct.pack_into("<I", D.bit_d, w, struct.unpack_from("<I", D.bit_d, w)[0] & ~m)
        struct.pack_into("<I", D.bit_c, w, struct.unpack_from("<I", D.bit_c, w)[0] | m)


def fijar_consts(D: Disposicion, valores: dict):
    """Reescribe pistas YA constantes. valores: {(hueso, t): rot (x,y,z,w) | tra (x,y,z)}.
    Rotacion: 4f si rfmt == 0; si no 3f xyz con el saneado de a_raw (w>=0 por negacion, |xyz|^2 <= 0.999998)."""
    for (b, t), v in valores.items():
        if (b, t) not in D.consts:
            raise KeyError(f"la pista {(b, t)} no es constante")
        if t == 0:
            D.consts[(b, t)] = struct.pack("<4f", *v[:4]) if D.rfmt == 0 else struct.pack("<3f", *_saneado(tuple(v)))
        else:
            D.consts[(b, t)] = struct.pack("<3f", *v[:3])


def pistas_por_nombre(D, nombres_clip, quienes, rot=True, tra=True):
    return [(nombres_clip.index(n), t) for n in quienes if n in nombres_clip for t in ((0,) if rot else ()) + ((1,) if tra else ())]


def prueba_fijar(C, A, acl13, ROOT):
    """fijar_consts: fija una rotacion y una traslacion constantes y comprueba con redecode (identidad ya cubierta por la prueba principal)."""
    vistos = set()
    for ruta, off, data in C.paquete(ROOT / "work" / "rda_clips_humanos.bin"):
        c = A.parse(data); b0 = c.parts[0].acl; blq = bytes(c.data)[b0:b0 + struct.unpack_from("<I", bytes(c.data), b0)[0]]
        D = parse(blq, c)
        if D.rfmt in vistos: continue
        pr = next((k for k in D.consts if k[1] == 0), None); pt = next((k for k in D.consts if k[1] == 1), None)
        if pr is None or pt is None: continue
        vistos.add(D.rfmt)
        q = (0.3, -0.2, 0.1, math.sqrt(1 - 0.14)); tv = (1.5, -2.25, 0.125)
        fijar_consts(D, {pr: q, pt: tv})
        r = acl13.redecode(c, build(D))
        e1 = acl13.ang(r["rot"][pr[0]][0], q); e2 = max(abs(a - b) for a, b in zip(r["tra"][pt[0]][0], tv))
        print(f"rfmt {D.rfmt}: error rot {e1:.4f} deg, tra {e2:.1e}", "OK" if e1 < 0.05 and e2 < 1e-6 else "FALLO")
        fijar_consts(D, {pr: (0.7, 0.7, 0.7, -0.1)})                     # saneado: w<0 -> negado y |xyz|^2 limitado (solo rfmt != 0)
        r = acl13.redecode(c, build(D)); v = r["rot"][pr[0]][0]
        print("  saneado:", [round(x, 4) for x in v], "NaN" if any(math.isnan(x) for x in v) else "sin NaN")


def prueba_default(C, A, acl13, ROOT):
    """default_a_const: convierte una pista default (rotacion) de un clip por formato rfmt, redecodifica y compara (<0.05 grados)."""
    vistos = set(); q = (0.3, -0.2, 0.1, math.sqrt(1 - 0.14))
    for ruta, off, data in C.paquete(ROOT / "work" / "rda_clips_humanos.bin"):
        c = A.parse(data); b0 = c.parts[0].acl; blq = bytes(c.data)[b0:b0 + struct.unpack_from("<I", bytes(c.data), b0)[0]]
        D = parse(blq, c)
        if D.rfmt in vistos: continue
        pr = next((b for b in range(D.nb) if (b, 0) not in D.consts and (b, 0) not in D.anim), None)
        if pr is None: continue
        vistos.add(D.rfmt); k = (pr, 0)
        default_a_const(D, [k], q)
        r = acl13.redecode(c, build(D)); e1 = acl13.ang(r["rot"][pr][0], q)
        print(f"rfmt {D.rfmt}: {ruta[-40:]} hueso {pr} default->const, error {e1:.4f} deg", "OK" if e1 < 0.05 and r["tipo_rot"][pr] == "const" else "FALLO")


if __name__ == "__main__":
    import animclip as A, acl13, rda_v1_chequeo as C
    ROOT = Path(__file__).resolve().parent.parent
    if "--default" in sys.argv:
        prueba_default(C, A, acl13, ROOT)
    if "--fijar" in sys.argv:
        prueba_fijar(C, A, acl13, ROOT); sys.exit(0)
    ok = dif = err = 0; motivos = {}
    for ruta, off, data in C.paquete(ROOT / "work" / "rda_clips_humanos.bin"):
        c = A.parse(data); b = c.parts[0].acl; sz = struct.unpack_from("<I", bytes(c.data), b)[0]; blq = bytes(c.data)[b:b + sz]
        try:
            nb = build(parse(blq, c))
        except Exception as e:
            err += 1; motivos[type(e).__name__ + str(e)[:40]] = motivos.get(type(e).__name__ + str(e)[:40], 0) + 1; continue
        if nb == blq:
            ok += 1
        else:
            dif += 1
            k = next((i for i in range(min(len(nb), len(blq))) if nb[i] != blq[i]), min(len(nb), len(blq)))
            m = f"len {len(nb)}vs{len(blq)} 1a dif {k}"
            if dif <= 8:
                print(ruta[-40:], m)
    print("identicos", ok, "distintos", dif, "errores", err, motivos)
