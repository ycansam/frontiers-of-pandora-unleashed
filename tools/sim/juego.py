"""Modo jugable del visor: una sesion en vivo (vivo.py) y el paquete de un fotograma para el navegador."""
from __future__ import annotations
import numpy as np
import cuerpo, dibujo, malla, paquete, simulacion, vivo  # noqa: E401

_sesion = None


def paso(teclas: int, n: int, giro: float, reiniciar: bool, maestro: bool) -> bytes:
    """Avanza n fotogramas de 1/60 s con esas teclas y devuelve el ultimo (coordenadas de dibujo: x -> -x)."""
    global _sesion
    if _sesion is None or reiniciar:
        if _sesion: _sesion.cerrar()
        _sesion = vivo.sesion(maestro=maestro)
    f = None
    for _ in range(max(1, min(n, 12))): f = _sesion.paso(teclas, giro)
    return empaquetar(f)


def empaquetar(f: dict) -> bytes:
    c = vivo.cuerpo_de([f]); m = simulacion.la_malla(); esq = simulacion.esqueleto(); espejo = paquete.ESPEJO
    piel = np.zeros(0)
    if m:
        M = malla.matrices_piel(m, esq, c["G"], c["P"]); M[:, :, 0] *= -1; piel = M.reshape(-1)
    arma = c["arma"][0].copy(); arma[0] *= -1
    cabeza = (c["J"][0, cuerpo.J["C_head"]] + c["G"][0, esq.indice["C_head"]] @ dibujo.CABEZA) * espejo
    J = c["J"][0] * espejo
    cab = {"estado": f["estado"], "v": round(float(f["v"]), 2), "angulo": round(float(f["angulo"]), 0), "paleta": len(m["paleta"]) if m else 0,
           "juntas": len(cuerpo.JUNTAS), "suelo": [-float(f["pos"][0]), float(f["pos"][2])], "altura": float(f["pos"][1]),
           "segmentos": cuerpo.SEGMENTOS, "colores": [[x / 255 for x in dibujo.color_segmento(cuerpo.JUNTAS[b])] for _, b, _ in cuerpo.SEGMENTOS],
           "cuello": cuerpo.J["C_neck_01"], "manos": [cuerpo.J[f"{l}_hand"] for l in "LR"]}
    return paquete._empaquetar(cab, [J.reshape(-1), piel, arma.reshape(-1), cabeza])
