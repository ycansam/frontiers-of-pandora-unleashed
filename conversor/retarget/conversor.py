"""Convierte una animacion Dunia al esqueleto Snowdrop.

Para cada hueso emparejado: G_destino(f) = C @ G_origen(f) @ M, con C el cambio de base (reflexion) y M una
constante sacada de las poses de reposo alineadas. Las traslaciones locales se calculan para que cada
articulacion emparejada quede donde esta en Dunia (proporciones originales).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from config.huesos import HUESOS, RAIZ
from lectura.esqueleto import Esqueleto
from lectura.mab import Animacion
from retarget.algebra import giro_minimo, giro_sobre_eje, quat_a_matriz, unitario


def cinematica(esq: Esqueleto, giros: np.ndarray, traslaciones: np.ndarray):
    """Giros y posiciones globales a partir de los locales."""
    g, p = np.empty_like(giros), np.empty_like(traslaciones)
    for i in esq.orden:
        j = esq.padres[i]
        if j < 0:
            g[i], p[i] = giros[i], traslaciones[i]
        else:
            g[i], p[i] = g[j] @ giros[i], p[j] + g[j] @ traslaciones[i]
    return g, p


def _base_anatomica(p: np.ndarray, e: Esqueleto, n: dict[str, str]) -> np.ndarray:
    """Columnas delante, izquierda, arriba del personaje en reposo."""
    izq = unitario(p[e.indice(n["lthigh"])] - p[e.indice(n["rthigh"])])
    arriba = p[e.indice(n["head"])] - p[e.indice(n["pelvis"])]
    arriba = unitario(arriba - (arriba @ izq) * izq)
    delante = unitario(np.cross(izq, arriba))
    pies = sum(p[e.indice(n[s + "toe"])] - p[e.indice(n[s + "foot"])] for s in ("l", "r"))
    return np.stack([delante if delante @ pies > 0 else -delante, izq, arriba], axis=1)


@dataclass(frozen=True)
class Convertida:
    giros: np.ndarray          # (muestras, huesos destino, 3, 3) locales
    traslaciones: np.ndarray   # (muestras, huesos destino, 3) locales


class Conversor:
    def __init__(self, origen: Esqueleto, destino: Esqueleto) -> None:
        self.origen, self.destino = origen, destino
        self.pares = {destino.indice(d): origen.indice(o) for d, (o, _h, _g) in HUESOS.items()
                      if d in destino.nombres and o in origen.nombres}
        self._rest_o = cinematica(origen, origen.giros, origen.posiciones)
        self._rest_d = cinematica(destino, destino.giros, destino.posiciones)
        self.base = self._cambio_de_base()
        self._m = self._constantes()

    def _cambio_de_base(self) -> np.ndarray:
        claves = ("pelvis", "head", "lthigh", "rthigh", "ltoe", "rtoe", "lfoot", "rfoot")
        o = dict(zip(claves, ("Pelvis", "Head", "L Thigh", "R Thigh", "L Toe", "R Toe", "L Foot", "R Foot")))
        d = dict(zip(claves, ("C_pelvis", "C_head", "L_upperLeg", "R_upperLeg", "L_toeBase", "R_toeBase",
                              "L_foot", "R_foot")))
        return _base_anatomica(self._rest_d[1], self.destino, d) @ _base_anatomica(self._rest_o[1], self.origen, o).T

    def _desplazamiento(self, g, p, esq: Esqueleto, a: str, b: str) -> np.ndarray:
        return p[esq.indice(b)] - p[esq.indice(a)]

    def _constantes(self) -> dict[int, np.ndarray]:
        """Alinea el reposo destino con el de origen (de padres a hijos) y devuelve M por hueso."""
        des, ori = self.destino, self.origen
        go, po = self._rest_o
        locales = des.giros.copy()
        m = {}
        for i in des.orden:
            if i not in self.pares:
                continue
            g, p = cinematica(des, locales, des.posiciones)
            _, hijo, par = HUESOS[des.nombres[i]]
            alineado = g[i]
            if hijo and hijo in des.nombres:
                actual = p[des.indice(hijo)] - p[i]
                buscado = self.base @ (po[ori.indice(HUESOS[hijo][0])] - po[self.pares[i]])
                correccion = giro_minimo(actual, buscado)
                if par:
                    u, v = (des.indice(x) for x in par)
                    ref = self.base @ (po[ori.indice(HUESOS[par[0]][0])] - po[ori.indice(HUESOS[par[1]][0])])
                    correccion = giro_sobre_eje(buscado, correccion @ (p[u] - p[v]), ref) @ correccion
                alineado = correccion @ g[i]
            padre = des.padres[i]
            locales[i] = (g[padre].T @ alineado) if padre >= 0 else alineado
            m[i] = go[self.pares[i]].T @ self.base.T @ alineado
        return m

    def _ancestro_emparejado(self, i: int) -> int:
        j = self.destino.padres[i]
        while j >= 0 and j not in self.pares:
            j = self.destino.padres[j]
        return j

    def pose_origen(self, anim: Animacion, f: int):
        """Giros y posiciones globales Dunia en la muestra f."""
        locales = self.origen.giros.copy()
        for h, q in anim.constantes.items():
            if h < len(locales):
                locales[h] = quat_a_matriz(q)
        for h, pista in anim.animadas.items():
            if h < len(locales):
                locales[h] = quat_a_matriz(pista[f])
        return cinematica(self.origen, locales, self.origen.posiciones)

    def _pose(self, anim: Animacion, f: int):
        des = self.destino
        go, po = self.pose_origen(anim, f)
        n = len(des.nombres)
        g, p = np.empty((n, 3, 3)), np.empty((n, 3))
        locales, tras = des.giros.copy(), des.posiciones.copy()
        raiz = des.indice(RAIZ)
        for i in des.orden:
            j = des.padres[i]
            base_g = g[j] if j >= 0 else np.eye(3)
            base_p = p[j] if j >= 0 else np.zeros(3)
            if i in self.pares:
                g[i] = self.base @ go[self.pares[i]] @ self._m[i]
                locales[i] = base_g.T @ g[i]
                if i == raiz:
                    tras[i] = base_g.T @ (self.base @ po[self.pares[i]] - base_p)
                else:
                    a = self._ancestro_emparejado(i)
                    if a >= 0:
                        meta = p[a] + self.base @ (po[self.pares[i]] - po[self.pares[a]])
                        tras[i] = base_g.T @ (meta - base_p)
            else:
                g[i] = base_g @ locales[i]
            p[i] = base_p + base_g @ tras[i]
        return locales, tras

    def convertir(self, anim: Animacion) -> Convertida:
        poses = [self._pose(anim, f) for f in range(anim.fotogramas)]
        return Convertida(np.array([g for g, _ in poses]), np.array([t for _, t in poses]))
