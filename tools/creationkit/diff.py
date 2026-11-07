"""Vista de cambios de un mod: diferencias línea a línea entre el original y el resultado construido."""
import difflib
from pathlib import Path

from .config import Config
from .juice import read_text


def mod_diff(config: Config, mod: str) -> str:
    out = config.mods / mod / "out"
    originals = config.work / "originals"
    chunks = []
    for built in sorted(p for p in out.rglob("*") if p.is_file()):
        relative = built.relative_to(out).as_posix()
        original = originals / relative
        new_bytes = built.read_bytes()
        if not original.exists():
            chunks.append(f"+++ {relative} (archivo nuevo, {len(new_bytes)} bytes)")
            continue
        old_bytes = original.read_bytes()
        if relative.endswith(".locpackbin"):
            chunks.append(f"~~~ {relative}: paquete de textos modificado ({len(old_bytes)} -> {len(new_bytes)} bytes)")
            continue
        lines = difflib.unified_diff(
            read_text(old_bytes).splitlines(), read_text(new_bytes).splitlines(),
            fromfile=f"original/{relative}", tofile=f"mod/{relative}", lineterm="", n=0)
        chunks.append("\n".join(lines))
    return "\n".join(c for c in chunks if c) or "(sin diferencias)"
