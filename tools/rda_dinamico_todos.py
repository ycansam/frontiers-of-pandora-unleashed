"""Bloque ACL dinamico en TODOS los clips (prueba F0): los huesos SLOTS pasan a const (identidad) y el .idx lista el offset de cada constante de rotacion
para que la DLL (runtime/dll/rda_dyn.c) la reescriba en cada fotograma.
  python -I tools/rda_dinamico_todos.py [--pagina]   -> work/rda_dinamico_todos.bin (RDAC) + work/rda_dinamico_todos.idx
.idx: b"RDYN", u32 nclips y por clip (orden del paquete): u32 n + n x {u32 offset (relativo al bloque ACL), u8 slot, u8 nfloats, u16 0}.
--pagina: relleno del bloque a 4096 B en vez de 16."""
from __future__ import annotations
import struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import animclip as A, acl13  # noqa: E402
import rda_v1_chequeo as C  # noqa: E402
from rda_dinamico import offsets  # noqa: E402
SLOTS = ["L_upperArm", "R_upperArm", "C_spine_02", "C_head"]
IDENT = (0.0, 0.0, 0.0, 1.0)
import re
SIN_LOCO = "--sin-locomocion" in sys.argv
LOCO = re.compile(r"walk|jog|run|sprint|strafe|jump|fall|land|slide|dodge|roll|climb|swim|glide|dive|lope|mount|vault|mantle|turn_360|surface")
ALINEA = 4096 if "--pagina" in sys.argv else 16


def main() -> None:
    blob = bytearray(); idx = bytearray(); n = 0; fallos = []; por_slot = [0] * 4; default = {s: 0 for s in SLOTS}; mal = []
    for ruta, off, data in C.paquete(ROOT / "work" / "rda_clips_humanos.bin"):
        blk = data[off:]; ents = []
        try:
            if SIN_LOCO and LOCO.search(ruta.rsplit("/", 1)[-1].lower()): raise ValueError("omitido: locomocion original")
            clip = A.parse(data); dec = acl13.decode(clip); nm = dec["nombres"]; N = dec["muestras"]
            rot = [list(r) for r in dec["rot"]]; tr_ = list(dec["tipo_rot"]); elegidos = []
            for s, h in enumerate(SLOTS):
                if h not in nm: continue
                b = nm.index(h)
                if tr_[b] == "default": default[h] += 1; continue
                tr_[b] = "const"; rot[b] = [IDENT] * N; elegidos.append((s, b))
            nb = acl13.encode_raw(clip, dec, rot, None, tr_, dec["tipo_tra"])
            o = offsets(nb); nf = 3 if o["rfmt"] != 0 else 4; dec2 = acl13.redecode(clip, nb)
            if o["fin"] > len(nb): raise ValueError("fin de constantes fuera del bloque")
            for s, b in elegidos:
                at = o["rot"].get(b)
                q = dec2["rot"][b][0] if at is not None else None
                if at is None or dec2["tipo_rot"][b] != "const" or struct.unpack_from("<3f", nb, at) != (0.0, 0.0, 0.0) or max(abs(q[0]), abs(q[1]), abs(q[2])) > 1e-6:
                    mal.append((ruta, SLOTS[s])); continue
                ents.append((at, s, nf)); por_slot[s] += 1
            blk = nb
        except Exception as e:
            fallos.append((ruta, str(e))); ents = []; blk = data[off:]
        idx += struct.pack("<I", len(ents)) + b"".join(struct.pack("<IBBH", a, s, f, 0) for a, s, f in ents)
        pb = ruta.encode("latin-1"); base = 8 + len(blob) + 2 + len(pb) + 8; pad = (-base) % ALINEA
        payload = bytes(pad) + blk
        blob += struct.pack("<H", len(pb)) + pb + struct.pack("<II", pad, len(payload)) + payload; n += 1
    (ROOT / "work" / "rda_dinamico_todos.bin").write_bytes(b"RDAC" + struct.pack("<I", n) + bytes(blob))
    (ROOT / "work" / "rda_dinamico_todos.idx").write_bytes(b"RDYN" + struct.pack("<I", n) + bytes(idx))
    print(f"{n} clips; entradas por slot {dict(zip(SLOTS, por_slot))}; fallos de codificacion {len(fallos)}; fallos de validacion {len(mal)}; relleno {ALINEA}")
    print("hueso default no escrito:", default)
    for f in fallos[:10]: print("  fallo", f)
    for f in mal[:10]: print("  validacion", f)


if __name__ == "__main__":
    main()
