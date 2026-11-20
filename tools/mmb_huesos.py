r"""Huesos de un `.mmb`: listar, comparar con un esqueleto y parchear nodos ausentes.

Uso: python -I tools\mmb_huesos.py listar <mmb>
     python -I tools\mmb_huesos.py comparar <pieza.mmb>... [--esqueleto ESQ]
     python -I tools\mmb_huesos.py parchear <pieza.mmb> <salida.mmb> [--esqueleto ESQ]
     python -I tools\mmb_huesos.py matrices <a.mmb> <b.mmb> [--huesos n1,n2,...]   (solo lectura)
     python -I tools\mmb_huesos.py injertar <pieza.mmb> <esqueleto.mmb> <salida.mmb>  (copia matrices por nombre)
     python -I tools\mmb_huesos.py hibrido <navi.mmb> <humano.mmb> <salida.mmb> [--mapa renombrados.json]
       (esqueleto hibrido: nodos y padres del Na'vi, pose de reposo humana; solo-Na'vi colapsados)
     parchear ... [--mapa-salida m.json]  (guarda {"pieza", "mapa": {hueso RDA: destino}} para `hibrido`)
Formato nodo: u16 len + nombre + 64 B matriz + i16 padre (nº de nodos en +12). `parchear` renombra los
nodos ausentes en ESQ por nombres de ESQ sin uso, con la misma suma de longitudes (mismo tamaño de archivo).
"""
from __future__ import annotations

import glob
import json
import math
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import animclip as A  # noqa: E402

DEFAULT_ESQ = ROOT / "work/originals/blue/baked/characterart/npc/rnf/default/body/male/rnf_body_01_m/rnf_body_01_m.mmb"
NAME = re.compile(rb"[A-Za-z_][A-Za-z0-9_.]{2,63}")


def parse(data: bytes) -> tuple[list[tuple[int, str, int]], int]:
    """Nodos (offset del u16 len, nombre, indice del padre) y offset de fin del bloque."""
    count = struct.unpack_from("<I", data, 12)[0]
    pos, nodes = 16, []
    for _ in range(count):
        n = struct.unpack_from("<H", data, pos)[0]
        name = data[pos + 2:pos + 2 + n].decode("latin-1")
        parent = struct.unpack_from("<h", data, pos + 2 + n + 64)[0]
        nodes.append((pos, name, parent))
        pos += 2 + n + 66
    return nodes, pos


def esq_names(esq: Path) -> tuple[list[tuple[int, str, int]], set[str]]:
    nodes, _ = parse(esq.read_bytes())
    return nodes, {n for _, n, _ in nodes}


def missing(nodes, names: set[str]) -> list[int]:
    return [i for i, (_, n, _) in enumerate(nodes) if n not in names]


def cmd_listar(path: str) -> int:
    data = Path(path).read_bytes()
    nodes, end = parse(data)
    h = struct.unpack_from("<3I", data, 4)
    print(f"magia {data[:4]!r} version/cabecera {[hex(x) for x in h]} nodos {len(nodes)} fin_bloque {end} tamano {len(data)}")
    for i, (_, n, p) in enumerate(nodes):
        print(f"{i:4d} {n} <- {nodes[p][1] if p >= 0 else '-'}")
    tail = data[end:end + 600]
    print("nombres siguientes:", [m.group().decode() for m in NAME.finditer(tail)][:20])
    return 0


def cmd_comparar(args: list[str]) -> int:
    esq = Path(DEFAULT_ESQ)
    if "--esqueleto" in args:
        k = args.index("--esqueleto")
        esq = Path(args[k + 1])
        args = args[:k] + args[k + 2:]
    _, names = esq_names(esq)
    files = [f for a in args for f in (sorted(glob.glob(a, recursive=True)) or [a])]
    bad = 0
    for f in files:
        try:
            nodes, _ = parse(Path(f).read_bytes())
        except (struct.error, UnicodeDecodeError) as e:
            print(f"{Path(f).name}: formato no analizable ({type(e).__name__})")
            continue
        ab = [nodes[i][1] for i in missing(nodes, names)]
        bad += len(ab)
        print(f"{Path(f).name}: {len(ab)} huesos ausentes: {ab}")
    return 1 if bad else 0


