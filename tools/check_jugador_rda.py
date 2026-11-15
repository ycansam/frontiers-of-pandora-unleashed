"""Comprobacion offline (solo lectura) del mod `jugador_rda`: mallas, huesos, clips, animsys, rig y cabeza.

Uso: python -I tools\\check_jugador_rda.py   (tras tools\\gen_jugador_rda.py; lee mods/jugador_rda/mod.json)
"""
from __future__ import annotations

import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import animclip as A  # noqa: E402
from creationkit import bv2  # noqa: E402

ORIG = ROOT / "work" / "originals"
MOD = ROOT / "mods" / "jugador_rda"
ART = "blue/baked/characterart/"
HUMAN_MMB = ART + "npc/human/body/male/hmn_body_01_m/hmn_body_01_m.mmb"
NAVI_MMB = ART + "npc/rnf/default/body/male/rnf_body_01_m/rnf_body_01_m.mmb"
TP = "baked_animsys/blue/animation/player_third_person_animsystem.manimsysbin"
RIGS = "blue/baked/animation/rigs/"
SKIN_MMBS = [ART + "gear/npc/rda/trooper/upperbody/g_rda_tro_upperbody_02/g_rda_tro_upperbody_02_m.mmb",
             ART + "gear/npc/rda/trooper/lowerbody/g_rda_tro_lowerbody_02/g_rda_tro_lowerbody_02_m.mmb",
             ART + "npc/human/head/female/hmn_head_01_f/hmn_head_01_f.mmb",
             ART + "npc/human/hair/hmn_hair_04/hmn_hair_04.mmb",
             ART + "npc/rnf/default/body/male/rnf_body_01_m/rnf_body_01_m.mmb",
             ART + "npc/rnf/default/body/female/rnf_body_01_f/rnf_body_01_f.mmb"]
TOKEN = re.compile(rb"[A-Za-z][A-Za-z0-9_]{2,40}")


def say(msg: str) -> None:
    print(msg[:300])


def _assets() -> set[str]:
    f = ROOT / "work" / "assets.txt"
    return {l.strip().lower() for l in f.open(encoding="utf-8")} if f.exists() else set()


ASSETS = _assets()


def exists(path: str) -> bool:
    return (ORIG / path).exists() or path.lower() in ASSETS


def read(path: str) -> bytes | None:
    p = ORIG / path
    return p.read_bytes() if p.exists() else None


def tokens(data: bytes) -> set[str]:
    return {t.decode() for t in TOKEN.findall(data)}


def has_mesh(mmb: bytes, name: str) -> bool:
    return struct.pack("<H", len(name)) + name.encode("latin-1") in mmb


def is_path(s: str) -> bool:
    return "/" in s or "." in s


def check_graphs(spec: dict) -> None:
    say("== 1. grafos: MeshName y rutas")
    bad = 0
    for patch in spec["patches"]:
        asset = patch["asset"]
        short = asset.rsplit("/", 1)[-1]
        data = read(asset)
        if data is None:
            say(f"  FALTA original del grafo {asset}")
            bad += 1
            continue
        vals = [t for t, f in bv2.parse(data).strings if not f]
        vlow = {v.lower() for v in vals}
        news = [op["new"] for op in patch["ops"]]
        for op in patch["ops"]:
            if op["old"].lower() not in vlow:
                say(f"  {short}: 'old' ausente: {op['old'][-60:]}")
                bad += 1
        olds = {op["old"].lower() for op in patch["ops"]}
        final = news + [v for v in vals if v.lower() not in olds]
        mmbs = {v: read(v) for v in final if v.lower().endswith(".mmb")}
        for v in news:
            low = v.lower()
            if low.endswith((".mmb", ".dds", ".manimsys", ".rlcdc", ".mshader")) and not exists(v):
                say(f"  {short}: ruta nueva no extraida: {v[-70:]}")
                bad += 1
        for new in news:
            if is_path(new) or not new.replace("_", "").isalnum() or re.search("Reflex|animsystem|Do_Not", new):
                continue
            if not any(d and has_mesh(d, new) for d in mmbs.values()):
                say(f"  {short}: MeshName '{new}' NO esta en ningun .mmb del grafo "
                    f"({[m.rsplit('/', 1)[-1] for m in mmbs]})")
                bad += 1
    say(f"  problemas: {bad}")


def check_bones(navi: dict, human: dict) -> None:
    say("== 2. huesos Na'vi (sin equivalente humano) en mallas y reflex")
    for p in SKIN_MMBS + [RIGS + "human/human_reflex.mreflex"]:
        d = read(p)
        if d is None:
            say(f"  {p.rsplit('/', 1)[-1]}: no extraido")
            continue
        miss = sorted(t for t in tokens(d) if t in navi and t not in human)
        say(f"  {p.rsplit('/', 1)[-1]}: {len(miss)} {miss[:8]}")


