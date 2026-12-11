"""Busca en la memoria de Avatar: The Game (solo LEE) las tablas de huesos del soldado: posiciones locales de pelvis_ref.skeleton
repetidas a paso fijo. Escribe work/atg_esqueleto.json con las candidatas y cuales cambian mientras el juego corre.
  python -I tools/atg_esqueleto.py"""
from __future__ import annotations
import ctypes, json, subprocess, sys, time
from ctypes import wintypes
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import mab  # noqa: E402

k32 = ctypes.windll.kernel32
k32.OpenProcess.restype = wintypes.HANDLE
k32.VirtualQueryEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
k32.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p]
ANCLA = 2                       # L Calf
TESTIGOS = (3, 12, 43, 44, 45, 62, 63)     # L Foot, Spine2, brazos y mano


class MBI(ctypes.Structure):
    _fields_ = [("base", ctypes.c_void_p), ("abase", ctypes.c_void_p), ("aprot", wintypes.DWORD), ("pad", wintypes.DWORD),
                ("size", ctypes.c_size_t), ("state", wintypes.DWORD), ("prot", wintypes.DWORD), ("type", wintypes.DWORD), ("pad2", wintypes.DWORD)]


def abrir():
    pid = int(subprocess.check_output(["powershell", "-NoProfile", "-Command", "(Get-Process Avatar).Id"]).split()[0])
    h = k32.OpenProcess(0x0410, False, pid)
    if not h:
        raise SystemExit("no se puede leer Avatar.exe (abierto como administrador)")
    return h


def leer(h, a, n):
    b = ctypes.create_string_buffer(n)
    return b.raw if k32.ReadProcessMemory(h, a, b, n, None) else None


def regiones(h):
    a, m = 0x10000, MBI()
    while a < 0xFFFF0000 and k32.VirtualQueryEx(h, a, ctypes.byref(m), ctypes.sizeof(m)):
        base, size = m.base or 0, m.size
        if m.state == 0x1000 and m.prot in (0x04, 0x40) and size <= 256 << 20:      # memoria de datos escribible
            yield base, size
        a = base + size


def buscar(h, huesos):
    pos = {i: np.array(huesos[i][3], np.float32) for i in (ANCLA,) + TESTIGOS}
    halladas = []
    for base, size in regiones(h):
        datos = leer(h, base, size)
        if not datos:
            continue
        f = np.frombuffer(datos[:size // 4 * 4], np.float32)
        if len(f) < 3000:
            continue
        with np.errstate(invalid="ignore"):
            cand = np.nonzero(np.abs(f[:-2] - pos[ANCLA][0]) < 2e-4)[0]
            cand = cand[(np.abs(f[cand + 1] - pos[ANCLA][1]) < 2e-4) & (np.abs(f[cand + 2] - pos[ANCLA][2]) < 2e-4)]
            for paso in range(3, 49):                                             # floats entre huesos (12 B a 192 B)
                vivos = cand
                for i in TESTIGOS:
                    j = vivos + (i - ANCLA) * paso
                    vivos = vivos[(j >= 0) & (j + 2 < len(f))]
                    j = vivos + (i - ANCLA) * paso
                    vivos = vivos[(np.abs(f[j] - pos[i][0]) < 2e-3) & (np.abs(f[j + 1] - pos[i][1]) < 2e-3)
                                  & (np.abs(f[j + 2] - pos[i][2]) < 2e-3)]
                    if not len(vivos):
                        break
                halladas += [{"hueso0": base + 4 * (int(v) - ANCLA * paso), "paso": paso * 4} for v in vivos]
    return halladas


def main() -> None:
    h = abrir(); huesos = mab.leer_lks(); t0 = time.time()
    tablas = buscar(h, huesos)
    print(f"{len(tablas)} tablas de huesos en {time.time() - t0:.0f} s")
    n = len(huesos)
    fotos = []
    for _ in range(6):
        fotos.append([leer(h, t["hueso0"], n * t["paso"]) for t in tablas]); time.sleep(0.25)
    for i, t in enumerate(tablas):
        serie = [f[i] for f in fotos if f[i]]
        cambian = 0
        if len(serie) > 1:
            a = np.array([np.frombuffer(s, np.uint32) for s in serie]); cambian = int((a != a[0]).any(axis=0).sum())
        t["palabras_que_cambian"] = cambian
        print(f"  {t['hueso0']:08x} paso {t['paso']:3d} B  cambian {cambian}")
    (ROOT / "work" / "atg_esqueleto.json").write_text(json.dumps(tablas), encoding="utf8")


if __name__ == "__main__":
    main()
