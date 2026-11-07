"""Edición de objetos: campos de un archivo Juice y guardado de cambios en mods/<mod>/mod.json."""
import json
import re
from pathlib import Path

from .config import Config
from .log import get

_FIELD = re.compile(r"^\t(\w+)[ \t]+(\S.*?)\r?$")


def parse_fields(text: str) -> list[tuple[str, str]]:
    """Campos de primer nivel del primer bloque de un archivo Juice (clave, valor)."""
    fields, inside = [], False
    for line in text.splitlines():
        if line.strip() == "{" and not inside:
            inside = True
            continue
        if not inside:
            continue
        found = _FIELD.match(line)
        if found:
            fields.append((found.group(1), found.group(2)))
    return fields


class ModStore:
    """Lee y escribe mods/<nombre>/mod.json."""

    def __init__(self, config: Config):
        self._c = config

    def names(self) -> list[str]:
        return sorted(p.parent.name for p in self._c.mods.glob("*/mod.json"))

    def _path(self, mod: str) -> Path:
        return self._c.mods / mod / "mod.json"

    def _load(self, mod: str) -> dict:
        path = self._path(mod)
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    def _save(self, mod: str, spec: dict) -> None:
        path = self._path(mod)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8")

    def create(self, mod: str) -> None:
        if self._path(mod).exists():
            raise FileExistsError(f"el mod '{mod}' ya existe")
        self._save(mod, {"patches": []})
        get().ok("mod '%s' creado", mod)

    def set_status(self, mod: str, status: str, note: str = "") -> None:
        spec = self._load(mod)
        spec["estado"] = status
        if note:
            spec["nota"] = note
        self._save(mod, spec)
        get().ok("mod '%s' marcado como %s%s", mod, status, f" ({note})" if note else "")

    def status_of(self, mod: str) -> str:
        return self._load(mod).get("estado", "")

    def useless(self) -> list[str]:
        return [m for m in self.names() if self.status_of(m) == "inutil"]

    def describe(self) -> str:
        rows = []
        for mod in self.names():
            spec = self._load(mod)
            tag = f" [{spec['estado'].upper()}{': ' + spec['nota'] if spec.get('nota') else ''}]" if spec.get("estado") else ""
            rows.append(f"{mod}{tag}: {len(spec.get('patches', []))} parche(s), {len(spec.get('strings', {}).get('set', {}))} texto(s)")
            patches = spec.get("patches", [])
            for patch in patches[:6]:
                ops = ", ".join(o.get("key") or o.get("op", "?") for o in patch.get("ops", [])) or "renombrado"
                rows.append(f"    {patch['asset'].rsplit('/', 1)[-1]}: {ops}")
            if len(patches) > 6:
                rows.append(f"    ... y {len(patches) - 6} más")
        return "\n".join(rows)

    def set_field(self, mod: str, asset: str, key: str, value: str, scope: list[str] | None = None) -> None:
        spec = self._load(mod)
        patches = spec.setdefault("patches", [])
        patch = next((p for p in patches if p.get("asset") == asset), None)
        if patch is None:
            patch = {"asset": asset, "ops": []}
            patches.append(patch)
        ops = patch.setdefault("ops", [])
        ops[:] = [o for o in ops if not (o.get("op") == "set" and o.get("key") == key and o.get("scope") == scope)]
        ops.append({"op": "set", "key": key, "value": value, **({"scope": scope} if scope else {})})
        self._save(mod, spec)
        get().ok("mod '%s': %s -> %s = %s", mod, asset.rsplit("/", 1)[-1], key, value)

    def add_op(self, mod: str, asset: str, op: dict) -> None:
        """Añade una operación cualquiera (p. ej. insert_block) al parche de un archivo, sin duplicarla."""
        spec = self._load(mod)
        patches = spec.setdefault("patches", [])
        patch = next((p for p in patches if p.get("asset") == asset), None)
        if patch is None:
            patch = {"asset": asset, "ops": []}
            patches.append(patch)
        if op not in patch["ops"]:
            patch["ops"].append(op)
        self._save(mod, spec)
        get().ok("mod '%s': %s -> %s", mod, asset.rsplit("/", 1)[-1], op.get("op"))

    def set_string(self, mod: str, guid: str, text: str) -> None:
        spec = self._load(mod)
        spec.setdefault("strings", {}).setdefault("set", {})[guid.upper()] = text
        self._save(mod, spec)
        get().ok("mod '%s': texto %s = %s", mod, guid[:8], text)
