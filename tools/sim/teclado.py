"""Bateria de acciones del usuario con el teclado sobre la capsula simulada: cada tecla, cada pareja de cambios, apuntar, saltar y secuencias al azar.
  python -I tools/sim/teclado.py [--peores N] [filtro]
Por prueba: patinaje del pie apoyado (m/s), mayor tiron de un hueso (grados por fotograma), estados que duran menos de 0,15 s y
retraso en quedar quieto tras soltar. Detalle en work/sim/teclado.json."""
from __future__ import annotations
import itertools, json, random, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import capsula as C, medidas, motor, vivo  # noqa: E402,E401

MOVER = {"W": C.W, "A": C.A, "S": C.S, "D": C.D, "WA": C.W | C.A, "WD": C.W | C.D, "SA": C.S | C.A, "SD": C.S | C.D}
MODOS = {"correr": 0, "andar": C.ALT, "apuntando": C.RMB, "andar_apuntando": C.ALT | C.RMB}


def pruebas() -> dict:
    """nombre -> [(segundos, teclas)]"""
    out = {}
    for (n, k), (m, e) in itertools.product(MOVER.items(), MODOS.items()):
        out[f"{n}/{m}/arrancar_y_parar"] = [(0.6, e), (1.8, k | e), (1.5, e)]
    for (a, ka), (b, kb) in itertools.permutations(MOVER.items(), 2):
        out[f"{a}->{b}/correr"] = [(0.4, 0), (1.2, ka), (1.2, kb), (0.8, 0)]
    for a, b in (("W", "S"), ("A", "D"), ("W", "A"), ("W", "D")):
        out[f"{a}->{b}/andar"] = [(0.4, C.ALT), (1.2, MOVER[a] | C.ALT), (1.2, MOVER[b] | C.ALT), (0.8, C.ALT)]
    for n, k in MOVER.items():
        out[f"{n}/toque"] = [(0.5, 0), (0.12, k), (1.2, 0)]
        out[f"{n}/soltar_y_volver"] = [(0.4, 0), (1.0, k), (0.1, 0), (1.0, k), (0.8, 0)]
    for n, k in (("quieto", 0), ("W", C.W), ("S", C.S), ("A", C.A), ("W_andando", C.W | C.ALT)):
        out[f"{n}/salto"] = [(0.8, k), (0.1, k | C.SPACE), (1.4, k), (0.8, 0)]
        out[f"{n}/apuntar_y_dejar"] = [(0.8, k), (1.0, k | C.RMB), (0.8, k)]
    out["W/esprintar"] = [(0.5, 0), (1.0, C.W), (1.5, C.W | C.SHIFT), (1.0, C.W), (1.2, 0)]
    out["esprintar/parar"] = [(0.5, 0), (2.0, C.W | C.SHIFT), (1.5, 0)]
    out["correr<->andar"] = [(0.5, 0), (1.0, C.W), (1.0, C.W | C.ALT), (1.0, C.W), (1.0, 0)]
    for i in range(6):
        r = random.Random(100 + i); sec = [(0.5, 0)]
        for _ in range(24):
            k = r.choice([0] + list(MOVER.values())) | r.choice([0, 0, C.ALT, C.RMB]) | (C.SPACE if r.random() < 0.06 else 0)
            sec.append((r.uniform(0.08, 0.9), k))
        out[f"azar_{i}"] = sec + [(1.0, 0)]
    return out


def correr(sec) -> list:
    s = vivo.sesion(); fotos = []
    try:
        for seg, k in sec:
            fotos += [s.paso(k) for _ in range(int(round(seg * vivo.HZ)))]
    finally:
        s.cerrar()
    return fotos


def patinaje(J, vel, suelo) -> list:
    """Velocidad en el mundo del punto de apoyo: solo el punto mas bajo de los dos pies (el que carga), si toca el suelo."""
    alto = medidas.CU.altura_reposo(); idx = [medidas.CU.J[p] for p in medidas.PIES]; base = np.array([alto[p] for p in medidas.PIES])
    h = J[:, idx, 1] - base; out = []
    for i in range(1, len(J)):
        p = int(h[i].argmin())
        if not suelo[i] or h[i, p] > 0.025 or h[i - 1, p] > 0.035: continue
        d = (J[i, idx[p]] - J[i - 1, idx[p]])[[0, 2]] * vivo.HZ + vel[i]; out.append(float(np.hypot(*d)))
    return out


def medir(fotos: list) -> dict:
    c = vivo.cuerpo_de(fotos); n = len(fotos); est = [f["estado"] for f in fotos]
    vel = np.array([f["vel"] for f in fotos]); suelo = np.array([f["pos"][1] <= 0.0 for f in fotos])
    desl = patinaje(c["J"], vel, suelo)
    k = np.array([f["teclas"] for f in fotos]); trans = np.zeros(n, bool)
    for i in np.nonzero(np.diff(k))[0] + 1: trans[i:i + int(0.8 * vivo.HZ)] = True            # 0,8 s tras cada cambio de teclas
    mueve = np.linalg.norm(vel, axis=1) > 0.3
    def fase(t):
        x = patinaje(c["J"], vel, suelo & (trans == t) & (mueve | t)); return round(float(np.mean(x)), 3) if x else None
    q = np.array([f["q"] for f in fotos]); d = np.abs((q[1:] * q[:-1]).sum(-1)).clip(0, 1)
    tiron = np.degrees(2 * np.arccos(d)).max(1)
    ini = [i for i in range(1, n) if est[i] != est[i - 1]]
    cortos = sum(1 for a, b in zip(ini, ini[1:]) if b - a < 0.15 * vivo.HZ)
    retraso = None
    suelta = [i for i in range(1, n) if not fotos[i]["teclas"] & 15 and fotos[i - 1]["teclas"] & 15]
    if suelta:
        i = suelta[-1]; j = next((k for k in range(i, n) if est[k] == "REPOSO"), n); retraso = (j - i) / vivo.HZ
    return {"patina": round(float(np.mean(desl)), 3) if desl else 0.0, "patina_max": round(float(np.percentile(desl, 95)), 3) if desl else 0.0,
            "patina_trans": fase(True), "patina_estable": fase(False),
            "tiron": round(float(tiron.max()), 1), "t_tiron": round(int(tiron.argmax() + 1) / vivo.HZ, 2), "parpadeo": cortos,
            "quieto_en": None if retraso is None else round(retraso, 2)}


def main() -> None:
    a = sys.argv[1:]; peores = 20
    if "--peores" in a: i = a.index("--peores"); peores = int(a[i + 1]); a = a[:i] + a[i + 2:]
    todas = {n: s for n, s in pruebas().items() if not a or a[0] in n}
    res = {n: medir(correr(s)) for n, s in todas.items()}
    (motor.OBRA / "teclado.json").write_text(json.dumps(res, indent=1), encoding="utf8")
    val = lambda k: np.array([r[k] for r in res.values() if r[k] is not None], float)
    print(f"{len(res)} pruebas")
    for k in ("patina", "patina_trans", "patina_estable", "tiron", "parpadeo", "quieto_en"):
        v = val(k)
        if len(v): print(f"  {k:10s} mediana {np.median(v):.2f}  p90 {np.percentile(v, 90):.2f}  peor {v.max():.2f}")
    for k in ("patina", "tiron", "parpadeo"):
        print(f"peores por {k}:")
        for n, r in sorted(res.items(), key=lambda x: -(x[1][k] or 0))[:peores // 2]:
            print(f"  {n:34s} {r}")


if __name__ == "__main__":
    main()
