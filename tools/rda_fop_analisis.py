"""Analiza work/fop/grabacion.npz: desvio por hueso (con el retraso de cada instante) y tramos en los que FOP no obedece.
  python -I tools/rda_fop_analisis.py [grabacion.npz]"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools")); sys.path.insert(0, str(ROOT / "tools" / "sim"))
import rda_fop, rda_fop_grabar as G, simulacion  # noqa: E402

TECLAS = (("W", 1), ("A", 2), ("S", 4), ("D", 8), ("May", 16), ("Ctrl", 32), ("Esp", 64), ("RMB", 128), ("LMB", 256), ("C", 512), ("Alt", 1024))


def cargar(ruta=None):
    """-> dict con L (n x 62 x 3 x 3 de FOP), Q (la escrita que mejor casa en cada fotograma), err (n x 62 grados), obedece, t, k."""
    d = np.load(ruta or G.SALIDA); esq = simulacion.esqueleto(); nombres = (ROOT / "work" / "rda_motor_huesos.txt").read_text().split()
    idx = [esq.indice[n] for n in nombres]; pad = [max(esq.padre[i], 0) for i in idx]
    Gm = np.swapaxes(d["M"][:, :, :12].reshape(len(d["M"]), 290, 3, 4)[:, :, :, :3], 2, 3).astype(float)
    L = np.swapaxes(Gm[:, pad], -1, -2) @ Gm[:, idx]; L[:, 0] = Gm[:, 0]
    R = rda_fop.q2m(d["Q"].astype(float)); tQ = d["tQ"]; col = [nombres.index(n) for n in G.CLAVE]
    elegido = np.empty(len(L), int); clave = np.empty(len(L)); retraso = np.empty(len(L))
    for i, t in enumerate(d["tF"]):
        b = max(int(np.searchsorted(tQ, t)), 1); a = min(int(np.searchsorted(tQ, t - 0.25)), b - 1)
        e = np.median(rda_fop.angulo(R[a:b][:, col], L[i][col][None]), axis=1); j = int(np.argmin(e))
        elegido[i] = a + j; clave[i] = e[j]; retraso[i] = t - tQ[a + j]
    return {"nombres": nombres, "L": L, "Q": R[elegido], "err": rda_fop.angulo(R[elegido], L), "clave": clave, "obedece": clave < 14,
            "t": d["tF"] - d["tF"][0], "tF": d["tF"], "k": d["K"][np.clip(np.searchsorted(tQ, d["tF"]), 0, len(tQ) - 1)],
            "retraso": retraso, "E": d["E"], "M": d["M"], "esq": esq}


def teclas(k: int) -> str:
    return "+".join(n for n, b in TECLAS if k & b) or "-"


def main() -> None:
    x = cargar(sys.argv[1] if len(sys.argv) > 1 else None); ob = x["obedece"]; n = x["nombres"]
    print(f"obedece {ob.mean():.0%}; retraso mediano {np.median(x['retraso'][ob]) * 1000:.0f} ms")
    print(f"{'hueso':24s} obedece(med/p90)   no obedece(med)")
    for i, h in enumerate(n):
        e1, e0 = x["err"][ob, i], x["err"][~ob, i]
        if np.median(e1) > 6 or np.percentile(e1, 90) > 25: print(f"{h:24s} {np.median(e1):5.0f} {np.percentile(e1, 90):5.0f}          {np.median(e0):5.0f}")
    print("\ntramos sin obedecer (>0,25 s): inicio, duracion, teclas, error, velocidad, alto de cadera")
    i = 0
    while i < len(ob):
        if ob[i]: i += 1; continue
        j = i
        while j < len(ob) and (not ob[j] or (j + 8 < len(ob) and not ob[j:j + 8].all())): j += 1
        j = min(j, len(ob) - 1)
        if x["t"][j] - x["t"][i] > 0.25:
            p = x["E"][i:j + 1, 12:15]; v = float(np.linalg.norm(p[-1, [0, 2]] - p[0, [0, 2]])) / max(x["t"][j] - x["t"][i], 1e-3)
            y = x["M"][i:j + 1, 0, 13] - x["E"][i:j + 1, 13]
            print(f"  {x['t'][i]:5.1f} s  {x['t'][j] - x['t'][i]:4.1f} s  {teclas(int(np.bitwise_or.reduce(x['k'][i:j + 1] & 0xffff))):16s} {np.median(x['clave'][i:j + 1]):4.0f}  {v:4.1f} m/s  {np.median(y):.2f}")
        i = j + 1


if __name__ == "__main__":
    main()
