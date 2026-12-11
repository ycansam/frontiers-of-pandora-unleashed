"""Empaqueta para el visor: u32 longitud + JSON (rellenado a 4 B) + float32. Ya en coordenadas de dibujo (x -> -x)."""
from __future__ import annotations
import json, struct
import numpy as np
import cuerpo, dibujo, escenarios, malla, medidas, simulacion  # noqa: E401

PASO = 2                                     # el visor recibe 30 fotogramas por segundo
ESPEJO = np.array([-1.0, 1.0, 1.0])


def _empaquetar(cabecera: dict, bloques) -> bytes:
    j = json.dumps(cabecera, allow_nan=False).encode(); j += b" " * (-len(j) % 4)
    return struct.pack("<I", len(j)) + j + b"".join(np.ascontiguousarray(b, "<f4").tobytes() for b in bloques)


def de_malla() -> bytes:
    m = simulacion.la_malla()
    if not m: return _empaquetar({"nv": 0, "nt": 0, "paleta": 0}, [])
    return _empaquetar({"nv": len(m["v"]), "nt": len(m["tri"]), "paleta": len(m["paleta"])},
                       [m["v"], m["w"], m["p"], m["tri"], m["color"] / 255.0])


def de_simulacion(nombre: str, arma: int, extra: dict) -> bytes:
    r = simulacion.simular(nombre, arma, **extra); m = simulacion.la_malla(); esq = simulacion.esqueleto()
    idx = np.arange(0, r["n"], PASO); ent = r["sim"]["ent"]
    Jotro = r["Jd"] if r.get("Jref") is None else r["Jref"]              # a la derecha, el ORIGINAL si el escenario lo tiene
    J = r["J"][idx] * ESPEJO; Jd = Jotro[idx] * ESPEJO
    piel = np.zeros((len(idx), 0))
    if m:
        M = malla.matrices_piel(m, esq, r["G"][idx], r["P"][idx]); M[:, :, 0] *= -1; piel = M.reshape(len(idx), -1)
    Mw = np.zeros((len(idx), 12))
    if r["arma"] is not None:
        W = r["arma"][idx].copy(); W[:, 0] *= -1; Mw = W.reshape(len(idx), 12)
    cabeza = (r["J"][idx, cuerpo.J["C_head"]] + r["G"][idx, esq.indice["C_head"]] @ dibujo.CABEZA) * ESPEJO
    suelo = np.cumsum(r["vel"], 0)[idx] / escenarios.HZ * [-1.0, 1.0]
    cab = {"n": len(idx), "hz": escenarios.HZ / PASO, "juntas": len(cuerpo.JUNTAS), "paleta": len(m["paleta"]) if m else 0, "arma": r["arma"] is not None,
           "segmentos": cuerpo.SEGMENTOS, "colores": [[c / 255 for c in dibujo.color_segmento(cuerpo.JUNTAS[b])] for _, b, _ in cuerpo.SEGMENTOS],
           "indice_manos": [cuerpo.J[f"{l}_{n}"] for l in "LR" for n in ("hand", "fingerMiddle_tip")], "cuello": cuerpo.J["C_neck_01"],
           "escala_dunia": float(r["J"][0, cuerpo.J["C_pelvis"], 1] / Jotro[0, cuerpo.J["C_pelvis"], 1]),
           "estados": [r["estados"][i] for i in idx], "fundido": [bool(r["fundido"][i]) for i in idx],
           "entradas": [[round(float(x), 2) for x in ent[i]] for i in idx], "fase": [round(float(r["sim"]["fase"][i]), 3) for i in idx],
           "suelo": [[round(float(a), 4), round(float(b), 4)] for a, b in suelo],
           "medidas": {medidas.UMBRALES[k][0]: v for k, v in medidas.medir(r).items() if k in medidas.UMBRALES}}
    datos = np.concatenate([J.reshape(len(idx), -1), Jd.reshape(len(idx), -1), piel, Mw, cabeza], 1)
    return _empaquetar(cab, [datos])
