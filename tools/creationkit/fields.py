"""Identificación de campos: tipo de valor y esquema (qué campos tiene cada tipo de objeto)."""
import re
from collections import Counter, defaultdict
from pathlib import Path

from .catalog import Entry
from .editor import parse_fields
from .juice import read_text

_NUMBER = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")
_HEX32 = re.compile(r"[0-9A-Fa-f]{32}")
_PATH = re.compile(r"(?:[\w .\-]+/)+[\w .\-]+\.[A-Za-z0-9]{2,20}")


def classify(value: str) -> str:
    """Tipo de un valor: number, bool, uid, path, ref, text, enum u other."""
    v = value.strip()
    if "< uid=" in v:
        return "ref"
    if v.startswith('"') and v.endswith('"') and len(v) >= 2:
        return "path" if _PATH.fullmatch(v[1:-1]) else "text"
    if _HEX32.fullmatch(v):
        return "uid"
    if _NUMBER.fullmatch(v):
        return "number"
    if v in ("TRUE", "FALSE"):
        return "bool"
    if _PATH.fullmatch(v):
        return "path"
    if re.fullmatch(r"\w+", v):
        return "enum"
    return "other"


def schema(entries: list[Entry], originals: Path, kind: str) -> list[dict]:
    """Por campo: en cuántos objetos aparece, tipos vistos y ejemplos de valores."""
    seen: dict[str, Counter] = defaultdict(Counter)
    examples: dict[str, Counter] = defaultdict(Counter)
    members = [e for e in entries if e.kind == kind]
    for entry in members:
        text = read_text((originals / entry.asset).read_bytes())
        for key, value in parse_fields(text):
            seen[key][classify(value)] += 1
            examples[key][value[:60]] += 1
    rows = []
    for key, types in seen.items():
        rows.append({
            "field": key,
            "count": sum(types.values()),
            "of": len(members),
            "types": dict(types),
            "examples": [v for v, _ in examples[key].most_common(3)],
        })
    return sorted(rows, key=lambda r: -r["count"])
