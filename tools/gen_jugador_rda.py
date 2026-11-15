"""Genera el mod `jugador_rda`: jugador con esqueleto, proporciones y mallas de soldado RDA.

Uso: python -I tools\\gen_jugador_rda.py   (requiere los clips `tpp*` y los `.mmb` extraidos en work/originals)
Mecanismo: docs/jugador/modelo.md. Reescribe mods/jugador_rda/mod.json y mods/jugador_rda/files/anim/*.anim.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import animclip as A  # noqa: E402
from creationkit import bv2  # noqa: E402

ORIG = ROOT / "work" / "originals"
MOD = ROOT / "mods" / "jugador_rda"
ART = "blue/baked/characterart/"
CLIPS = "blue/baked/snowdrop/animation/"
NAVI_MMB = ART + "npc/rnf/default/body/male/rnf_body_01_m/rnf_body_01_m.mmb"
HUMAN_MMB = ART + "npc/human/body/male/hmn_body_01_m/hmn_body_01_m.mmb"
RIGS = "blue/baked/animation/rigs/"
TP_ANIMSYS = "baked_animsys/blue/animation/player_third_person_animsystem.manimsysbin"
ASH_ANIMSYS = "baked_animsys/dlc3/animation/npc_navi_ash_body_animsystem.manimsysbin"
CAMERA_BONE = "CameraMarker"      # hueso de camara del esqueleto Na'vi
CAMERA_HUMAN = "Do_Not_Delete"    # nodo raiz libre del esqueleto humano que hace de hueso de camara
EYE_ABOVE_HEAD = 0.04             # ojos sobre la articulacion C_head (m)
TOL = 0.012


def _len(v) -> float:
    return math.sqrt(sum(x * x for x in v))


def _world_y(skel: dict, name: str) -> float:
    y = 0.0
    while name:
        y += skel[name][0][1]
        name = skel[name][2]
    return y


class Retargeter:
    """Pasa un clip del esqueleto Na'vi a proporciones humanas sin tocar las rotaciones."""

    def __init__(self, navi: dict, human: dict, keep_names: bool = False):
        self.navi, self.human, self.keep_names = navi, human, keep_names
        self.k = human["C_pelvis"][0][1] / navi["C_pelvis"][0][1]
        self.cam = (_world_y(human, "C_head") + EYE_ABOVE_HEAD) / navi[CAMERA_BONE][0][1]

    def _ratio(self, name: str) -> float:
        if name == "C_pelvis" or name not in self.navi:
            return self.k
        a, b = _len(self.navi[name][0]), _len(self.human[name][0])
        return b / a if a > 0.03 and b > 0.01 else self.k

    def _scale(self, clip: A.Clip, track: A.Track, factor: float) -> bool:
        if track.kind == "const":
            A.set_vec(clip, track.offset, [x * factor for x in A.vec(clip, track)])
        elif track.kind == "anim":
            if track.offset < 0:
                return False
            for off in (track.offset, track.offset + 12):
                A.set_vec(clip, off, [x * factor for x in struct_vec(clip, off)])
        return True

    def is_navi(self, clip: A.Clip) -> bool:
        part, hit, total = clip.parts[0], 0, 0
        for name, track in zip(part.names, part.tra):
            if track.kind == "const" and name in self.navi and name != "C_pelvis":
                total += 1
                hit += all(abs(a - b) < TOL for a, b in zip(A.vec(clip, track), self.navi[name][0]))
        return total > 10 and hit / total > 0.5

    def apply(self, clip: A.Clip) -> dict:
        part, stats = clip.parts[0], {"exact": 0, "scaled": 0, "skipped": 0}
        for name, track in zip(part.names, part.tra):
            if name == CAMERA_BONE:
                stats["scaled" if self._scale(clip, track, self.cam) else "skipped"] += 1
            elif name not in self.human or track.kind == "default":
                continue
            elif track.kind == "const" and name in self.navi and name != "C_pelvis" and all(
                    abs(a - b) < TOL for a, b in zip(A.vec(clip, track), self.navi[name][0])):
                A.set_vec(clip, track.offset, self.human[name][0])
                stats["exact"] += 1
            else:
                stats["scaled" if self._scale(clip, track, self._ratio(name)) else "skipped"] += 1
        stats["camera"] = "navi" if self.keep_names else rename_camera(clip, self.human)
        return stats


