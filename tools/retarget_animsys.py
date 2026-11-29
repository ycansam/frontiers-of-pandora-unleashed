"""Retargetea el bloque de esqueleto del animsys copiado (rda_jugador_animsystem) de proporciones Na'vi a humanas, hueso a hueso.
Lector: tools/animsys_skel.py (estructuras K10/K2 del bloque `transforms`; nombre del hueso por boneIDToSkelIndex + alineacion por valores).
Cada traslacion local (TX,TY,TZ) de un hueso con homonimo en hmn_body_01_m.mmb pasa al valor humano. Los tokens se reescriben como decimal
propio (0x04 = cero) aunque cambien de tamano: la cola BV2 es un flujo sin longitudes ni desplazamientos internos (se comprueba al abrir el juego);
las referencias compartidas quedan sin usar. Uso: python -I tools/retarget_animsys.py [archivo]  (por defecto la salida de `kit build`)."""
from __future__ import annotations
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import animclip as A  # noqa: E402
from animsys_skel import Bones, write_f5  # noqa: E402
from creationkit import bv2  # noqa: E402

ORIG = ROOT / "work" / "originals"
PLAYER_MMB = ORIG / "blue/baked/characterart/player/body/male/p_body_01_m/p_body_01_m.mmb"
HUMAN_MMB = ORIG / "blue/baked/characterart/npc/human/body/male/hmn_body_01_m/hmn_body_01_m.mmb"
OUT = ROOT / "mods/rda_animsys/out/baked_animsys/blue/animation/rda_jugador_animsystem.manimsysbin"
TOL = 2e-4


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    data = path.read_bytes()
    pb, hum = A.skeleton(PLAYER_MMB.read_bytes()), A.skeleton(HUMAN_MMB.read_bytes())
    B = Bones(data)
    B.align(pb)
    plan = defaultdict(list)                       # offset del K10 local -> [(hueso, objetivo xyz, K10)]
    for name, loc, _ in B.bones:
        if name in hum and loc is not None and loc[0] == "K10":
            plan[loc[1]].append((name, hum[name][0], loc))
    edits, conflicts, same = [], [], 0
    for off, items in plan.items():
        tgt = items[0][1]
        if any(max(abs(a - b) for a, b in zip(i[1], tgt)) > TOL for i in items):
            conflicts.append((off, [i[0] for i in items]))
            continue
        loc = items[0][2]
        for ax in range(3):
            tk, hv = loc[2][7 + ax], tgt[ax]
            if tk.kind != "ref" and tk.value is not None and abs(tk.value - hv) <= TOL:
                same += 1
                continue
            new = b"\x04" if abs(hv) < 1e-6 else write_f5(hv)
            edits.append((tk.at, tk.size, new, items[0][0], ax, hv))
    tail = bytearray(B.skel.tail)
    delta = 0
    for at, size, new, *_ in sorted(edits, key=lambda e: -e[0]):
        tail[at:at + size] = new
        delta += len(new) - size
    out = data[:B.skel.base] + bytes(tail)
    bv2.parse(out)                                  # el resultado sigue siendo un BV2 valido
    B2 = Bones(out)
    B2.bones = [(B.names[j], l, o) for j, (_, l, o) in enumerate(B2.bones)]   # mismos nombres por ordinal
    skipped = {n for c in conflicts for n in c[1]}
    ok = bad = 0
    for name, loc, _ in B2.bones:
        if name in hum and loc is not None and loc[0] == "K10" and name not in skipped:
            for ax in range(3):
                tk = loc[2][7 + ax]
                if tk.kind == "ref":
                    continue
                good = abs(tk.value - hum[name][0][ax]) <= 1e-3
                ok += good
                bad += not good
    path.write_bytes(out)
    print(f"huesos del bloque {len(B.bones)}; con homonimo humano {sum(len(v) for v in plan.values())}; componentes editadas {len(edits)}; ya iguales {same}")
    print(f"conflictos (estructura local compartida con valores distintos): {len(conflicts)}; cambio de tamano de la cola: {delta:+d} bytes")
    print(f"verificacion tras escribir: {ok} componentes correctas, {bad} incorrectas")
    for c in conflicts[:6]:
        print("  conflicto", c[1])
    for at, size, new, name, ax, hv in sorted(edits, key=lambda e: e[0])[:10]:
        print(f"  {name} eje {ax} -> {hv:+.4f} ({size}B -> {len(new)}B)")


if __name__ == "__main__":
    main()
