"""Simulador del motor de pose: compila runtime/dll/rda_motor_core.c (via tools/motor_sim.c) con gcc (WinLibs), lo alimenta con el guion sintetico
(runtime/dll/rda_motor_guion.c) y comprueba: sin NaN, salto angular <=25 grados por fotograma fuera de los fundidos, deslizamiento del pie de apoyo en LOCO,
y dibuja hojas de contactos en work/mab_poses/motor_*.png.
  python -I tools/motor_sim.py [arma 0-3] [--entrada traza.rde]      (arma: 0 nowep 1 stdissue 2 medwep 3 lrgwep)
Con --entrada reproduce una traza grabada en el juego ([rda] motor_grabar) con su dt real, calcula las mismas metricas (sin hojas) y resume la traza."""
from __future__ import annotations
import math, shutil, struct, subprocess, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import dunia_retarget as DR  # noqa: E402
import rda_poses_png as PNG  # noqa: E402
EXE = ROOT / "work" / "motor_sim.exe"; SALIDA = ROOT / "work" / "motor_sim.bin"; FLUJOS = ROOT / "work" / "rda_motor_flujos.bin"
ESTADOS = ["REPOSO", "ARRANQUE", "LOCO", "PARADA", "GIRO", "ANTIC", "AIRE", "ATERR", "CAMBIO"]
DT = 1 / 60
MUESTRA = np.dtype([("t", "<f4"), ("v_raw", "<f4"), ("htg", "<f4"), ("rot", "<f4"), ("tang", "<f4"), ("aim", "<f4", 4), ("banderas", "<u4"),
                    ("v", "<f4"), ("angulo", "<f4"), ("pitch", "<f4"), ("amb", "<i4"), ("estado", "<i4"), ("fase", "<f4")])   # MeMuestra, 64 B
TECLAS = ("W", "A", "S", "D", "Shift", "Ctrl", "Space", "RMB", "LMB")      # bits 2-10 de banderas


def gcc() -> str:
    g = shutil.which("gcc")
    if g: return g
    base = Path.home() / "AppData/Local/Microsoft/WinGet/Packages"
    for p in base.glob("BrechtSanders.WinLibs*/mingw64/bin/gcc.exe"): return str(p)
    raise FileNotFoundError("falta gcc (WinLibs)")


def compilar():
    r = subprocess.run([gcc(), "-O2", "-o", str(EXE), str(ROOT / "tools" / "motor_sim.c"), "-lm"], capture_output=True, text=True)
    if r.returncode: print(r.stderr); raise SystemExit("fallo al compilar el nucleo")


def simular(arma: int, traza: str | None = None):
    r = subprocess.run([str(EXE), str(FLUJOS), str(SALIDA), str(arma), str(DT * 1000)] + ([traza] if traza else []), capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr); raise SystemExit("fallo del simulador")
    d = SALIDA.read_bytes(); nh, nfr = struct.unpack_from("<II", d, 0); nombres = [d[8 + 40 * i:8 + 40 * i + 40].split(b"\0")[0].decode() for i in range(nh)]
    p = 8 + 40 * nh; fl = 7 + nh * 4 + 3; arr = np.frombuffer(d, dtype="<f4", offset=p).reshape(nfr, fl)
    return nombres, arr


def fk_pos(nombres, q):
    """posiciones Snowdrop (FK) con las rotaciones q (nh x 4); huesos sin dato -> reposo. -> dict nombre -> posicion"""
    idx = {n: k for k, n in enumerate(nombres)}
    R = [DR.q2m(q[idx[n]]) if n in idx and q[idx[n]][3] > 0 else DR.S_REST_R[i] for i, n in enumerate(DR.SN)]
    _, P = DR._fk(R, DR.S_POS, DR.SPAR); return {n: P[i] for i, n in enumerate(DR.SN)}


def ang_q(a, b):
    d = abs(float(np.dot(a, b))); return math.degrees(2 * math.acos(min(1.0, d)))


def combo(b: int) -> str:
    teclas = [k for i, k in enumerate(TECLAS) if b >> (2 + i) & 1 and k != "LMB"] + [k for i, k in ((12, "C"), (13, "Alt")) if b >> i & 1]
    return "+".join(teclas) or "(nada)"


