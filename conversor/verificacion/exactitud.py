"""Mide, sobre la salida convertida, cuanto se aparta cada articulacion de su posicion en Dunia."""
from __future__ import annotations

import numpy as np

from config.huesos import HUESOS, RAIZ
from lectura.mab import Animacion
from retarget.conversor import Conversor, Convertida, cinematica


def error_de_posicion(conv: Conversor, anim: Animacion, salida: Convertida) -> tuple[float, str]:
    """-> (peor distancia en metros respecto a la pelvis, hueso donde ocurre)."""
    des = conv.destino
    raiz = des.indice(RAIZ)
    indices = sorted(conv.pares)
    peor, donde = 0.0, ""
    for f in range(anim.fotogramas):
        _, po = conv.pose_origen(anim, f)
        _, pd = cinematica(des, salida.giros[f], salida.traslaciones[f])
        buscado = np.array([conv.base @ (po[conv.pares[i]] - po[conv.pares[raiz]]) for i in indices])
        distancia = np.linalg.norm(pd[indices] - pd[raiz] - buscado, axis=1)
        k = int(distancia.argmax())
        if distancia[k] > peor:
            peor, donde = float(distancia[k]), des.nombres[indices[k]]
    return peor, donde


def error_de_direccion(conv: Conversor, anim: Animacion, salida: Convertida) -> tuple[float, str]:
    """Solo rotaciones, con las longitudes de hueso del destino: peor angulo (grados) entre cada hueso y el de Dunia."""
    des, ori = conv.destino, conv.origen
    segmentos = [(des.indice(a), des.indice(hijo), ori.indice(o), ori.indice(HUESOS[hijo][0]))
                 for a, (o, hijo, _g) in HUESOS.items() if hijo]
    peor, donde = 0.0, ""
    for f in range(anim.fotogramas):
        _, po = conv.pose_origen(anim, f)
        _, pd = cinematica(des, salida.giros[f], des.posiciones)
        for i, h, a, b in segmentos:
            u, w = pd[h] - pd[i], conv.base @ (po[b] - po[a])
            angulo = float(np.degrees(np.arctan2(np.linalg.norm(np.cross(u, w)), u @ w)))
            if angulo > peor:
                peor, donde = angulo, des.nombres[i]
    return peor, donde
