"""Lista la tabla de clips cargados del juego (solo LEE). Estructura (de la busqueda en rva 0x180b890): [t]=entradas, u32 [t+8]=n;
entrada de 24 B: +0 nombre (puntero si el byte +0xf != 0, si no texto), +0x10 objeto.
  python -I tools/rda_clips_tabla.py [filtro ...]"""
from __future__ import annotations
import struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import rda_pose_buscar as B  # noqa: E402
import rda_pos  # noqa: E402

TABLA = 0x8de3ae8


def base_exe(h) -> int:
    import ctypes
    from ctypes import wintypes
    mods = (ctypes.c_void_p * 1)(); n = wintypes.DWORD()
    ctypes.windll.psapi.EnumProcessModules(wintypes.HANDLE(h), mods, ctypes.sizeof(mods), ctypes.byref(n))
    return mods[0]


def cadena(h, a: int) -> str:
    b = B.legible(h, a, 0x200) or b""
    return b.split(b"\0", 1)[0].decode("latin1")


def leer_tabla() -> tuple:
    h, _ = B.abrir(); t = base_exe(h) + TABLA
    ent, n = struct.unpack("<QI", B.leer(h, t, 12))
    datos = B.leer(h, ent, 24 * n)
    out = []
    for i in range(n):
        e = datos[24 * i:24 * i + 24]
        nombre = cadena(h, struct.unpack("<Q", e[:8])[0]) if e[15] else e[:15].split(b"\0", 1)[0].decode("latin1")
        out.append((nombre, struct.unpack("<Q", e[16:24])[0]))
    return h, out


if __name__ == "__main__":
    h, filas = leer_tabla()
    print(len(filas), "clips en la tabla")
    for f in sys.argv[1:]:
        sel = [(n, o) for n, o in filas if f in n]
        print(f"-- {f}: {len(sel)}")
        for n, o in sorted(sel)[:40]: print(f"   {o:x} {n}")
