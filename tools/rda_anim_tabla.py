"""Tabla de equivalencias clip Navi (animsys del jugador) -> clip humano RDA (rda_animsystem) y ops para mods/rda_animsys.
Reglas: docs/jugador/rda-anim.md. Solo se usan rutas de clip YA registradas en el motor (los nombres nuevos cierran el juego).
Uso: python -I tools/rda_anim_tabla.py [--tramos 1,2,3,4] [--aplicar]   -> work/rda_anim_tabla.{csv,json}, work/rda_anim_destinos.txt
--aplicar escribe las ops en mods/rda_animsys/mod.json (tras las ops base, solo los tramos pedidos)."""
from __future__ import annotations
import csv, json, re, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from creationkit import bv2  # noqa: E402
import animclip as A  # noqa: E402

ORIG = ROOT / "work" / "originals"
PJ = "baked_animsys/blue/animation/player_third_person_animsystem.manimsysbin"
RD = "baked_animsys/blue/animation/rda_animsystem.manimsysbin"
RDA_DIR = ORIG / "blue" / "baked" / "snowdrop" / "animation"


def anim_strings(p):
    return [s for s in bv2.strings((ORIG / p).read_bytes()) if s.lower().endswith(".anim")]


PLAYER = anim_strings(PJ)
RDA = {}                      # base en minusculas -> ruta exacta de la cadena del animsys RDA
for s in anim_strings(RD):
    RDA.setdefault(s.lower().rsplit("/", 1)[-1][:-5], s)
VALID = set()                 # destinos que el lector de clips acepta (v17-19)
FORZAR = {"rda_un_st_cas_idle_01"}   # registrados en rda_animsystem aunque animclip no los parsea (sin duracion medida)
for b in RDA:
    f = RDA_DIR / (b + ".anim")
    if f.exists():
        try:
            A.parse(f.read_bytes())
            VALID.add(b)
        except Exception:
            pass
VALID |= {x for x in FORZAR if x in RDA}

N = {"ST": "rda_rif_st_cas_idle_01", "AL": "rda_rif_st_alert_01", "CR": "rda_rif_cr_com_idle_01",
     "AIM": "rda_rif_st_aim_01", "CRAIM": "rda_rif_cr_com_idle_aim_01", "UN": "rda_un_st_cas_idle_01"}
N["AIR"] = N["AL"]


def pick(*c):
    for x in c:
        if x and x in VALID:
            return x
    return None


def heading(b):
    m = re.search(r"_h(-?\d+)", b)
    return int(m.group(1)) if m else 0


def foot(b):
    return "lf" if "_lt_" in b or b.endswith("_lt") else ("rf" if "_rt_" in b or b.endswith("_rt") else "lf")


# Maestros de esqueleto: el animsys resuelve las pistas por defecto de cada clip contra el maestro; deben ser los humanos (los que usa rda_animsystem).
MASTER = {"player_third_person_skeleton_master": "vh_skelsuit_human_master_skeleton",
          "player_third_person_bindpose": "hmn_body_01_m", "p_body_01_m": "hmn_body_01_m"}


