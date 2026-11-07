"""Grafo de referencias entre objetos: salientes (qué usa), entrantes (quién lo usa) y cadenas indirectas."""
import re
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path

from .catalog import BV2_KINDS, Entry
from .juice import read_text

_QUOTED_PATH = re.compile(r'"((?:[\w .\-]+/)+[\w .\-]+\.[A-Za-z0-9]{2,20})"')
_BARE_PATH = re.compile(r"(?:^|[\s=])((?:[\w.\-]+/)+[\w.\-]+\.[A-Za-z0-9]{2,20})(?=\s|$)")
_HEX32 = re.compile(r"(?<![#\w])([0-9A-Fa-f]{32})(?!\w)")
_DEFINES = re.compile(r"<\s*uid=([0-9A-Fa-f]{32})")
_FIELD = re.compile(r"^\t(\w+)")


@dataclass(frozen=True)
class Edge:
    field: str
    target: str  # asset del catálogo, o ruta de un archivo no catalogado


class Graph:
    def __init__(self, entries: list[Entry], originals: Path):
        self._by_asset = {e.asset.lower(): e for e in entries}
        self._by_uid = {e.uid.upper(): e for e in entries if e.uid}
        # ids de objetos de datos (no BV2) para casar con cadenas sueltas de misiones, diálogos y scripts
        self._by_ident = {e.ident: e for e in entries if e.kind not in BV2_KINDS.values() and len(e.ident) >= 8}
        self._out: dict[str, list[Edge]] = {}
        self._in: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for entry in entries:
            edges = self._extract(entry, read_text((originals / entry.asset).read_bytes()))
            self._out[entry.asset] = edges
            for edge in edges:
                self._in[edge.target].append((entry.asset, edge.field))

    def _extract(self, entry: Entry, text: str) -> list[Edge]:
        own = {u.upper() for u in _DEFINES.findall(text)}
        edges: dict[tuple[str, str], Edge] = {}
        field = "include"
        is_bv2 = entry.kind in BV2_KINDS.values()
        for line in text.splitlines():
            if is_bv2:  # en BV2 cada línea es una cadena: id de un objeto o ruta completa de otro archivo
                text_line = line.strip()
                hit = self._by_ident.get(text_line) or self._by_asset.get(text_line.lower())
                if hit and hit.asset != entry.asset:
                    edges[("string", hit.asset)] = Edge("string", hit.asset)
                elif "/" in text_line and "." in text_line.rsplit("/", 1)[-1] and text_line.lower() != entry.asset.lower():
                    edges[("string", text_line)] = Edge("string", text_line)
            head = _FIELD.match(line)
            if head:
                field = head.group(1)
            elif line and not line.startswith(("\t", "{", "}")):
                field = "include" if line.startswith("include") else field
            for path in _QUOTED_PATH.findall(line) + _BARE_PATH.findall(line):
                found = self._by_asset.get(path.lower())
                target = found.asset if found else path
                if target != entry.asset:
                    edges[(field, target)] = Edge(field, target)
            for uid in _HEX32.findall(line):
                found = self._by_uid.get(uid.upper())
                if found and uid.upper() not in own and found.asset != entry.asset:
                    edges[(field, found.asset)] = Edge(field, found.asset)
        return list(edges.values())

    def out(self, asset: str) -> list[Edge]:
        return self._out.get(asset, [])

    def incoming(self, asset: str) -> list[tuple[str, str]]:
        return self._in.get(asset, [])

    def walk(self, asset: str, depth: int, up: bool = False, limit: int = 300) -> list[tuple[int, str, str]]:
        """Recorrido en anchura: (nivel, campo, asset). `up` sigue las referencias entrantes."""
        seen, rows, queue = {asset}, [], deque([(asset, 0)])
        while queue and len(rows) < limit:
            current, level = queue.popleft()
            if level >= depth:
                continue
            neighbours = self.incoming(current) if up else [(e.target, e.field) for e in self.out(current)]
            for target, field in neighbours:
                if target in seen:
                    continue
                seen.add(target)
                rows.append((level + 1, field, target))
                queue.append((target, level + 1))
        return rows
