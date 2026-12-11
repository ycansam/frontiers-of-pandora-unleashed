"""Busca el bloque de la pose viva del soldado siguiendo punteros desde el personaje (solo LEE memoria del juego).
  python -I tools/rda_pose_buscar.py [profundidad=4]
Firma: las traslaciones locales del brazo humano (hmn_body_01_m.mmb): lowerArm (0,29961) y hand (0,27651) en el mismo bloque."""
from __future__ import annotations
import ctypes, re, subprocess, sys, time
from ctypes import wintypes
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from rda_pos import LOG, k32, leer  # noqa: E402

TROZO, GRANDE, MAX_BLOQUES = 0x2000, 0x20000, 120000
LARGOS = (0.29961, 0.27651)


def abrir():
    pid = int(re.search(rb'"afop.exe","(\d+)"', subprocess.run(["tasklist", "/FI", "IMAGENAME eq afop.exe", "/FO", "CSV"], capture_output=True).stdout).group(1))
    P = int(re.findall(r"rda: PERSONAJE ([0-9A-Fa-f]+)", LOG.read_text(errors="replace"))[-1], 16)
    return k32.OpenProcess(0x0410, False, pid), P


def legible(h, d, n):
    while n >= 0x100:
        b = leer(h, d, n)
        if b: return b
        n //= 2
    return None


def main() -> None:
    prof = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    h, P = abrir(); nivel = [(P, "P")]; vistos = {P}; hallados = []; leidos = 0; t0 = time.time()
    for k in range(prof + 1):
        sig = []
        for d, ruta in nivel:
            b = legible(h, d, GRANDE if k >= 2 else TROZO)
            if not b: continue
            leidos += 1
            f = np.frombuffer(b[:len(b) // 4 * 4], dtype=np.float32)
            pos = [np.nonzero(np.abs(np.abs(f) - L) < 1.5e-4)[0] for L in LARGOS]
            if len(pos[0]) and len(pos[1]):
                hallados.append((d, ruta, (pos[0][:6] * 4).tolist(), (pos[1][:6] * 4).tolist(), len(pos[0]), len(pos[1])))
            if k < prof and len(sig) < MAX_BLOQUES:
                q = np.frombuffer(b[:TROZO // 8 * 8 if len(b) >= TROZO else len(b) // 8 * 8], dtype=np.uint64)
                for off in np.nonzero((q > 0x10000000) & (q < 0x7FF000000000) & (q % 8 == 0))[0]:
                    x = int(q[off])
                    if x not in vistos:
                        vistos.add(x); sig.append((x, f"{ruta}>{int(off) * 8:x}"))
        print(f"nivel {k}: {len(nivel)} bloques, {len(hallados)} con la firma, {time.time() - t0:.0f} s", flush=True)
        nivel = sig
        if time.time() - t0 > 240: break
    for d, ruta, a, b, na, nb in hallados[:60]:
        print(f"{d:014x} {ruta}  lowerArm@{[hex(x) for x in a]}({na}) hand@{[hex(x) for x in b]}({nb})")


if __name__ == "__main__":
    main()
