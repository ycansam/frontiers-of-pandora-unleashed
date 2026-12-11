"""Paquete del motor de pose para ALOJARLO en el animsys del soldado (rda_animsystem): sus clips pasan a portadores que la DLL reescribe.
  python -I tools/rda_soldado_pack.py      -> work/rda_motor_soldado.bin y .idx ([rda] clips_humanos= y motor_idx=, con motor=1)
Ojo: los clips son compartidos, asi que los soldados NPC cargados copian la pose del jugador mientras este activo."""
from __future__ import annotations
import os, runpy, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import animclip as A  # noqa: E402
from creationkit import bv2  # noqa: E402
import rda_animdatas as AD  # noqa: E402

ORIG = ROOT / "work" / "originals"
ENTRADA = ROOT / "work" / "rda_soldado_clips.bin"


def juntar() -> Path:
    """Escribe los clips originales del soldado en formato RDAC con la ruta tal como la cita su animsys (el registro distingue mayusculas)."""
    sistema = next(ORIG.rglob("rda_animsystem.manimsysbin"))
    blob, vistos, ilegibles = bytearray(), set(), 0
    for ruta in sorted({s for s in bv2.strings(sistema.read_bytes()) if s.lower().endswith(".anim")}, key=str.lower):
        fichero = ORIG / ruta.lower()
        if ruta.lower() in vistos or not fichero.exists():
            continue
        vistos.add(ruta.lower())
        try:
            clip = A.parse(fichero.read_bytes())
        except A.AnimError:
            ilegibles += 1
            continue
        pb, data = ruta.encode("latin-1"), bytes(clip.data)
        blob += struct.pack("<H", len(pb)) + pb + struct.pack("<II", clip.parts[0].acl, len(data)) + data
    n = len(vistos) - ilegibles
    ENTRADA.write_bytes(b"RDAC" + struct.pack("<I", n) + bytes(blob))
    print(f"{n} clips del soldado ({ilegibles} ilegibles) -> {ENTRADA.name}")
    return sistema


if __name__ == "__main__":
    AD.SRC = juntar()                                   # IsMirror se lee de los animDatas del soldado, no de los del jugador
    os.environ["RDA_PACK_IN"] = str(ENTRADA)
    os.environ["RDA_PACK_NOMBRE"] = "rda_motor_soldado"
    runpy.run_path(str(ROOT / "tools" / "rda_motor_pack.py"), run_name="__main__")
