"""Trocea un volcado de texto grande en partes legibles: work/<carpeta>/partes/<nombre>/NNN.txt (por defecto 400 lineas) + INDEX.txt
con el rango de lineas y la primera cadena de cada parte. No modifica el original. Uso: python -I tools/trocear.py archivo [lineas_por_parte]"""
import sys
from pathlib import Path

def main():
    src = Path(sys.argv[1]); n = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    out = src.parent / "partes" / src.stem
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.txt"):
        old.unlink()
    lines = src.read_text(encoding="utf8", errors="replace").split("\n")
    idx = [f"# {src.name}: {len(lines)} lineas en partes de {n}"]
    for k in range(0, len(lines), n):
        chunk = lines[k:k + n]
        name = f"{k // n + 1:03d}.txt"
        (out / name).write_text("\n".join(chunk), encoding="utf8")
        first = next((l.strip()[:90] for l in chunk if l.strip()), "")
        idx.append(f"{name}  lineas {k + 1}-{k + len(chunk)}  | {first}")
    (out / "INDEX.txt").write_text("\n".join(idx) + "\n", encoding="utf8")
    print(src.name, "->", len(idx) - 1, "partes en", out)

if __name__ == "__main__":
    main()
