r"""Arranca o engancha Avatar: The Game para que funcione en segundo plano.

Uso:  python -I tools\puente\segundo_plano.py [--lanzar]
Se queda abierto y atiende las órdenes de work/puente/orden.txt (una por línea):
  tecla <nombre|código> <ms>   pulsa una tecla virtual que solo ve el juego
  salir                        suelta el juego
El estado se escribe en work/puente/estado.json y los avisos en registro.txt.
"""
import json
import os
import sys
import time
from pathlib import Path

import frida

AQUI = Path(__file__).resolve().parent
TRABAJO = AQUI.parents[1] / "work" / "puente"
CARPETA_JUEGO = Path(r"C:\Games\Avatar The Game\bin")
PROCESO = "Avatar.exe"
ESPERA_VENTANA = 25
TECLAS = {"enter": 0x0D, "esc": 0x1B, "espacio": 0x20, "arriba": 0x26, "abajo": 0x28,
          "izquierda": 0x25, "derecha": 0x27, "shift": 0xA0, "alt": 0xA4, "clic": 0x01}


def anotar(texto):
    with (TRABAJO / "registro.txt").open("a", encoding="utf-8") as salida:
        salida.write(f"{time.strftime('%H:%M:%S')} {texto}\n")


def cargar(sesion, nombre):
    script = sesion.create_script((AQUI / nombre).read_text(encoding="utf-8"))
    script.on("message", lambda mensaje, _: anotar(json.dumps(mensaje)))
    script.load()
    anotar(f"cargado {nombre}")
    return script


def lanzar():
    # El juego tiene RUNASADMIN en compatibilidad; elevado, Frida no puede engancharlo.
    os.environ["__COMPAT_LAYER"] = "RunAsInvoker"
    pid = frida.spawn([str(CARPETA_JUEGO / PROCESO)], cwd=str(CARPETA_JUEGO))
    sesion = frida.attach(pid)
    ventana = cargar(sesion, "ventana.js")
    frida.resume(pid)
    time.sleep(ESPERA_VENTANA)
    return sesion, ventana


def atender(plano, orden):
    partes = orden.split()
    if partes[0] == "tecla":
        nombre = partes[1].lower()
        codigo = TECLAS.get(nombre) or ord(nombre.upper())
        plano.exports_sync.pulsar(codigo, int(partes[2]))
        anotar(orden)


def main():
    TRABAJO.mkdir(parents=True, exist_ok=True)
    (TRABAJO / "registro.txt").write_text("", encoding="utf-8")
    buzon = TRABAJO / "orden.txt"
    buzon.unlink(missing_ok=True)
    sesion, ventana = lanzar() if "--lanzar" in sys.argv else (frida.attach(PROCESO), None)
    plano = cargar(sesion, "segundo_plano.js")
    ultimo = 0.0
    while not sesion.is_detached:
        if buzon.exists():
            ordenes = [o for o in buzon.read_text(encoding="utf-8-sig").splitlines() if o.strip()]
            buzon.unlink()
            if "salir" in ordenes:
                break
            for orden in ordenes:
                atender(plano, orden)
        if time.time() - ultimo > 2:
            ultimo = time.time()
            estado = plano.exports_sync.estado()
            if ventana:
                estado["direct3d"] = ventana.exports_sync.estado()
            (TRABAJO / "estado.json").write_text(json.dumps(estado), encoding="utf-8")
        time.sleep(0.1)
    anotar("juego cerrado" if sesion.is_detached else "fin")


if __name__ == "__main__":
    main()