def side(name: str) -> str:
    return name[:2] if name[:2] in ("L_", "R_") else "C_"


BAD = re.compile(r"foot|toe|Target|weaponAttachment|handWeapon|_End|Leg|spine|neck|hair|tail|pelvis|head|kuru", re.I)
REGION = ("hand", "lowerArm", "upperArm", "shoulder")
BAD_PIE = re.compile(r"weaponAttachment|handWeapon|_End|spine|neck|hair|tail|pelvis|head|kuru", re.I)
REGION_PIE = ("foot", "toeBase", "lowerLeg", "upperLeg")   # --region pie: piezas de piernas (destinos de pie permitidos)


def anat_cands(enodes, own: set[str], pie: bool = False) -> dict[str, list[str]]:
    """Candidatos anatomicos (mano/brazo/hombro) por lado: nombres de ESQ ausentes en la pieza."""
    par = {n: (enodes[p][1] if p >= 0 else "") for _, n, p in enodes}
    out: dict[str, list[str]] = {"L_": [], "R_": []}
    bad, region = (BAD_PIE, REGION_PIE) if pie else (BAD, REGION)
    for _, n, _p in enodes:
        if n in own or n[:2] not in out or bad.search(n):
            continue
        a, ok = n, False
        while a:
            if a[2:] in region:
                ok = True
            a = par[a]
        if ok:
            out[n[:2]].append(n)
    return out


def dist(par: dict[str, str], a: str, b: str) -> int:
    pa, d = {}, 0
    x = a
    while x:
        pa[x] = d
        d += 1
        x = par[x]
    d, x = 0, b
    while x and x not in pa:
        d += 1
        x = par[x]
    return d + pa.get(x, 99)


def assign(absent: list[str], cands: dict[str, list[str]], cost: dict[tuple[str, str], int]) -> dict[str, str] | None:
    """Asigna a cada ausente un candidato distinto del mismo lado, suma de longitudes igual, coste anatomico minimo."""
    sys.setrecursionlimit(10000)
    for limit in range(1, 16):
        dead: set[tuple[int, int]] = set()
        used: set[str] = set()
        out: dict[str, str] = {}

        def rec(i: int, delta: int) -> bool:
            if i == len(absent):
                return delta == 0
            if (i, delta) in dead:
                return False
            a = absent[i]
            opts = [c for c in cands[side(a)] if c not in used and cost[(a, c)] <= limit]
            opts.sort(key=lambda c: (cost[(a, c)], abs(len(c) - len(a))))
            for c in opts:
                used.add(c)
                out[a] = c
                if rec(i + 1, delta + len(c) - len(a)):
                    return True
                used.discard(c)
            dead.add((i, delta))
            return False

        if rec(0, 0):
            return out
    return None


