"""Esqueleto que FOP dibuja de verdad: 290 matrices de 64 B (orden de huesos de la malla) en *(P+1b8,910,898,818,48)+65b0.
Solo LEE memoria. Posiciones relativas a la cadera, en el marco del personaje (X derecha, Y arriba, Z delante)."""
from __future__ import annotations
import struct, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import rda_pose_buscar as B  # noqa: E402

N = 290


class Fop:
    def __init__(self) -> None:
        self.h, self.P = B.abrir()

    def _q(self, a: int) -> int:
        b = B.leer(self.h, a, 8); return struct.unpack("<Q", b)[0] if b else 0

    def leer(self):
        """-> (matriz del personaje 16 float, matrices de hueso N x 16) o None."""
        d = self.P
        for o in (0x1b8, 0x910, 0x898, 0x818, 0x48): d = self._q(d + o)
        m, b = B.leer(self.h, self.P + 0x40, 64), B.leer(self.h, d + 0x65b0, 64 * N) if d else None
        if not (m and b): return None
        return np.frombuffer(m, np.float32).copy(), np.frombuffer(b, np.float32).reshape(N, 16).copy()


def relativas(m: np.ndarray, M: np.ndarray, cadera: int = 0) -> np.ndarray:
    """N x 3: posiciones respecto a la cadera en el marco del personaje."""
    R = np.array([m[0:3], m[4:7], m[8:11]], float); T = M[:, 12:15].astype(float)
    return (T - T[cadera]) @ R.T


def giros(M: np.ndarray) -> np.ndarray:
    """N x 3 x 3: orientacion de cada hueso en el mundo, convencion columna (hijo = padre @ local)."""
    return np.swapaxes(M[:, :12].reshape(len(M), 3, 4)[:, :, :3], 1, 2).astype(float)


def angulo(A: np.ndarray, B_: np.ndarray) -> np.ndarray:
    """Grados entre dos pilas de rotaciones."""
    return np.degrees(np.arccos(np.clip((np.einsum("...ij,...ij->...", A, B_) - 1) / 2, -1, 1)))


def locales(G: np.ndarray, padre) -> np.ndarray:
    p = np.array([max(x, 0) for x in padre])
    return np.swapaxes(G[p], -1, -2) @ G


def escrita(shm) -> tuple | None:
    """Pose que escribe la DLL (memoria compartida): (hora, teclas, y, nh x 4). Reintenta si se estaba escribiendo."""
    for _ in range(50):
        shm.seek(0); a = struct.unpack("<I", shm.read(4))[0]
        if a & 1: continue
        shm.seek(0); b = shm.read(32 + 16 * 256)
        shm.seek(0)
        if struct.unpack("<I", shm.read(4))[0] != a: continue
        _, nh, t, y, k = struct.unpack("<IIdfI", b[:24])
        if not 0 < nh <= 256: return None
        return t, k, y, np.frombuffer(b[32:32 + 16 * nh], np.float32).reshape(nh, 4).copy()
    return None


def abrir_escrita():
    import mmap
    return mmap.mmap(-1, 8192, "Local\rda_pose")


def q2m(q: np.ndarray) -> np.ndarray:
    x, y, z, w = np.moveaxis(q / np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-9), -1, 0)
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z),
                     2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(q.shape[:-1] + (3, 3))
