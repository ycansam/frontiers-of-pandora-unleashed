"""Ciclo de vida de un mod: construir -> instalar -> desinstalar.

Un mod es la carpeta mods/<nombre>/ con mod.json:
  {"patches": [{"asset": "blue/...", "ops": [...], "to": "ruta de destino opcional"}], "files": {"blue/...": "ruta/relativa/al/mod"}}
"""
import json
import shutil
from pathlib import Path

from .config import Config
from .extractor import Extractor
from .log import get
from .juice import PatchError, apply_ops
from .localization import DEFAULT_LANGS, LocalizationBuilder, item_name_guid


class ModManager:
    def __init__(self, config: Config, extractor: Extractor):
        self._c = config
        self._x = extractor

    def _mod_dir(self, name: str) -> Path:
        path = self._c.mods / name
        if not (path / "mod.json").exists():
            raise FileNotFoundError(f"No existe {path / 'mod.json'}")
        return path

    def _load_manifest(self) -> dict:
        if self._c.manifest_file.exists():
            return json.loads(self._c.manifest_file.read_text(encoding="utf-8"))
        return {}

    def _save_manifest(self, manifest: dict) -> None:
        self._c.manifest_file.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    def build(self, name: str) -> list[str]:
        """Extrae los originales, aplica los parches y deja el resultado en mods/<n>/out/."""
        mod_dir = self._mod_dir(name)
        spec = json.loads((mod_dir / "mod.json").read_text(encoding="utf-8"))
        out = mod_dir / "out"
        if out.exists():
            shutil.rmtree(out)
        originals = self._c.work / "originals"
        built = []
        log = get()
        log.info("construyendo mod '%s'", name)
        label_edits: dict[str, tuple[str, str]] = {}
        for guid, text in spec.get("strings", {}).get("set", {}).items():
            label_edits[guid.upper()] = ("", text)
        for patch in spec.get("patches", []):
            asset = patch["asset"]
            source = self._x.extract(asset, originals)
            target = out / patch.get("to", asset)  # "to": el resultado se instala en otra ruta del juego
            target.parent.mkdir(parents=True, exist_ok=True)
            before = source.read_bytes()
            if "label_prefix" in patch:  # renombra el objeto en el juego (los textos viven en la localización)
                guid = item_name_guid(before.decode("latin-1"))
                if guid:
                    label_edits[guid] = (patch["label_prefix"], "")
                else:
                    log.warning("sin nombre localizable: %s", asset)
            if not patch.get("ops"):
                continue
            try:
                after = apply_ops(before, patch["ops"])
            except PatchError as error:
                if not patch.get("optional"):
                    raise
                log.warning("omitido (opcional) %s: %s", asset, error)
                continue
            target.write_bytes(after)
            log.ok("parcheado %s: %d operación(es), %d -> %d bytes", asset, len(patch["ops"]), len(before), len(after))
            built.append(patch.get("to", asset))
        for asset, relative in spec.get("files", {}).items():
            target = out / asset
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(mod_dir / relative, target)
            log.ok("archivo propio añadido: %s", asset)
            built.append(asset)
        if label_edits:
            langs = spec.get("strings", {}).get("langs", DEFAULT_LANGS)
            built += LocalizationBuilder(self._x, originals).build(out, label_edits, langs)
        log.ok("mod '%s' construido: %d archivo(s)", name, len(built))
        return built

    def install(self, name: str) -> list[str]:
        out = self._mod_dir(name) / "out"
        if not out.exists():
            self.build(name)
        manifest = self._load_manifest()
        owned = {f for files in manifest.values() for f in files}
        installed = []
        for source in sorted(p for p in out.rglob("*") if p.is_file()):
            relative = source.relative_to(out).as_posix()
            destination = self._c.game / relative
            if destination.exists() and relative not in owned:
                get().error("conflicto: %s ya existe en el juego y no es de ningún mod", relative)
                raise FileExistsError(f"El juego ya tiene {relative} y no es de ningún mod")
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
            get().info("copiado al juego: %s", relative)
            installed.append(relative)
        manifest[name] = installed
        self._save_manifest(manifest)
        get().ok("mod '%s' instalado (%d archivo[s]); se aplica al reiniciar el juego", name, len(installed))
        return installed

    def uninstall(self, name: str) -> list[str]:
        manifest = self._load_manifest()
        files = manifest.pop(name, [])
        for relative in files:
            path = self._c.game / relative
            if path.exists():
                path.unlink()
                get().info("borrado del juego: %s", relative)
            else:
                get().warning("ya no existía: %s", relative)
            for parent in path.parents:  # limpia carpetas vacías sin salir de la carpeta del juego
                if parent == self._c.game or parent.exists() and any(parent.iterdir()):
                    break
                if parent.exists():  # si ya no está (instalación a medias), sigue con la siguiente
                    parent.rmdir()
        self._save_manifest(manifest)
        get().ok("mod '%s' desinstalado (%d archivo[s])", name, len(files))
        return files

    def status(self) -> dict:
        return self._load_manifest()
