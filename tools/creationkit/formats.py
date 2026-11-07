"""Reconocimiento de formatos: clasifica cada tipo de archivo del juego por una muestra (texto, binjuice, binario)."""
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

_JUICE_HEADER = re.compile(rb"^[A-Za-z]\w*\s+\"?[^\s\"<]+\"?\s*<\s*uid=", re.M)


@dataclass
class Format:
    ext: str
    count: int
    samples: int
    kind: str
    detail: str
    editable: str


def classify_bytes(data: bytes) -> tuple[str, str]:
    """(tipo, detalle) de un archivo a partir de sus primeros bytes."""
    head = data[:4096]
    if not head:
        return "vacío", ""
    if data.startswith(b"binjuice"):
        return "binjuice", "Juice binario (hace falta lector)"
    if head.startswith((b"<?xml", b"<")) and b"\x00" not in head:
        return "xml", head[:30].decode("latin-1").strip()
    sample = head.decode("latin-1")
    if b"\x00" not in head and sum(c.isprintable() or c in "\r\n\t" for c in sample) / len(sample) > 0.97:
        if _JUICE_HEADER.search(data[:20000]):
            return "juice texto", "se puede editar con el kit"
        return "texto", sample[:40].replace("\r", " ").replace("\n", " ").strip()
    magic = head[:4]
    shown = magic.decode("latin-1") if all(32 <= b < 127 for b in magic) else magic.hex()
    return "binario", f"magic {shown!r}"


_EDITABLE = {"juice texto": "sí", "texto": "sí (texto)", "xml": "sí (texto)", "binjuice": "falta lector", "binario": "falta lector/convertidor", "vacío": "-"}


def survey(samples_dir: Path, counts: dict[str, int]) -> list[Format]:
    by_ext: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for path in samples_dir.rglob("*"):
        if path.is_file():
            by_ext[path.suffix.lower()].append(classify_bytes(path.read_bytes()))
    rows = []
    for ext, results in by_ext.items():
        kinds = sorted({k for k, _ in results})
        kind = "/".join(kinds)
        detail = next((d for k, d in results if d), "")
        editable = ", ".join(sorted({_EDITABLE.get(k, "?") for k in kinds}))
        rows.append(Format(ext or "(sin ext)", counts.get(ext, 0), len(results), kind, detail, editable))
    return sorted(rows, key=lambda r: -r.count)
