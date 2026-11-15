"""`kit continuar`: lanza el juego, espera al menú (modloader_log quieto), pulsa Continuar y dice si la carga terminó."""
import subprocess
import time
from pathlib import Path

from . import teclas
from .config import Config
from .doctor import game_running
from .log import get

STEAM_URL = "steam://rungameid/2840770"
MARCA_ANIMSYS = "player_third_person_animsystem"


def _lineas(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def _esperar_menu(logp: Path, limite: int) -> bool:
    """Menú listo: el log ya pidió la pantalla de inicio y lleva 8 s sin crecer."""
    ini, ultimo, cambio = time.time(), -1, time.time()
    while time.time() - ini < limite:
        n = len(_lineas(logp)) if game_running() else 0
        if n != ultimo:
            ultimo, cambio = n, time.time()
        elif n > 20000 and time.time() - cambio >= 8 and any("start screen" in x for x in _lineas(logp)):
            return True
        time.sleep(2)
    return False


def cargar(config: Config, lanzar: bool = True, espera_menu: int = 150, vigilar: int = 150) -> dict:
    """Devuelve {estado: TERMINO|ATASCADO|SIN_MENU|SIN_ENTRADA|CERRADO, ...}. Criterio: tras la marca del animsystem
    del jugador el log debe seguir avanzando; si lleva >60 s sin crecer, ATASCADO."""
    log, logp = get(), config.game / "modloader_log.txt"
    if lanzar:
        subprocess.run(["cmd", "/c", "start", "", STEAM_URL], capture_output=True)
        time.sleep(15)
    if not _esperar_menu(logp, espera_menu):
        log.error("continuar: el menú no llegó (log quieto o juego cerrado)")
        return {"estado": "SIN_MENU"}
    base = len(_lineas(logp))
    for intento in range(4):  # Intro = Continuar (opción por defecto del menú)
        hwnd = teclas.ventana_juego()
        if not hwnd or not teclas.enfocar(hwnd):
            log.warn("continuar: no se pudo enfocar la ventana (intento %d)", intento)
        teclas.pulsar("enter")
        time.sleep(10)
        if len(_lineas(logp)) - base > 3000:
            break
    else:
        log.error("continuar: Intro no inició la carga")
        return {"estado": "SIN_ENTRADA"}
    ini, anim, ult_n, ult_t = time.time(), None, -1, time.time()
    while time.time() - ini < vigilar:
        if not game_running():
            log.error("continuar: el juego se cerró durante la carga")
            return {"estado": "CERRADO"}
        lineas = _lineas(logp)
        if anim is None and any(MARCA_ANIMSYS in x for x in lineas):
            anim = time.time()
        if len(lineas) != ult_n:
            ult_n, ult_t = len(lineas), time.time()
        elif time.time() - ult_t > 60:
            log.error("continuar: ATASCADO (log parado %d s, %d líneas)", time.time() - ult_t, ult_n)
            return {"estado": "ATASCADO", "lineas": ult_n}
        time.sleep(3)
    ok = anim is not None
    (log.ok if ok else log.error)("continuar: %s (%d líneas, animsystem %s)", "TERMINO" if ok else "ATASCADO", ult_n,
                                  "visto" if ok else "no visto")
    return {"estado": "TERMINO" if ok else "ATASCADO", "lineas": ult_n}