# Cadenas no-clip del animsys Na'vi que deben ser humanas: maestro de esqueleto (variante con mayusculas), solver IK, ragdoll y perfiles.
EXTRA = [
    ("blue/baked/snowdrop/animation/Player_Third_Person_Skeleton_Master.anim", "dlc3/baked/snowdrop/animation/vh_skelSuit_human_master_Skeleton.anim"),
    ("blue/baked/Animation/Rigs/Player/Third_Person/Player_BionIk_Solver_Rig.biksolver", "blue/baked/animation/rigs/human/human_bionik_solver_rig.biksolver"),
    ("blue/baked/animation/rigs/player/third_person/player_bionik_solver_rig.biksolver", "blue/baked/animation/rigs/human/human_bionik_solver_rig.biksolver"),
    ("blue/baked/Animation/Rigs/Player/Third_Person/Player_Third_Person_Ragdoll.mragdoll", "blue/baked/animation/rigs/human/human_ragdoll.mragdoll"),
    ("blue/animation/player_third_person_ragdoll_body_animation(1).partialragdollprofile", "blue/animation/human_ragdoll_rda_animation(1).partialragdollprofile"),
    ("blue/animation/player_third_person_ragdoll_body_ragdoll(1).partialragdollprofile", "blue/animation/human_ragdoll_rda_ragdoll(1).partialragdollprofile"),
    ("blue/animation/player_third_person_ragdoll_body_partial(1).partialragdollprofile", "blue/animation/human_ragdoll_rda_partial(1).partialragdollprofile"),
    ("blue/animation/player_third_person_ragdoll_player_fullmotors.partialragdollprofile", "blue/animation/human_ragdoll_rda_full_motor.partialragdollprofile"),
    ("blue/animation/player_third_person_ragdoll_body_death_partial.partialragdollprofile", "blue/animation/human_ragdoll_rda_partial_motor.partialragdollprofile"),
    ("blue/animation/player_third_person_ragdoll_kuru_loose(2).partialragdollprofile", "blue/animation/human_ragdoll_rda_zero_motor.partialragdollprofile"),
    ("blue/animation/player_third_person_ragdoll_kuru_animation(1).partialragdollprofile", "blue/animation/human_ragdoll_rda_zero_motor.partialragdollprofile"),
    ("blue/animation/player_third_person_ragdoll_body_partial_rider.partialragdollprofile", "blue/animation/human_ragdoll_rda_zero_motor.partialragdollprofile"),
    ("blue/animation/player_third_person_ragdoll_kuru_flight.partialragdollprofile", "blue/animation/human_ragdoll_rda_zero_motor.partialragdollprofile"),
    ("blue/animation/player_third_person_ragdoll_locomotion_kuru_partialragdoll.partialragdollprofile", "blue/animation/human_ragdoll_rda_zero_motor.partialragdollprofile"),
    ("blue/animation/player_third_person_ragdoll_tail.partialragdollprofile", "blue/animation/human_ragdoll_rda_zero_motor.partialragdollprofile"),
    ("blue/animation/player_third_person_ragdoll_player_paperdoll.partialragdollprofile", "blue/animation/human_ragdoll_rda_zero_motor.partialragdollprofile"),
    ("blue/animation/player_third_person_ragdoll_player_kuru_partialragdoll.partialragdollprofile", "blue/animation/human_ragdoll_rda_zero_motor.partialragdollprofile"),
    ("blue/animation/player_third_person_ragdoll_player_tail_partialragdoll.partialragdollprofile", "blue/animation/human_ragdoll_rda_zero_motor.partialragdollprofile"),
    ("CameraMarker", "Do_Not_Delete"),
    ("FlinchAngle", "StrafeAngle"),
    ("blue/animation/player_third_person_animsystem.manimsys", "blue/animation/rda_jugador_animsystem.manimsys"),
]


_MED = {}


def theta_navi(b):
    """Angulo de marcha (grados) de un clip Na'vi: atan2(desplazamiento lateral, avance) de la pelvis; None si no se puede medir."""
    if b not in _MED:
        import rda_anim_medidas as M
        m = M.medir(f"blue/baked/snowdrop/animation/{b}.anim")
        _MED[b] = m["theta"] if m and m["dist"] > 0.3 else None
    return _MED[b]


def vel_navi(b):
    import rda_anim_medidas as M
    m = M.medir(f"blue/baked/snowdrop/animation/{b}.anim")
    return m["vel"] if m and m["dist"] > 0.3 else None


def r_ok(a, rows, mot):
    """Un .anim solo se sustituye si es maestro/bindpose (familia 'maestro') o un clip de los motivos pedidos."""
    low = a.lower()
    return any(r["clip_navi"].lower() == low and (r["familia"] == "maestro" or r["motivo"] in mot) for r in rows) or low.endswith("skeleton_master.anim")


