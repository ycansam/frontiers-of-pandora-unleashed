"""Ajusta animLength/currAnimLength de cada entrada `animDatas` del animsys copiado (rda_jugador_animsystem) a la duracion del clip RDA que ahora usa.
Entrada: 24 tokens tras la lista de claves: tok0 = cadena del clip (indice global de la tabla), tok11 animLength, tok12 currAnimLength (f5 de 5 B, patron en su sitio).
Tokens: 03 + u32 (float), 04 = 0, resto: entero LE de 1/2/4/8 B segun los 2 bits bajos. Uso:
  python -I tools/rda_animdatas.py verificar            # empareja las entradas del ORIGINAL Na'vi con la duracion de su clip
  python -I tools/rda_animdatas.py parchear [archivo]   # por defecto la salida de `kit build` (despues de retarget_animsys.py)"""
from __future__ import annotations
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import animclip as A  # noqa: E402
from creationkit import bv2  # noqa: E402

ORIG = ROOT / "work/originals"
SRC = ORIG / "baked_animsys/blue/animation/player_third_person_animsystem.manimsysbin"
RDS = ORIG / "baked_animsys/blue/animation/rda_animsystem.manimsysbin"
OUT = ROOT / "mods/rda_animsys/out/baked_animsys/blue/animation/rda_jugador_animsystem.manimsysbin"


def rotl(v, n): return ((v << n) | (v >> (32 - n))) & 0xFFFFFFFF
def rotr(v, n): return ((v >> n) | (v << (32 - n))) & 0xFFFFFFFF


def dec_f(v: int):
    if v & 3 != 1:
        return None
    bits = (rotr(v, 2) - 0x10000000) & 0xFFFFFFFF
    if bits >= 0x80000000:
        return None
    return struct.unpack("<f", struct.pack("<I", bits))[0]


def enc_f(x: float) -> bytes:
    bits = struct.unpack("<I", struct.pack("<f", x))[0]
    return struct.pack("<I", rotl((bits + 0x10000000) & 0xFFFFFFFF, 2))


def tok_size(t: bytes, p: int) -> int:
    b = t[p]
    if b == 0x03:
        return 5
    return {0: 1, 1: 2, 2: 4, 3: 8}[b & 3]


def entries(tail: bytes, S):
    ka, kc = (struct.pack("<I", (S.index(n) << 5) | 0x0A) for n in ("animLength", "currAnimLength"))
    for m in re.finditer(re.escape(ka), tail):
        p = m.start()
        if tail[p + 4:p + 8] != kc:
            continue
        b = p
        while True:                                   # fin de la lista de claves contigua
            v = struct.unpack_from("<I", tail, b)[0]
            if v & 0x1F == 0x0A and (v >> 5) < len(S):
                b += 4
            else:
                break
        toks, q = [], b
        for _ in range(24):
            toks.append(q)
            q += tok_size(tail, q)
        yield toks


def clip_idx(tail: bytes, at: int):
    sz = tok_size(tail, at)
    v = int.from_bytes(tail[at:at + sz], "little")
    pay = v >> 2
    return pay >> 3 if pay & 7 == 6 else None


def duration(S, idx):
    s = S[idx]
    f = ORIG / s
    if not f.exists():
        return None
    try:
        return A.parse(f.read_bytes()).duration
    except Exception:
        return None


def escalar() -> None:
    """V1: distance (tok14) y speed (tok22) x k en las entradas cuyo clip va en work/rda_clips_humanos.bin (la raiz de esos clips se escalo x k)."""
    import gen_jugador_rda as G, rda_v1_chequeo as C
    k = float(sys.argv[2]) if len(sys.argv) > 2 else G.Retargeter(A.skeleton((G.ORIG / G.NAVI_MMB).read_bytes()), A.skeleton((G.ORIG / G.HUMAN_MMB).read_bytes())).k
    hum = {r.lower() for r, _o, _d in C.paquete()}
    data = OUT.read_bytes(); doc = bv2.parse(data); base = len(data) - len(doc.tail); tail = bytearray(doc.tail); S = bv2.strings(data); n = 0
    for toks in entries(bytes(tail), S):
        i = clip_idx(bytes(tail), toks[0])
        if i is None or i >= len(S) or S[i].lower() not in hum:
            continue
        for t in (toks[14], toks[22]):
            v = dec_f(struct.unpack_from("<I", tail, t + 1)[0]) if tail[t] == 0x03 else None
            if v:
                tail[t + 1:t + 5] = enc_f(v * k); n += 1
    out = data[:base] + bytes(tail); bv2.parse(out); assert len(out) == len(data); OUT.write_bytes(out)
    print(f"escalar: k={k:.4f}; valores escalados {n}")


