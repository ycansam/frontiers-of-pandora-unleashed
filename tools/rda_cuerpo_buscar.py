"""Busca la orientacion del CUERPO visible (distinta de la que lee la DLL en personaje+0x40). Solo LEE memoria y teclas.
  python -I tools/rda_cuerpo_buscar.py [segundos=40]
Candidatas: matrices 4x4 situadas donde el personaje, siguiendo punteros desde el. Con el juego en primer plano se muestrean mientras
se juega; gana la que se da la vuelta al ir hacia atras (S) y coincide al ir hacia delante (W)."""
from __future__ import annotations
import ctypes, json, sys, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import rda_pose_buscar as B  # noqa: E402

SALIDA = ROOT / "work" / "rda_cuerpo.json"
PROF, ESPERA = 3, 900


def candidatas(h, P) -> dict:
    """direccion -> ruta de las matrices (16 float) ortonormales cuya traslacion esta junto al personaje."""
    m0 = np.frombuffer(B.leer(h, P + 0x40, 64), np.float32); pos = m0[12:15].astype(float)
    out = {}; nivel = [(P, "P")]; vistos = {P}; t0 = time.time()
    for k in range(PROF + 1):
        sig = []
        for d, ruta in nivel:
            b = B.legible(h, d, B.GRANDE if k >= 2 else B.TROZO)
            if not b: continue
            f = np.frombuffer(b[:len(b) // 4 * 4], np.float32)
            with np.errstate(all="ignore"):
                if len(f) >= 16:                                      # x de la traslacion en la posicion 12 de la matriz
                    i = np.nonzero(np.abs(f[12:len(f) - 3] - pos[0]) < 0.8)[0]
                    i = i[(i % 4 == 0)]
                    i = i[(np.abs(f[i + 14] - pos[2]) < 0.8) & (np.abs(f[i + 13] - pos[1]) < 2.5)]
                    for x in i:
                        M = f[x:x + 16].astype(float); R = M[[0, 1, 2, 4, 5, 6, 8, 9, 10]].reshape(3, 3)
                        if np.abs(R @ R.T - np.eye(3)).max() < 0.02 and abs(R[1, 1]) > 0.9: out[int(d) + 4 * int(x)] = f"{ruta}+{4 * int(x):x}"
            if k < PROF and len(sig) < B.MAX_BLOQUES:
                n = min(len(b), B.TROZO) // 8; q = np.frombuffer(b[:n * 8], np.uint64)
                for off in np.nonzero((q > 0x10000000) & (q < 0x7FF000000000) & (q % 8 == 0))[0]:
                    x = int(q[off])
                    if x not in vistos: vistos.add(x); sig.append((x, f"{ruta}>{int(off) * 8:x}"))
        nivel = sig
        if time.time() - t0 > 120: break
    return out


def yaw(m: np.ndarray) -> float:
    return float(np.degrees(np.arctan2(m[8], m[10])))


def dif(a: float, b: float) -> float:
    return (a - b + 180) % 360 - 180


def main() -> None:
    seg = float(sys.argv[1]) if len(sys.argv) > 1 else 40
    h, P = B.abrir(); cand = candidatas(h, P); print(f"{len(cand)} matrices candidatas", flush=True)
    u = ctypes.windll.user32
    hwnd = u.FindWindowW(None, "Avatar: Frontiers of Pandora™")
    tecla = lambda vk: bool(u.GetAsyncKeyState(vk) & 0x8000)
    t0 = time.time()
    while u.GetForegroundWindow() != hwnd:
        if time.time() - t0 > ESPERA: raise SystemExit("el juego no llego a primer plano")
        time.sleep(0.2)
    datos = {a: [] for a in cand}; base = []; t0 = time.time(); activo = 0.0
    while activo < seg and time.time() - t0 < ESPERA:
        if u.GetForegroundWindow() == hwnd:
            b = B.leer(h, P + 0x40, 64)
            if b:
                m0 = np.frombuffer(b, np.float32)
                w, s, a, d, rmb = (tecla(v) for v in (0x57, 0x53, 0x41, 0x44, 0x02))
                base.append((yaw(m0), w, s, a, d, rmb))
                for dire in datos:
                    c = B.leer(h, dire, 64)
                    datos[dire].append(np.frombuffer(c, np.float32) if c else np.zeros(16, np.float32))
                activo += 0.05
        time.sleep(0.05)
    y0 = np.array([x[0] for x in base]); K = np.array([x[1:] for x in base], bool); w, s, a, d, rmb = K.T
    solo_w, solo_s = w & ~s & ~a & ~d, s & ~w & ~a & ~d
    print(f"muestras {len(base)}: solo W {solo_w.sum()}, solo S {solo_s.sum()}")
    res = []
    for dire, l in datos.items():
        M = np.array(l); y = np.degrees(np.arctan2(M[:, 8], M[:, 10])); e = np.abs((y - y0 + 180) % 360 - 180)
        vivo = np.abs(M[:, 12:15] - M[0, 12:15]).max() > 1.0
        if not vivo or not solo_w.any() or not solo_s.any(): continue
        res.append((float((e[solo_s] > 120).mean()), -float(np.median(e[solo_w])), cand[dire], hex(dire),
                    float(np.median(e[solo_w])), float((e > 25).mean())))
    res.sort(reverse=True)
    for r in res[:12]: print(f"  vuelta en S {r[0]:.0%}  error en W {r[4]:.0f}  distinta {r[5]:.0%}  {r[2]}  {r[3]}")
    SALIDA.write_text(json.dumps([{"vuelta_s": r[0], "error_w": r[4], "distinta": r[5], "ruta": r[2], "dir": r[3]} for r in res[:40]], indent=1), encoding="utf8")


if __name__ == "__main__":
    main()