def resumen_traza(ruta: str, tc, est):
    """coincidencia estado/entrada (reproducido y grabado en el juego) y MovementSpeed tipico por combinacion de teclas"""
    d = Path(ruta).read_bytes(); m = np.frombuffer(d, dtype=MUESTRA, offset=8, count=(len(d) - 8) // MUESTRA.itemsize); n = len(m)
    b = m["banderas"].astype(np.int64); valido = (b >> 14 & 1) == 1; aire = (m["amb"] & 1) == 1
    print(f"traza: {n} muestras, {tc[-1]:.1f} s, ctrl valido {100 * valido.mean():.0f}%, primer plano {100 * np.mean(b >> 11 & 1):.0f}%, en el aire {100 * aire.mean():.1f}%")
    quieto = np.zeros(n, bool); desde = None
    for i in range(n):
        if m["v"][i] < 0.2 and not aire[i]:
            desde = tc[i] if desde is None else desde; quieto[i] = tc[i] - desde > 0.5
        else: desde = None
    mueve = (m["v"] > 0.5) & ~aire
    for nombre, e in (("reproducido", est), ("grabado", m["estado"])):
        a = f"{100 * np.mean(np.isin(e[mueve], (1, 2))):.1f}% de {int(mueve.sum())}" if mueve.any() else "sin muestras"
        q = f"{100 * np.mean(e[quieto] == 0):.1f}% de {int(quieto.sum())}" if quieto.any() else "sin muestras"
        print(f"  estado {nombre}: v>0.5 -> LOCO/ARRANQUE {a}; v<0.2 durante >0.5 s -> REPOSO {q}")
    grupos = {}; ini = 0
    for i in range(n):                                      # solo regimen estable: misma combinacion durante >0.5 s, sin salto
        if i and combo(int(b[i])) != combo(int(b[i - 1])): ini = i
        if valido[i] and b[i] >> 11 & 1 and not aire[i] and tc[i] - tc[ini] > 0.5: grupos.setdefault(combo(int(b[i])), []).append(float(m["v_raw"][i]))
    print("  MovementSpeed por combinacion de teclas (mediana, p10, p90, muestras):")
    for k, l in sorted(grupos.items(), key=lambda x: -len(x[1])):
        if len(l) >= 30: print(f"    {k}: {np.median(l):.2f}  [{np.percentile(l, 10):.2f} .. {np.percentile(l, 90):.2f}]  n={len(l)}")


def main():
    args = sys.argv[1:]; traza = None
    if "--entrada" in args:
        i = args.index("--entrada")
        if i + 1 >= len(args): raise SystemExit("--entrada necesita la ruta del .rde")
        traza = args[i + 1]; del args[i:i + 2]
    arma = int(args[0]) if args and args[0].isdigit() else 1
    compilar(); nombres, A = simular(arma, traza); nh = len(nombres); n = len(A)
    t, v, fase, est, fl, pit, ang = A[:, 0], A[:, 1], A[:, 2], A[:, 3].view("<i4") if False else A[:, 3].astype(np.int32), A[:, 4], A[:, 5], A[:, 6]
    est = np.frombuffer(A[:, 3].tobytes(), dtype="<i4"); fl = np.frombuffer(A[:, 4].tobytes(), dtype="<i4")
    Q = A[:, 7:7 + nh * 4].reshape(n, nh, 4); Y = A[:, 7 + nh * 4 + 1]
    tc = t.astype(float) if traza else np.arange(n) * DT      # segundos de cada fotograma
    hasta = lambda i, s: int(np.searchsorted(tc, tc[i] + s - 1e-6))
    print(f"simulacion: {n} fotogramas ({(n - 1) / max(tc[-1], 1e-6):.0f} Hz de media), {nh} huesos, arma {arma}")
    print("NaN/inf:", int(np.sum(~np.isfinite(A))), "| |q|-1 max:", float(np.max(np.abs(np.linalg.norm(Q[Q[:, :, 3] > 0], axis=1) - 1))), "| w<0:", int(np.sum(Q[:, :, 3] < 0)),
          "| huesos sin dato (w=0) por fotograma, max:", int(np.max(np.sum(Q[:, :, 3] <= 0, axis=1))))
    # estados recorridos
    seg = []; c = 0
    for i in range(1, n + 1):
        if i == n or est[i] != est[c]: seg.append((ESTADOS[est[c]], round(float(t[c]), 2), round(float(t[i - 1]), 2))); c = i
    print("estados:", " ".join(f"{a}[{b}-{e}]" for a, b, e in seg))
    # fundidos: 0,25 s tras un cambio de estado o de apuntar/sube
    cam = np.zeros(n, bool)
    for i in range(1, n):
        if est[i] != est[i - 1] or (fl[i] & 5) != (fl[i - 1] & 5): cam[i:hasta(i, 0.25)] = True
    # salto angular por fotograma
    mx = 0.0; peor = None; hist = []
    for i in range(1, n):
        if cam[i]: continue
        for h in range(nh):
            if Q[i, h, 3] > 0 and Q[i - 1, h, 3] > 0:
                a = ang_q(Q[i, h], Q[i - 1, h]); hist.append(a)
                if a > mx: mx = a; peor = (round(float(t[i]), 2), nombres[h], ESTADOS[est[i]])
    hist = np.array(hist if hist else [0.0]); print(f"salto angular por fotograma fuera de fundidos: max {mx:.1f} grados en {peor}; p99 {np.percentile(hist, 99):.2f}; >25: {int(np.sum(hist > 25))} de {len(hist)}")
    mxf = 0.0
    for i in range(1, n):
        if cam[i]:
            for h in range(nh):
                if Q[i, h, 3] > 0 and Q[i - 1, h, 3] > 0: mxf = max(mxf, ang_q(Q[i, h], Q[i - 1, h]))
    print(f"  (dentro de fundidos: max {mxf:.1f})   salto de pelvis Y max por fotograma: {float(np.max(np.abs(np.diff(Y)))) * 100:.2f} cm")
    # deslizamiento del pie de apoyo en LOCO
    pies = ("L_foot", "R_foot", "L_toeBase", "R_toeBase"); rel = []
    for i in range(n):
        P = fk_pos(nombres, Q[i]); rel.append({k: P[k] - P["C_pelvis"] for k in pies})
    RAT = []; desl = {"walk": [], "run": [], "sprint": []}; todos = []; low = lambda r, l: min(r[f"{l}_foot"][1], r[f"{l}_toeBase"][1])
    sop = ["L" if low(rel[i], "L") < low(rel[i], "R") else "R" for i in range(n)]
    i = 2
    while i < n:                                            # tramos continuos de LOCO con el mismo pie de apoyo (el mas bajo): deslizamiento medio del tramo
        if est[i] != 2 or cam[i]: i += 1; continue
        j = i
        while j + 1 < n and est[j + 1] == 2 and not cam[j + 1] and sop[j + 1] == sop[i]: j += 1
        if j - i >= 4:
            l = sop[i]; dur = tc[j] - tc[i]; vel = np.zeros(2)
            for k in range(i, j + 1): th = math.radians(ang[k] if fl[k] & 1 else 0.0); vel += v[k] * np.array([math.sin(th), math.cos(th)]) / (j - i + 1)
            sl = []
            for pt in ("foot", "toeBase"):
                dd = np.array([rel[j][f"{l}_{pt}"][0] - rel[i][f"{l}_{pt}"][0], rel[j][f"{l}_{pt}"][2] - rel[i][f"{l}_{pt}"][2]]) / dur; sl.append(float(np.linalg.norm(vel + dd)))
            vm = float(np.mean(v[i:j + 1])); RAT.append((vm, -float(np.dot(dd, vel / max(np.linalg.norm(vel), 1e-6))) / max(vm, 1e-6), est[i])); todos.append(min(sl)); desl["walk" if vm < 3 else ("run" if vm < 6.5 else "sprint")].append((min(sl), vm))
        i = j + 1
    for k, l in desl.items():
        if l: s_ = np.array([x[0] for x in l]); print(f"deslizamiento medio por tramo de apoyo {k}: tramos={len(l)} media {s_.mean():.3f} m/s, mediana {np.median(s_):.3f}, p90 {np.percentile(s_, 90):.3f}, <0.1: {100 * np.mean(s_ < 0.1):.0f}%  (v media {np.mean([x[1] for x in l]):.1f})")
    print('  razon velocidad-pie/v por tramo (v, razon):', [(round(a, 1), round(b, 2)) for a, b, _ in RAT])
    if todos: print(f"  todos: media {np.mean(todos):.3f} m/s")
    if traza:
        resumen_traza(traza, tc, est); return
    # hojas de contactos
    sdp = lambda nn: (DR.SN[DR.SPAR[DR.SI[nn]]] if DR.SPAR[DR.SI[nn]] >= 0 else None); aris = PNG.aristas(sdp)
    def hoja(nombre, instantes):
        img = np.full((PNG.H, PNG.W * 2 * len(instantes), 3), 255, np.uint8)
        for k, tt in enumerate(instantes):
            i = min(int(round(tt / DT)), n - 1); P = fk_pos(nombres, Q[i]); pos = {j: P[j] - P["C_pelvis"] for j in PNG.JUNTAS}
            for vv, ej in enumerate((0, 2)):
                ox = (k * 2 + vv) * PNG.W; PNG.panel(img, ox, pos, ej, (220, 40, 40), aris); img[:, ox] = (180, 180, 180)
        PNG.png(PNG.OUT / f"motor_{nombre}.png", img); print("  hoja", PNG.OUT / f"motor_{nombre}.png", [f"t={x}" for x in instantes])
    PNG.OUT.mkdir(parents=True, exist_ok=True)
    hoja("reposo_andar", [1.0, 3.2, 3.55, 4.2, 4.6]); hoja("correr_esprintar", [6.0, 6.2, 9.5, 9.7, 10.2])
    hoja("apuntar", [16.5, 17.0, 17.9, 19.5, 20.4]); hoja("salto_giro", [13.8, 22.1, 22.7, 23.4, 27.8])
    print("resumen por segmentos de guion (v, estado, pelvis Y):")
    for tt in (1, 3, 4, 6.5, 9.5, 11.5, 14, 17, 19, 20, 22.2, 22.8, 23.5, 28):
        i = int(tt / DT); print(f"  t={tt}: v={v[i]:.2f} {ESTADOS[est[i]]} fase={fase[i]:.2f} pitch={pit[i]:.0f} ang={ang[i]:.0f} pelvisY={Y[i]:.3f}")


if __name__ == "__main__":
    main()
