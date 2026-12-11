"""Entrega: mete animaciones convertidas en el paquete RDAC que la DLL carga en vivo.

Sustituye las rotaciones de los clips elegidos (mismas muestras y huesos que el original) y deja el resto
del paquete intacto. El contenedor ACL es el de tools/ (acl13_trans), el que el motor ya ha aceptado.

  python -I conversor/entrega/paquete.py <recetas.json> <salida.bin>

recetas.json: [{"clip": "<nombre.anim>", "inferior": "<ruta.mab>", "superior": "<ruta.mab>"}]
(rutas relativas a animations/corporation; "superior" opcional).
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

CONVERSOR = Path(__file__).resolve().parents[1]
ROOT = CONVERSOR.parent
sys.path[:0] = [str(CONVERSOR), str(ROOT / "tools")]

import numpy as np  # noqa: E402

import convertir  # noqa: E402
from lectura import mab  # noqa: E402
from retarget.algebra import matriz_a_quat, slerp  # noqa: E402

BASE = ROOT / "work" / "rda_clips_humanos.bin"
TRONCO = "C_spine_01"       # de este hueso hacia abajo del arbol manda la animacion superior


def _descendientes(esqueleto, nombre: str) -> set[str]:
    dentro = {esqueleto.indice(nombre)}
    for i in esqueleto.orden:
        if esqueleto.padres[i] in dentro:
            dentro.add(i)
    return {esqueleto.nombres[i] for i in dentro}


def _intermedios(conversor) -> dict[str, tuple[float, ...]]:
    """Huesos sin pareja que quedan entre dos emparejados (vertebras de mas): van en reposo, como asume el conversor."""
    des = conversor.destino
    emparejados = set(conversor.pares)
    raiz = des.indice("C_pelvis")
    dentro: set[int] = set()
    for i in emparejados:
        camino = []
        j = des.padres[i]
        while j >= 0 and j != raiz and j not in emparejados:
            camino.append(j)
            j = des.padres[j]
        if j >= 0:
            dentro.update(camino)
    return {des.nombres[i]: tuple(float(x) for x in matriz_a_quat(des.giros[i])) for i in dentro}


class Fuente:
    """Rotaciones locales (x,y,z,w) por hueso emparejado, en ciclo."""

    def __init__(self, conversor, ruta: Path) -> None:
        anim = mab.leer(ruta.read_bytes())
        giros = conversor.convertir(anim).giros
        self.duracion = anim.duracion
        self.pistas = {conversor.destino.nombres[i]: [np.asarray(matriz_a_quat(m)) for m in giros[:, i]]
                       for i in conversor.pares}

    def en(self, hueso: str, fase: float) -> tuple[float, ...]:
        pista = self.pistas[hueso]
        u = (fase % 1.0) * (len(pista) - 1)
        i = min(int(u), len(pista) - 2)
        return tuple(float(x) for x in slerp(pista[i], pista[i + 1], u - i))


def retocar(dec: dict, fps: float, inferior: Fuente, superior: Fuente | None, de_arriba: set[str], reposo: dict):
    """Rotaciones del clip destino con la fuente repetida un numero entero de ciclos."""
    muestras = dec["muestras"]
    duracion = (muestras - 1) / fps
    rotaciones = [list(r) for r in dec["rot"]]
    cambiados = 0
    for b, hueso in enumerate(dec["nombres"]):
        if hueso in reposo and dec["tipo_rot"][b] != "default":
            rotaciones[b] = [reposo[hueso]] * muestras
            continue
        fuente = superior if superior and hueso in de_arriba else inferior
        if hueso not in fuente.pistas or dec["tipo_rot"][b] == "default":
            continue
        ciclos = max(1, round(duracion / fuente.duracion))
        fases = [ciclos * i / (muestras - 1) for i in range(muestras)]
        if dec["tipo_rot"][b] == "anim":
            rotaciones[b] = [fuente.en(hueso, f) for f in fases]
        else:
            rotaciones[b] = [fuente.en(hueso, 0.0)] * muestras
        cambiados += 1
    return rotaciones, cambiados


def construir(recetas: list[dict], salida: Path) -> None:
    import acl13
    import animclip
    import rda_trasplante as contenedor
    import rda_v1_chequeo

    conversor = convertir.crear_conversor()
    de_arriba = _descendientes(conversor.destino, TRONCO)
    reposo = _intermedios(conversor)
    por_clip = {r["clip"].lower(): r for r in recetas}
    cache: dict[str, Fuente] = {}

    def fuente(rel: str) -> Fuente:
        if rel not in cache:
            cache[rel] = Fuente(conversor, convertir.ANIMACIONES / rel)
        return cache[rel]

    blob, n, hechos = bytearray(), 0, []
    for ruta, desplazamiento, datos in rda_v1_chequeo.paquete(BASE):
        bloque = datos[desplazamiento:]
        receta = por_clip.get(ruta.rsplit("/", 1)[-1].lower())
        if receta:
            clip = animclip.parse(datos)
            dec = acl13.decode(clip)
            superior = fuente(receta["superior"]) if receta.get("superior") else None
            rot, cambiados = retocar(dec, clip.fps, fuente(receta["inferior"]), superior, de_arriba, reposo)
            bloque, cambio_rot, cambio_tra = contenedor.bloque_seg(clip, dec, rot, dec["tra"])
            fallos = contenedor.valida_seg(clip, dec, bloque, rot, dec["tra"], cambio_rot, cambio_tra)
            if fallos:
                raise ValueError(f"{receta['clip']}: bloque invalido {fallos[:3]}")
            hechos.append(f"{receta['clip']}: {cambiados} huesos, {dec['muestras']} muestras")
        nombre = ruta.encode("latin-1")
        relleno = (-(8 + len(blob) + 2 + len(nombre) + 8)) % 16
        carga = bytes(relleno) + bloque
        blob += struct.pack("<H", len(nombre)) + nombre + struct.pack("<II", relleno, len(carga)) + carga
        n += 1
    faltan = set(por_clip) - {h.split(":")[0].lower() for h in hechos}
    if faltan:
        raise ValueError(f"clips que no estan en el paquete base: {sorted(faltan)}")
    salida.write_bytes(b"RDAC" + struct.pack("<I", n) + bytes(blob))
    print("\n".join(hechos))
    print(f"{n} clips en el paquete, {len(hechos)} sustituidos -> {salida}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    argumentos = sys.argv[1:]
    sys.argv = sys.argv[:1]     # rda_trasplante lee opciones de sys.argv al importarse
    construir(json.loads(Path(argumentos[0]).read_text(encoding="utf-8")), Path(argumentos[1]))
