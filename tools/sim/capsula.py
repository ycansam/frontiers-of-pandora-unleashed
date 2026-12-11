"""La capsula de Frontiers a partir de las teclas: velocidades y aceleracion medidas en la traza real (work/rda_entrada.rde)."""
from __future__ import annotations
import math
import numpy as np

W, A, S, D, SHIFT, CTRL, SPACE, RMB = (1 << i for i in range(8))
ALT = 1 << 10
V_ANDAR, V_CORRER, V_LADO, V_ESPRINT = 1.45, 5.3, 4.8, 9.5     # m/s
ACEL = 35.0                                                     # m/s2: 90 % de la velocidad en ~0,15 s, igual al frenar
V_SALTO, GRAVEDAD = 5.0, 12.0


class Capsula:
    def __init__(self):
        self.pos = np.zeros(3); self.vel = np.zeros(2); self.vy = 0.0; self.yaw = 0.0

    def paso(self, teclas: int, dt: float, giro: float = 0.0) -> np.ndarray:
        """Avanza dt y devuelve la matriz 4x4 por filas (derecha, arriba, delante, posicion). giro: rad/s de la mirada."""
        self.yaw += giro * dt
        x = bool(teclas & D) - bool(teclas & A); z = bool(teclas & W) - bool(teclas & S)
        s, c = math.sin(self.yaw), math.cos(self.yaw)
        derecha, delante = np.array([c, -s]), np.array([s, c])
        obj = np.zeros(2)
        if x or z:
            d = derecha * x + delante * z; d /= np.linalg.norm(d)
            recto = z > 0 and not x
            v = V_ANDAR if teclas & ALT else (V_ESPRINT if teclas & SHIFT and z > 0 else (V_CORRER if recto else V_LADO))
            obj = d * v
        dif = obj - self.vel; n = np.linalg.norm(dif)
        self.vel += dif if n <= ACEL * dt else dif / n * ACEL * dt
        if teclas & SPACE and self.pos[1] <= 0.0 and self.vy == 0.0: self.vy = V_SALTO
        if self.vy != 0.0 or self.pos[1] > 0.0:
            self.vy -= GRAVEDAD * dt; self.pos[1] += self.vy * dt
            if self.pos[1] <= 0.0: self.pos[1] = 0.0; self.vy = 0.0
        self.pos[0] += self.vel[0] * dt; self.pos[2] += self.vel[1] * dt
        m = np.zeros((4, 4), np.float32); m[0, :3] = (c, 0, -s); m[1, :3] = (0, 1, 0); m[2, :3] = (s, 0, c); m[3, :3] = self.pos; m[3, 3] = 1
        return m

    def vel_local(self) -> np.ndarray:
        s, c = math.sin(self.yaw), math.cos(self.yaw)
        return np.array([self.vel @ (c, -s), self.vel @ (s, c)])
