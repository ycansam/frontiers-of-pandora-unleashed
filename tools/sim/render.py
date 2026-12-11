"""Capturas PNG sin navegador -> work/sim/png/<estado>.png. Filas: instantes; columnas: nuestro RDA (frente, lado, manos) y Dunia (frente, lado, manos).
  python -I tools/sim/render.py <estado> [--t 3.0,3.3] [--v 2.0] [--pitch 30] [--angulo 90] [--apuntar 1] [--capsulas] [--arma 0-3]"""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import escenarios, motor, simulacion, dibujo  # noqa: E402,E401


def main() -> int:
    a = sys.argv[1:]; op = {}
    for k in ("--t", "--v", "--pitch", "--angulo", "--apuntar", "--arma"):
        if k in a:
            i = a.index(k); op[k[2:]] = a[i + 1]; a = a[:i] + a[i + 2:]
    capsulas = "--capsulas" in a; a = [x for x in a if x != "--capsulas"]
    if len(a) != 1 or a[0] not in simulacion.NOMBRES:
        print(__doc__); print("estados:", " ".join(simulacion.NOMBRES)); return 2
    extra = {k: float(op[k]) for k in ("v", "pitch", "angulo", "apuntar") if k in op}
    r = simulacion.simular(a[0], int(op.get("arma", 1)), **extra)
    dur = r["n"] / escenarios.HZ
    por_defecto = {"salto": [1.1, 1.45, 2.35], "giro": [1.2, 1.6, 2.3], "ciclo": [1.0, 4.0, 9.5], "apuntar": [4.5, 6.5, 8.5]}.get(a[0], [4.0, 4.25, 4.5])
    if r["ref"] is not None: por_defecto = [r["ref"].t0 + f * r["ref"].dur for f in (0.0, 0.25, 0.5, 0.75, 1.0)]
    ts = [float(x) for x in op["t"].split(",")] if "t" in op else por_defecto
    idx = [min(int(round(t * escenarios.HZ)), r["n"] - 1) for t in ts if t <= dur]
    out = motor.OBRA / "png"; out.mkdir(parents=True, exist_ok=True); ruta = out / f"{a[0]}.png"
    dibujo.hoja(r, idx, None if capsulas else simulacion.la_malla()).save(ruta)
    print(ruta, [f"t={i / escenarios.HZ:.2f} {r['estados'][i]}" for i in idx])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
