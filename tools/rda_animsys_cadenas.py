"""SOLO LECTURA: cadenas del animsys del jugador RDA y donde se usan (IK, look-at, aditivos, pesos...).
  python -I tools/rda_animsys_cadenas.py [archivo]          vuelca work/rda_animsys_cadenas.txt y muestra las que casan con el filtro
  python -I tools/rda_animsys_cadenas.py --ctx <regex> [n]  contexto en la cola de los n primeros usos de las cadenas que casan
Cola BV2: tamano de cada token por sus 2 bits bajos (1/2/4/8 B); cadena = indice v>>5 con (v>>2)&7 == 2 o 6 (las de 4 B acaban en 0xA tanto
si son nombre de campo como valor, asi que la clase 'k'/'s' es orientativa); 0x03 + 4 B float, 0x04 cero. Es un barrido lineal: el contexto sirve para leerlo, no es un analisis del arbol."""
from __future__ import annotations
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from creationkit import bv2  # noqa: E402
from animsys_skel import read_tok  # noqa: E402

SRC = ROOT / "mods/rda_animsys/out/baked_animsys/blue/animation/rda_jugador_animsystem.manimsysbin"
OUT = ROOT / "work" / "rda_animsys_cadenas.txt"
FILTRO = re.compile(r"(?i)ik|lookat|additive|bionik|uneven|ragdoll|weight|aim|mirror|hand|foot")


def tokens(tail: bytes, S: list):
    """-> lista de (offset, clase, texto) con clase 'k' campo, 's' cadena, 'f' numero, 'x' otro."""
    out, p, n = [], 0, len(tail)
    while p < n:
        b = tail[p]
        size = 5 if b == 0x03 else {0: 1, 1: 2, 2: 4, 3: 8}[b & 3]
        if p + size > n:
            break
        v = int.from_bytes(tail[p:p + size], "little")
        t, i = (v >> 2) & 7, v >> 5
        if b in (0x03, 0x04):
            out.append((p, "f", f"{read_tok(tail, p).value:.4g}"))
        elif t in (2, 6) and size > 1 and i < len(S):
            out.append((p, "k" if t == 2 else "s", S[i]))
        else:
            out.append((p, "x", f"{v:x}"))
        p += size
    return out


def main() -> None:
    a = sys.argv[1:]
    ctx = None
    if a[:1] == ["--ctx"]:
        ctx, n_ctx = re.compile(a[1]), int(a[2]) if len(a) > 2 else 3
        a = []
    data = (Path(a[0]) if a else SRC).read_bytes()
    doc = bv2.parse(data)
    S = [s for s, _ in doc.strings]
    toks = tokens(bytes(doc.tail), S)
    usos = Counter((c, x) for _, c, x in toks if c in "ks")
    if ctx:
        vistos = Counter()
        for k, (at, c, x) in enumerate(toks):
            if c in "ks" and ctx.search(x) and vistos[x] < n_ctx:
                vistos[x] += 1
                vecinos = " ".join(("." if cc == "k" else "") + (repr(xx) if cc == "s" else xx) for _, cc, xx in toks[max(0, k - 25):k + 35])
                print(f"@{at:#x} {c} {x!r}\n   {vecinos}\n")
        return
    OUT.write_text("".join(f"{i}\t{'campo' if f else 'valor'}\tcampo={usos[('k', s)]} valor={usos[('s', s)]}\t{s}\n" for i, (s, f) in enumerate(doc.strings)), encoding="utf8")
    print(f"{len(S)} cadenas, {len(toks)} tokens -> {OUT}")
    for s, f in doc.strings:
        if FILTRO.search(s) and not s.lower().endswith(".anim"):
            print(f"{'C' if f else 'v'} {usos[('k', s)] + usos[('s', s)]:5d} {s}")


if __name__ == "__main__":
    main()