def check_clips(spec: dict, human: dict) -> None:
    say("== 3. clips generados")
    st = {"n": 0, "tam": 0, "parse": 0, "fuera": 0, "trunc": 0}
    ejemplos: list[str] = []
    for key, rel in spec["files"].items():
        if not key.endswith(".anim"):
            continue
        st["n"] += 1
        new, old = (MOD / rel).read_bytes(), read(key)
        if old is None or len(new) != len(old):
            st["tam"] += 1
        try:
            clip = A.parse(new)
        except A.AnimError as e:
            st["parse"] += 1
            ejemplos.append(f"{rel}: {e}")
            continue
        names = clip.parts[0].names
        st["fuera"] += any(n not in human for n in names)
        try:
            orig = A.parse(old).parts[0].names if old else names
            st["trunc"] += sum(1 for a, b in zip(orig, names) if a != b and a != "CameraMarker")
        except A.AnimError:
            pass
    say(f"  {st} (fuera = clips con pistas fuera del esqueleto humano; trunc = nombres victima truncados)")
    for e in ejemplos[:5]:
        say("  " + e)


def check_animsys(navi: dict, human: dict) -> None:
    say("== 4. animsys del jugador")
    data = read(TP)
    if data is None:
        say("  no extraido")
        return
    doc = bv2.parse(data)
    vals = [t for t, f in doc.strings if not f]
    bones = sorted(v for v in vals if v in navi and v not in human)
    say(f"  huesos Na'vi ausentes del humano en el animsys: {len(bones)} {bones[:10]}")
    say(f"  ida y vuelta parse/serialize identica: {bv2.serialize(doc) == data}")
    say(f"  'CameraMarker' en cadenas: {'CameraMarker' in vals}; 'Do_Not_Delete' ya presente: {'Do_Not_Delete' in vals}")


def check_rig(navi: dict, human: dict) -> None:
    say("== 5. ragdoll / bionik: cadenas Na'vi sin hueso humano")
    pairs = ((RIGS + "player/third_person/player_third_person_ragdoll.mragdoll", RIGS + "human/human_ragdoll.mragdoll"),
             (RIGS + "player/third_person/player_bionik_solver_rig.biksolver", RIGS + "human/human_bionik_solver_rig.biksolver"))
    for pl, hu in pairs:
        a, b = read(pl), read(hu)
        if a is None or b is None:
            say(f"  {pl.rsplit('/', 1)[-1]}: no extraido")
            continue
        ta, tb = tokens(a), tokens(b)
        miss = sorted(t for t in ta if t in navi and t not in human)
        missh = sorted(t for t in tb if t in navi and t not in human)
        say(f"  {pl.rsplit('/', 1)[-1]}: tokens Na'vi sin humano {len(miss)} {miss[:8]}; "
            f"equivalente humano: {len(missh)} {missh[:4]}")


def check_head(spec: dict) -> None:
    say("== 6. cabeza: p_head vs human_character_01")
    hc = read("blue/graph objects/character/human_character_01.mgraphobject")
    hvals = [t for t, f in bv2.parse(hc).strings if not f] if hc else []
    say("  human_character_01: " + "; ".join(
        v.rsplit("/", 1)[-1] for v in hvals if re.search(r"head|mdna|rlcdc|animsys", v.lower())))
    for patch in spec["patches"]:
        name = patch["asset"].rsplit("/", 1)[-1]
        if not name.startswith("p_head"):
            continue
        d = read(patch["asset"])
        if d is None:
            continue
        olds = {o["old"].lower() for o in patch["ops"]}
        rest = [t for t, f in bv2.parse(d).strings if not f and t.lower() not in olds
                and re.search(r"\.mdna|\.rlcdc|animsys|\.mmb", t.lower())]
        if rest:
            say(f"  {name}: sin parchear -> {[r.rsplit('/', 1)[-1] for r in rest]}")


def main() -> int:
    spec = json.loads((MOD / "mod.json").read_text(encoding="utf-8"))
    navi = A.skeleton((ORIG / NAVI_MMB).read_bytes())
    human = A.skeleton((ORIG / HUMAN_MMB).read_bytes())
    say(f"esqueleto humano {len(human)} nodos, Na'vi {len(navi)}")
    for fn in (lambda: check_graphs(spec), lambda: check_bones(navi, human), lambda: check_clips(spec, human),
               lambda: check_animsys(navi, human), lambda: check_rig(navi, human), lambda: check_head(spec)):
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            say(f"  ERROR {type(e).__name__}: {e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
