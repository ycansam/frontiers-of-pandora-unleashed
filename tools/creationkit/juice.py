"""Edición de texto Juice (.mstat, .blueitemtype, .juice...). Conserva bytes y saltos de línea.

Operaciones (dict):
  {"op": "set",     "key": "myStatValue", "value": "1500.0"}   cambia el valor de una clave
  {"op": "scale",   "key": "myStatValue", "factor": 100}       multiplica el primer número de la clave
  {"op": "replace", "find": "texto", "with": "otro"}           reemplazo literal
Opcional en todas: "all": true (por defecto solo la primera coincidencia).
"""
import re

_NUMBER = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")


class PatchError(Exception):
    pass


def _key_line(key: str) -> re.Pattern:
    return re.compile(r"(?m)^([ \t]*)" + re.escape(key) + r"([ \t]+)(.*?)(\r?)$")


def _set(text: str, op: dict) -> str:
    pattern = _key_line(op["key"])
    count = 0 if op.get("all") else 1
    new, n = pattern.subn(lambda m: f"{m.group(1)}{op['key']}{m.group(2)}{op['value']}{m.group(4)}", text, count=count)
    if n == 0:
        raise PatchError(f"clave no encontrada: {op['key']}")
    return new


def _scale(text: str, op: dict) -> str:
    pattern = _key_line(op["key"])
    factor = float(op["factor"])

    def repl(m: re.Match) -> str:
        value = m.group(3)
        found = _NUMBER.search(value)
        if not found:
            raise PatchError(f"{op['key']} no tiene número: {value}")
        scaled = float(found.group(0)) * factor
        formatted = f"{scaled:.6g}" if scaled != int(scaled) else f"{scaled:.1f}"
        value = value[:found.start()] + formatted + value[found.end():]
        return f"{m.group(1)}{op['key']}{m.group(2)}{value}{m.group(4)}"

    count = 0 if op.get("all") else 1
    new, n = pattern.subn(repl, text, count=count)
    if n == 0:
        raise PatchError(f"clave no encontrada: {op['key']}")
    return new


def _replace(text: str, op: dict) -> str:
    if op["find"] not in text:
        raise PatchError(f"texto no encontrado: {op['find'][:40]}")
    return text.replace(op["find"], op["with"]) if op.get("all") else text.replace(op["find"], op["with"], 1)


def _insert_field(text: str, op: dict) -> str:
    """Añade `\tclave valor` como primera línea del bloque principal (tras la primera `{` en columna 0).

    op: {"op": "insert_field", "key": "myCampo", "value": "TRUE"}. Si el campo ya existe en el archivo no hace nada.
    Conserva el salto de línea del archivo. El bloque debe empezar en una cabecera `Tipo nombre < uid=... >`.
    """
    if re.search(r"(?m)^\t" + re.escape(op["key"]) + r"\b", text):
        return text
    brace = re.search(r"(?m)^\{[ \t]*((?:\r?\n)+)", text)
    if brace is None:
        raise PatchError("bloque principal no encontrado")
    nl = brace.group(1)
    return text[:brace.end()] + f"\t{op['key']} {op['value']}" + nl + text[brace.end():]


def _deactivate_volume_type(text: str, op: dict) -> str:
    """Capas de mapa en texto: pone `isActive = false` en todos los volúmenes (coreVolume) del tipo `type`.

    op: {"op": "deactivate_volume_type", "type": "VolumeModifier_SafeZone"}. También acepta "also": {campo: valor}
    para fijar otros booleanos del mismo volumen (p. ej. shouldHolsterWeapon).
    """
    quote = chr(34)
    pattern = re.compile(r"(isActive = )true(,(?:(?!coreVolume).)*?type = " + quote + re.escape(op["type"]) + quote + ")", re.S)
    new, count = pattern.subn(lambda m: m.group(1) + "false" + m.group(2), text)
    if count == 0 and "isActive = false" not in text:
        raise PatchError(f"no hay volúmenes activos del tipo {op['type']}")
    for key, value in (op.get("also") or {}).items():
        new = re.sub(r"(" + re.escape(key) + r" = )(true|false)", lambda m: m.group(1) + str(value), new)
    return new


def _remove_volume_modifier(text: str, op: dict) -> str:
    """Capas de mapa en texto: quita de `modifiers` la entrada `{ type = "<type>", ... }` (el volumen queda sin ese efecto, active o no).

    op: {"op": "remove_volume_modifier", "type": "VolumeModifier_NarrativeEncounterSafeZone"}.
    """
    quote = chr(34)
    pattern = re.compile(r"\{\s*type = " + quote + re.escape(op["type"]) + quote + r",?[^{}]*\},?")
    new, count = pattern.subn("", text)
    if count == 0:
        raise PatchError(f"no hay modificadores del tipo {op['type']}")
    return new


_OPS = {"set": _set, "scale": _scale, "replace": _replace, "insert_field": _insert_field,
        "deactivate_volume_type": _deactivate_volume_type, "remove_volume_modifier": _remove_volume_modifier}


def read_text(data: bytes) -> str:
    """Texto de un archivo de datos: Juice, binjuice (vista reconstruida) o BV2 (sus cadenas, una por línea)."""
    from . import binjuice, bv2
    if binjuice.is_binjuice(data):
        return binjuice.to_text(data)
    if bv2.is_bv2(data):
        try:
            return chr(10).join(bv2.strings(data))
        except ValueError:
            return ""
    return data.decode("latin-1")


def apply_ops(data: bytes, ops: list[dict]) -> bytes:
    from . import binjuice, bv2
    if binjuice.is_binjuice(data):
        return binjuice.apply_ops(data, ops)
    if bv2.is_bv2(data):
        try:
            return bv2.apply_ops(data, ops)
        except bv2.Bv2Error as error:
            raise PatchError(str(error)) from error
    text = data.decode("latin-1")
    for op in ops:
        handler = _OPS.get(op.get("op"))
        if handler is None:
            raise PatchError(f"operación desconocida: {op.get('op')}")
        text = handler(text, op)
    return text.encode("latin-1")
