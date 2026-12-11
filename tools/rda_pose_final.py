"""Busca el esqueleto COMPLETO que dibuja FOP, a partir de las transformadas vivas ya localizadas. Solo LEE memoria (punteros desde el
personaje, sin barrido). Firma: cadera, columna 1 y 3 en huesos consecutivos (cadera+0, +1, +3) y la cabeza 7 u 8 huesos despues.
  python -I tools/rda_pose_final.py [profundidad=3] [segundos=420]      (con el personaje quieto)"""
from __future__ import annotations
import struct, sys, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import rda_pose_buscar as B  # noqa: E402

PASOS = (3, 4, 7, 8, 10, 12, 16, 28)         # floats por hueso
REFS = {"p": 0x1840, "s1": 0x1760, "s3": 0x16f0, "h": 0x1990}


def referencias(h, P):
    d = P
    for o in (0x1b8, 0x910, 0x1a58): d = struct.unpack("<Q", B.leer(h, d + o, 8))[0]
    m = np.frombuffer(B.leer(h, P + 0x40, 64), np.float32).astype(float)
    alt = {n: float(np.frombuffer(B.leer(h, d + o, 64), np.float32)[13] - m[13]) for n, o in REFS.items()}
    return d, alt, float(m[13])


def esqueleto(f: np.ndarray, i: int, s: int, k: int, marco: str) -> bool:
    """Huesos centrados sobre la cadera y separaciones desiguales (descarta tablas de tiempos)."""
    if i < 2 or i + k * s + 3 >= len(f): return False
    huesos = [i + s * n for n in range(k + 1)]
    if np.std(np.diff(f[huesos])) < 0.015: return False
    if marco == "mundo": return True
    return any(all(abs(f[j + a]) < 0.25 and abs(f[j + b]) < 0.25 for j in huesos) for a, b in ((-1, 1), (-2, -1), (1, 2)))


def buscar(f: np.ndarray, alt: dict, suelo: float):
    """-> [(indice float de la cadera, paso, huesos hasta la cabeza, 'modelo'|'mundo')]"""
    out = []; n = len(f)
    for marco, base in (("modelo", 0.0), ("mundo", suelo)):
        cand = np.nonzero(np.abs(f - (base + alt["p"])) < 0.08)[0]
        if not len(cand): continue
        for s in PASOS:
            for k in (7, 8):
                i = cand[cand + k * s < n]
                if not len(i): continue
                ok = ((np.abs(f[i + s] - f[i] - (alt["s1"] - alt["p"])) < 0.012) & (np.abs(f[i + 3 * s] - f[i] - (alt["s3"] - alt["p"])) < 0.018)
                      & (np.abs(f[i + k * s] - f[i] - (alt["h"] - alt["p"])) < 0.03) & (np.abs(f[i] - (base + alt["p"])) < 0.04))
                out += [(int(x), s, k, marco) for x in i[ok] if esqueleto(f, int(x), s, k, marco)][:4]
    return out


def main() -> None:
    prof = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    tope = float(sys.argv[2]) if len(sys.argv) > 2 else 420
    h, P = B.abrir(); d0, alt, suelo = referencias(h, P)
    print("alturas de referencia:", {k: round(v, 3) for k, v in alt.items()}, flush=True)
    obj = struct.unpack("<Q", B.leer(h, struct.unpack("<Q", B.leer(h, P + 0x1b8, 8))[0] + 0x910, 8))[0]
    vistos = {obj, P}; nivel = [(d0, "T"), (obj, "P>1b8>910"), (P, "P")]; hall = []; t0 = time.time()
    for k in range(prof + 1):
        sig = []
        for d, ruta in nivel:
            if time.time() - t0 > tope: break
            b = B.legible(h, d, B.GRANDE if k >= 1 else 0x8000)
            if not b: continue
            f = np.frombuffer(b[:len(b) // 4 * 4], np.float32)
            with np.errstate(all="ignore"):
                for i, s, kh, marco in buscar(f, alt, suelo):
                    hall.append((d + 4 * i, f"{ruta}+{4 * i:x}", s, kh, marco)); print(f"  {ruta}+{4 * i:x}  paso {4 * s} B  cabeza +{kh}  {marco}", flush=True)
            if k < prof and len(sig) < B.MAX_BLOQUES:
                n = min(len(b), B.TROZO) // 8; q = np.frombuffer(b[:n * 8], np.uint64)
                for off in np.nonzero((q > 0x10000000) & (q < 0x7FF000000000) & (q % 8 == 0))[0]:
                    x = int(q[off])
                    if x not in vistos: vistos.add(x); sig.append((x, f"{ruta}>{int(off) * 8:x}"))
        print(f"nivel {k}: {len(nivel)} bloques, {len(hall)} hallazgos, {time.time() - t0:.0f} s", flush=True)
        nivel = sig
        if time.time() - t0 > tope: break
    np.save(ROOT / "work" / "analisis" / "pose_final.npy", np.array([(str(a), r, s, kh, m) for a, r, s, kh, m in hall]))


if __name__ == "__main__":
    main()
