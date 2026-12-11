"""Graba a la vez lo que FOP dibuja (290 huesos), la pose que escribe la DLL y las teclas, mientras se juega. Solo LEE el juego.
  python -I tools/rda_fop_grabar.py [segundos=60]     espera a que el juego tenga el foco; salida work/fop/grabacion.npz e informe
  python -I tools/rda_fop_grabar.py informe           repite el informe de la ultima grabacion
"Obedece" = el cuerpo de FOP coincide (columna, brazos y piernas, con hasta 250 ms de retraso) con la pose escrita."""
from __future__ import annotations
import ctypes, sys, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools")); sys.path.insert(0, str(ROOT / "tools" / "sim"))
import rda_fop  # noqa: E402

SALIDA = ROOT / "work" / "fop" / "grabacion.npz"
CLAVE = ("C_spine_03", "L_upperArm", "L_lowerArm", "R_upperArm", "R_lowerArm", "L_upperLeg", "R_upperLeg", "L_lowerLeg", "R_lowerLeg")


def grabar(segundos: float) -> None:
    f = rda_fop.Fop(); shm = rda_fop.abrir_escrita(); u = ctypes.windll.user32
    hwnd = u.FindWindowW(None, "Avatar: Frontiers of Pandora™")
    t0 = time.time()
    while u.GetForegroundWindow() != hwnd:
        if time.time() - t0 > 900: raise SystemExit("el juego no llego a primer plano")
        time.sleep(0.2)
    tF, M, E, tQ, Q, K = [], [], [], [], [], []; activo = 0.0; t0 = ant = time.time()
    while activo < segundos and time.time() - t0 < 900:
        ahora = time.time()
        if u.GetForegroundWindow() == hwnd:
            activo += ahora - ant
            w = rda_fop.escrita(shm); r = f.leer()
            if w: tQ.append(w[0]); Q.append(w[3]); K.append(w[1])
            if r: tF.append(ahora); M.append(r[1]); E.append(r[0])
        ant = ahora; time.sleep(0.012)
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(SALIDA, tF=tF, M=np.array(M, np.float32), E=np.array(E, np.float32), tQ=tQ, Q=np.array(Q, np.float32), K=np.array(K, np.uint32))
    print(f"grabados {len(tF)} fotogramas de FOP en {activo:.0f} s")


def informe() -> None:
    import simulacion
    d = np.load(SALIDA); esq = simulacion.esqueleto()
    nombres = (ROOT / "work" / "rda_motor_huesos.txt").read_text().split()
    col = [nombres.index(n) for n in CLAVE]; idx = [esq.indice[n] for n in CLAVE]; pad = [esq.padre[i] for i in idx]
    G = np.swapaxes(d["M"][:, :, :12].reshape(len(d["M"]), 290, 3, 4)[:, :, :, :3], 2, 3).astype(float)
    L = np.swapaxes(G[:, pad], -1, -2) @ G[:, idx]
    R = rda_fop.q2m(d["Q"][:, col].astype(float)); tQ = d["tQ"]; err = np.empty(len(L))
    for i, t in enumerate(d["tF"]):
        a, b = np.searchsorted(tQ, t - 0.25), max(np.searchsorted(tQ, t) , 1)
        a = min(a, b - 1)
        err[i] = np.median(rda_fop.angulo(R[a:b:3], L[i][None]), axis=1).min()
    k = d["K"][np.clip(np.searchsorted(tQ, d["tF"]), 0, len(tQ) - 1)]
    obedece = err < 14
    nombres_k = (("W", 1), ("A", 2), ("S", 4), ("D", 8), ("Mayus", 16), ("Espacio", 64), ("apuntar", 128), ("disparar", 256))
    etiqueta = np.array(["+".join(n for n, bit in nombres_k if x & bit) or "quieto" for x in k])
    print(f"FOP obedece al motor el {obedece.mean():.0%} del tiempo (error mediano {np.median(err):.0f} grados)")
    print(f"  {'teclas':22s} segundos  obedece  error")
    dur = (d["tF"][-1] - d["tF"][0]) / max(len(d["tF"]), 1)
    for e in sorted(set(etiqueta), key=lambda x: -(etiqueta == x).sum())[:14]:
        s = etiqueta == e
        print(f"  {e:22s} {s.sum() * dur:7.1f}  {obedece[s].mean():6.0%}  {np.median(err[s]):5.0f}")
    t = d["tF"] - d["tF"][0]
    print("linea de tiempo (cada letra 0,5 s; # obedece, . no):")
    print("  " + "".join("#" if obedece[(t >= a) & (t < a + 0.5)].mean() > 0.5 else "." for a in np.arange(0, t[-1], 0.5) if ((t >= a) & (t < a + 0.5)).any()))


if __name__ == "__main__":
    if sys.argv[1:2] != ["informe"]:
        grabar(float(sys.argv[1]) if len(sys.argv) > 1 else 60)
    informe()
