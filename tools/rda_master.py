"""Maestro de esqueleto humano con la mano RDA completa: los huesos que el Na'vi no tiene (anular y base del pulgar) no tienen pista en los clips
Na'vi y toman su pose del maestro `vh_skelSuit_human_master_Skeleton.anim` (rectos). Aqui se reescriben sus rotaciones CONSTANTES con la mano de
agarre de Dunia (idle stdissue aimmid, retarget `arriba`), la misma que escribe el motor en el resto de dedos. Salida: mods/rda_animsys/files/vh_master.anim + entrada `files` en mod.json (override por ruta)."""
from __future__ import annotations
import json, re, struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import animclip as A  # noqa: E402
import rda_manos as H  # noqa: E402
import dunia_retarget as DR  # noqa: E402
RUTA = "dlc3/baked/snowdrop/animation/vh_skelSuit_human_master_Skeleton.anim"
SRC = ROOT / "work" / "originals" / RUTA
POSE_MANO = ("idle/corp_idle_+000_lowbody_stdissue_safe.mab", "idle/corp_idle_+000_upbody_aimmid_stdissue.mab")
NUEVOS = re.compile(r"^[LR]_(fingerThumbBase_01|fingerRingBase_01|fingerRing_0[1-3])(_pilot)?$")


def main() -> None:
    clip = A.parse(SRC.read_bytes()); p = clip.parts[0]; n = H.rot_n(clip)
    fu = DR.fuente(*POSE_MANO, "arriba"); nom = fu["nombres"]
    hechos = 0
    for name, t in zip(p.names, p.rot):
        if not NUEVOS.match(name) or t.kind != "const":
            continue
        base = name.replace("_pilot", "")
        if base not in nom:
            continue
        q = fu["rot"][nom.index(base)][0]
        if "--prueba" in sys.argv: q = (0.7071068, 0.0, 0.0, 0.7071068)   # prueba: dedos nuevos a 90 grados (si el maestro se lee, se vera)
        struct.pack_into(f"<{n}f", clip.data, t.offset, *q[:n]); hechos += 1
    out = ROOT / "mods" / "rda_animsys" / "files"; out.mkdir(parents=True, exist_ok=True)
    (out / "vh_master.anim").write_bytes(bytes(clip.data))
    mj = ROOT / "mods" / "rda_animsys" / "mod.json"; m = json.loads(mj.read_text(encoding="utf8"))
    m.setdefault("files", {})[RUTA] = "files/vh_master.anim"
    mj.write_text(json.dumps(m, indent=1), encoding="utf8")
    print(f"maestro humano: {hechos} rotaciones de mano ajustadas; {len(clip.data)} B (original {SRC.stat().st_size})")


if __name__ == "__main__":
    main()