def fijar() -> None:
    """Clips trasplantados (work/rda_trasplante_datos.json: ruta -> [distance, speed] medidos en el clip nuevo): tok14 y tok22 = esos valores."""
    import json
    datos = json.loads((ROOT / "work" / "rda_trasplante_datos.json").read_text(encoding="utf8"))
    data = OUT.read_bytes(); doc = bv2.parse(data); base = len(data) - len(doc.tail); tail = bytearray(doc.tail); S = bv2.strings(data); n = 0
    for toks in entries(bytes(tail), S):
        i = clip_idx(bytes(tail), toks[0])
        if i is None or i >= len(S) or S[i].lower() not in datos:
            continue
        for t, v in ((toks[14], datos[S[i].lower()][0]), (toks[22], datos[S[i].lower()][1])):
            if tail[t] == 0x03 and v > 0:
                tail[t + 1:t + 5] = enc_f(v); n += 1
    out = data[:base] + bytes(tail); bv2.parse(out); assert len(out) == len(data); OUT.write_bytes(out)
    print(f"fijar: valores fijados {n} ({len(datos)} clips)")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "verificar"
    if mode == "escalar":
        return escalar()
    if mode == "fijar":
        return fijar()
    path = SRC if mode == "verificar" else (Path(sys.argv[2]) if len(sys.argv) > 2 else OUT)
    data = path.read_bytes()
    doc = bv2.parse(data)
    base = len(data) - len(doc.tail)
    tail = bytearray(doc.tail)
    S = bv2.strings(data)
    So = bv2.strings(SRC.read_bytes())
    ok = bad = cero = noanim = n = patched = dv = 0
    copied = {k: 0 for k in (14, 15, 19, 22, 23)}
    rds_idx = {}
    if mode == "parchear" and "--solo-duracion" not in sys.argv and RDS.exists():
        rd = RDS.read_bytes(); rdoc = bv2.parse(rd); rtail = bytes(rdoc.tail); RS = bv2.strings(rd)
        for rtoks in entries(rtail, RS):
            ri = clip_idx(rtail, rtoks[0])
            if ri is not None and ri < len(RS) and RS[ri].lower().endswith(".anim"):
                rds_idx.setdefault(RS[ri].lower(), (rtail, rtoks))
    muestras = []
    for toks in entries(bytes(tail), S):
        n += 1
        i = clip_idx(bytes(tail), toks[0])
        if i is None or i >= len(S) or not S[i].lower().endswith(".anim"):
            noanim += 1
            continue
        t11, t12 = toks[11], toks[12]
        if tail[t11] != 0x03:
            cero += 1
            continue
        L = dec_f(struct.unpack_from("<I", tail, t11 + 1)[0])
        if mode == "verificar":
            d = duration(S, i)
            if d is None:
                noanim += 1
            elif L is not None and abs(L - d) < 1 / 30 + 1e-3:
                ok += 1
            else:
                bad += 1
                if len(muestras) < 8:
                    muestras.append((S[i].split("/")[-1], L, d))
        else:
            if S[i].lower() == So[i].lower():
                continue                                 # clip no sustituido
            d = duration(S, i)
            ent0 = rds_idx.get(S[i].lower())
            if d is None and ent0 and tail[t12] == 0x03:                # clip no parseable: duracion cocinada del animsys RDA
                rt, rk = ent0
                if rt[rk[11]] == 0x03:
                    tail[t11 + 1:t11 + 5] = rt[rk[11] + 1:rk[11] + 5]
                    tail[t12 + 1:t12 + 5] = rt[rk[11] + 1:rk[11] + 5]
                    patched += 1
                    continue
            if d is None or tail[t12] != 0x03:
                noanim += 1
                continue
            e = enc_f(d)
            tail[t11 + 1:t11 + 5] = e
            tail[t12 + 1:t12 + 5] = e
            patched += 1
            if "--solo-duracion" not in sys.argv:
                import rda_anim_medidas as M
                m = M.medir(S[i])
                if m and m["dist"] > 0.3 and tail[toks[14]] == 0x03 and tail[toks[22]] == 0x03:       # distance (tok14) y speed (tok22) del clip RDA
                    tail[toks[14] + 1:toks[14] + 5] = enc_f(m["dist"])
                    tail[toks[22] + 1:toks[22] + 5] = enc_f(m["vel"])
                    dv += 1
                ent = rds_idx.get(S[i].lower())
                if ent:                                                  # valores cocinados del propio animsys RDA (solo f5/cero del mismo tamaño)
                    rtail, rtoks = ent
                    for k in (14, 15, 19, 22, 23):
                        a, b2 = toks[k], rtoks[k]
                        if tail[a] == rtail[b2] and tok_size(bytes(tail), a) == tok_size(rtail, b2) and tail[a] in (0x03, 0x04):
                            if tail[a] == 0x03:
                                tail[a + 1:a + 5] = rtail[b2 + 1:b2 + 5]
                            copied[k] += 1
    print(f"entradas {n}; ok {ok}; no coinciden {bad}; animLength cero {cero}; sin clip/duracion {noanim}; parcheadas {patched}; distance/speed {dv}; copiados del animsys RDA {copied}")
    for m in muestras:
        print("  no coincide:", m)
    if mode == "parchear":
        out = data[:base] + bytes(tail)
        bv2.parse(out)
        assert len(out) == len(data)
        path.write_bytes(out)
        print("escrito", path)


if __name__ == "__main__":
    main()
