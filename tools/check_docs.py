"""Comprueba la documentación: enlaces a .md existentes y límites de tamaño.

Uso: python -I tools\\check_docs.py   (código de salida 1 si hay fallos)
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_LINES = 62
MAX_BYTES = 6300
SKIP = {ROOT / "runtime" / "historial.md"}  # lo escribe el kit
REF = re.compile(r"[A-Za-z0-9_~./\\-]*[A-Za-z0-9_-]\.md\b")


def doc_files():
    files = [ROOT / "CLAUDE.md", ROOT / "README.md"]
    files += sorted((ROOT / "docs").rglob("*.md"))
    return [f for f in files if f not in SKIP]


def resolves(ref, source):
    ref = ref.replace("\\", "/")
    if ref.startswith("~/"):
        return (Path.home() / ref[2:]).exists()
    bases = [source.parent, ROOT, ROOT / "docs", ROOT / "runtime"]
    return any((base / ref).exists() for base in bases)


def main():
    broken, big = [], []
    files = doc_files()
    for f in files:
        data = f.read_bytes()
        text = data.decode("utf-8-sig")
        lines = text.count("\n") + (0 if text.endswith("\n") else 1)
        limit = 70 if f.name == "CLAUDE.md" else MAX_LINES  # CLAUDE.md: índice de tareas
        if lines > limit or len(data) > MAX_BYTES:
            big.append(f"{f.relative_to(ROOT)}: {lines} líneas, {len(data)} bytes")
        for n, line in enumerate(text.splitlines(), 1):
            for ref in REF.findall(line):
                if not resolves(ref, f):
                    broken.append(f"{f.relative_to(ROOT)}:{n}: {ref}")
    for f in files:
        data = f.read_bytes()
        count = data.count(b"\n")
        print(f"{count:4d} líneas {len(data):6d} B  {f.relative_to(ROOT)}")
    print(f"\n{len(files)} archivos; enlaces rotos: {len(broken)}; fuera de límite: {len(big)}")
    for item in broken:
        print("ROTO   ", item)
    for item in big:
        print("GRANDE ", item)
    return 1 if broken or big else 0


if __name__ == "__main__":
    sys.exit(main())
