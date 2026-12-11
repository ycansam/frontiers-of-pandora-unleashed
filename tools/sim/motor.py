"""Compila tools/sim/nucleo.c (que incluye el nucleo real de la DLL, sin tocarlo) y lo ejecuta sobre una secuencia de entradas.
RDA_SALIDA=<carpeta> usa los flujos de esa carpeta; RDA_NUCLEO=<rda_motor_core.c> compila otro nucleo (para comparar antes/despues)."""
from __future__ import annotations
import os, struct, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from motor_sim import gcc  # noqa: E402
OBRA = ROOT / "work" / "sim"; FLUJOS = Path(os.environ.get("RDA_SALIDA") or ROOT / "work") / "rda_motor_flujos.bin"
NUCLEO = os.environ.get("RDA_NUCLEO"); EXE = OBRA / ("nucleo_otro.exe" if NUCLEO else "nucleo.exe")
FUENTES = [ROOT / "tools" / "sim" / "nucleo.c", Path(NUCLEO) if NUCLEO else ROOT / "runtime" / "dll" / "rda_motor_core.c", ROOT / "runtime" / "dll" / "rda_motor_guion.c",
           ROOT / "runtime" / "dll" / "rda_motor_ik.c", ROOT / "runtime" / "dll" / "rda_motor_ik_tabla.h"]
ESTADOS = ["REPOSO", "ARRANQUE", "LOCO", "PARADA", "GIRO", "ANTIC", "AIRE", "ATERR", "CAMBIO"]


def compilar() -> None:
    """Recompila solo si cambia alguna fuente (un cambio en el nucleo entra en la siguiente simulacion)."""
    OBRA.mkdir(parents=True, exist_ok=True)
    if not NUCLEO and not os.environ.get("RDA_CFLAGS") and EXE.exists() and EXE.stat().st_mtime > max(f.stat().st_mtime for f in FUENTES): return
    extra = [f'-DMC_NUCLEO="{FUENTES[1].resolve().as_posix()}"'] if NUCLEO else []
    extra += os.environ.get("RDA_CFLAGS", "").split()
    r = subprocess.run([gcc(), "-O2", *extra, "-o", str(EXE), str(FUENTES[0]), "-lm"], capture_output=True, text=True)
    if r.returncode: raise RuntimeError("fallo al compilar el nucleo:\n" + r.stderr)


def ejecutar(entradas, arma: int = 1) -> dict:
    """entradas: array n x 7 (v, aire, sube, apuntar, pitch, angulo, giro), n x 8 (mas dt) o None = guion de la DLL."""
    compilar()
    with tempfile.TemporaryDirectory(dir=OBRA) as tmp:
        fe = "-"
        if entradas is not None:
            fe = os.path.join(tmp, "entradas.bin"); a = np.asarray(entradas, "<f4")
            Path(fe).write_bytes(struct.pack("<I", len(a)) + a.tobytes())
        fs = os.path.join(tmp, "salida.bin")
        r = subprocess.run([str(EXE), str(FLUJOS), fe, fs, str(arma)], capture_output=True, text=True)
        if r.returncode: raise RuntimeError("fallo del nucleo: " + r.stderr)
        d = Path(fs).read_bytes()
    nh, n = struct.unpack_from("<II", d, 0)
    nombres = [d[8 + 40 * i:48 + 40 * i].split(b"\0")[0].decode() for i in range(nh)]
    p = 8 + 40 * nh; nf = struct.unpack_from("<I", d, p)[0]; p += 4
    flujos = [d[p + 48 * i:p + 48 * i + 48].split(b"\0")[0].decode() for i in range(nf)]; p += 48 * nf
    mez = np.dtype([("fl", "<i4"), ("u", "<f4"), ("w", "<f4"), ("solo", "<i4")])
    tipo = np.dtype([("est", "<i4"), ("var", "<i4"), ("t", "<f4"), ("t_idle", "<f4"), ("fase", "<f4"), ("fund", "<f4"), ("ent", "<f4", 7), ("pose", "<f4", nh * 4 + 3),
                     ("wp", "<f4"), ("nm", "<i4"), ("mezcla", mez, 32)])
    A = np.frombuffer(d, dtype=tipo, count=n, offset=p)
    return {"nombres": nombres, "est": A["est"], "var": A["var"], "t": A["t"], "t_idle": A["t_idle"], "fase": A["fase"], "fund": A["fund"], "ent": A["ent"],
            "q": A["pose"][:, :nh * 4].reshape(n, nh, 4), "pelvis": A["pose"][:, nh * 4:], "wp": A["wp"],
            "mezcla": [[(flujos[m["fl"]], float(m["u"]), float(m["w"]), ("all", "low", "up")[m["solo"]]) for m in A["mezcla"][k][:A["nm"][k]]] for k in range(n)]}
