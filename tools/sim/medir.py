"""Puerta de calidad del motor de pose, sin el juego. Tabla PASA/FALLA por estado y JSON en work/sim/medidas.json. Sale con 1 si algo falla.
  python -I tools/sim/medir.py [estado ...] [--arma 0-3] [--transiciones]
Sin nombres mide todo: estados sostenidos, transiciones contra el ORIGINAL, pruebas bruscas y la traza real (--transiciones: sin los sostenidos)."""
from __future__ import annotations
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import escenarios, medidas, motor, original, simulacion, transiciones  # noqa: E402,E401

BARRIDO_V = [1.0, 1.5, 2.0, 3.0, 4.0, 5.5, 7.0, 8.0]          # deslizamiento por velocidad


def celda(m) -> str:
    if m.get("nota"): return "sin apoyo X"
    if m["valor"] is None: return "-"
    return f"{m['valor']:.2f}{'' if m['pasa'] else ' X'}"


def tabla(cab, filas) -> None:
    anchos = [max(len(str(f[i])) for f in [cab] + filas) for i in range(len(cab))]
    for f in [cab] + filas: print("  ".join(str(c).ljust(w) for c, w in zip(f, anchos)))


def sostenidos(nombres, arma, out) -> int:
    claves = list(medidas.UMBRALES); filas = []; fallos = 0
    for n in nombres:
        r = simulacion.simular(n, arma); m = medidas.medir(r); out["estados"][n] = {**m, "dunia": medidas.dunia_referencia(r)}
        mal = [k for k in claves if not m[k]["pasa"]]; fallos += len(mal)
        filas.append([n, f"{m['_info']['v']:g}"] + [celda(m[k]) for k in claves] + ["PASA" if not mal else "FALLA"])
    tabla(["estado", "v"] + [medidas.UMBRALES[k][0] for k in claves] + ["resultado"], filas)
    print("\numbrales (X = fuera):")
    for k, (t, u, q) in medidas.UMBRALES.items(): print(f"  {t:15s} {'' if u is None else '<= %g' % u:7s} {q}")
    print("\nreferencia Dunia (desliz m/s, brazo-torso cm):", {n: (e["dunia"]["desliz"], e["dunia"]["brazo_torso"]) for n, e in out["estados"].items()})
    return fallos


def de_transicion(nombres, arma, out) -> int:
    filas = []; fallos = 0; out["transiciones"] = {}
    for n in nombres:
        m = transiciones.medir(n, arma); out["transiciones"][n] = m
        mal = [k for k in transiciones.CLAVES if not m[k]["pasa"]]; fallos += len(mal)
        filas.append([n] + [celda(m[k]) for k in transiciones.CLAVES] + ["PASA" if not mal else "FALLA"])
    print("\ntransiciones (X = fuera de umbral):"); tabla(["escenario"] + transiciones.CLAVES + ["resultado"], filas)
    print("err_ref sin los 0,2 s tras cada empalme seco de la referencia (informativo):",
          {n: m["_err_sin_empalmes"] for n, m in out["transiciones"].items() if m["_err_sin_empalmes"] is not None})
    return fallos


def main() -> int:
    a = sys.argv[1:]; arma = 1
    if "--arma" in a:
        i = a.index("--arma"); arma = int(a[i + 1]); a = a[:i] + a[i + 2:]
    solo_tr = "--transiciones" in a; a = [x for x in a if x != "--transiciones"]
    todas_tr = original.NOMBRES + escenarios.BRUSCOS + [escenarios.CRUCE]
    pedidas = [n for n in a if n in todas_tr]
    nombres = [n for n in a if n not in todas_tr] if a else ([] if solo_tr else [n for n in escenarios.BASICOS if n != "manual"])
    out = {"arma": arma, "umbrales": {k: {"umbral": u, "mide": q} for k, (_, u, q) in medidas.UMBRALES.items()}, "estados": {}, "barrido_v": []}; fallos = 0
    if nombres: fallos += sostenidos(nombres, arma, out)
    if pedidas or not a: fallos += de_transicion(pedidas or todas_tr, arma, out)
    if not a:
        tr = transiciones.medir_traza(arma); out["traza"] = tr
        if tr: print("\ntraza real (ventanas +-1 s):", tr); fallos += (not tr["pasa_parpadeo"]) + (tr["congelado"] > 0)
    if not a and not solo_tr:
        print("\ndeslizamiento por velocidad (sin apuntar):")
        for v in BARRIDO_V:
            m = medidas.medir(simulacion.simular("manual", arma, v=v))["desliz"]; out["barrido_v"].append({"v": v, **m})
            print(f"  v={v:<4g} {celda(m):12s} umbral {m['umbral']:.2f}  {'PASA' if m['pasa'] else 'FALLA'}")
            fallos += not m["pasa"]
    motor.OBRA.mkdir(parents=True, exist_ok=True); ruta = motor.OBRA / ("medidas_antes.json" if motor.NUCLEO else "medidas.json")
    ruta.write_text(json.dumps(out, indent=1), encoding="utf8")
    print(f"\nJSON: {ruta}\nTOTAL: {'PASA' if not fallos else f'FALLA ({fallos} medidas fuera de umbral)'}")
    return 1 if fallos else 0


if __name__ == "__main__":
    raise SystemExit(main())
