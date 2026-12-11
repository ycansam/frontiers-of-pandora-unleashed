"""Sesion jugable: teclas -> capsula -> motor de la DLL (nucleo_vivo.c, mismo codigo de entrada y de pose) -> esqueleto del soldado."""
from __future__ import annotations
import os, struct, subprocess, sys
from pathlib import Path
import numpy as np
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import capsula, cuerpo, motor, simulacion  # noqa: E402,E401
from motor_sim import gcc  # noqa: E402

EXE = motor.OBRA / "nucleo_vivo.exe"
HZ = 60


def compilar() -> None:
    fuentes = [AQUI / "nucleo_vivo.c"] + list((motor.ROOT / "runtime" / "dll").glob("rda_motor*.[ch]"))
    motor.OBRA.mkdir(parents=True, exist_ok=True)
    extra = os.environ.get("RDA_CFLAGS", "").split()
    if not extra and EXE.exists() and EXE.stat().st_mtime > max(f.stat().st_mtime for f in fuentes): return
    r = subprocess.run([gcc(), "-O2", *extra, "-o", str(EXE), str(fuentes[0]), "-lm"], capture_output=True, text=True)
    if r.returncode: raise RuntimeError("fallo al compilar nucleo_vivo:\n" + r.stderr)


class Sesion:
    def __init__(self, arma: int = 1, maestro: bool = True):
        """maestro=False: anular y base del pulgar quedan en el reposo de la malla (si el juego no leyera vh_master.anim)."""
        compilar()
        self.p = subprocess.Popen([str(EXE), str(motor.FLUJOS), str(arma)], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        nh = struct.unpack("<I", self._leer(4))[0]
        self.nombres = [self._leer(40).split(b"\0")[0].decode() for _ in range(nh)]
        self.tam = 12 + (nh * 4 + 3) * 4
        self.capsula = capsula.Capsula(); self.guardada = self.f6 = False
        rep, mae = cuerpo._reposo_paquete(), cuerpo._maestro()                  # como cuerpo.valores_dll, fotograma a fotograma
        dr = cuerpo.DR
        self.q = np.array([(mae.get(h) if maestro else None) or (None if maestro or h not in mae else dr.m2q(dr.S_REST_R[dr.SI[h]])) or rep.get(h) or dr.m2q(dr.S_REST_R[dr.SI[h]]) for h in self.nombres], float)
        self.fijo = np.array([h in mae for h in self.nombres]); self.y = float(dr.S_POS[dr.SI["C_pelvis"]][1])

    def _leer(self, n: int) -> bytes:
        d = self.p.stdout.read(n)
        if len(d) != n: raise RuntimeError("el nucleo se ha cerrado")
        return d

    def paso(self, teclas: int, giro: float = 0.0, dt: float = 1.0 / HZ) -> dict:
        m = self.capsula.paso(teclas, dt, giro)
        return self.paso_matriz(m, teclas, dt, self.capsula.vel_local(), self.capsula.pos.copy())

    def paso_matriz(self, m: np.ndarray, teclas: int, dt: float, vel=(0.0, 0.0), pos=(0.0, 0.0, 0.0)) -> dict:
        """Con la matriz del personaje dada: la de la capsula simulada o la grabada en la partida."""
        self.p.stdin.write(m.tobytes() + struct.pack("<If", teclas, dt)); self.p.stdin.flush()
        d = self._leer(self.tam); est, v, ang = struct.unpack_from("<iff", d)
        pose = np.frombuffer(d, "<f4", offset=12).astype(float)
        q = pose[:-3].reshape(-1, 4); w = (q[:, 3] > 0) & ~self.fijo; self.q[w] = q[w]
        if 0.3 < pose[-2] < 3.0: self.y = float(pose[-2])
        return {"estado": motor.ESTADOS[est], "v": v, "angulo": ang, "q": self.q.copy(), "y": self.y, "vel": vel,
                "pos": pos, "teclas": teclas, "sin_arma": self._sin_arma(teclas)}

    def _sin_arma(self, k: int) -> bool:
        """Misma regla que rda_motor_pos.c (F6 alterna; apuntar o disparar la saca): solo para colocar el fusil."""
        f6 = bool(k & 2048)
        if f6 and not self.f6: self.guardada = not self.guardada
        self.f6 = f6
        cuerpo = ((k >> 16) & 0xffff) - (0x10000 if k & 0x80000000 else 0)
        if abs(cuerpo) > 100: self.guardada = True
        if k & (128 | 256): self.guardada = False
        return self.guardada

    def cerrar(self) -> None:
        self.p.stdin.close(); self.p.wait(timeout=5)


def cuerpo_de(fotos: list) -> dict:
    """Cinematica directa y arma de una lista de fotogramas de Sesion.paso."""
    esq = simulacion.esqueleto(); q = np.array([f["q"] for f in fotos]); y = np.array([f["y"] for f in fotos])
    G, P = esq.fk(NOMBRES_CACHE, q, y)
    i = esq.indice["R_hand"]
    arma = np.concatenate([G[:, i] @ simulacion.DR.q2m(simulacion.AGARRE_Q), (P[:, i] + G[:, i] @ np.array(simulacion.AGARRE_P))[:, :, None]], 2)
    s = esq.indice["C_spine_04"]
    for k, f in enumerate(fotos):
        if f.get("sin_arma"):                                  # a la espalda (mismas constantes que rda_motor.c)
            arma[k] = np.column_stack([G[k, s] @ simulacion.DR.q2m((-0.2084, 0.6294, -0.7276, 0.1761)), P[k, s] + G[k, s] @ np.array((-0.087, 0.0909, -0.2052))])
    return {"G": G, "P": P, "J": cuerpo.juntas(esq, P), "arma": arma}


NOMBRES_CACHE: list = []


def sesion(arma: int = 1, maestro: bool = True) -> Sesion:
    s = Sesion(arma, maestro); NOMBRES_CACHE[:] = s.nombres; return s
