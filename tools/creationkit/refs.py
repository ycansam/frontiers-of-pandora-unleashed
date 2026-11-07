"""Referencias cruzadas: qué archivos mencionan un identificador, modelo o GUID."""
from pathlib import Path

from .catalog import EXTENSIONS

_EXTRA = (".juice", ".fruit", ".mreward", ".mgraphobject")


def used_by(originals: Path, needle: str, limit: int = 200) -> list[str]:
    """Archivos extraídos cuyo contenido contiene `needle` (texto o binario)."""
    key = needle.encode("latin-1", "ignore")
    hits = []
    for path in originals.rglob("*"):
        if path.is_file() and path.suffix in (*EXTENSIONS, *_EXTRA) and path.stat().st_size < 2_000_000:
            if key in path.read_bytes():
                hits.append(path.relative_to(originals).as_posix())
                if len(hits) >= limit:
                    break
    return hits
