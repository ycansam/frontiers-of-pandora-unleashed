"""Graba las poses del soldado en Avatar: The Game (solo LEE memoria y teclas) mientras su ventana tiene el foco.
Necesita work/atg_esqueleto.json (tools/atg_esqueleto.py). Salida work/fop/atg.npz: t, K (teclas), Q (muestras x tablas x huesos x 4).
  python -I tools/atg_grabar.py [segundos=60]"""
from __future__ import annotations
import ctypes, json, sys, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import atg_esqueleto as E  # noqa: E402

TECLAS = ((0x57, 1), (0x41, 2), (0x53, 4), (0x44, 8), (0x10, 16), (0x11, 32), (0x20, 64), (0x02, 128), (0x01, 256))
HUESOS = 93


def main() -> None:
    segundos = float(sys.argv[1]) if len(sys.argv) > 1 else 60
    h = E.abrir(); u = ctypes.windll.user32
    tablas = [t for t in json.loads((ROOT / "work" / "atg_esqueleto.json").read_text()) if t["paso"] == 48]
    ventana = u.FindWindowW(None, "James Cameron's AVATAR™: EL VIDEOJUEGO")
    t0 = time.time()
    while u.GetForegroundWindow() != ventana:
        if time.time() - t0 > 900:
            raise SystemExit("el juego no llego a primer plano")
        time.sleep(0.2)
    t, K, Q = [], [], []; activo = 0.0; t0 = ant = time.time()
    while activo < segundos and time.time() - t0 < 900:
        ahora = time.time()
        if u.GetForegroundWindow() == ventana:
            activo += ahora - ant
            fila = []
            for tb in tablas:
                b = E.leer(h, tb["hueso0"] - 16, HUESOS * 48)
                fila.append(np.frombuffer(b, np.float32).reshape(HUESOS, 12)[:, :4] if b else np.zeros((HUESOS, 4), np.float32))
            Q.append(np.array(fila, np.float32)); t.append(ahora)
            K.append(sum(bit for vk, bit in TECLAS if u.GetAsyncKeyState(vk) & 0x8000))
        ant = ahora; time.sleep(0.012)
    salida = ROOT / "work" / "fop" / "atg.npz"
    salida.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(salida, t=t, K=np.array(K, np.uint32), Q=np.array(Q, np.float32), base=[tb["hueso0"] for tb in tablas])
    Q = np.array(Q); cambios = (np.abs(np.diff(Q, axis=0)).max(axis=(2, 3)) > 1e-5).sum(axis=0)
    print(f"{len(t)} muestras en {activo:.0f} s; fotogramas con cambio por tabla: {cambios.tolist()}")
    print("muestras con teclas:", int(sum(1 for k in K if k)))


if __name__ == "__main__":
    main()
