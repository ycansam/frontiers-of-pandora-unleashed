"""Mide cuanto patina el pie de apoyo en el esqueleto que dibuja FOP. Solo LEE memoria y teclas.
  python -I tools/rda_fop_patinaje.py [segundos=60]    graba work/fop/patinaje.npz mientras se juega (espera el foco) e informa
  python -I tools/rda_fop_patinaje.py informe [npz]    informa de una grabacion (tambien las de rda_fop_grabar.py)
Patinaje = velocidad horizontal del pie mas quieto en cada fotograma nuevo, en llano (0 = siempre hay un pie clavado)."""
from __future__ import annotations
import ctypes, sys, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools")); sys.path.insert(0, str(ROOT / "tools" / "sim"))
import rda_fop  # noqa: E402

SALIDA = ROOT / "work" / "fop" / "patinaje.npz"
TECLAS = ((0x57, 1, "W"), (0x41, 2, "A"), (0x53, 4, "S"), (0x44, 8, "D"), (0x10, 16, "Mayus"), (0x20, 64, "Espacio"), (0x12, 1024, "Alt"))


def grabar(segundos: float) -> None:
    f = rda_fop.Fop(); u = ctypes.windll.user32
    hwnd = u.FindWindowW(None, "Avatar: Frontiers of Pandora™")
    t0 = time.time()
    while u.GetForegroundWindow() != hwnd:
        if time.time() - t0 > 900: raise SystemExit("el juego no llego a primer plano")
        time.sleep(0.2)
    tF, M, E, K = [], [], [], []; activo = 0.0; t0 = ant = time.time()
    while activo < segundos and time.time() - t0 < 900:
        ahora = time.time()
        if u.GetForegroundWindow() == hwnd:
            activo += ahora - ant
            r = f.leer()
            if r:
                tF.append(ahora); E.append(r[0]); M.append(r[1])
                K.append(sum(bit for vk, bit, _ in TECLAS if u.GetAsyncKeyState(vk) & 0x8000))
        ant = ahora; time.sleep(0.012)
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(SALIDA, tF=tF, M=np.array(M, np.float32), E=np.array(E, np.float32), K=np.array(K, np.uint32))


def informe(ruta: Path) -> None:
    import simulacion
    d = np.load(ruta); esq = simulacion.esqueleto(); t = d["tF"]
    pies = d["M"][:, [esq.indice["L_foot"], esq.indice["R_foot"]], 12:15].astype(float)
    k = d["K"] if len(d["K"]) == len(t) else d["K"][np.clip(np.searchsorted(d["tQ"], t), 0, len(d["tQ"]) - 1)]
    cuerpo = d["E"][:, 12:15].astype(float)
    nuevos = np.r_[True, np.any(np.diff(pies[:, 0], axis=0) != 0, axis=1)]            # el juego dibuja mas despacio de lo que se lee
    t, pies, cuerpo, k = t[nuevos], pies[nuevos], cuerpo[nuevos], k[nuevos]
    filas = []                                                                       # (teclas, velocidad del cuerpo, patinaje)
    paso = 2
    for i in range(paso, len(t)):
        j = i - paso; dt = t[i] - t[j]
        if not 0.02 < dt < 0.2: continue
        if np.linalg.norm(pies[i] - pies[j], axis=1).max() > 4.0: continue            # cambio de origen de sector o teletransporte
        if abs(cuerpo[i, 1] - cuerpo[j, 1]) / dt > 0.8: continue                      # solo llano: sin saltos, caidas ni cuestas fuertes
        v = np.hypot(*(pies[i] - pies[j])[:, [0, 2]].T) / dt
        filas.append((int(k[i]), np.hypot(*(cuerpo[i] - cuerpo[j])[[0, 2]]) / dt, v.min()))
    if not filas: raise SystemExit("sin muestras en llano")
    kk, vc, vp = (np.array(x) for x in zip(*filas))
    etiqueta = np.array(["+".join(n for _, bit, n in TECLAS if x & bit) or "quieto" for x in kk])
    print(f"{ruta.name}: {len(filas)} fotogramas en llano")
    print(f"  {'teclas':20s} muestras  cuerpo m/s  patinaje m/s (mediana)")
    for e in sorted(set(etiqueta), key=lambda x: -(etiqueta == x).sum())[:10]:
        s = etiqueta == e
        print(f"  {e:20s} {s.sum():8d}  {np.median(vc[s]):10.2f}  {np.median(vp[s]):8.2f}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["informe"]:
        informe(Path(sys.argv[2]) if len(sys.argv) > 2 else SALIDA)
    else:
        grabar(float(sys.argv[1]) if len(sys.argv) > 1 else 60); informe(SALIDA)
