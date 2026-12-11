"""Figuras de palitos (frente y lado) de Dunia original (azul) y Snowdrop reconstruido (rojo), PNG escrito a mano -> work/mab_poses/
  python -I tools/rda_poses_png.py [familia ...]        (por defecto: reposo, andar, correr, esprintar)
Ambos se dibujan en el marco Snowdrop (X derecha, Y arriba, Z delante) y relativos a la pelvis."""
from __future__ import annotations
import csv, struct, sys, zlib
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import dunia_retarget as D  # noqa: E402
OUT = ROOT / "work" / "mab_poses"
JUNTAS = ["C_pelvis", "C_spine_01", "C_spine_03", "C_spine_04", "C_neck_01", "C_head"] + [f"{s}_{n}" for s in "LR" for n in
          ("shoulder", "upperArm", "lowerArm", "hand", "fingerMiddle_01", "upperLeg", "lowerLeg", "foot", "toeBase")]
W, H = 220, 330; ESC = 150.0                                 # pixeles por metro


def png(path, img):
    h, w, _ = img.shape; raw = b"".join(b"\0" + img[y].tobytes() for y in range(h))
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw, 6)) + ch(b"IEND", b""))


def linea(img, a, b, col):
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
    for t in np.linspace(0, 1, n * 2):
        x = int(round(a[0] + (b[0] - a[0]) * t)); y = int(round(a[1] + (b[1] - a[1]) * t))
        if 1 <= x < img.shape[1] - 1 and 1 <= y < img.shape[0] - 1: img[y - 1:y + 1, x - 1:x + 1] = col


def aristas(padre_de):
    out = []
    for n in JUNTAS:
        p = padre_de(n)
        while p is not None and p not in JUNTAS: p = padre_de(p)
        if p: out.append((p, n))
    return out


def panel(img, ox, pos, ejex, col, aris):
    for a, b in aris:
        pa, pb = pos[a], pos[b]
        pt = lambda p: (ox + W / 2 + p[ejex] * ESC, H * 0.36 - p[1] * ESC)
        linea(img, pt(pa), pt(pb), col)
    for n in ("C_head",): x, y = ox + W / 2 + pos[n][ejex] * ESC, H * 0.36 - pos[n][1] * ESC; img[int(y) - 3:int(y) + 3, int(x) - 3:int(x) + 3] = col


ERR = {}


def figura(nombre, lo, up, frames=3):
    freq, N, rotd = D.muestrear(lo, up); fc = N - 1; fu = D.fuente(lo, up, "todo"); C = D.modelo()["C"]
    sdp = lambda n: (D.SN[D.SPAR[D.SI[n]]] if D.SPAR[D.SI[n]] >= 0 else None)
    ddp = lambda n: (D.MAPA.get(D.DN[D.DPAR[D.DI[D.INV[n]]]]) if D.DPAR[D.DI[D.INV[n]]] >= 0 and D.DN[D.DPAR[D.DI[D.INV[n]]]] in D.MAPA else (None if D.DPAR[D.DI[D.INV[n]]] < 0 else "?"))
    def dpadre(n):
        i = D.DPAR[D.DI[D.INV[n]]]
        while i >= 0 and D.DN[i] not in D.MAPA: i = D.DPAR[i]
        return D.MAPA[D.DN[i]] if i >= 0 else None
    ad, as_ = aristas(dpadre), aristas(sdp)
    sel = [0, fc // 4, fc // 2][:frames]; img = np.full((H, W * 2 * len(sel), 3), 255, np.uint8)
    for k, s in enumerate(sel):
        Pd = D.posiciones_dunia(rotd, s); Ps = D.posiciones_snowdrop(fu, s)
        pd = {n: C @ (Pd[D.DI[D.INV[n]]] - Pd[D.DI["Pelvis"]]) for n in JUNTAS}; ps = {n: Ps[n] - Ps["C_pelvis"] for n in JUNTAS}
        for (a, b) in as_:                                  # error angular de cada segmento frente a Dunia (mismas aristas por construccion de JUNTAS)
            if (a, b) in ad:
                u, w = pd[b] - pd[a], ps[b] - ps[a]; e = float(np.degrees(np.arccos(np.clip(u @ w / np.linalg.norm(u) / np.linalg.norm(w), -1, 1)))); ERR.setdefault(b, []).append(e)
        for v, ej in enumerate((0, 2)):
            ox = (k * 2 + v) * W
            panel(img, ox, pd, ej, (30, 80, 220), ad); panel(img, ox, ps, ej, (220, 40, 40), as_)
            img[:, ox] = (180, 180, 180)
    g = lambda ks: np.mean([e for n, v in ERR.items() if any(k in n for k in ks) for e in v]); mx = lambda ks: max(e for n, v in ERR.items() if any(k in n for k in ks) for e in v)
    print(f"  {nombre}: error angular de segmento vs Dunia (media/max grados): columna+cabeza {g(['spine', 'neck', 'head']):.1f}/{mx(['spine', 'neck', 'head']):.1f}, piernas {g(['Leg', 'foot', 'toe']):.1f}/{mx(['Leg', 'foot', 'toe']):.1f}, brazos {g(['shoulder', 'Arm', 'hand', 'finger']):.1f}/{mx(['shoulder', 'Arm', 'hand', 'finger']):.1f}"); ERR.clear()
    OUT.mkdir(parents=True, exist_ok=True); png(OUT / f"{nombre}.png", img); print(OUT / f"{nombre}.png", "fotogramas", sel, "de", fc)


def main():
    tabla = {r["familia"]: r for r in csv.DictReader(open(ROOT / "work" / "rda_mab_tabla.csv", encoding="utf8"))}
    fams = [a for a in sys.argv[1:] if not a.startswith("--")] or ["reposo", "andar", "correr", "esprintar"]
    for f in fams: figura(f.replace(" ", "_"), tabla[f]["lowbody"], tabla[f]["upbody"] or None)


if __name__ == "__main__":
    main()
