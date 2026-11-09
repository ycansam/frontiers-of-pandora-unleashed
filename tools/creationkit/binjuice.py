"""Juice binario (`binjuice`): texto Juice troceado en piezas separadas por NUL.

Cabecera: `binjuice`, número. Una línea Juice = piezas separadas por un NUL; el fin de línea/indentación son
varios NUL seguidos. Se edita a nivel de piezas, así que reescribir sin cambios devuelve los mismos bytes.
"""
import hashlib
import json
import re
from dataclasses import dataclass

MAGIC = b"binjuice\0"
_NUMBER = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")


def is_binjuice(data: bytes) -> bool:
    return data.startswith(MAGIC)


def tokens(data: bytes) -> list[bytes]:
    return data.split(b"\0")


def join(parts: list[bytes]) -> bytes:
    return b"\0".join(parts)


def _runs(parts: list[bytes]) -> list[tuple[int, int]]:
    """(inicio, fin) de cada tramo de piezas no vacías consecutivas (= una línea)."""
    runs, start = [], None
    for i, part in enumerate(parts):
        if part and start is None:
            start = i
        elif not part and start is not None:
            runs.append((start, i))
            start = None
    if start is not None:
        runs.append((start, len(parts)))
    return runs


def to_text(data: bytes) -> str:
    """Vista en texto Juice (sangría por llaves) para leer y analizar; no se usa para escribir."""
    parts = tokens(data)
    lines, depth = [], 0
    for n, (start, end) in enumerate(_runs(parts)):
        words = [p.decode("latin-1") for p in parts[start:end]]
        if n == 0 and words[0] == "binjuice":
            words = words[2:]  # cabecera: magic + versión
            if not words:
                continue
        out, i = [], 0
        while i < len(words):
            if words[i] == "uid" and i > 0 and words[i - 1] == "<" and i + 1 < len(words):
                out.append("uid=" + words[i + 1])
                i += 2
            else:
                out.append(words[i])
                i += 1
        if out[0] == "}":
            depth -= 1
        lines.append("\t" * max(depth, 0) + " ".join(out))
        if out[-1] == "{":
            depth += 1
    return "\r\n".join(lines) + "\r\n"


from .juice import PatchError  # noqa: E402  (la misma excepción que el Juice de texto)


def _set_value(parts: list[bytes], start: int, end: int, value: str) -> None:
    words = value.split(" ") if end - start > 2 else [value]  # valor de varias piezas solo si ya lo era
    parts[start + 1:end] = [w.encode("latin-1") for w in words]


def _scale_value(parts: list[bytes], start: int, key: str, factor: float) -> None:
    found = _NUMBER.search(parts[start + 1].decode("latin-1"))
    if not found:
        raise PatchError(f"{key} no tiene número")
    scaled = float(found.group(0)) * factor
    parts[start + 1] = (f"{scaled:.6g}" if scaled != int(scaled) else f"{scaled:.1f}").encode("latin-1")


def _scoped_runs(parts: list[bytes]) -> list[tuple[int, int, list[str]]]:
    """Cada línea con la ruta de bloques que la contiene (cabeceras `Tipo Nombre` de los `{` abiertos)."""
    stack: list[str] = []
    out: list[tuple[int, int, list[str]]] = []
    header = ""
    for start, end in _runs(parts):
        words = [p.decode("latin-1") for p in parts[start:end]]
        if words == ["{"]:
            stack.append(header)
        elif words == ["}"]:
            if stack:
                stack.pop()
        else:
            header = " ".join(words[:2])
            out.append((start, end, list(stack)))
    return out


@dataclass
class _Block:
    path: list[str]      # cabeceras de los bloques abiertos, incluida la suya (la última)
    start: int           # índice de la primera pieza de su cabecera
    end: int             # índice justo después de su `}`
    inner_end: int       # índice justo después de la última línea de su contenido


def _blocks(parts: list[bytes]) -> list[_Block]:
    stack: list[tuple[str, int]] = []
    out: list[_Block] = []
    header, header_start, last_end = "", 0, 0
    for start, end in _runs(parts):
        words = [p.decode("latin-1") for p in parts[start:end]]
        if words == ["{"]:
            stack.append((header, header_start))
        elif words == ["}"]:
            if stack:
                name, begin = stack.pop()
                out.append(_Block([h for h, _ in stack] + [name], begin, end, last_end))
        else:
            header, header_start = " ".join(words[:2]), start
        last_end = end
    return out


def _find_block(blocks: list[_Block], scope: list[str]) -> _Block:
    for block in blocks:
        if block.path[-1] == scope[-1] and _in_scope(block.path, scope):
            return block
    raise PatchError("bloque no encontrado: " + " > ".join(scope))


def _fresh_uid(old: bytes, salt: str) -> bytes:
    return hashlib.sha1(old + salt.encode()).hexdigest()[:32].upper().encode()


