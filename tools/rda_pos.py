"""Localiza la posicion del jugador respecto al puntero del personaje (solo LEE memoria y teclas).
  python -I tools/rda_pos.py grabar [s=40]    -> work/rda_pos.npz mientras el usuario anda, corre y se para
  python -I tools/rda_pos.py buscar           -> rutas P+a[>+b] cuyo vector de 3 float se mueve como un personaje"""
from __future__ import annotations
import ctypes, re, subprocess, sys, time
from ctypes import wintypes
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "work" / "rda_pos.npz"
LOG = Path(r"C:\Program Files (x86)\Steam\steamapps\common\AFOP\afopkit_log.txt")
k32 = ctypes.WinDLL("kernel32", use_last_error=True); u32 = ctypes.windll.user32
k32.OpenProcess.restype = wintypes.HANDLE
k32.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
RAIZ, HIJO, MAXH = 0x3000, 0x400, 600
KEYS = (0x57, 0x41, 0x53, 0x44, 0x20)          # W A S D espacio


def leer(h, dire, n):
    b = ctypes.create_string_buffer(n); got = ctypes.c_size_t()
    return b.raw if k32.ReadProcessMemory(h, ctypes.c_void_p(dire), b, n, ctypes.byref(got)) and got.value == n else None


def grabar(seg: float) -> None:
    pid = int(re.search(rb'"afop.exe","(\d+)"', subprocess.run(["tasklist", "/FI", "IMAGENAME eq afop.exe", "/FO", "CSV"], capture_output=True).stdout).group(1))
    P = int(re.findall(r"rda: PERSONAJE ([0-9A-Fa-f]+)", LOG.read_text(errors="replace"))[-1], 16)
    h = k32.OpenProcess(0x0410, False, pid)
    base = leer(h, P, RAIZ); hijos = []; vistos = {P}
    for off in range(0, RAIZ, 8):
        q = int.from_bytes(base[off:off + 8], "little")
        if 0x10000 < q < 0x7FF000000000 and q % 8 == 0 and q not in vistos and leer(h, q, HIJO):
            vistos.add(q); hijos.append((off, q))
        if len(hijos) >= MAXH:
            break
    filas, teclas, ts = [], [], []; t0 = time.time()
    while time.time() - t0 < seg:
        t = time.time() - t0
        trozos = [leer(h, P, RAIZ) or bytes(RAIZ)] + [leer(h, q, HIJO) or bytes(HIJO) for _, q in hijos]
        filas.append(np.frombuffer(b"".join(trozos), dtype=np.float32).copy())
        teclas.append(sum(1 << i for i, vk in enumerate(KEYS) if u32.GetAsyncKeyState(vk) & 0x8000)); ts.append(t)
        time.sleep(0.08)
    np.savez_compressed(OUT, f=np.array(filas), k=np.array(teclas), t=np.array(ts), offs=np.array([o for o, _ in hijos]))
    print(len(ts), "muestras,", len(hijos), "hijos; teclas pulsadas en", int(sum(1 for x in teclas if x & 15)))


def buscar() -> None:
    z = np.load(OUT); f, k, t, offs = z["f"].astype(np.float64), z["k"], z["t"], z["offs"]
    mueve = (k & 15) > 0
    # estable: llevan >0.6 s sin cambiar de estado
    est = np.array([all(mueve[j] == mueve[i] for j in range(len(t)) if t[i] - 0.6 <= t[j] <= t[i]) for i in range(len(t))])
    dt = np.diff(t); n = f.shape[1]; res = []
    f = np.where(np.isfinite(f) & (np.abs(f) < 1e6), f, np.nan)
    d = np.diff(f, axis=0)
    mm, qq = mueve[1:] & est[1:], ~mueve[1:] & est[1:]
    for i in range(n - 2):
        if i % 4 > 1:
            continue
        v = np.sqrt((d[:, i:i + 3] ** 2).sum(1)) / dt
        if not np.isfinite(v).all():
            continue
        a, b = np.median(v[mm]) if mm.any() else 0, np.percentile(v[qq], 80) if qq.any() else 9
        if 0.8 < a < 12 and b < 0.15 and np.abs(f[:, i:i + 3]).max() > 5 and v.max() < 40:
            res.append((a - 10 * b, i, a, b))
    def ruta(i):
        byte = i * 4
        if byte < RAIZ:
            return f"P+0x{byte:x}"
        j, r = divmod(byte - RAIZ, HIJO)
        return f"P+0x{offs[j]:x}>+0x{r:x}"
    res.sort(reverse=True)
    print(len(res), "candidatos")
    for _, i, a, b in res[:15]:
        v = f[-1, i:i + 3]
        print(f"{ruta(i):22} v_mov={a:5.2f} v_quieto={b:5.3f}  xyz={v.round(2)}")


if __name__ == "__main__":
    grabar(float(sys.argv[2]) if len(sys.argv) > 2 else 40) if sys.argv[1:2] == ["grabar"] else buscar()
