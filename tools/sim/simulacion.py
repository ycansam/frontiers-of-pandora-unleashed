"""Orquesta un escenario: entradas -> nucleo real -> valores de la DLL -> FK, malla, arma y original Dunia."""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(ROOT / "tools"))
import motor, escenarios, cuerpo, dunia, malla, original  # noqa: E402,E401
import dunia_retarget as DR, animclip as A, acl13, rda_v1_chequeo as VC  # noqa: E402,E401
_cache = {}


def la_malla():
    if "malla" not in _cache:
        try: _cache["malla"] = malla.cargar()
        except (OSError, ValueError) as e: print("sin malla:", e); _cache["malla"] = None
    return _cache["malla"]


def esqueleto():
    if "esq" not in _cache:
        m = la_malla(); _cache["esq"] = cuerpo.Esqueleto(m["extra"] if m else ())
    return _cache["esq"]


AGARRE_P, AGARRE_Q = (0.136, 0.011, -0.075), (-0.549, 0.4195, -0.560, 0.457)      # mismas constantes que rda_motor.c
# clips Na'vi humanizados del jugador de los que sale C_weaponMain (sin apuntar, apuntando)
CLIPS_ARMA = ("tppl_ar_st_idle_01.anim", "tppl_ar_st_aim_idle_h0_01.anim")


def arma_navi():
    """Local (R, T) de C_weaponMain (hijo de C_spine_04) en el fotograma 0 de cada clip de CLIPS_ARMA; el motor no lo escribe."""
    if "arma" not in _cache:
        hallados = {}
        for ruta, _, data in VC.paquete(ROOT / "work" / "rda_clips_humanos.bin"):
            nom = ruta.rsplit("/", 1)[-1]
            if nom not in CLIPS_ARMA: continue
            d = acl13.decode(A.parse(data)); i = d["nombres"].index("C_weaponMain")
            hallados[nom] = (DR.q2m(d["rot"][i][0]), np.array(d["tra"][i][0], float))
        _cache["arma"] = [hallados[n] for n in CLIPS_ARMA] if len(hallados) == 2 else None
    return _cache["arma"]


NOMBRES = escenarios.NOMBRES + original.NOMBRES


def _referencia(nombre, arma):
    """Referencia original del escenario, con el instante de la orden sincronizado con el paso del motor."""
    k = ("ref", nombre, arma)
    if k not in _cache:
        previo = original.sincronizar(nombre, lambda e: motor.ejecutar(e, arma)["q"].astype(float))
        _cache[k] = original.referencia(nombre, previo)
    return _cache[k]


def simular(nombre: str, arma: int = 1, **k) -> dict:
    ref = _referencia(nombre, arma) if nombre in original.NOMBRES else None
    ent = ref.ent if ref else escenarios.entradas(nombre, **k)
    if nombre.startswith("par_") or nombre == "dip_v_0.15s":      # como en la partida: parada = teclas sueltas; bache = tecla pulsada
        t = np.arange(len(ent)) / escenarios.HZ; teclas = np.where(t >= ref.t0, 2, 1) if ref else np.ones(len(ent))
        ent = np.column_stack([ent[:, :7], np.full(len(ent), 1 / escenarios.HZ), teclas])
    s = motor.ejecutar(ent, arma)
    q, y = cuerpo.valores_dll(s["nombres"], s["q"].astype(float), s["pelvis"].astype(float))
    esq = esqueleto(); G, P = esq.fk(s["nombres"], q, y)
    qd, usados = dunia.poses(s)
    n = len(s["est"]); estados = [motor.ESTADOS[e] for e in s["est"]]
    fund = np.zeros(n, bool); ap = s["ent"][:, 3] > 0.5
    for i in range(1, n):
        if s["est"][i] != s["est"][i - 1] or ap[i] != ap[i - 1]: fund[i:i + 15] = True          # 0,25 s tras un cambio
    th = np.radians(s["ent"][:, 5]); vel = np.stack([s["ent"][:, 0] * np.sin(th), s["ent"][:, 0] * np.cos(th)], 1)    # el juego mueve de lado y atras sin apuntar
    i = esq.indice["R_hand"]                                    # como rda_motor.c: el arma en la mano derecha
    arma_m = np.concatenate([G[:, i] @ DR.q2m(AGARRE_Q), (P[:, i] + G[:, i] @ np.array(AGARRE_P))[:, :, None]], 2)
    Jref = None
    if ref:
        qr = ref.q.copy(); qr[np.linalg.norm(qr, axis=-1) < 1e-6] = (0, 0, 0, 1)
        Jref = cuerpo.juntas(esq, esq.fk(original.HUESOS, qr, ref.y)[1])
    return {"ref": ref, "Jref": Jref, "nombre": nombre, "n": n, "sim": s, "q": q, "y": y, "G": G, "P": P, "J": cuerpo.juntas(esq, P), "Jd": dunia.posiciones(qd),
            "estados": estados, "fundido": fund, "vel": vel, "flujos": usados, "arma": arma_m, "pecho_ref": dunia.pecho(s)}