def insert_block(parts: list[bytes], op: dict) -> list[bytes]:
    """Crea un bloque nuevo copiando uno existente (`from`) al final de otro (`into`).

    op: {"op": "insert_block", "into": [cabeceras del bloque padre], "from": [cabeceras del bloque modelo],
         "set": {clave: valor}, "rename": {pieza: pieza}}.
    Los UID que DEFINE el bloque copiado (`< uid X >`) se regeneran; las referencias (tras `=`) se conservan.
    """
    blocks = _blocks(parts)
    parent, template = _find_block(blocks, op["into"]), _find_block(blocks, op["from"])
    clone = list(parts[template.start:template.end])
    gap = 0
    while template.start - gap - 1 >= 0 and parts[template.start - gap - 1] == b"":
        gap += 1
    salt = json.dumps(op, sort_keys=True)
    for i in range(1, len(clone)):
        if clone[i - 1] == b"uid" and len(clone[i]) == 32:
            clone[i] = _fresh_uid(clone[i], salt)
    for old, new in (op.get("rename") or {}).items():
        clone = [new.encode("latin-1") if p == old.encode("latin-1") else p for p in clone]
    for key, value in (op.get("set") or {}).items():
        hits = [(s, e) for s, e in _runs(clone) if clone[s] == key.encode("latin-1") and e - s >= 2]
        if not hits:
            raise PatchError(f"clave no encontrada en el bloque copiado: {key}")
        start, end = hits[0]
        clone[start + 1:end] = [str(value).encode("latin-1")]
    at = parent.inner_end
    return parts[:at] + [b""] * gap + clone + parts[at:]


def insert_field(parts: list[bytes], op: dict) -> list[bytes]:
    """Añade la línea `key value` justo después de la línea modelo `after` dentro del bloque `into`.

    op: {"op": "insert_field", "into": [cabeceras], "after": "claveModelo", "key": "nueva", "value": "TRUE" | [piezas]}.
    La línea nueva copia el separador NUL de la modelo (misma profundidad). `value` puede ser una lista de piezas.
    """
    scope = op.get("into") or []
    model = next(((s, e) for s, e, path in _scoped_runs(parts)
                  if parts[s] == op["after"].encode("latin-1") and _in_scope(path, scope)), None)
    if model is None:
        raise PatchError(f"línea modelo no encontrada: {op['after']}" + (f" en {' > '.join(scope)}" if scope else ""))
    start, end = model
    gap = 0
    while start - gap - 1 >= 0 and parts[start - gap - 1] == b"":
        gap += 1
    value = op["value"] if isinstance(op["value"], list) else [op["value"]]
    new_line = [op["key"].encode("latin-1")] + [str(v).encode("latin-1") for v in value]
    return parts[:end] + [b""] * gap + new_line + parts[end:]


def _in_scope(path: list[str], scope: list[str]) -> bool:
    """¿Aparecen las cabeceras de `scope`, en ese orden, en la ruta de bloques? (se pueden saltar niveles)"""
    remaining = iter(path)
    return all(any(header == wanted for header in remaining) for wanted in scope)


def apply_ops(data: bytes, ops: list[dict]) -> bytes:
    """Operaciones `set` y `scale` sobre la primera línea cuya primera pieza sea la clave (todas con "all").

    `scope` (opcional): cabeceras de bloque `Tipo Nombre` que deben contener la línea, de fuera a dentro y en
    ese orden, p. ej. ["FactionRelations Navi", "FactionRelation Player"]; se pueden saltar bloques intermedios.
    """
    parts = tokens(data)
    for op in ops:
        kind, key = op.get("op"), op.get("key", "")
        if kind == "insert_block":
            parts = insert_block(parts, op)
            continue
        if kind == "insert_include":  # añade `include "ruta` tras el último include de la cabecera
            at = max(i for i, x in enumerate(parts) if x == b"include") + 4
            parts = parts[:at] + [b"include", op["path"].encode("latin-1"), b"", b""] + parts[at:]
            continue
        if kind == "insert_field":  # añade una línea `clave valor...` tras otra línea del mismo bloque (su modelo)
            parts = insert_field(parts, op)
            continue
        if kind == "replace_token":  # reemplaza una pieza exacta (p. ej. una ruta) en todo el archivo
            old, new = op["old"].encode("latin-1"), op["new"].encode("latin-1")
            if old not in parts:
                raise PatchError(f"pieza no encontrada: {op['old'][:60]}")
            parts = [new if p == old else p for p in parts]
            continue
        if kind not in ("set", "scale"):
            raise PatchError(f"operación '{kind}' no soportada en binjuice (usa set, scale o insert_block)")
        target = key.encode("latin-1")
        scope = op.get("scope") or []
        matches = [(s, e) for s, e, path in _scoped_runs(parts)
                   if parts[s] == target and e - s >= 2 and _in_scope(path, scope)]
        if not matches:
            raise PatchError(f"clave no encontrada: {key}" + (f" en {' > '.join(scope)}" if scope else ""))
        for start, end in (matches if op.get("all") else matches[:1])[::-1]:  # de atrás a delante: los índices no se mueven
            if kind == "set":
                _set_value(parts, start, end, str(op["value"]))
            else:
                _scale_value(parts, start, key, float(op["factor"]))
    return join(parts)
