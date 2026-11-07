"""Genera files/keybinds.mkeybinds: el archivo de atajos del juego con atajos propios sin contexto.

Uso (desde la raíz del proyecto): python -I mods/dev_keys/generate.py
El original se toma de work/originals (kit get snowdrop/faceman/keybinds.mkeybinds). El resultado NO se versiona.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "work" / "originals" / "snowdrop" / "faceman" / "keybinds.mkeybinds"
TARGET = Path(__file__).resolve().parent / "files" / "keybinds.mkeybinds"

# (código de escaneo DirectInput, comando)
BINDINGS = [
    (63, "Blue.LocalPlayer.Teleport.SaveLocationForTeleport"),     # F5: guardar posición
    (67, "Blue.LocalPlayer.Teleport.TeleportToSavedLocation"),     # F9: volver a la posición
    (64, 'console.cmd cmd="blue.savegame.hotreload"'),             # F6: recargar la partida guardada
    (65, 'console.cmd cmd="blue.perception.ignoreplayer 1"'),      # F7: los NPC te ignoran
    (66, 'console.cmd cmd="blue.perception.ignoreplayer 0"'),      # F8: vuelven a verte
]


def entry(key: int, command: str, nl: str) -> str:
    quote = "'" if '"' in command else '"'
    lines = ["\t{", '\t\t["3dsMax"] = true,', "\t\tBlender = true,", "\t\tMaya = true,", "\t\tModo = true,", "\t\tUnreal = true,",
             "\t\tWASD = true,", f"\t\tcommand = {quote}{command}{quote},", '\t\tdescription = "",', f"\t\tkey = {key},",
             "\t\tmodifiers = 0,", "\t\tmouse_modifiers = 0,", "\t},"]
    return nl.join(lines) + nl


raw = SOURCE.read_bytes().decode("latin-1")
nl = "\r\n" if "\r\n" in raw else "\n"
first = raw.index("{") + 1
first = first + len(nl) if raw[first:first + len(nl)] == nl else first
new = raw[:first] + "".join(entry(k, c, nl) for k, c in BINDINGS) + raw[first:]
TARGET.parent.mkdir(exist_ok=True)
TARGET.write_bytes(new.encode("latin-1"))
print(f"{len(BINDINGS)} atajos añadidos -> {TARGET.relative_to(ROOT)} ({len(raw)} -> {len(new)} bytes)")
