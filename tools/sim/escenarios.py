"""Secuencias de entrada (60 Hz) de cada estado probado. Columnas: v, aire, sube, apuntar, pitch, angulo, giro."""
from __future__ import annotations
import numpy as np
HZ = 60
ESTABLE_DESDE = 3.0                      # s: a partir de aqui el estado sostenido se considera asentado
# nombre -> (v, apuntar, angulo)
SOSTENIDOS = {"quieto": (0.0, 0, 0), "andar": (1.5, 0, 0), "correr": (4.0, 0, 0), "esprintar": (7.0, 0, 0), "apuntar": (0.0, 1, 0),
              "strafe_90": (1.5, 1, 90), "strafe_-90": (1.5, 1, -90), "strafe_180": (1.5, 1, 180), "manual": (1.5, 0, 0)}
BASICOS = ["quieto", "andar", "correr", "esprintar", "apuntar", "strafe_90", "strafe_-90", "strafe_180", "salto", "giro", "ciclo", "manual"]
BRUSCOS = ["brusco_0a5", "paso_ang_45", "dip_v_0.15s", "aim_toggle_corriendo", "aire_falso_0.1s", "apice_sube_flicker"]
CRUCE = "cruce_180"                      # sin clip de cruce valido: no tiene referencia original
NOMBRES = BASICOS + BRUSCOS + [CRUCE]


def _brusco(nombre):
    """Entradas a 60 Hz de las pruebas bruscas; la orden brusca empieza en t=3 s (brusco_0a5: t=1 s)."""
    n = int(5.0 * HZ); a = np.zeros((n, 7), np.float32); t = np.arange(n) / HZ
    if nombre == "brusco_0a5": a[:, 0] = 5.0 * np.clip((t - 1.0) / 0.28, 0, 1); return a
    a[:, 0] = 4.0 * np.clip((t - 0.5) / 0.3, 0, 1)
    en = lambda d, h: (t >= d - 1e-6) & (t < h - 1e-6)
    if nombre == "paso_ang_45": a[t >= 3.0, 5] = 45
    elif nombre == "dip_v_0.15s": a[en(3.0, 3.15), 0] = 0
    elif nombre == "aim_toggle_corriendo": a[en(3.0, 4.0), 3] = 1
    elif nombre == "aire_falso_0.1s": a[en(3.0, 3.1), 1] = 1
    elif nombre == "apice_sube_flicker":
        a[en(3.0, 4.0), 1] = 1; a[en(3.0, 3.45), 2] = 1
        for k in range(4): a[en(3.5 + 0.1 * k, 3.55 + 0.1 * k), 2] = 1
    elif nombre == CRUCE:
        a[:, 5] = 180; a[en(3.0, 3.15), 5] = -160; a[t >= 3.15, 5] = -180
    return a


def entradas(nombre: str, v=None, pitch=None, angulo=None, apuntar=None):
    """-> array n x 7, o None para "ciclo" (guion de rda_motor_guion.c). v/pitch/angulo/apuntar sustituyen el valor sostenido."""
    if nombre == "ciclo": return None
    if nombre in BRUSCOS or nombre == CRUCE: return _brusco(nombre)
    if nombre in ("salto", "giro"):
        a = np.zeros((int(4.0 * HZ), 7), np.float32)
        a[:, 0] = v or 0.0; a[:, 3] = apuntar or 0
        if nombre == "salto":
            a[60:132, 1] = 1; a[60:90, 2] = 1
        else:
            a[60:120, 6] = 1.5
        return a
    v0, ap0, ang0 = SOSTENIDOS[nombre]
    v0 = v0 if v is None else v; ap0 = ap0 if apuntar is None else apuntar; ang0 = ang0 if angulo is None else angulo
    dur = 9.0 if nombre == "apuntar" else 7.0; n = int(dur * HZ); a = np.zeros((n, 7), np.float32); t = np.arange(n) / HZ
    a[:, 0] = v0 * np.clip((t - 0.5) / 0.3, 0, 1)            # medio segundo quieto y rampa de arranque
    a[:, 3] = np.where(t >= 0.5, ap0, 0); a[:, 5] = ang0
    if pitch is not None: a[:, 4] = pitch
    elif nombre == "apuntar": a[:, 4] = np.interp(t, [0, 3, 4.5, 6.5, 7.5, 9], [0, 0, 40, -40, 0, 0])
    return a
