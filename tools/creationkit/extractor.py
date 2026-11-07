"""Búsqueda y extracción de assets del juego mediante fop-extract."""
import os
import subprocess
from pathlib import Path

from .config import Config
from .log import get


class Extractor:
    def __init__(self, config: Config):
        self._c = config

    def _run(self, *args: str) -> subprocess.CompletedProcess:
        env = {**os.environ, "FOP_KEY": self._c.key, "FOP_IV": self._c.iv}
        return subprocess.run(
            [str(self._c.extractor), str(self._c.game), *args],
            env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
        )

    def build_index(self) -> int:
        """Vuelca la lista completa de assets a work/assets.txt."""
        result = self._run("list", ".", "3000000")
        names = [l.strip().lstrip("﻿") for l in result.stdout.splitlines() if "/" in l]
        self._c.work.mkdir(parents=True, exist_ok=True)
        self._c.index_file.write_text("\n".join(names), encoding="utf-8")
        return len(names)

    def find(self, text: str, limit: int) -> list[str]:
        if not self._c.index_file.exists():
            self.build_index()
        needle = text.lower()
        hits = []
        with self._c.index_file.open(encoding="utf-8") as f:
            for line in f:
                name = line.strip()
                if needle in name.lower():
                    hits.append(name)
                    if len(hits) >= limit:
                        break
        return hits

    def sample_each_extension(self, per_extension: int, out_dir: Path) -> str:
        """Extrae N muestras de cada extensión del juego en una sola pasada."""
        get().info("extrayendo %d muestra(s) por extensión...", per_extension)
        result = self._run("sample", str(per_extension), str(out_dir))
        line = (result.stdout.strip().splitlines() or ["?"])[-1]
        get().ok("%s", line)
        return line

    def dump_matching(self, text: str, out_dir: Path) -> None:
        """Extrae de una sola vez todos los assets cuya ruta contiene `text` (mucho más rápido que uno a uno)."""
        get().info("extrayendo en bloque: *%s*", text)
        result = self._run("dump", text, str(out_dir))
        get().ok("bloque '%s': %s", text, (result.stdout.strip().splitlines() or ["?"])[-1])

    def extract(self, asset: str, out_dir: Path) -> Path:
        """Extrae un asset a out_dir/<ruta del asset>; devuelve la ruta del archivo."""
        log = get()
        target = out_dir / asset
        if target.exists():
            log.info("extracción en caché: %s", asset)
            return target
        log.info("extrayendo del juego: %s", asset)
        result = self._run("dump", asset, str(out_dir))
        if not target.exists():
            log.error("extracción fallida: %s | %s", asset, (result.stdout + result.stderr).strip()[-300:])
            raise FileNotFoundError(f"No se pudo extraer: {asset}")
        log.ok("extraído %s (%d bytes)", asset, target.stat().st_size)
        return target
