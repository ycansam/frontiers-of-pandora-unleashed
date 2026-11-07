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


_OPS = {"set": _set, "scale": _scale, "replace": _replace}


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
    from . import binjuice
    if binjuice.is_binjuice(data):
        return binjuice.apply_ops(data, ops)
    text = data.decode("latin-1")
    for op in ops:
        handler = _OPS.get(op.get("op"))
        if handler is None:
            raise PatchError(f"operación desconocida: {op.get('op')}")
        text = handler(text, op)
    return text.encode("latin-1")
