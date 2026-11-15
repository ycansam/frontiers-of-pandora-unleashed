"""`kit probar <mod>`: ciclo completo de prueba (cerrar juego, instalar mod, lanzar, esperar, informar).
Con `--sin clave,...` prueba una copia del mod sin esas operaciones (clave de campo o tipo de op) para localizar cuál rompe el juego."""
import json
import shutil
import subprocess
import time
from pathlib import Path

from .config import Config
from .doctor import game_running
from .log import get
from .mods import ModManager

STEAM_URL = "steam://rungameid/2840770"


def _stop_game() -> None:
    subprocess.run(["taskkill", "/IM", "afop.exe", "/F"], capture_output=True)
    for _ in range(20):
        if not game_running():
            break
        time.sleep(0.5)
    time.sleep(25)  # enfriamiento: lanzar justo después de cerrar hace que el juego muera a los ~10 s (falso cierre)


def _filtered_copy(config: Config, name: str, skip: set[str]) -> str:
    """Crea mods/<name>_probe sin las operaciones cuya clave u op estén en `skip`."""
    data = json.loads((config.mods / name / "mod.json").read_text(encoding="utf-8-sig"))
    for patch in data.get("patches", []):
        patch["ops"] = [o for o in patch.get("ops", []) if o.get("key") not in skip and o.get("op") not in skip]
    data["patches"] = [p for p in data.get("patches", []) if p.get("ops") or "label_prefix" in p]
    probe = f"{name}_probe"
    folder = config.mods / probe
    folder.mkdir(exist_ok=True)
    if (config.mods / name / "files").is_dir():  # archivos propios ("files"): la copia los necesita
        shutil.copytree(config.mods / name / "files", folder / "files", dirs_exist_ok=True)
    (folder / "mod.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return probe


def _tail(path: Path, count: int) -> list[str]:
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    return [x[:140] for x in lines[-count:]]


def probar(config: Config, mods: ModManager, name: str, wait: int = 90, skip: set[str] | None = None,
           cargar: bool = False) -> bool:
    """True si el juego sigue vivo tras `wait` segundos."""
    log = get()
    was_installed = name in mods.status()
    target = _filtered_copy(config, name, skip) if skip else name
    try:
        mods.build(target)  # antes de cerrar el juego: si el mod no se construye, el juego sigue abierto
        _stop_game()
        mods.install(target)
        subprocess.run(["cmd", "/c", "start", "", STEAM_URL], capture_output=True)
        if cargar:  # lanza, pulsa Continuar y juzga la carga real
            from .continuar import cargar as cargar_partida
            return cargar_partida(config, lanzar=False)["estado"] == "TERMINO"
        start, seen, gone = time.time(), None, None
        while time.time() - start < wait:
            if game_running():
                seen, gone = seen or time.time(), None
            elif seen is not None:  # el lanzador reinicia el proceso: solo cuenta si falta más de 8 s seguidos
                gone = gone or time.time()
                if time.time() - gone > 8:
                    break
            time.sleep(1)
        alive = game_running()
        lived = f"{time.time() - seen:.0f} s" if seen else "nunca arrancó"
        modlog = _tail(config.game / "modloader_log.txt", 3)
        kitlog = _tail(config.game / "afopkit_log.txt", 6)
        (log.ok if alive else log.error)("probar %s%s: juego %s (vivió %s)", name, f" sin {sorted(skip)}" if skip else "",
                                         "VIVO" if alive else "CERRADO", lived)
        for line in modlog:
            log.info("modloader: %s", line)
        for line in kitlog:
            log.info("afopkit: %s", line)
        return alive
    finally:
        if skip:  # la copia comparte archivos con el mod real: al quitarla hay que devolver el original
            mods.uninstall(target)
            shutil.rmtree(config.mods / target, ignore_errors=True)
            if was_installed:
                mods.build(name)
                mods.install(name)