def classify(b):
    """b = clip en minusculas sin .anim -> (destino|None, familia, tramo, relleno, motivo). None = no tocar."""
    cr = bool(re.search(r"(^|_)cr(_|$)|crouch", b))
    fire = bool(re.search(r"_ar_|_stg_|assaultrifle|shotgun|heavymachinegun|_mg_", b))
    if "skeleton_master" in b or "bindpose" in b or b == "p_body_01_m" or b.startswith("pr_"):
        return None, "maestro", 4, False, "no se toca"
    if re.search(r"_mt_|_ban_|fly|bansheebow|2navi|rider_|dir_idle|tppp_mt|mount", b):
        return N["ST"], "montura/vuelo", 4, True, "sin equivalente"
    if b.startswith("navi_") or "tail" in b:
        return N["UN"], "parcial navi", 4, True, "parcial de cola"
    if re.search(r"swim|water", b):
        return N["UN"], "agua", 3, True, "sin equivalente"
    if re.search(r"dhr_|drown", b):
        return pick("rda_rif_st_status_disoriented_idle_01", N["ST"]), "ahogado", 3, True, "sin equivalente"
    if re.search(r"lift|brace", b):
        return N["AIR"], "lift/brace", 3, True, "sin equivalente"
    if "mantle_" in b:
        return N["AL"], "trepar", 4, True, "sin equivalente"
    if re.search(r"inter_|ldi_|lever|valve|wire|sabotage|harvest|lootpile|soothing|emote|meditation|fpp_|mq\d|cap_|point|ttw_|hack", b):
        return N["ST"], "interaccion", 4, True, "sin equivalente"
    if "hit_reaction" in b or "flinch" in b:
        h = heading(b)
        part = "head" if "head" in b else ("leg" if "leg" in b else "torso")
        if "knockback" in b:
            return pick("rda_rif_com_heavy_stagger_b_01", N["AL"]), "golpe", 3, False, "knockback"
        if "shock" in b:
            return pick("rda_rif_st_electrified_reaction_03", N["AL"]), "golpe", 3, False, "shock"
        if "onfire" in b:
            return pick("rda_rif_st_com_onfire_01", N["AL"]), "golpe", 3, False, "fuego"
        if re.search(r"cough|spore", b):
            return pick("rda_rif_st_status_poisoned_idle_01", N["AL"]), "golpe", 3, False, "veneno"
        side = "front" if abs(h) < 90 else "back"
        c = {"torso": f"rda_rif_st_com_flinch_{side}_chest_r_01", "head": f"rda_rif_st_com_flinch_{side}_head_r_01",
             "leg": f"rda_rif_st_com_flinch_{side}_leg_r_01"}[part]
        return pick(c, N["AL"]), "golpe", 3, False, "reaccion " + part
    if re.search(r"knockback|launch_bw|bounce", b):
        return pick("rda_rif_com_heavy_stagger_b_01", N["AL"]), "golpe", 3, False, "empuje"
    if re.search(r"launch_fw|flip|spin", b):
        return pick("rda_rif_com_heavy_stagger_f_01", N["AL"]), "golpe", 3, False, "empuje"
    if "shock" in b:
        return pick("rda_rif_st_electrified_reaction_03", N["AL"]), "golpe", 3, False, "shock"
    if "onfire" in b:
        return pick("rda_rif_st_com_onfire_01", N["AL"]), "golpe", 3, False, "fuego"
    if re.search(r"cough|sporeblast", b):
        return pick("rda_rif_st_status_poisoned_idle_01", N["AL"]), "golpe", 3, False, "veneno"
    if re.search(r"melee|berserk|knife|punch|kick|stomp|kneethrust", b):
        return N["AL"], "mele", 4, True, "sin equivalente"
    if re.search(r"(^|_)thr_|throw", b) and "throw_away" not in b:
        return pick("rda_grenade_st_start", N["AL"]), "granada", 2, False, "lanzar"
    if "pdp_thr" in b:
        return pick("rda_grenade_st_idle", N["AL"]), "granada", 2, False, "granada reposo"
    rl = bool(re.search(r"_rl_|rocketlauncher", b))
    if rl or fire:
        w = "rpg" if rl else "rif"
        if re.search(r"fire|singleshot|auto|recoil", b):
            if rl:
                c = ["rda_rpg_st_com_recoil_kickback_01"]
            else:
                c = (["rda_rif_st_com_recoil_burst_01"] if "auto" in b else
                     (["rda_rif_st_com_recoil_noise_01"] if "alert" in b else [])) + ["rda_rif_st_com_recoil_kickback_01"]
            return pick(*c, N["AIM"]), "disparo", 2, False, "retroceso"
        if re.search(r"reload|ammoswap|chamber", b):
            return pick(f"rda_{w}_cr_com_idle_aim_reload_01" if cr else f"rda_{w}_st_alert_idle_aim_reload_01",
                        N["CRAIM"] if cr else N["AIM"]), "recarga", 2, False, "recarga"
        if re.search(r"aim|zoom|shoulderswap", b):
            return (N["CRAIM"] if cr else pick(f"rda_{w}_st_com_idle_01", N["AIM"])), "apuntar", 2, False, "apuntar"
        if re.search(r"jog|run|walk|sprint", b):
            return pick(f"rda_{w}_st_alert_jog_01", N["AL"]), "locomocion arma", 2, False, "jog con arma"
        if "fidget" in b:
            k = re.search(r"fidget_0?(\d)", b)
            i = int(k.group(1)) if k else 1
            if cr:
                return N["CR"], "fidget", 2, False, "fidget agachado"
            nm = ["checkgun_01", "checkgun_02", "stretch_01", "sigh_01"][(i - 1) % 4]
            return pick(f"rda_{w}_st_cas_idle_breaker_{nm}", f"rda_{w}_st_cas_idle_breaker_01", N["ST"]), "fidget", 2, False, "fidget"
        if re.search(r"equip|stow|settle|discard|pickup", b):
            return (N["CR"] if cr else N["AL"]), "equipar", 2, True, "sin equivalente"
        if "alert" in b:
            return (N["CR"] if cr else pick("rda_rif_st_alert_01" if w == "rif" else f"rda_{w}_st_alert_idle_01", N["AL"])), "reposo arma", 2, False, "reposo alerta"
        return (N["CR"] if cr else pick(f"rda_{w}_st_cas_idle_01", N["ST"])), "reposo arma", 2, False, "reposo arma"
    if re.search(r"bow|sling|_spr_|multi|(^|_)tt_|hvybow|shortbow", b):
        if re.search(r"aim|pull|hold|release|zoom|exhaust|recovery|chamber|fire|cancel|reload|ammoswap", b):
            return (N["CRAIM"] if cr else N["AIM"]), "arco", 2, True, "sin equivalente (arco)"
        return (N["CR"] if cr else (N["AL"] if "alert" in b else N["ST"])), "arco", 2, True, "sin equivalente (arco)"
    if "unarmed" in b:
        return (N["CR"] if cr else N["UN"]), "desarmado", 1, True, "desarmado"
    if "land" in b:
        return pick("rda_rif_cr_com_idle_to_st_com_idle" if ("hard" in b or "roll" in b) else "rda_rif_st_com_settle_light_01", N["AIR"]), "aterrizaje", 3, False, "aterrizaje"
    if re.search(r"jump|fall|airboost|walljump|charge|idle_air", b):
        if re.search(r"moving_jump_charge", b):                       # cargar en movimiento: sin postura agachada
            return N["AL"], "salto/caida", 3, False, "carga en movimiento"
        if re.search(r"jump_charge(_|\d|$)", b):                      # cargar el salto parado: sentadilla (no 'charged', que es despegue)
            return pick("rda_rif_cr_com_idle_01", N["AIR"]), "salto/caida", 3, False, "carga (agachado)"
        return pick("rda_rif_st_alert_01", N["AIR"]), "salto/caida", 3, False, "despegue/aire (de pie)"
    if "slide" in b:
        return N["CR"], "deslizar", 3, True, "sin equivalente"
    if "dodge" in b:
        return pick("rda_rif_st_com_strafedodge_right_01" if "right" in b else "rda_rif_st_com_strafedodge_bw_01", N["AL"]), "esquiva", 3, False, "esquiva"
    if cr:
        if "turn_360_left_45" in b:
            return pick("rda_rif_st_crouchturn_-45_01", N["CR"]), "giro agachado", 1, False, "giro"
        if "turn_360_left_90" in b:
            return pick("rda_rif_st_crouchturn_-90_01", N["CR"]), "giro agachado", 1, False, "giro"
        if "crouch_transitions" in b:
            return pick("rda_rif_cr_com_idle_to_st_com_idle", N["CR"]), "agachado", 1, False, "transicion"
        if re.search(r"(^|_)start", b):                                   # arranque agachado: transicion a de pie
            return pick("rda_un_st_cas_walk_01", N["CR"]), "agachado", 1, False, "arranque agachado (clip de pie)"
        if re.search(r"(^|_)stop", b):
            return N["CR"], "agachado", 1, False, "parada agachada"
        if re.search(r"walk|fwd|bwd|strafe|jog|run", b):    # no hay marcha agachada humana: las piernas usan los clips de pie
            if re.search(r"bwd|_bw", b):
                return pick("rda_rif_st_com_strafe_bw_01", N["ST"]), "agachado", 1, False, "marcha agachada (clip de pie)"
            if "left" in b or "_lt_h-90" in b:
                return pick("rda_rif_st_com_strafe_right_01", N["ST"]), "agachado", 1, False, "marcha agachada (clip de pie)"
            if "right" in b or "_rt_h90" in b:
                return pick("rda_rif_st_com_strafe_left_01", N["ST"]), "agachado", 1, False, "marcha agachada (clip de pie)"
            return pick("rda_un_st_cas_walk_01", N["ST"]), "agachado", 1, False, "marcha agachada (clip de pie)"
        return N["CR"], "agachado", 1, True, "sin marcha agachado"
    h = heading(b)
    f = foot(b)
    bwd = bool(re.search(r"bwd|bw\d|_bw_|back", b))
    k = re.search(r"(walk|jog|sprint)_start", b) or re.search(r"start_(sprint)", b)
    if k:                                                                 # arranque: juego sin arma de la MISMA marcha que su bucle
        if k.group(1) == "walk":
            hh = {0: "0", 90: "-90", 270: "-90", -90: "90", -270: "90"}.get(h)       # Na'vi +h = izquierda; RDA lf_90 = derecha
            if hh is None:
                hh = "180" if f == "lf" else "-180"
            ff = "lf" if hh in ("90", "180") else ("rf" if hh in ("-90", "-180") else f)
            c = f"rda_un_st_cas_idle_to_walk_{ff}_{hh}_01"
        else:
            c = {0: f"rda_un_st_cas_idle_to_jog_fw_{f}", 90: "rda_un_st_cas_idle_to_jog_l90_rf", 270: "rda_un_st_cas_idle_to_jog_l90_rf",
                 -90: "rda_un_st_cas_idle_to_jog_r90_lf", -270: "rda_un_st_cas_idle_to_jog_r90_lf"}.get(h)
            if c is None:
                c = "rda_un_st_cas_idle_to_jog_l180_rf" if h > 0 else "rda_un_st_cas_idle_to_jog_r180_lf"
        return pick(c, N["ST"]), "arranque", 1, False, f"arranque {k.group(1)} h{h}"
    k = re.search(r"(walk|jog|sprint)_stop", b)
    if k:                                                                 # parada: juego sin arma de la misma marcha
        base = "walk" if k.group(1) == "walk" else "jog"
        return pick(f"rda_un_st_cas_{base}_to_idle_{f}_max_01", N["ST"]), "parada", 1, False, f"parada {base}"
    if "turn_360" in b:                                                   # giro parado
        m = re.search(r"(\d+)", b.split("turn_360")[1])
        ang = int(m.group(1)) if m else 90
        ang = min((45, 90, 180), key=lambda x: abs(x - ang))
        return pick(f"rda_un_st_cas_idleturn_{'l' if 'left' in b else 'r'}{ang}_01", N["ST"]), "giro", 1, False, "giro parado"
    if re.search(r"quickturn|loping_switch_r|turn_360", b):
        m = re.search(r"loping_switch_r(\d+)", b)
        if m and int(m.group(1)) == 0:
            return pick("rda_rif_st_com_run_01", N["AL"]), "giro", 1, False, "cambio de pie sin giro"
        if m:
            d = {45: 45, 90: 90, 110: 135, 180: 180}.get(int(m.group(1)), 90)
            return pick(f"rda_rif_st_com_run_planted_turn_lf_{d}_01", N["AL"]), "giro", 1, False, "giro corriendo"
        if h == 0:
            return pick("rda_rif_st_com_run_01", N["AL"]), "giro", 1, False, "sin giro"
        d = abs(h) if abs(h) in (45, 135, 180) else 90
        return pick(f"rda_rif_st_com_run_planted_turn_lf_{'-' if h < 0 else ''}{d}_01", f"rda_rif_st_com_run_planted_turn_lf_{d}_01", N["AL"]), "giro", 1, False, "giro rapido"
    if re.search(r"runstrafe_switch|strafe_switch", b):
        d = "bw" if "b180" in b else ("left" if "l90" in b else ("right" if "r90" in b else "fw"))
        return pick(f"rda_rif_st_com_strafe_{d}_01", N["ST"]), "lateral", 1, False, "cambio lateral"
    if "_add" in b and "sprint" in b:
        return pick("rda_un_st_com_sprint_01", N["ST"]), "aditivo", 1, False, "aditivo -> bucle de sprint"
    if re.search(r"walk|jog|sprint|runstrafe|loping", b) and not re.search(r"start|stop|quickturn|turn|land|jump|fall|pose|_add", b):
        th, vel = theta_navi(b), vel_navi(b)
        if "strafe" in b:                                                 # modo strafe (apuntando): direccion medida, clips con arma
            if th is not None and abs(th) > 135:
                d = "rda_rif_st_com_strafe_bw_01"
            elif th is not None and abs(th) > 45:
                d = "rda_rif_st_com_strafe_right_01" if th > 0 else "rda_rif_st_com_strafe_left_01"
            else:
                d = "rda_rif_st_com_strafe_fw_01"
            return pick(d, N["ST"]), "direccional", 1, False, f"strafe theta {th}"
        if re.search(r"bwd|_bw\d|bw180", b):
            return pick("rda_rif_st_com_strafe_bw_01", N["ST"]), "atras", 1, False, "atras"
        if vel is None:
            vel = 8 if "sprint" in b else (5 if "loping" in b else (3 if "jog" in b else 1.5))
        gait = "walk" if vel < 1.8 else ("jog" if vel < 3.5 else ("run" if vel < 6.5 else "sprint"))
        d = {"walk": "rda_un_st_cas_walk_01", "jog": "rda_un_st_cas_jog_01", "run": "rda_un_st_com_run_01", "sprint": "rda_un_st_com_sprint_01"}[gait]
        return pick(d, N["ST"]), "andar" if gait == "walk" else ("esprintar" if gait == "sprint" else "correr"), 1, False, f"{gait} vel {vel:.1f}"
    if re.search(r"casual_2_alert", b):
        return pick("rda_rif_st_idle_to_idle_alert_01", N["ST"]), "postura", 1, False, "cambio postura"
    if "alert" in b:
        return N["AL"], "reposo", 1, False, "alerta"
    if re.search(r"idle|casual|stance", b):
        return N["ST"], "reposo", 1, False, "reposo sin arma"
    if re.search(r"pdp_(lmg|scr)|machinegun", b):
        return N["ST"], "pdp", 4, True, "pose de arma"
    if "pdp_" in b:
        return (N["UN"] if re.search(r"un|solek", b) else N["ST"]), "pdp", 4, True, "pdp"
    return N["ST"], "otros", 4, True, "sin regla"


