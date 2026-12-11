"""Un clip con piernas de uno y torso/brazos de otro (acompasados por la pisada), aplicado al juego abierto desde fuera.
  python -I tools/rda_mezcla_clip.py <clip_piernas> <clip_torso>     (rutas de asset .anim ya extraidas)
  python -I tools/rda_mezcla_clip.py restaurar
El clip es compartido: los soldados NPC que lo usen se ven igual."""
from __future__ import annotations
import ctypes as C, importlib.util, json, struct, sys
from ctypes import wintypes as W
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
SALIDA = ROOT / "work" / "rda_mezcla_clip.json"
TORSO = ("spine", "neck", "head", "shoulder", "upperArm", "lowerArm", "hand", "finger", "thumb", "clavicle")
spec = importlib.util.spec_from_file_location("vel", ROOT / "tools" / "rda_velocidad.py")
vel = importlib.util.module_from_spec(spec); spec.loader.exec_module(vel)
vel.k.VirtualAllocEx.restype = C.c_void_p
vel.k.VirtualAllocEx.argtypes = [W.HANDLE, C.c_void_p, C.c_size_t, W.DWORD, W.DWORD]


def mezclar(ruta_piernas: str, ruta_torso: str) -> tuple[bytes, bytes, int]:
    """(bloque ACL original de las piernas, bloque nuevo, huesos cambiados)."""
    argv, sys.argv = sys.argv, sys.argv[:1]                      # rda_trasplante lee argv al importarse
    import rda_trasplante as T, animclip as A, acl13
    sys.argv = argv
    cargar = lambda r: A.parse((ROOT / "work" / "originals" / r).read_bytes())
    clip, otro = cargar(ruta_piernas), cargar(ruta_torso)
    dec, src = acl13.decode(clip), acl13.decode(otro)
    n, ns = dec["muestras"], src["muestras"]
    ciclo = (ns - 1) / otro.fps
    desfase = T._pasos_navi(src, otro.fps)[1] - T._pasos_navi(dec, clip.fps)[1]
    rot, idx, cambiados = [list(r) for r in dec["rot"]], {h: i for i, h in enumerate(src["nombres"])}, 0
    for b, nombre in enumerate(dec["nombres"]):
        j = idx.get(nombre)
        if j is None or "weapon" in nombre.lower() or not any(p.lower() in nombre.lower() for p in TORSO):
            continue
        if dec["tipo_rot"][b] == "default" or src["tipo_rot"][j] == "default":
            continue
        for i in range(n):
            u = (((i / clip.fps) + desfase) % ciclo) * otro.fps
            i0 = min(int(u), ns - 2)
            rot[b][i] = T.slerp(src["rot"][j][i0], src["rot"][j][i0 + 1], u - i0)
        if dec["tipo_rot"][b] != "anim":
            rot[b] = [rot[b][0]] * n
        cambiados += 1
    tra = [list(t) for t in dec["tra"]]
    nuevo, cr, ct = T.bloque_seg(clip, dec, rot, tra)
    mal = T.valida_seg(clip, dec, nuevo, rot, tra, cr, ct)
    if mal:
        sys.exit(f"bloque invalido: {mal[:4]}")
    return T._bloque_orig(clip), nuevo, cambiados


def direcciones(h: int, patron: bytes) -> list[int]:
    hallado = []
    for base, tam in vel.regiones(h):
        for ini in range(base, base + tam, 1 << 24):
            d = vel.leer(h, ini, min((1 << 24) + len(patron), base + tam - ini))
            if d is None:
                continue
            p = d.find(patron)
            while p >= 0 and p < 1 << 24:
                hallado.append(ini + p); p = d.find(patron, p + 1)
    return hallado


def punteros(h: int, valor: int) -> list[int]:
    hallado = []
    for base, tam in vel.regiones(h):
        for ini in range(base, base + tam, 1 << 24):
            d = vel.leer(h, ini, min(1 << 24, base + tam - ini))
            if d:
                a = np.frombuffer(d, np.uint64, len(d) // 8)
                hallado += [ini + int(i) * 8 for i in np.nonzero(a == np.uint64(valor))[0]]
    return hallado


def poner(h: int, dir_: int, datos: bytes) -> bool:
    return bool(vel.k.WriteProcessMemory(h, dir_, datos, len(datos), None))


def main() -> None:
    h = vel.abrir()
    vel.k.SetPriorityClass(vel.k.GetCurrentProcess(), 0x4000)
    if sys.argv[1:] == ["restaurar"]:
        for p, viejo, nuevo in json.loads(SALIDA.read_text()):
            d = vel.leer(h, p, 8)
            if d and struct.unpack("<Q", d)[0] == nuevo:
                poner(h, p, struct.pack("<Q", viejo))
        print("restaurado"); return
    viejo, nuevo, huesos = mezclar(sys.argv[1], sys.argv[2])
    bloques = direcciones(h, viejo[:96])
    hechos = []
    for en in bloques:
        refs = punteros(h, en)
        if not refs:
            continue
        mio = vel.k.VirtualAllocEx(h, None, len(nuevo), 0x3000, 0x04)
        poner(h, mio, nuevo)
        hechos += [[p, en, mio] for p in refs if poner(h, p, struct.pack("<Q", mio))]
    SALIDA.write_text(json.dumps(hechos))
    print(f"huesos de torso cambiados {huesos}; bloques en memoria {len(bloques)}; punteros cambiados {len(hechos)}")


if __name__ == "__main__":
    main()
