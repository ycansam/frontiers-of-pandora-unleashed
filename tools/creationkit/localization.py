"""Cambios de textos del juego (nombres, descripciones) escribiendo paquetes .locpackbin modificados."""
import re
from pathlib import Path

from . import locpack
from .extractor import Extractor
from .log import get

# El índice usa minúsculas; el juego pide estas mayúsculas exactas.
GAME_FOLDER = {
    "spanish_default_m": "spanish_Default_M",
    "spanish_n": "spanish_N",
    "spanish_f": "spanish_F",
}
DEFAULT_LANGS = ["spanish_default_m", "spanish_n", "spanish_f"]

_NAME_GUID = re.compile(r'myUIName\s+".*?guid = #([0-9A-Fa-f]{32})')


def item_name_guid(juice_text: str) -> str | None:
    """GUID del nombre de un objeto (campo myUIName de un archivo Juice)."""
    found = _NAME_GUID.search(juice_text)
    return found.group(1).upper() if found else None


class LocalizationBuilder:
    def __init__(self, extractor: Extractor, originals: Path):
        self._x = extractor
        self._originals = originals

    def build(self, out_dir: Path, edits: dict[str, tuple[str, str]], langs: list[str], package: str = "menus") -> list[str]:
        """edits: guid -> (prefijo, texto_nuevo_o_vacío). Si el texto nuevo va vacío solo se añade el prefijo."""
        log = get()
        built = []
        for lang in langs:
            asset = f"blue/localization/packages/{lang}/{package}.locpackbin"
            version, lines = locpack.parse(self._x.extract(asset, self._originals).read_bytes())
            changed = 0
            for line in lines:
                if line.guid in edits:
                    prefix, new_text = edits[line.guid]
                    line.text = new_text or (prefix + line.text)
                    changed += 1
            target_asset = f"blue/localization/packages/{GAME_FOLDER.get(lang, lang)}/{package}.locpackbin"
            target = out_dir / target_asset
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(locpack.serialize(version, lines))
            log.ok("textos %s: %d de %d GUID(s) cambiados", lang, changed, len(edits))
            built.append(target_asset)
        return built