def struct_vec(clip: A.Clip, offset: int):
    return A.vec(clip, A.Track("raw", offset))


def rename_camera(clip: A.Clip, human: dict) -> str:
    """Renombra la pista CameraMarker a un nodo que existe en el esqueleto humano. La tabla NAME conserva su
    tamano: el byte de mas se quita del nombre de un hueso que el humano no tiene."""
    part = clip.parts[0]
    if CAMERA_BONE not in part.names:
        return "sin pista"
    names = list(part.names)
    victims = sorted((n for n in names if n not in human and n != CAMERA_BONE and len(n) > 3
                      and n[:-1] not in human and n[:-1] not in names), key=len, reverse=True)
    if not victims:
        return "sin hueco"
    names[names.index(victims[0])] = victims[0][:-1]
    names[names.index(CAMERA_BONE)] = CAMERA_HUMAN
    old = b"".join(n.encode("latin-1") + b"\0" for n in part.names)
    new = b"".join(n.encode("latin-1") + b"\0" for n in names)
    at = clip.data.find(b"NAME", part.acl) + 4
    if len(new) != len(old) or clip.data[at:at + len(old)] != old:
        return "tabla incoherente"
    clip.data[at:at + len(new)] = new
    return "ok"


def clip_ops_and_files(navi: dict, human: dict) -> tuple[list[dict], dict, dict]:
    strings = bv2.strings((ORIG / TP_ANIMSYS).read_bytes())
    shared = {s.lower() for s in bv2.strings((ORIG / ASH_ANIMSYS).read_bytes()) if s.lower().endswith(".anim")}
    rt, files, report = Retargeter(navi, human, "--navi" in sys.argv), {}, {"ok": 0, "otro_rig": 0, "falta": 0, "compartido": 0,
                                                       "error": 0, "camara_ok": 0, "camara_sin_hueco": 0, "pista_sin_rango": 0}
    out_dir = MOD / "files" / "anim"
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.anim"):
        old.unlink()
    for path in sorted({s for s in strings if s.lower().endswith(".anim")}, key=str.lower):
        base = path.rsplit("/", 1)[-1].lower()
        if not path.lower().startswith(CLIPS) or not base.startswith("tpp"):
            continue
        if path.lower() in shared:
            report["compartido"] += 1
            continue
        source = ORIG / CLIPS / base
        if not source.exists():
            report["falta"] += 1
            continue
        try:
            clip = A.parse(source.read_bytes())
        except A.AnimError:
            report["error"] += 1
            continue
        if not rt.is_navi(clip):
            report["otro_rig"] += 1
            continue
        stats = rt.apply(clip)
        report["ok"] += 1
        report["pista_sin_rango"] += stats["skipped"]
        report["camara_ok"] += stats["camera"] == "ok"
        report["camara_sin_hueco"] += stats["camera"] in ("sin hueco", "tabla incoherente")
        (out_dir / base).write_bytes(clip.data)
        files[CLIPS + base] = "files/anim/" + base
    report["factor_cuerpo"] = round(rt.k, 4)
    report["factor_camara"] = round(rt.cam, 4)
    return [], files, report


def rs(old: str, new: str) -> dict:
    return {"op": "replace_string", "old": old, "new": new}


