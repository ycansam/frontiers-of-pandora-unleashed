"""Reubica las direcciones (RVA) tras una actualizacion del juego comparando con el volcado anterior work/afop_mem.bin. Solo LEE memoria.
  python -I tools/reubicar.py volcar     -> work/afop_mem_nuevo.bin (juego abierto con la partida cargada, sin la DLL)
  python -I tools/reubicar.py buscar     -> work/reubicacion.json (viejo -> nuevo, con votos) a partir de patches.json y las constantes de runtime/dll
  python -I tools/reubicar.py aplicar    -> reescribe runtime/patches.json y las constantes de runtime/dll/*.c (copia en work/antes_reubicar/)"""
from __future__ import annotations
import ctypes, json, re, shutil, struct, subprocess, sys
from collections import Counter
from ctypes import wintypes
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
VIEJO, NUEVO = ROOT / "work" / "afop_mem.bin", ROOT / "work" / "afop_mem_nuevo.bin"
MAPA = ROOT / "work" / "reubicacion.json"
DATOS = {0x98adbb8: "ajustes", 0x8de3ae8: "tabla de clips", 0x6193a80: "vtable del personaje"}
RE_CTE = re.compile(r"(?:g_base|base|\bb)\s*\+\s*(0x[0-9a-fA-F]{5,8})|(?:CLIP_BUSCA|CLIP_TABLA|RDA_VT_RVA)\s+(0x[0-9a-fA-F]+)")


def volcar() -> None:
    k32 = ctypes.WinDLL("kernel32", use_last_error=True); psapi = ctypes.WinDLL("psapi")
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq afop.exe", "/FO", "CSV"], capture_output=True).stdout
    m = re.search(rb'"afop.exe","(\d+)"', out)
    if not m:
        raise SystemExit("el juego no esta abierto")
    h = k32.OpenProcess(0x0410, False, int(m.group(1)))
    mods = (ctypes.c_void_p * 1)(); need = wintypes.DWORD()
    psapi.EnumProcessModules.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    if not psapi.EnumProcessModules(h, mods, ctypes.sizeof(mods), ctypes.byref(need)):
        raise SystemExit("no se pueden leer los modulos")
    base = mods[0]

    def leer(a, n):
        b = ctypes.create_string_buffer(n); got = ctypes.c_size_t()
        return b.raw if k32.ReadProcessMemory(h, ctypes.c_void_p(a), b, n, ctypes.byref(got)) and got.value == n else None
    cab = leer(base, 0x1000); pe = struct.unpack_from("<I", cab, 0x3C)[0]; size = struct.unpack_from("<I", cab, pe + 24 + 56)[0]
    img = bytearray(size); fallos = 0
    for off in range(0, size, 0x1000):
        p = leer(base + off, 0x1000)
        if p is None:
            fallos += 1
        else:
            img[off:off + 0x1000] = p
    NUEVO.write_bytes(img)
    (ROOT / "work" / "afop_mem_nuevo.base").write_text(hex(base))
    print(f"base {base:#x}, {size / 1e6:.0f} MB, paginas ilegibles {fallos}")


def delta_codigo(viejo: bytes, nuevo: bytes, r: int, radio: int = 0x80000):
    """Desplazamiento mas votado de trozos de 12 B alrededor de r (aguanta saltos relativos distintos)."""
    votos = Counter()
    for k in range(-128, 192, 4):
        s = viejo[r + k:r + k + 12]
        if len(s) < 12 or len(set(s)) < 5:
            continue
        a, z = max(0, r + k - radio), min(len(nuevo), r + k + radio)
        i = nuevo.find(s, a, z); n = 0
        while i >= 0 and n < 4:
            votos[i - (r + k)] += 1 if n == 0 else 0.25; n += 1
            i = nuevo.find(s, i + 1, z)
    if not votos:
        return None, 0, 0
    (d, v), resto = votos.most_common(1)[0], votos.most_common(2)[1:]
    return d, v, (resto[0][1] if resto else 0)


