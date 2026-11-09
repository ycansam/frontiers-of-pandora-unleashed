"""Rutas y credenciales del proyecto (una sola fuente de verdad)."""
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Config:
    game: Path
    extractor: Path
    work: Path
    mods: Path
    key: str
    iv: str

    @property
    def runtime_dir(self) -> Path:
        return ROOT / "runtime"

    @property
    def index_file(self) -> Path:
        return self.work / "assets.txt"

    @property
    def manifest_file(self) -> Path:
        return self.work / "installed.json"


def _read_key(work: Path) -> tuple[str, str]:
    values = {}
    for line in (work / "key.txt").read_text(encoding="utf-8").splitlines():
        if "=" in line:
            name, value = line.split("=", 1)
            values[name.strip()] = value.strip()
    return values["key"], values["iv"]


def load() -> Config:
    work = ROOT / "work"
    key, iv = _read_key(work)
    return Config(
        game=Path(r"C:\Program Files (x86)\Steam\steamapps\common\AFOP"),
        extractor=ROOT / "tools" / "fop-extract" / "bin" / "Release" / "net8.0" / "fop-extract.exe",
        work=work,
        mods=ROOT / "mods",
        key=key,
        iv=iv,
    )