def graph_patches() -> list[dict]:
    upper = ART + "gear/npc/rda/trooper/upperbody/g_rda_tro_upperbody_02/"
    lower = ART + "gear/npc/rda/trooper/lowerbody/g_rda_tro_lowerbody_02/"
    rda_shader = "blue/shaders/PX_Character_RDA_Human.mshader"
    rig = {"asset": "blue/graph objects/character/p_body_01_m_rig.mgraphobject", "ops": [
        rs("blue/baked/characterart/NPC/RNF/default/body/male/rnf_body_01_m/rnf_body_01_m.mmb", HUMAN_MMB),
        rs("blue/baked/animation/rigs/player/Third_Person/Player_Third_Person_Reflex.mreflex",
           "blue/baked/Animation/Rigs/human/Human_Reflex.mreflex"),
        rs("Player_Third_Person_Reflex", "Human_Reflex"),
        rs("blue/baked/characterart/player/head/male/p_head_01_m/p_head_01_m.mmb", HEAD_MMB),
        rs("Player_Head_animsystem_01", "Human_Head_animsystem_01"),
        rs("blue/animation/Player_Head_animsystem_01.manimsys", "blue/animation/Human_Head_animsystem_01.manimsys"),
        rs("blue/gameplay/animation/facialanimation/control_driver_config_player.rlcdc",
           "blue/gameplay/animation/facialanimation/control_driver_config_human.rlcdc"),
    ]}
    animsys = {"asset": TP_ANIMSYS, "ops": [rs(CAMERA_BONE, CAMERA_HUMAN),
        rs(RIGS + "player/third_person/player_bionik_solver_rig.biksolver", RIGS + "human/human_bionik_solver_rig.biksolver")]}
    bodies = []
    for sex in ("f", "m"):
        tex = f"blue/baked/characterart/Player/body/{'female' if sex == 'f' else 'male'}/p_body_01_{sex}/textures/p_body_01_{sex}_"
        ops = [
            rs(ART + f"npc/rnf/default/body/{'female' if sex == 'f' else 'male'}/rnf_body_01_{sex}/rnf_body_01_{sex}.mmb",
               UPPER_MMB),
            rs("Body", "Body_mesh"), rs("Tailhair", "Vest_Mesh"), rs("KuruLowpoly", "Accesories"),
            rs("blue/baked/characterart/Player/hair/Shared/kuru_lowpoly_01.mmb", UPPER_MMB),
            rs("blue/shaders/px_character_skin_player.mshader", rda_shader),
            rs("blue/shaders/px_hair2_3color_tousle.mshader", rda_shader),
            rs(tex + "d.dds", upper + "Textures/g_rda_tro_upperbody_02_d.dds"),
            rs(tex + "n.dds", upper + "Textures/g_rda_tro_upperbody_02_n.dds"),
            rs(tex.replace("/Player/", "/player/") + "m.dds" if sex == "m" else tex + "m.dds",
               upper + "Textures/g_rda_tro_upperbody_02_m.dds"),
            rs("snowdrop/baked/sd_gn_default_grey_d.dds", upper + "Textures/g_rda_tro_upperbody_02_accessories_d.dds"),
        ]
        if sex == "m":   # el grafo masculino usa la malla femenina para Tailhair
            ops.insert(1, rs(ART + "npc/rnf/default/body/female/rnf_body_01_f/rnf_body_01_f.mmb",
                             UPPER_MMB))
        bodies.append({"asset": f"blue/graph objects/gear/p_body_01_{sex}.mgraphobject", "ops": ops})
    return [rig, animsys, *bodies]


GEAR_DIR = "blue/graph objects/gear/"
LOWER = ART + "gear/npc/rda/trooper/lowerbody/g_rda_tro_lowerbody_02/"
LOWER_MMB = LOWER + "g_rda_tro_lowerbody_02_m.mmb"
LOWER_MESH = "g_rda_tro_lowerbody_02"
RDA_SHADER = "blue/shaders/PX_Character_RDA_Human.mshader"
UPPER = ART + "gear/npc/rda/trooper/upperbody/g_rda_tro_upperbody_02/"
UPPER_MMB = UPPER + "g_rda_tro_upperbody_02_m.mmb"
HAIR_DIR = ART + "NPC/human/hair/hmn_hair_04/"
# ranura -> (malla .mmb, nombre de malla, prefijo de texturas, sufijo de la malla) segun el nombre del grafo
SLOTS = {
    "upper": (UPPER_MMB, "Body_mesh", UPPER + "Textures/g_rda_tro_upperbody_02_"),
    "arms": (UPPER_MMB, "Vest_Mesh", UPPER + "Textures/g_rda_tro_upperbody_02_"),
    "lower": (LOWER_MMB, LOWER_MESH, LOWER + "textures/g_rda_tro_lowerbody_02_"),
    "hair": (HAIR_DIR + "hmn_hair_04.mmb", "hmn_hair_04", None),
}