def cmd_parchear(args: list[str]) -> int:
    esq = Path(DEFAULT_ESQ)
    if "--esqueleto" in args:
        k = args.index("--esqueleto")
        esq = Path(args[k + 1])
        args = args[:k] + args[k + 2:]
    pie = "--region" in args and args[args.index("--region") + 1] == "pie"
    if "--region" in args:
        k = args.index("--region")
        args = args[:k] + args[k + 2:]
    mapa_out = None
    if "--mapa-salida" in args:
        k = args.index("--mapa-salida")
        mapa_out = Path(args[k + 1])
        args = args[:k] + args[k + 2:]
    src, dst = Path(args[0]), Path(args[1])
    data = src.read_bytes()
    nodes, end = parse(data)
    enodes, enames = esq_names(esq)
    eparent = {n: (enodes[p][1] if p >= 0 else "") for _, n, p in enodes}
    own = {n for _, n, _ in nodes}
    idx = missing(nodes, enames)
    absent = [nodes[i][1] for i in idx]
    cands = anat_cands(enodes, own, pie)
    cost: dict[tuple[str, str], int] = {}
    for i in idx:
        j = nodes[i][2]
        while j >= 0 and nodes[j][1] not in enames:
            j = nodes[j][2]
        anc = nodes[j][1] if j >= 0 else ""
        for c in cands[side(nodes[i][1])]:
            cost[(nodes[i][1], c)] = dist(eparent, anc, c)
    mapping = assign(absent, cands, cost)
    if mapping is None:
        print("ERROR: sin solucion con la misma suma de longitudes; no se escribe nada")
        return 2
    new = bytearray(data[:16])
    pos = 16
    for _off, name, _p in nodes:
        n = len(name)
        rec = data[pos:pos + 2 + n + 66]
        if name in mapping:
            nn = mapping[name]
            rec = struct.pack("<H", len(nn)) + nn.encode("latin-1") + rec[2 + n:]
        new += rec
        pos += 2 + n + 66
    new += data[end:]
    nn_, nend = parse(bytes(new))
    assert len(new) == len(data) and nend == end and bytes(new[nend:]) == data[end:], "tamano o resto distintos"
    assert [p for _, _, p in nn_] == [p for _, _, p in nodes]
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(bytes(new))
    for a, b in mapping.items():
        print(f"  {a} -> {b}")
    if mapa_out:
        mapa_out.write_text(json.dumps({"pieza": str(src.resolve()), "mapa": mapping}, indent=1), encoding="utf-8")
    left = missing(nn_, enames)
    print(f"{len(left)} huesos ausentes; fin_bloque {nend}; tamano {len(new)}")
    return 0 if not left else 1


DEF_HUESOS = ["C_pelvis", "C_spine_01", "C_spine_02", "C_spine_03", "C_spine_04"] + [
    f"{s}_{b}" for s in "LR" for b in ("upperArm", "lowerArm", "hand", "upperLeg", "lowerLeg")]


def read_mats(data: bytes) -> dict[str, tuple[tuple, int, str]]:
    """nombre -> (16 floats, indice, nombre del padre)."""
    nodes, _ = parse(data)
    out = {}
    for i, (off, name, p) in enumerate(nodes):
        m = struct.unpack_from("<16f", data, off + 2 + len(name))
        out[name] = (m, i, nodes[p][1] if p >= 0 else "")
    return out


def rot_dev(m) -> float:
    ident = (1, 0, 0, 0, 1, 0, 0, 0, 1)
    vals = (m[0], m[1], m[2], m[4], m[5], m[6], m[8], m[9], m[10])
    return max(abs(a - b) for a, b in zip(vals, ident))


def world_y(mats: dict, name: str) -> float:
    y = 0.0
    while name:
        y += mats[name][0][13]
        name = mats[name][2]
    return y


def cmd_matrices(args: list[str]) -> int:
    names = None
    if "--huesos" in args:
        k = args.index("--huesos")
        names = args[k + 1].split(",")
        args = args[:k] + args[k + 2:]
    a, b = read_mats(Path(args[0]).read_bytes()), read_mats(Path(args[1]).read_bytes())
    names = names or DEF_HUESOS
    print(f"A={args[0]}\nB={args[1]}")
    for n in names:
        if n not in a or n not in b:
            print(f"{n}: falta en {'A' if n not in a else 'B'}")
            continue
        ta, tb = a[n][0][12:15], b[n][0][12:15]
        la, lb = math.sqrt(sum(x * x for x in ta)), math.sqrt(sum(x * x for x in tb))
        q = f"{la / lb:.4f}" if lb > 1e-9 else "inf"
        print(f"{n}: rotdev A={rot_dev(a[n][0]):.5f} B={rot_dev(b[n][0]):.5f} | tA=({ta[0]:.4f},{ta[1]:.4f},{ta[2]:.4f}) "
              f"tB=({tb[0]:.4f},{tb[1]:.4f},{tb[2]:.4f}) | |A|/|B|={q} | Ymundo A={world_y(a, n):.4f} B={world_y(b, n):.4f}")
    only = [n for n in a if n not in b]
    print(f"nodos de A ausentes en B: {len(only)}")
    for n in only:
        t = a[n][0][12:15]
        print(f"  {n} <- {a[n][2] or '-'} t=({t[0]:.4f},{t[1]:.4f},{t[2]:.4f})")
    return 0


