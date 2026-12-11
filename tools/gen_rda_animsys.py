"""Fase 2 de rda_animsys: convierte los clips `tpp*` del animsys del jugador a proporciones humanas (Retargeter de
gen_jugador_rda.py) y los guarda con nombre nuevo `rdj_<clip>.anim`; añade al parche del animsys copiado una sustitución de ruta
por clip. No toca los clips originales (el Na'vi sigue igual). Uso: python -I tools/gen_rda_animsys.py"""
from __future__ import annotations
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import animclip as A  # noqa: E402
from creationkit import bv2  # noqa: E402
import gen_jugador_rda as G  # noqa: E402
import rda_manos as H  # noqa: E402
MAESTROS = {"player_third_person_skeleton_master.anim", "player_third_person_bindpose.anim", "p_body_01_m.anim"}

MOD = ROOT / "mods" / "rda_animsys"
OUT = MOD / "files" / "anim"

# nombres que el motor registra con otras mayusculas que el animsys (su busqueda distingue)
REGISTRADOS = {"tpp_st_idle_01.anim": "TPP_ST_Idle_01.anim"}


def main() -> None:
    """Escribe work/rda_clips_humanos.bin: por clip del animsys del jugador, su ruta exacta (clave del registro del motor), el
    desplazamiento del bloque ACL y el .anim convertido a proporciones humanas. Lo consumen frida_vivo.js (clipswap) y la DLL."""
    import struct
    nums = [a for a in sys.argv[1:] if a.isdigit()]; limite = int(nums[0]) if nums else 0
    manos, maestros = "--manos" in sys.argv, "--maestros" in sys.argv
    arma = float(sys.argv[sys.argv.index("--arma") + 1]) if "--arma" in sys.argv else None
    poses = {f: H.pose(c) for f, c in H.POSES.items()} if manos else None
    navi, human = A.skeleton((G.ORIG / G.NAVI_MMB).read_bytes()), A.skeleton((G.ORIG / G.HUMAN_MMB).read_bytes())
    rt = G.Retargeter(navi, human)
    strings = bv2.strings((G.ORIG / G.TP_ANIMSYS).read_bytes())
    shared = {s.lower() for s in bv2.strings((G.ORIG / G.ASH_ANIMSYS).read_bytes()) if s.lower().endswith(".anim")}
    rep = {"ok": 0, "otro_rig": 0, "falta": 0, "compartido": 0, "error": 0, "dedos": {}}
    blob, seen = bytearray(), set()
    for path in sorted({s for s in strings if s.lower().endswith(".anim")}, key=str.lower):
        low = path.lower(); base = low.rsplit("/", 1)[-1]
        if not low.startswith(G.CLIPS) or not (base.startswith("tpp") or (maestros and base in MAESTROS)) or low in seen: continue
        seen.add(low)
        if limite and rep["ok"] >= limite: break
        if low in shared: rep["compartido"] += 1; continue
        src = G.ORIG / G.CLIPS / base
        if not src.exists(): rep["falta"] += 1; continue
        try: clip = A.parse(src.read_bytes())
        except A.AnimError: rep["error"] += 1; continue
        if not rt.is_navi(clip): rep["otro_rig"] += 1; continue
        rt.apply(clip); rep["ok"] += 1
        if arma:
            for nm, t in zip(clip.parts[0].names, clip.parts[0].tra):
                if nm == "C_weaponMain": rt._scale(clip, t, arma / rt.k)
        if manos:
            for k2, v in H.aplicar(clip, base, poses).items(): rep["dedos"][k2] = rep["dedos"].get(k2, 0) + v
        pb = (path[:-len(base)] + REGISTRADOS.get(base, path[-len(base):])).encode("latin-1"); data = bytes(clip.data)
        blob += struct.pack("<H", len(pb)) + pb + struct.pack("<II", clip.parts[0].acl, len(data)) + data
    (ROOT / "work" / "rda_clips_humanos.bin").write_bytes(b"RDAC" + struct.pack("<I", rep["ok"]) + bytes(blob))
    rep["bytes"] = len(blob); rep["factor_cuerpo"] = round(rt.k, 4)
    print(json.dumps(rep))

if __name__ == "__main__":
    main()
