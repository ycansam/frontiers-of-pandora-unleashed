"""Cadena completa del animsys del jugador RDA: tabla de clips -> kit build -> retarget del esqueleto -> duraciones de animDatas -> kit install.
Uso: python -I tools/rda_anim_build.py   (cierra el juego antes; despues arrancarlo)."""
import subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
V1 = "--v1" in sys.argv       # clips tpp originales + cambio humano en memoria (DLL clips_humanos); sin ajustes de animDatas
pasos = ([["tools/rda_anim_tabla.py", "--aplicar", "--sin-clips", "--motivos", "reposo sin arma,fidget,reposo arma"], ["tools/kit.py", "build", "rda_animsys"], ["tools/retarget_animsys.py"]] + [["tools/rda_animdatas.py", "parchear"]] + ([["tools/rda_animdatas.py", "escalar"]] if "--escalar-datos" in sys.argv else []) + [["tools/rda_master.py"], ["tools/kit.py", "install", "rda_animsys"]] if V1 else
         [["tools/rda_anim_tabla.py", "--aplicar"], ["tools/kit.py", "build", "rda_animsys"], ["tools/retarget_animsys.py"],
          ["tools/rda_animdatas.py", "parchear"], ["tools/kit.py", "install", "rda_animsys"]])
for cmd in pasos:
    print(">>", " ".join(cmd))
    r = subprocess.run([sys.executable, "-I", *cmd], cwd=R)
    if r.returncode:
        raise SystemExit(f"fallo en {cmd[0]}")
