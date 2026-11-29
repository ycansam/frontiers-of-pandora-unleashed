"""Mide el movimiento de la pelvis de cada clip de la tabla Na'vi->RDA (rango de la pista de traslacion de C_pelvis, sin descomprimir ACL):
desplazamiento firmado por eje (x lateral, y vertical, z avance), distancia horizontal, velocidad, angulo de marcha theta=atan2(x, z) y altura minima.
Salida work/rda_anim_medidas.csv. Calibra contra el animsys original (distance=tok14, speed=tok22 de animDatas).  Uso: python -I tools/rda_anim_medidas.py"""
from __future__ import annotations
import csv, math, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import animclip as A  # noqa: E402

ORIG = ROOT / "work/originals"
_cache = {}


def medir(path: str):
    if path in _cache:
        return _cache[path]
    r = None
    f = ORIG / path
    if f.exists():
        try:
            c = A.parse(f.read_bytes()); p = c.parts[0]
            if "C_pelvis" in p.names:
                t = p.tra[p.names.index("C_pelvis")]
                if t.kind == "anim" and t.offset >= 0:
                    mn = struct.unpack_from("<3f", c.data, t.offset); ex = struct.unpack_from("<3f", c.data, t.offset + 12)
                    d = [e if abs(m) <= abs(m + e) else -e for m, e in zip(mn, ex)]     # signo: el clip empieza cerca del origen
                    dh = math.hypot(d[0], d[2]); dur = c.duration
                    r = dict(dx=d[0], dy=d[1], dz=d[2], dist=dh, dur=dur, vel=dh / dur if dur else 0,
                             theta=math.degrees(math.atan2(d[0], d[2])) if dh > 0.05 else 0.0, miny=mn[1])
        except Exception:
            r = None
    _cache[path] = r
    return r


def main():
    rows = list(csv.DictReader(open(ROOT / "work/rda_anim_tabla.csv", encoding="utf8")))
    out = []
    for r in rows:
        mn, mr = medir(r["clip_navi"]), medir(r["clip_rda"]) if r["clip_rda"] else None
        out.append({"clip_navi": r["clip_navi"].split("/")[-1], "clip_rda": r["clip_rda"].split("/")[-1], "familia": r["familia"],
                    **{f"navi_{k}": round(v, 3) for k, v in (mn or {}).items()}, **{f"rda_{k}": round(v, 3) for k, v in (mr or {}).items()}})
    keys = sorted({k for o in out for k in o}, key=lambda k: (not k.startswith("clip"), k))
    with open(ROOT / "work/rda_anim_medidas.csv", "w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(out)
    print("filas", len(out), "con medida navi", sum(1 for o in out if "navi_vel" in o), "rda", sum(1 for o in out if "rda_vel" in o))
    # cuarteto RDA
    for n in ("fw", "left", "right", "bw"):
        m = medir(f"blue/baked/snowdrop/animation/rda_rif_st_com_strafe_{n}_01.anim")
        print("RDA strafe", n, {k: round(v, 2) for k, v in (m or {}).items()})
    # calibracion con animDatas original
    import rda_animdatas as D
    from creationkit import bv2
    data = D.SRC.read_bytes(); doc = bv2.parse(data); tail = bytes(doc.tail); S = bv2.strings(data)
    ratios_d, ratios_v = [], []
    for toks in D.entries(tail, S):
        i = D.clip_idx(tail, toks[0])
        if i is None or i >= len(S) or not S[i].lower().endswith(".anim"):
            continue
        m = medir(S[i])
        if not m or tail[toks[14]] != 3 or tail[toks[22]] != 3:
            continue
        dist = D.dec_f(struct.unpack_from("<I", tail, toks[14] + 1)[0]); sp = D.dec_f(struct.unpack_from("<I", tail, toks[22] + 1)[0])
        if dist and dist > 0.3 and m["dist"] > 0.05: ratios_d.append(m["dist"] / dist)
        if sp and sp > 0.3 and m["vel"] > 0.05: ratios_v.append(m["vel"] / sp)
    import statistics as st
    for lab, rs in (("dist_medida/tok14", ratios_d), ("vel_medida/tok22", ratios_v)):
        if rs:
            rs.sort()
            print(f"calibracion {lab}: n={len(rs)} mediana={st.median(rs):.3f} p25={rs[len(rs)//4]:.3f} p75={rs[3*len(rs)//4]:.3f}")


if __name__ == "__main__":
    main()
