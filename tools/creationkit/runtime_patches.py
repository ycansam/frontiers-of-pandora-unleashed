"""Catálogo de parches de memoria del ejecutable (runtime/patches.json): modelo, validación y guion Frida."""
import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

STATES = ("probado", "sin probar", "inutil")
_HEX = re.compile(r"^(?:[0-9a-fA-F]{2}\s*)+$")


@dataclass
class Patch:
    name: str
    rva: int
    expect: str      # bytes originales esperados (hex separado por espacios)
    patch: str       # bytes nuevos; no más largos que `expect`
    note: str = ""
    status: str = "sin probar"
    enabled: bool = False

    def expect_bytes(self) -> bytes:
        return bytes.fromhex(self.expect)

    def patch_bytes(self) -> bytes:
        return bytes.fromhex(self.patch)

    def validate(self) -> None:
        if not re.fullmatch(r"[a-z0-9_]+", self.name):
            raise ValueError(f"nombre '{self.name}': solo minúsculas, números y _")
        for label, text in (("expect", self.expect), ("patch", self.patch)):
            if not _HEX.match(text):
                raise ValueError(f"{self.name}: '{label}' no es hex válido")
        e, p = self.expect_bytes(), self.patch_bytes()
        if not p or len(p) > len(e):
            raise ValueError(f"{self.name}: el parche ({len(p)} B) debe caber en lo esperado ({len(e)} B)")
        if e[:len(p)] == p:
            raise ValueError(f"{self.name}: el parche coincide con el original (no cambia nada)")
        if self.status not in STATES:
            raise ValueError(f"{self.name}: estado '{self.status}' no válido {STATES}")


def _norm(text: str) -> str:
    return " ".join(text.lower().split())


class PatchStore:
    def __init__(self, folder: Path):
        self._file = folder / "patches.json"

    def all(self) -> list[Patch]:
        if not self._file.exists():
            return []
        raw = json.loads(self._file.read_text(encoding="utf-8"))["patches"]
        return [Patch(p["name"], int(p["rva"], 16), _norm(p["expect"]), _norm(p["patch"]),
                      p.get("note", ""), p.get("status", "sin probar"), p.get("enabled", False)) for p in raw]

    def save(self, patches: list[Patch]) -> None:
        rows = [{**asdict(p), "rva": hex(p.rva)} for p in patches]
        self._file.parent.mkdir(parents=True, exist_ok=True)
        self._file.write_text(json.dumps({"patches": rows}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    def get(self, name: str) -> Patch:
        for p in self.all():
            if p.name == name:
                return p
        raise LookupError(f"parche '{name}' no existe (mira 'kit rt list')")

    def history(self, text: str) -> None:
        """Anota una línea fechada en runtime/historial.md (se crea con cabecera la primera vez)."""
        path = self._file.parent / "historial.md"
        if not path.exists():
            path.write_text("# Historial de parches de memoria\n\nUna línea por cambio: fecha · evento.\n\n", encoding="utf-8")
        with path.open("a", encoding="utf-8") as f:
            f.write(f"- {datetime.now():%Y-%m-%d %H:%M} · {text}\n")

    def add(self, patch: Patch) -> None:
        patch.validate()
        patches = self.all()
        if any(p.name == patch.name for p in patches):
            raise FileExistsError(f"ya existe el parche '{patch.name}'")
        self.save(patches + [patch])
        self.history(f"AÑADIDO `{patch.name}` base+0x{patch.rva:X} [{patch.status}] {patch.note}")

    def update(self, name: str, **changes) -> None:
        patches = self.all()
        target = next((p for p in patches if p.name == name), None)
        if target is None:
            raise LookupError(f"parche '{name}' no existe (mira 'kit rt list')")
        for key, value in changes.items():
            setattr(target, key, value)
        target.validate()
        self.save(patches)
        self.history(f"CAMBIADO `{name}`: " + ", ".join(f"{k}={v}" for k, v in changes.items()))


def frida_script(patch: Patch) -> str:
    """Guion Frida (REA `instrument_with_frida`) que aplica el parche en vivo comprobando antes los bytes."""
    body = ", ".join(f"0x{b:02x}" for b in patch.patch_bytes())
    return (
        "var b=Process.enumerateModules()[0].base; var a=b.add(0x%X);\n"
        "function hx(p,n){return Array.from(new Uint8Array(p.readByteArray(n))).map(x=>('0'+x.toString(16)).slice(-2)).join(' ');}\n"
        "if(hx(a,%d)==='%s'){ Memory.patchCode(a,%d,function(c){c.writeByteArray([%s]);}); send('%s OK'); }\n"
        "else send('%s: bytes inesperados '+hx(a,%d));"
    ) % (patch.rva, len(patch.expect_bytes()), patch.expect, len(patch.patch_bytes()), body, patch.name, patch.name, len(patch.expect_bytes()))