def slot_of(name: str) -> str:
    if "_hair_" in name or "_head_" in name:
        return "hair"
    if "_torso_" in name:
        return "upper"
    if "_arm_" in name:
        return "arms"
    return "lower"   # _legs_, _waist_ y el resto
HEAD_MMB = ART + "NPC/human/head/female/hmn_head_01_f/hmn_head_01_f.mmb"
HEAD_RULES = [   # (expresion sobre la cadena en minusculas, sustituto)
    (r"/p_head_\d+_[mf]\.mmb$", HEAD_MMB),
    (r"px_character_navi_face\.mshader$", "blue/shaders/px_character_skin_human_face.mshader"),
    (r"head_\d+_[mf]_d\.dds$", ART + "NPC/shared/textures/skin/hmn_head_01_d.dds"),
    (r"p_head_\d+_[mf]_n\.dds$", ART + "NPC/human/head/female/hmn_head_01_f/textures/hmn_head_01_f_n.dds"),
    (r"p_head_\d+_[mf]_m\.dds$", ART + "NPC/human/head/female/hmn_head_01_f/textures/hmn_head_01_f_m.dds"),
    (r"p_eyes_\d+_d\.dds$", ART + "NPC/shared/textures/hmn_eyes_d.dds"),
    (r"p_eyes_\d+_n\.dds$", ART + "NPC/shared/textures/hmn_eyes_n.dds"),
    (r"p_eyes_\d+_h\.dds$", ART + "NPC/shared/textures/hmn_eyes_h.dds"),
    (r"p_mouth_\d+_d\.dds$", ART + "NPC/human/head/shared/hmn_mouth_d.dds"),
    (r"player_head_animsystem_01\.manimsys$", "blue/animation/Human_Head_animsystem_01.manimsys"),
]


def _values(asset: str) -> list[str]:
    doc = bv2.parse((ORIG / asset).read_bytes())
    return [text for text, flag in doc.strings if not flag]


def head_patches() -> list[dict]:
    """Cabezas del jugador -> cabeza humana (mismos nombres de malla: head, teeth, eyeLeft...)."""
    import re
    out = []
    for path in sorted((ORIG / GEAR_DIR).glob("p_head_*.mgraphobject")):
        ops, seen = [], set()
        for text in _values(GEAR_DIR + path.name):
            for pattern, new in HEAD_RULES:
                if re.search(pattern, text.lower()) and text.lower() not in seen and text.lower() != new.lower():
                    seen.add(text.lower())
                    ops.append(rs(text, new))
        if ops:
            out.append({"asset": GEAR_DIR + path.name, "ops": ops})
    return out


def _mesh_names(mmb: bytes, candidates: list[str]) -> list[str]:
    import struct
    try:
        bones = set(A.skeleton(mmb))
    except (struct.error, IndexError, UnicodeDecodeError):
        bones = set()
    return [c for c in candidates
            if 3 <= len(c) <= 48 and c.replace("_", "").isalnum() and c not in bones
            and struct.pack("<H", len(c)) + c.encode("latin-1") in mmb]