def refs(viejo: bytes, objetivo: int, maximo: int = 40):
    """Sitios con un desplazamiento relativo (rip) que apunta a `objetivo`: (posicion del disp32, bytes inmediatos detras)."""
    a = np.frombuffer(viejo, dtype=np.uint8); out = []
    n = len(viejo) - 4
    for ali in range(4):
        v = np.frombuffer(viejo, dtype="<i4", count=(n - ali) // 4, offset=ali).astype(np.int64)
        pos = np.arange(len(v), dtype=np.int64) * 4 + ali
        for extra in (0, 1, 4):
            for p in pos[v + pos + 4 + extra == objetivo]:
                if p < 0x6000000:
                    out.append((int(p), extra))
    del a
    return out[:maximo]


def buscar() -> None:
    viejo, nuevo = VIEJO.read_bytes(), NUEVO.read_bytes()
    parches = json.loads((ROOT / "runtime" / "patches.json").read_text(encoding="utf8"))["patches"]
    rvas = {int(p["rva"], 16): "parche " + p["name"] for p in parches}
    for f in (ROOT / "runtime" / "dll").glob("*.c"):
        for m in RE_CTE.finditer(f.read_text(encoding="utf8")):
            r = int(m.group(1) or m.group(2), 16)
            if r > 0x10000:
                rvas.setdefault(r, f.name)
    for p in parches:                                      # direcciones usadas dentro de las notas no se tocan
        pass
    res = {}
    for r, quien in sorted(rvas.items()):
        if r in DATOS:
            votos = Counter()
            for p, extra in refs(viejo, r):
                d, v, seg = delta_codigo(viejo, nuevo, p)
                if d is None or v < 4:
                    continue
                q = p + d
                votos[q + 4 + extra + struct.unpack_from("<i", nuevo, q)[0]] += 1
            if votos:
                nv, v = votos.most_common(1)[0]
                res[r] = {"nuevo": nv, "votos": v, "otros": sum(votos.values()) - v, "quien": quien}
            else:
                res[r] = {"nuevo": None, "votos": 0, "otros": 0, "quien": quien}
        else:
            d, v, seg = delta_codigo(viejo, nuevo, r)
            if d is None:
                d, v, seg = delta_codigo(viejo, nuevo, r, 0x800000)
            res[r] = {"nuevo": None if d is None else r + d, "votos": v, "otros": seg, "quien": quien}
    for p in parches:
        r = int(p["rva"], 16); nv = res[r]["nuevo"]; esp = bytes.fromhex(p["expect"].replace(" ", ""))
        res[r]["expect_ok"] = nv is not None and nuevo[nv:nv + len(esp)] == esp
    MAPA.write_text(json.dumps({hex(k): v for k, v in res.items()}, indent=1), encoding="utf8")
    for r, v in sorted(res.items()):
        nv = v["nuevo"]
        print(f"{r:#10x} -> {'?' if nv is None else hex(nv):10} {'' if nv is None else f'{nv - r:+#x}':>8} votos {v['votos']:5.1f}/{v['otros']:4.1f} "
              f"{'' if 'expect_ok' not in v else ('bytes OK' if v['expect_ok'] else 'BYTES NO')}  {v['quien']}")


def aplicar() -> None:
    res = {int(k, 16): v for k, v in json.loads(MAPA.read_text(encoding="utf8")).items()}
    copia = ROOT / "work" / "antes_reubicar"; copia.mkdir(exist_ok=True)
    pj = ROOT / "runtime" / "patches.json"; shutil.copy2(pj, copia / "patches.json")
    d = json.loads(pj.read_text(encoding="utf8"))
    for p in d["patches"]:
        r = int(p["rva"], 16)
        if res[r].get("expect_ok"):
            p["rva"] = hex(res[r]["nuevo"])
        else:
            p["enabled"] = False; p["note"] = "SIN REUBICAR tras la actualizacion del juego. " + p.get("note", "")
    pj.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf8")
    cambios = 0
    for f in (ROOT / "runtime" / "dll").glob("*.c"):
        s = f.read_text(encoding="utf8"); shutil.copy2(f, copia / f.name)
        def sub(m):
            nonlocal cambios
            g = m.group(1) or m.group(2); r = int(g, 16)
            if r not in res or res[r]["nuevo"] is None:
                return m.group(0)
            cambios += 1
            return m.group(0).replace(g, hex(res[r]["nuevo"]))
        f.write_text(RE_CTE.sub(sub, s), encoding="utf8")
    print("constantes reescritas:", cambios)


if __name__ == "__main__":
    {"volcar": volcar, "buscar": buscar, "aplicar": aplicar}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: print(__doc__))()
