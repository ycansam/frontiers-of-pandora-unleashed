"""Velocidades del jugador a las de un soldado RDA, en el juego abierto y SIN Frida (no lo congela): lee la memoria
desde fuera y reescribe mySpeed de controllersettings.juice ya cargado.
  python -I tools/rda_velocidad.py            aplica (guarda lo cambiado en work/rda_velocidad.json)
  python -I tools/rda_velocidad.py restaurar  vuelve a los valores del juego"""
from __future__ import annotations
import ctypes as C, json, subprocess, sys
from ctypes import wintypes as W
from pathlib import Path
import numpy as np

SALIDA = Path(__file__).resolve().parent.parent / "work" / "rda_velocidad.json"
# (nombre, {mySpeed, myMinAcceleration, myMaxAcceleration} del juego, velocidad nueva en m/s)
OBJETIVOS = [("normal", (5.0, 40.0, 50.0), 2.0), ("sprint", (7.5, 20.0, 30.0), 5.69),
             ("sprint_rapido", (10.0, 3.4, 20.0), 7.07), ("andar_restringido", (2.75, 35.0, 62.0), 1.3)]
k = C.WinDLL("kernel32", use_last_error=True)
k.OpenProcess.restype = W.HANDLE
k.VirtualQueryEx.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t]; k.VirtualQueryEx.restype = C.c_size_t
k.ReadProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.c_void_p]
k.WriteProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.c_void_p]


class MBI(C.Structure):
    _fields_ = [("base", C.c_void_p), ("abase", C.c_void_p), ("aprot", W.DWORD), ("part", W.WORD),
                ("size", C.c_size_t), ("state", W.DWORD), ("protect", W.DWORD), ("type", W.DWORD)]


def abrir() -> int:
    s = subprocess.run(["tasklist", "/FI", "IMAGENAME eq afop.exe", "/NH", "/FO", "CSV"], capture_output=True, text=True).stdout
    if "afop.exe" not in s:
        sys.exit("el juego no esta abierto")
    return k.OpenProcess(0x0400 | 0x0010 | 0x0020 | 0x0008, False, int(s.split('","')[1]))


def regiones(h: int):
    dir_, m = 0, MBI()
    while k.VirtualQueryEx(h, dir_, C.byref(m), C.sizeof(m)):
        if m.state == 0x1000 and m.protect in (0x04, 0x08):          # reservada y escribible, sin guardas
            yield m.base or 0, m.size
        dir_ = (m.base or 0) + m.size


def leer(h: int, dir_: int, n: int) -> bytes | None:
    buf = C.create_string_buffer(n)
    return buf.raw if k.ReadProcessMemory(h, dir_, buf, n, None) else None


def escribir(h: int, dir_: int, v: float) -> bool:
    f = C.c_float(v)
    return bool(k.WriteProcessMemory(h, dir_, C.byref(f), 4, None))


def sigue(a: np.ndarray, i: int, v: float) -> int:
    """Indice del primer `v` en los 4 floats tras `i`; 0 si no esta."""
    for j in range(i + 1, min(i + 5, len(a))):
        if a[j] == np.float32(v):
            return j
    return 0


def aplicar(h: int) -> None:
    hechos, total = [], {n: 0 for n, _f, _v in OBJETIVOS}
    for base, tam in regiones(h):
        for ini in range(base, base + tam, 1 << 24):                 # trozos de 16 MB
            datos = leer(h, ini, min(1 << 24, base + tam - ini))
            if datos is None:
                continue
            a = np.frombuffer(datos, np.float32, len(datos) // 4)
            for nombre, (x, y, z), nueva in OBJETIVOS:
                for i in np.nonzero(a == np.float32(x))[0]:
                    j = sigue(a, int(i), y)
                    if j and sigue(a, j, z) and escribir(h, ini + int(i) * 4, nueva):
                        hechos.append([ini + int(i) * 4, x, nueva]); total[nombre] += 1
    SALIDA.write_text(json.dumps({"cambiados": hechos, "total": total}), encoding="utf-8")
    print(total)


def restaurar(h: int) -> None:
    n = 0
    for dir_, antes, nueva in json.loads(SALIDA.read_text(encoding="utf-8"))["cambiados"]:
        d = leer(h, dir_, 4)
        if d and np.frombuffer(d, np.float32)[0] == np.float32(nueva):
            n += escribir(h, dir_, antes)
    print("restaurados", n)


if __name__ == "__main__":
    h = abrir()
    k.SetPriorityClass(k.GetCurrentProcess(), 0x4000)                # prioridad baja: que no quite fotogramas
    restaurar(h) if sys.argv[1:] == ["restaurar"] else aplicar(h)
