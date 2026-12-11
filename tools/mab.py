"""Lector de animaciones .mab (Dunia, Avatar: The Game / Far Cry 2) y esqueletos .skeleton (LKS). Reimplementado a partir de la descripcion del formato.
  python -I tools/mab.py info <fichero.mab> [esqueleto]     python -I tools/mab.py barrido [carpeta]
Rotaciones: cuaternion 'smallest three' de 6 B, locales ABSOLUTAS (no deltas). Las traslaciones (UnkSec3, mascara 0x38) no se leen."""
from __future__ import annotations
import math, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
CORP = ROOT / "work" / "avatar_pak" / "data" / "animations" / "corporation"
LKS_CORP = ROOT / "work" / "avatar_pak" / "data" / "graphics" / "av_characters" / "corp" / "original_template" / "pelvis_ref.skeleton"
K = 4.315969e-05


def leer_lks(path=LKS_CORP):
    """-> lista (nombre, padre, quat xyzw, pos) en el orden de huesos del .skeleton (bit i de las mascaras)."""
    d = Path(path).read_bytes(); n = struct.unpack_from("<H", d, 16)[0]; out = []
    ln = struct.unpack_from("<I", d, 74)[0]; out.append((d[78:78 + ln].decode("latin-1"), -1, struct.unpack_from("<4f", d, 28), struct.unpack_from("<3f", d, 44)))
    p = 78 + ln + 1
    for _ in range(n - 1):
        ln = struct.unpack_from("<I", d, p + 59)[0]
        if ln > 256:
            ln = struct.unpack_from("<I", d, p + 67)[0]; nm = d[p + 71:p + 71 + ln]; nxt = p + 71 + ln + 1
        else:
            nm = d[p + 63:p + 63 + ln]; nxt = p + 63 + ln + 1
        out.append((nm.decode("latin-1"), struct.unpack_from("<H", d, p + 47)[0], struct.unpack_from("<4f", d, p + 13), struct.unpack_from("<3f", d, p + 29))); p = nxt
    return out


def _q6(d, o):
    fw, sw, tw = struct.unpack_from("<HHh", d, o)
    f1 = (fw & 0x7fff) * K - 0.7071068; f2 = (sw & 0x7fff) * K - 0.7071068; f3 = tw * K - 0.7071068
    r = 1.0 - f1 * f1 - f2 * f2 - f3 * f3
    if r < -1e-3:
        raise ValueError("radicando negativo")
    f4 = math.sqrt(max(0.0, r)); a, b = fw >> 15, sw >> 15
    if not a and not b: return (f4, f1, f2, f3)
    if a and not b: return (f1, f4, f2, f3)
    if not a and b: return (f1, f2, f4, f3)
    return (f1, f2, f3, f4)


def _bits(d, o, n=160):
    return [i for i in range(n) if (d[o + i // 8] >> (i % 8)) & 1]


def _slerp(a, b, u):
    c = sum(x * y for x, y in zip(a, b))
    if c < 0: b = tuple(-x for x in b)
    q = tuple(x + (y - x) * u for x, y in zip(a, b)); m = math.sqrt(sum(x * x for x in q)) or 1.0
    return tuple(x / m for x in q)


def leer_mab(d: bytes) -> dict:
    if d[0] != 0x4C:
        raise ValueError("version %#x" % d[0])
    animlen = struct.unpack_from("<f", d, 0x84)[0]; raw = struct.unpack_from("<9i", d, 0x88)
    sec = [(r + 16 if r > 0 else 0) for r in raw]                     # UnkSec2, UnkSec1, RootRot, Keyframes, UnkSec3, Offsets, Events, UnkSec4, UnkSec5
    cte, ani, tra = _bits(d, 0x10), _bits(d, 0x24), _bits(d, 0x38)
    const = {}
    if sec[2] and cte:
        cnt = struct.unpack_from("<i", d, sec[2])[0]
        for j, h in enumerate(cte[:cnt]): const[h] = _q6(d, sec[2] + 8 + 6 * j)
    kf = sec[3]; N, fc = struct.unpack_from("<HH", d, kf); nt = struct.unpack_from("<I", d, kf + 4)[0]
    if N != len(ani):
        raise ValueError(f"N={N} mascara={len(ani)} pistas={nt}")
    claves = [[None] * (fc + 1 if fc else 0) for _ in range(N)]
    if fc:                                                             # fc+1 fotogramas (el fc cierra el bucle) en grupos de 8
        ng = (fc >> 3) + 1; offs = struct.unpack_from(f"<{ng + 1}i", d, kf + 8)
        for g in range(ng):
            b = kf + offs[g]; f0 = g * 8
            for t in range(N): claves[t][f0] = _q6(d, b + 6 * t)
            mk = b + 6 * N; p = mk + ((N + 1) & ~1)
            for t in range(N):
                for sf in range(1, 8):
                    if d[mk + t] & (1 << (sf - 1)):                    # bit sf-1 = fotograma f0+sf
                        if f0 + sf <= fc: claves[t][f0 + sf] = _q6(d, p)
                        p += 6
            if p - kf != offs[g + 1]: raise ValueError("grupo de claves con tamano inesperado")
    for c in claves:                                                   # huecos: slerp entre claves vecinas
        idx = [i for i, q in enumerate(c) if q is not None]
        for i in range(len(c)):
            if c[i] is None:
                a = max(j for j in idx if j < i); z = min((j for j in idx if j > i), default=None)
                c[i] = c[a] if z is None else _slerp(c[a], c[z], (i - a) / (z - a))
    return {"animlen": animlen, "fc": fc, "fps_a": (fc - 1) / animlen if animlen else 0, "fps_b": fc / animlen if animlen else 0,
            "anim": {h: claves[t] for t, h in enumerate(ani)}, "const": const, "tra_bits": tra, "mascara_anim": ani, "mascara_const": cte}


def barrido(carpeta=CORP):
    from collections import Counter
    fps = Counter(); bad = []; n = 0; maxsalto = []
    for f in sorted(Path(carpeta).rglob("*.mab")):
        try:
            m = leer_mab(f.read_bytes()); n += 1; fps[(round(m["fps_a"], 1), round(m["fps_b"], 1))] += 1
            if m["mascara_const"] and max(m["mascara_const"]) >= 93 or max(m["mascara_anim"], default=0) >= 93: bad.append((f.name, "hueso>=93"))
            sj = 0.0
            for q in m["anim"].values():
                for i in range(1, len(q)):
                    dd = abs(sum(a * b for a, b in zip(q[i - 1], q[i]))); sj = max(sj, 2 * math.degrees(math.acos(min(1.0, dd))))
            maxsalto.append((sj, f.name))
        except Exception as e:
            bad.append((f.name, str(e)))
    print("leidos", n, "fallos", len(bad)); [print("  ", x) for x in bad[:15]]
    print("fps (n-1/len, n/len) mas comunes:", fps.most_common(6))
    maxsalto.sort(reverse=True); print("saltos angulares max entre fotogramas:", [(round(a), b) for a, b in maxsalto[:6]], "mediana", round(maxsalto[len(maxsalto) // 2][0]))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "info":
        m = leer_mab(Path(sys.argv[2]).read_bytes()); sk = leer_lks(sys.argv[3] if len(sys.argv) > 3 else LKS_CORP)
        print("fc", m["fc"], "len", m["animlen"], "fps", m["fps_a"], m["fps_b"]); print("animados", [sk[h][0] for h in m["mascara_anim"]]); print("constantes", [sk[h][0] for h in m["mascara_const"]][:20], "...")
    else:
        barrido(sys.argv[2] if len(sys.argv) > 2 else CORP)