def equipment_patches() -> tuple[list[dict], dict]:
    """Pelo y piezas equipadas (mallas con huesos Na'vi) -> pantalon del soldado, todas con la misma malla,
    sombreador y texturas, para que las piezas repetidas se dibujen identicas."""
    out, report = [], {"equipo": 0, "sin_malla_extraida": 0}
    for path in sorted((ORIG / GEAR_DIR).glob("*.mgraphobject")):
        name = path.name.lower()
        if name.startswith(("p_body", "p_head")):
            continue
        try:
            values = _values(GEAR_DIR + path.name)
        except bv2.Bv2Error:
            continue
        mmbs = [v for v in values if v.lower().endswith(".mmb")
                and ("characterart/gear/player/" in v.lower() or "characterart/player/hair/" in v.lower())]
        if not mmbs:
            continue
        slot = slot_of(name)
        slot_mmb, slot_mesh, slot_tex = SLOTS[slot]
        ops, seen, missing = [], set(), False
        for mmb in mmbs:
            source = ORIG / mmb
            if mmb.lower() in seen:
                continue
            if not source.exists():
                missing = True
                break
            ops.append(rs(mmb, slot_mmb))
            seen.add(mmb.lower())
            for mesh in _mesh_names(source.read_bytes(), [v for v in values if v.lower() not in seen]):
                seen.add(mesh.lower())
                ops.append(rs(mesh, slot_mesh))
        if missing:
            report["sin_malla_extraida"] += 1
            continue
        for v in values:
            low = v.lower()
            if low in seen:
                continue
            new = None
            if slot == "hair":   # el pelo humano conserva su sombreador; solo la mascara de forma
                if low.endswith("_m.dds"):
                    new = HAIR_DIR + "hmn_hair_04_mask.dds"
            elif low.startswith("blue/shaders/px_") and "workbench" not in low:
                new = RDA_SHADER
            elif low.endswith("_d.dds"):
                new = slot_tex + "d.dds"
            elif low.endswith("_n.dds") and "detail" not in low and "/dn_" not in low:
                new = slot_tex + "n.dds"
            elif low.endswith("_m.dds"):
                new = slot_tex + "m.dds"
            if new and new.lower() != low:
                seen.add(low)
                ops.append(rs(v, new))
        out.append({"asset": GEAR_DIR + path.name, "ops": ops})
        report["equipo"] += 1
        report[slot] = report.get(slot, 0) + 1
    return out, report


HITBOX = "blue/game system data/juice/agentcollision/playerhitboxstates.juice"
HITBOX_KEYS = {b"myAimTargetOffset", b"myLOSOffset", b"mySecondaryLOSOffset", b"myCombatLOSOffset",
               b"mySecondaryCombatLOSOffset", b"myEyeOffset", b"myOffset", b"mySize"}
HITBOX_SKIP_STATES = {b"FlyingMount"}   # sobre el ikran manda la montura


def hitbox_file(factor: float) -> dict:
    """Cajas de impacto y alturas de vista del jugador a escala humana: multiplica la Y de cada vector."""
    tokens = (ORIG / HITBOX).read_bytes().split(b"\0")
    state, changed = b"", 0
    for i, token in enumerate(tokens[:-1]):
        if token == b"HumanHitboxState":
            state = tokens[i + 1]
        if token in HITBOX_KEYS and state not in HITBOX_SKIP_STATES and tokens[i + 1].count(b";") == 2:
            x, y, z = tokens[i + 1].decode().split(";")
            if float(y) > 0.01:
                tokens[i + 1] = f"{x};{round(float(y) * factor, 4)};{z}".encode()
                changed += 1
    out = MOD / "files" / "playerhitboxstates.juice"
    out.write_bytes(b"\0".join(tokens))
    print("hitbox: vectores escalados", changed)
    return {HITBOX: "files/playerhitboxstates.juice"}


CAMERA = "blue/gameplay/camerapreset/camerapresetsettings.juice"
CAMERA_TYPES = {b"UnmountedThirdPersonCameraPreset", b"GroundMountCameraPreset", b"FlyingMountCameraPreset"}
CAMERA_DISTANCE = 0.8


def camera_file(factor: float) -> dict:
    """Camaras de 3a persona a pie: ancla a la altura de un humano y algo mas cerca."""
    tokens = (ORIG / CAMERA).read_bytes().split(b"\0")
    kind, changed = b"", 0
    for i, token in enumerate(tokens[:-1]):
        if token in CAMERA_TYPES:
            kind = token
        if kind != b"UnmountedThirdPersonCameraPreset":
            continue
        value = tokens[i + 1]
        if token.endswith(b"AnchorOffset") and value.count(b";") == 2:
            x, y, z = (float(v) for v in value.decode().split(";"))
            tokens[i + 1] = f"{round(x * CAMERA_DISTANCE, 4)};{round(y * factor, 4)};{z}".encode()
            changed += 1
        elif token == b"myCameraDistance":
            try:
                tokens[i + 1] = str(round(float(value) * CAMERA_DISTANCE, 4)).encode()
                changed += 1
            except ValueError:
                pass
    (MOD / "files" / "camerapresetsettings.juice").write_bytes(b"\0".join(tokens))
    print("camara 3a persona: valores escalados", changed)
    return {CAMERA: "files/camerapresetsettings.juice"}


