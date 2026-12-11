"""Busca la pose FINAL del soldado en la memoria del juego (solo LEE, siguiendo punteros desde el personaje) por las rotaciones que escribe la DLL.
  python -I tools/rda_pose_rot.py [profundidad=4]     (con el personaje quieto y con el arma en la mano)
Firma: varias rotaciones locales de la pose de reposo del simulador, cercanas entre si en el mismo bloque."""
from __future__ import annotations
import sys, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools")); sys.path.insert(0, str(ROOT / "tools" / "sim"))
import rda_pose_buscar as B, vivo  # noqa: E402,E401

HUESOS = ("L_upperArm", "L_lowerArm", "R_upperArm", "R_lowerArm", "L_upperLeg", "L_lowerLeg", "R_upperLeg", "R_lowerLeg")
TOL, CERCA = 0.025, 0x3000


def objetivos() -> np.ndarray:
    """-> (muestras, huesos, 4): la pose de reposo a lo largo de un ciclo de respiracion."""
    s = vivo.sesion(); f = [s.paso(0) for _ in range(300)]; s.cerrar()
    idx = [vivo.NOMBRES_CACHE.index(h) for h in HUESOS]
    return np.array([x["q"][idx] for x in f[60::30]], np.float32)


def main() -> None:
    prof = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    obj = objetivos(); medio = obj.mean(0); amplio = np.abs(obj - medio).max(0) + TOL
    h, P = B.abrir(); nivel = [(P, "P")]; vistos = {P}; hits: dict = {}; t0 = time.time()
    for k in range(prof + 1):
        sig = []
        for d, ruta in nivel:
            b = B.legible(h, d, B.GRANDE if k >= 2 else B.TROZO)
            if not b: continue
            f = np.frombuffer(b[:len(b) // 4 * 4], np.float32)
            if len(f) < 4: continue
            with np.errstate(all="ignore"):
                for j in range(len(HUESOS)):
                    for signo in (1.0, -1.0):
                        t = medio[j] * signo; c = int(np.argmax(np.abs(t)))                # primero la componente mayor
                        i = np.nonzero(np.abs(f[:len(f) - 3 + c][c:] - t[c]) < amplio[j][c])[0]
                        for e in range(4):
                            if e != c and len(i): i = i[np.abs(f[i + e] - t[e]) < amplio[j][e]]
                        for x in i: hits[int(d) + 4 * int(x)] = (j, ruta)
            if k < prof and len(sig) < B.MAX_BLOQUES:
                n = min(len(b), B.TROZO) // 8; q = np.frombuffer(b[:n * 8], np.uint64)
                for off in np.nonzero((q > 0x10000000) & (q < 0x7FF000000000) & (q % 8 == 0))[0]:
                    x = int(q[off])
                    if x not in vistos: vistos.add(x); sig.append((x, f"{ruta}>{int(off) * 8:x}"))
        print(f"nivel {k}: {len(nivel)} bloques, {len(hits)} aciertos, {time.time() - t0:.0f} s", flush=True)
        nivel = sig
        if time.time() - t0 > 240: break
    dirs = sorted(hits); grupos = []; ini = 0
    for i in range(1, len(dirs) + 1):
        if i == len(dirs) or dirs[i] - dirs[i - 1] > CERCA:
            g = dirs[ini:i]; n = len({hits[a][0] for a in g}); ini = i
            if n >= 4: grupos.append((n, g))
    print(f"bloques con 4 o mas huesos: {len(grupos)}")
    for n, g in sorted(grupos, key=lambda x: (-x[0], len(x[1])))[:12]:
        print(f"  {n} huesos en {g[0]:x}..{g[-1]:x} ruta {hits[g[0]][1]}")
        for a in g[:16]: print(f"      +{a - g[0]:6x}  {HUESOS[hits[a][0]]}")


if __name__ == "__main__":
    main()