def main():
    tramos = {1, 2, 3, 4}
    if "--tramos" in sys.argv:
        tramos = {int(x) for x in sys.argv[sys.argv.index("--tramos") + 1].split(",")}
    rows, seen = [], set()
    for path in sorted(PLAYER, key=str.lower):
        low = path.lower()
        if path in seen:
            continue
        seen.add(path)
        b = low.rsplit("/", 1)[-1][:-5]
        if b in MASTER:
            rows.append({"clip_navi": path, "familia": "maestro", "tramo": 0, "clip_rda": RDA[MASTER[b]],
                         "relleno": "no", "motivo": "maestro de esqueleto humano"})
            continue
        dest, fam, tr, fill, why = classify(b)
        if dest is not None and dest not in VALID:
            raise SystemExit("destino invalido " + str(dest) + " para " + b)
        rows.append({"clip_navi": path, "familia": fam, "tramo": tr, "clip_rda": RDA[dest] if dest else "",
                     "relleno": "si" if fill else "no", "motivo": why})
    (ROOT / "work").mkdir(exist_ok=True)
    json.dump(rows, open(ROOT / "work" / "rda_anim_tabla.json", "w", encoding="utf8"), ensure_ascii=False, indent=0)
    with open(ROOT / "work" / "rda_anim_tabla.csv", "w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    dests = sorted({r["clip_rda"] for r in rows if r["clip_rda"]})
    (ROOT / "work" / "rda_anim_destinos.txt").write_text("\n".join(dests) + "\n", encoding="utf8")
    c = Counter((r["tramo"], r["relleno"]) for r in rows)
    print("clips", len(rows), "destinos distintos", len(dests), "(tramo, relleno):", dict(sorted(c.items())))
    print("destinos validos", len(VALID), "de", len(RDA))
    if "--aplicar" in sys.argv:
        p = ROOT / "mods" / "rda_animsys" / "mod.json"
        m = json.loads(p.read_text(encoding="utf8"))
        anim = [x for x in m["patches"] if x.get("to", "").endswith("rda_jugador_animsystem.manimsysbin")][0]
        if "--sin-clips" in sys.argv:        # V1: clips tpp originales (la DLL los cambia en memoria a version humana); solo maestro/solver/ragdoll/variables
            vistos, ops1 = set(), []
            mot = set(sys.argv[sys.argv.index("--motivos") + 1].split(",")) if "--motivos" in sys.argv else set()
            cr = lambda p: re.search(r"(^|_)cr(_|$)", p.lower().rsplit("/", 1)[-1])
            pares = list(EXTRA) + [(r["clip_navi"], r["clip_rda"]) for r in rows if r["clip_rda"] and
                                   (r["familia"] == "maestro" or (r["motivo"] in mot and not cr(r["clip_navi"])))]
            for a, b2 in pares:                                    # replace_string ignora mayusculas: una sola op por cadena
                if (not a.lower().endswith(".anim") or r_ok(a, rows, mot)) and a.lower() not in vistos:
                    vistos.add(a.lower()); ops1.append({"op": "replace_string", "old": a, "new": b2})
            anim["ops"] = ops1
            p.write_text(json.dumps(m, indent=1), encoding="utf8")
            print("V1: ops sin clips:", len(anim["ops"]))
            return
        base = [{"op": "replace_string", "old": a, "new": b2} for a, b2 in EXTRA]
        anim["ops"] = base + [{"op": "replace_string", "old": r["clip_navi"], "new": r["clip_rda"]}
                              for r in rows if r["clip_rda"] and (r["tramo"] in tramos or r["tramo"] == 0)]
        seen2, uniq = set(), []
        for o in anim["ops"]:
            if o["old"].lower() not in seen2:
                seen2.add(o["old"].lower())
                uniq.append(o)
        anim["ops"] = uniq
        p.write_text(json.dumps(m, indent=1), encoding="utf8")
        print("ops de clip escritas:", len(anim["ops"]) - len(base), "tramos", sorted(tramos))


if __name__ == "__main__":
    main()