def cmd_injertar(args: list[str]) -> int:
    src, esq, dst = Path(args[0]), Path(args[1]), Path(args[2])
    data = src.read_bytes()
    em = read_mats(esq.read_bytes())
    nodes, end = parse(data)
    new, copied = bytearray(data), 0
    for off, name, _p in nodes:
        if name in em:
            at = off + 2 + len(name)
            new[at:at + 64] = struct.pack("<16f", *em[name][0])
            copied += 1
    n2, end2 = parse(bytes(new))
    assert len(new) == len(data) and end2 == end and bytes(new[end:]) == data[end:], "tamano o resto distintos"
    assert [(n, p) for _, n, p in n2] == [(n, p) for _, n, p in nodes]
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(bytes(new))
    print(f"{copied} nodos copiados de {len(nodes)}; tamano {len(new)}")
    return 0


IDENT = (1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0)


def cmd_hibrido(args: list[str]) -> int:
    """Esqueleto hibrido: nodos/padres/tamano del Na'vi; matriz local humana en los comunes, identidad en los
    solo-Na'vi (colapsados). Con --mapa, los destinos de renombrado llevan la matriz del hueso RDA que sustituyen."""
    mapa = None
    if "--mapa" in args:
        k = args.index("--mapa")
        mapa = json.loads(Path(args[k + 1]).read_text(encoding="utf-8"))
        args = args[:k] + args[k + 2:]
    navi_p, hum_p, dst = Path(args[0]), Path(args[1]), Path(args[2])
    data = navi_p.read_bytes()
    nodes, end = parse(data)
    hm = read_mats(hum_p.read_bytes())
    subst: dict[str, tuple] = {}
    if mapa:
        rda = read_mats(Path(mapa["pieza"]).read_bytes())
        subst = {dest: rda[src][0] for src, dest in mapa["mapa"].items() if src in rda}
    new = bytearray(data)
    common = collapsed = substituted = 0
    for off, name, _p in nodes:
        at = off + 2 + len(name)
        if name in subst:
            m, substituted = subst[name], substituted + 1
        elif name in hm:
            m, common = hm[name][0], common + 1
        else:
            m, collapsed = IDENT, collapsed + 1
        new[at:at + 64] = struct.pack("<16f", *m)
    n2, end2 = parse(bytes(new))
    assert len(new) == len(data) and end2 == end and bytes(new[end:]) == data[end:], "tamano o resto distintos"
    assert [(n, p) for _, n, p in n2] == [(n, p) for _, n, p in nodes], "nombres o padres distintos"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(bytes(new))
    print(f"{len(nodes)} nodos: comunes con matriz humana {common}, colapsados {collapsed}, "
          f"con matriz de hueso RDA sustituido {substituted}; tamano {len(new)} (original {len(data)})")
    return 0


def main() -> int:
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == "matrices":
        return cmd_matrices(a[1:])
    if len(a) >= 4 and a[0] == "hibrido":
        return cmd_hibrido(a[1:])
    if len(a) >= 4 and a[0] == "injertar":
        return cmd_injertar(a[1:])
    if len(a) >= 2 and a[0] == "listar":
        return cmd_listar(a[1])
    if len(a) >= 2 and a[0] == "comparar":
        return cmd_comparar(a[1:])
    if len(a) >= 3 and a[0] == "parchear":
        return cmd_parchear(a[1:])
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
