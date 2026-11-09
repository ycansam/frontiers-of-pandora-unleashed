"""Comprobación de estado: herramientas, modloader, mods instalados y copias de seguridad."""
import json
import subprocess

from .config import Config
from .log import get


def _running(name: str) -> bool:
    out = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {name}"], capture_output=True, text=True).stdout
    return name.lower() in out.lower()


def game_running() -> bool:
    return _running("afop.exe")


def run(config: Config) -> int:
    log = get()
    problems = 0

    def check(ok: bool, good: str, bad: str, fatal: bool = True) -> None:
        nonlocal problems
        if ok:
            log.ok(good)
        else:
            log.warning(bad) if not fatal else log.error(bad)
            problems += 1 if fatal else 0

    game = config.game
    check((game / "afop.exe").exists(), "juego encontrado", f"no existe afop.exe en {game}")
    check(config.extractor.exists(), "extractor compilado", "falta fop-extract: compílalo con dotnet build")
    check((config.extractor.parent / "ThirdParty" / "oo2core.dll").exists(), "Oodle (ooz) instalado", "falta oo2core.dll del shim")
    check((config.work / "key.txt").exists(), "clave presente", "falta work/key.txt")
    check((game / "dbgcore_old.dll").exists(), "modloader: original guardado (dbgcore_old.dll)", "falta dbgcore_old.dll: el modloader no está bien instalado")
    loader, original = game / "dbgcore.dll", game / "dbgcore_old.dll"
    check(loader.exists() and original.exists() and loader.stat().st_size != original.stat().st_size,
          "modloader activo (dbgcore.dll es el proxy)", "dbgcore.dll parece el original: el modloader no está activo")
    check((config.work / "catalog.json").exists(), "catálogo construido", "sin catálogo: ejecuta 'kit catalog'", fatal=False)

    manifest = json.loads(config.manifest_file.read_text(encoding="utf-8")) if config.manifest_file.exists() else {}
    for mod, files in manifest.items():
        missing = [f for f in files if not (game / f).exists()]
        check(not missing, f"mod '{mod}': {len(files)} archivo(s) en su sitio", f"mod '{mod}': faltan {len(missing)} archivo(s) en el juego")

    backups = sorted(config.work.glob("backup_partida_*"))
    check(bool(backups), f"copia de la partida: {backups[-1].name if backups else ''}", "sin copia de seguridad de la partida", fatal=False)
    check(not _running("afop.exe"), "el juego está cerrado (se puede instalar)", "el juego está abierto: cierra antes de instalar", fatal=False)
    log.info("estado: %s", "todo correcto" if problems == 0 else f"{problems} problema(s)")
    return 0 if problems == 0 else 1
