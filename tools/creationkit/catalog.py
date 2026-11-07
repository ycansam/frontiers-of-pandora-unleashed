"""Catálogo de objetos del juego: tipo, id, nombre real (localizado), modelo. Se guarda en work/catalog.json."""
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from . import locpack
from .config import Config
from .extractor import Extractor
from .juice import read_text
from .localization import item_name_guid
from .log import get

# Extensiones de datos en Juice (texto o binjuice) que se catalogan.
EXTENSIONS = [".blueitemtype", ".mnpc", ".mstat", ".mtalent", ".mgameplayeffectgroup", ".mattrib", ".mplayerweapondata",
              ".mreward", ".mtalentrules", ".mgearset", ".mcollectible", ".mloadingtip", ".mitem", ".mweapon",
              ".mvendorconfig", ".mdict", ".mcraftingrecipe", ".msciencedatatype"]

# Binarios BV2: se catalogan por extensión; su "texto" son sus cadenas (rutas, ids de objetos, nombres...).
BV2_KINDS = {".mquest": "Quest", ".mquestobjective": "QuestObjective", ".msequence": "Sequence",
             ".mdialoguescript": "DialogueScript", ".mdialoguegraph": "DialogueGraph", ".mscript": "Script",
             ".mcapscript": "CapScript", ".mcompoundnode": "CompoundNode"}

_HEADER = re.compile(r'^([A-Za-z]\w*)\s+"?([^\s"<]+)"?\s*<\s*uid=([0-9A-Fa-f]+)', re.M)
_MODEL = re.compile(r'myGearGraphFilename\s+"([^"]+)"')
_NAME_PACKAGE = "blue/localization/packages/spanish_default_m/menus.locpackbin"


@dataclass
class Entry:
    asset: str
    kind: str
    ident: str
    name: str
    model: str
    uid: str = ""


def _names(extractor: Extractor, originals: Path) -> dict[str, str]:
    path = extractor.extract(_NAME_PACKAGE, originals)
    return {line.guid: line.text for line in locpack.parse(path.read_bytes())[1]}


def _entry(path: Path, originals: Path, names: dict[str, str]) -> Entry | None:
    kind = BV2_KINDS.get(path.suffix.lower())
    if kind:
        if not read_text(path.read_bytes()):
            return None  # BV2 que el lector aún no entiende
        return Entry(asset=path.relative_to(originals).as_posix(), kind=kind, ident=path.stem, name="", model="")
    text = read_text(path.read_bytes())
    header = _HEADER.search(text)
    if not header:
        return None
    guid = item_name_guid(text)
    model = _MODEL.search(text)
    return Entry(
        asset=path.relative_to(originals).as_posix(),
        kind=header.group(1),
        ident=header.group(2),
        name=names.get(guid, "") if guid else "",
        model=model.group(1) if model else "",
        uid=header.group(3).upper(),
    )


def build(config: Config, extractor: Extractor, extract: bool = True) -> list[Entry]:
    originals = config.work / "originals"
    for extension in (EXTENSIONS + list(BV2_KINDS)) if extract else []:
        extractor.dump_matching(extension, originals)
    names = _names(extractor, originals)
    entries, skipped = [], 0
    for extension in EXTENSIONS + list(BV2_KINDS):
        for path in sorted(originals.rglob("*" + extension)):
            try:
                entry = _entry(path, originals, names)
            except OSError as error:  # p. ej. ruta de más de 260 caracteres en Windows
                skipped += 1
                get().warning("omitido: %s (%s)", path.name[:60], error.strerror)
                continue
            if entry:
                entries.append(entry)
    (config.work / "catalog.json").write_text(json.dumps([asdict(e) for e in entries]), encoding="utf-8")
    named = sum(1 for e in entries if e.name)
    get().ok("catálogo: %d objetos (%d con nombre), %d tipos, %d omitidos", len(entries), named, len({e.kind for e in entries}), skipped)
    return entries


def load(config: Config) -> list[Entry] | None:
    path = config.work / "catalog.json"
    if not path.exists():
        return None
    return [Entry(**row) for row in json.loads(path.read_text(encoding="utf-8"))]


def resolve(entries: list[Entry], ref: str) -> Entry:
    """Entrada a partir de una ruta de asset, un id o un nombre exacto. Falla si es ambiguo o no existe."""
    exact = [e for e in entries if ref in (e.asset, e.ident) or ref.lower() == e.name.lower()]
    if len(exact) == 1:
        return exact[0]
    if not exact:
        partial = [e for e in entries if ref.lower() in e.ident.lower()]
        if len(partial) == 1:
            return partial[0]
        raise LookupError(f"'{ref}' no encontrado" if not partial else
                          f"'{ref}' es ambiguo ({len(partial)}): " + ", ".join(e.ident for e in partial[:8]))
    raise LookupError(f"'{ref}' es ambiguo ({len(exact)}): " + ", ".join(e.asset for e in exact[:6]))


def search(entries: list[Entry], text: str = "", kind: str = "", limit: int = 400) -> list[Entry]:
    needle = text.lower()
    hits = [e for e in entries if (not kind or e.kind == kind) and (needle in e.name.lower() or needle in e.ident.lower())]
    return hits[:limit]
