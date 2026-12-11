"""Comparacion con la partida: graba la ventana del juego y repite en el motor, con las mismas matrices y teclas que leyo la DLL, cada instante."""
from __future__ import annotations
import json, subprocess, sys
import numpy as np
import juego, motor, vivo

GRAB = motor.ROOT / "work" / "comparar"
CAPTURA = motor.ROOT / "work" / "rda_entrada.rde.cap2"
REG = np.dtype([("m", "<f4", (4, 4)), ("teclas", "<u4"), ("dt", "<f4"), ("t", "<f8")])
PREVIO = 3.0                              # s de entrada anteriores al primer fotograma, para que el motor llegue al mismo estado
_proceso = None
_fotos: list = []


def grabar(segundos: float) -> None:
    global _proceso
    if _proceso and _proceso.poll() is None: return
    GRAB.mkdir(parents=True, exist_ok=True); (GRAB / "horas.txt").unlink(missing_ok=True)
    _proceso = subprocess.Popen([sys.executable, "-I", str(motor.ROOT / "tools" / "grabar.py"), str(min(max(segundos, 5), 90)), "10", str(GRAB)])


def preparar() -> bytes:
    """Repite en el motor lo grabado; -> JSON {n, estado} o {grabando} o {error}."""
    if _proceso and _proceso.poll() is None: return json.dumps({"grabando": True}).encode()
    if not (GRAB / "horas.txt").exists(): return json.dumps({"error": "no hay grabacion"}).encode()
    horas = [float(x) for x in (GRAB / "horas.txt").read_text().split()]
    if not horas: return json.dumps({"error": "la grabacion no tiene fotogramas: el juego no llego a tener el foco"}).encode()
    d = CAPTURA.read_bytes() if CAPTURA.exists() else b""
    r = np.frombuffer(d, REG, count=len(d) // REG.itemsize)
    r = r[(r["t"] >= horas[0] - PREVIO) & (r["t"] <= horas[-1] + 0.5)]
    if len(r) < 20: return json.dumps({"error": "la DLL no registro entrada en ese tramo (modo RDA y juego en primer plano)"}).encode()
    s = vivo.sesion(); fotos: list = []; k = 0; ant = None; f = None
    try:
        for x in r:
            m, dt = x["m"], float(x["dt"]); pos = m[3, :3].astype(float)
            v = (pos - ant) / max(dt, 1e-3) if ant is not None else np.zeros(3); ant = pos
            f = s.paso_matriz(m, int(x["teclas"]), dt, (float(v @ m[0, :3]), float(v @ m[2, :3])), (pos[0], 0.0, pos[2]))
            while k < len(horas) and x["t"] >= horas[k]: fotos.append((k, f)); k += 1
    finally:
        s.cerrar()
    _fotos[:] = fotos
    return json.dumps({"n": len(fotos)}).encode()


def foto(i: int) -> bytes:
    return (GRAB / f"f{_fotos[i][0]:04d}.jpg").read_bytes()


def pose(i: int) -> bytes:
    return juego.empaquetar(_fotos[i][1])
