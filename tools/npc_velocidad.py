"""Busca en la grabacion de tools/npc_graba.js que campos siguen la velocidad de cada personaje.

  python -I tools/npc_velocidad.py
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np

WORK = Path(__file__).resolve().parent.parent / "work"


def main() -> None:
    meta = json.loads((WORK / "npc_graba.json").read_text())
    t = np.array(meta["tiempos"], float) / 1000.0
    n = len(t)
    paso = sum(b["n"] for b in meta["bloques"])
    datos = (WORK / "npc_graba.bin").read_bytes()
    assert len(datos) == paso * n, (len(datos), paso * n)
    bruto = np.frombuffer(datos, np.uint8).reshape(n, paso)

    campos, desde = [], 0
    for b in meta["bloques"]:
        campos.append((b, np.frombuffer(bruto[:, desde:desde + b["n"]].tobytes(), "<f4").reshape(n, b["n"] // 4)))
        desde += b["n"]

    velocidad = {}
    for b, v in campos:
        if b["ruta"] == "obj":
            p = v[:, 0x70 // 4:0x70 // 4 + 3].astype(float)
            d = np.zeros_like(p)
            d[2:-2] = (p[4:] - p[:-4]) / (t[4:] - t[:-4])[:, None]
            velocidad[b["de"]] = d
            rapidez = np.hypot(d[2:-2, 0], d[2:-2, 2])
            print(f"personaje {b['de']} clase {b['c']}: rapidez media {rapidez.mean():.2f} m/s, maxima {rapidez.max():.2f}")

    escalar, vector = defaultdict(set), defaultdict(set)
    for b, v in campos:
        d = velocidad.get(b["de"])
        if d is None:
            continue
        d = d[2:-2]
        rapidez = np.hypot(d[:, 0], d[:, 2])
        andando = rapidez > 0.3
        if andando.sum() < 10:
            continue
        x = np.nan_to_num(v[2:-2].astype(float), nan=1e9, posinf=1e9, neginf=1e9)
        x[np.abs(x) > 1e6] = 1e9
        cambia = x.std(axis=0) > 0.05
        error = np.median(np.abs(x - rapidez[:, None]), axis=0)
        for i in np.flatnonzero((error < 0.2) & cambia):
            escalar[(b["c"], b["ruta"], i * 4)].add(b["de"])
        for i in range(x.shape[1] - 2):
            e = np.median(np.linalg.norm(x[andando, i:i + 3] - d[andando], axis=1))
            if e < 0.3:
                vector[(b["c"], b["ruta"], i * 4)].add(b["de"])

    for titulo, tabla in (("VECTOR velocidad", vector), ("ESCALAR rapidez", escalar)):
        print(titulo)
        for (clase, ruta, o), quien in sorted(tabla.items(), key=lambda kv: -len(kv[1]))[:20]:
            print(f"  clase {clase} {ruta} +0x{o:x}: {len(quien)} personajes")


if __name__ == "__main__":
    main()