def main() -> int:
    navi = A.skeleton((ORIG / NAVI_MMB).read_bytes())
    human = A.skeleton((ORIG / HUMAN_MMB).read_bytes())
    _ops, files, report = clip_ops_and_files(navi, human)
    files.update(hitbox_file(report["factor_cuerpo"]))
    files.update(camera_file(report["factor_cuerpo"]))
    spec = {
        "nota": "Jugador como soldado RDA: esqueleto y reflex humanos, clips del jugador con proporciones "
                "humanas, hueso de camara y mallas del soldado. Generado por tools/gen_jugador_rda.py",
        "patches": graph_patches() + head_patches(),
        "files": files,
    }
    equipment, gear_report = equipment_patches()
    spec["patches"] += equipment
    if "--navi" in sys.argv:   # rig y animsys Na'vi intactos
        spec["patches"] = [p for p in spec["patches"] if not p["asset"].endswith("p_body_01_m_rig.mgraphobject")
                           and p["asset"] != TP_ANIMSYS]
    if "--invisible" in sys.argv:   # cuerpo Na'vi invisible: solo cambia los shaders
        for p in spec["patches"]:
            if p["asset"].rsplit("/", 1)[-1] in ("p_body_01_f.mgraphobject", "p_body_01_m.mgraphobject"):
                p["ops"] = [rs("blue/shaders/px_character_skin_player.mshader", "blue/shaders/px_invisible.mshader"),
                            rs("blue/shaders/px_hair2_3color_tousle.mshader", "blue/shaders/px_invisible.mshader")]
    report.update(gear_report, cabezas=len(head_patches()))
    skip = set(sys.argv[sys.argv.index("--sin") + 1].split(",")) if "--sin" in sys.argv else set()
    if skip:   # variantes de prueba: quitar un bloque para localizar el que cuelga la carga
        def keep(patch: dict) -> bool:
            name = patch["asset"].rsplit("/", 1)[-1]
            if "animsys" in skip and patch["asset"] == TP_ANIMSYS:
                return False
            if "cabeza" in skip and name.startswith("p_head"):
                return False
            if "pelo" in skip and "_hair_" in name:
                return False
            if "equipo" in skip and "/gear/" in patch["asset"] and "_hair_" not in name \
                    and not name.startswith(("p_body", "p_head")):
                return False
            if "equipo_parcial" in skip and "/gear/" in patch["asset"] and not name.startswith(("p_body", "p_head"))                     and slot_of(name) not in ("hair", "upper", "lower"):
                return False
            if "cuerpo" in skip and name.startswith("p_body_01_") and "rig" not in name:
                return False
            return True
        spec["patches"] = [p for p in spec["patches"] if keep(p)]
        if "cuerpo_mat" in skip:   # deja la malla del cuerpo y quita shader/texturas
            for p in spec["patches"]:
                n = p["asset"].rsplit("/", 1)[-1]
                if n.startswith("p_body_01_") and "rig" not in n:
                    p["ops"] = [o for o in p["ops"] if not o["old"].endswith((".mshader", ".dds"))]
        rigs = [p for p in spec["patches"] if p["asset"].endswith("p_body_01_m_rig.mgraphobject")]
        if "cabeza" in skip and rigs:
            rig_ops = rigs[0]["ops"]
            rigs[0]["ops"] = [o for o in rig_ops if "head" not in o["new"].lower() and "rlcdc" not in o["new"]]
        if "reflex" in skip and rigs:
            rig = rigs[0]
            rig["ops"] = [o for o in rig["ops"] if "Human_Reflex" not in o["new"]]
        if "hitbox" in skip:
            files.pop(HITBOX, None)
        if "camara3" in skip:
            files.pop(CAMERA, None)
        if "clips" in skip:
            for key in [k for k in files if k.endswith(".anim")]:
                files.pop(key)
        report["sin"] = sorted(skip)
    (MOD / "mod.json").write_text(json.dumps(spec, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

