"""Genera, compila e instala la DLL proxy (version.dll) con los parches de runtime/patches.json."""
import shutil
import subprocess
from pathlib import Path

from .config import Config
from .doctor import game_running
from .log import get
from .runtime_patches import Patch, PatchStore

MARK = b"AFOPKIT-PROXY"
# exports de C:\Windows\System32\version.dll (el proxy los reenvía todos a la original)
_EXPORTS = ("GetFileVersionInfoA", "GetFileVersionInfoByHandle", "GetFileVersionInfoExA", "GetFileVersionInfoExW",
            "GetFileVersionInfoSizeA", "GetFileVersionInfoSizeExA", "GetFileVersionInfoSizeExW",
            "GetFileVersionInfoSizeW", "GetFileVersionInfoW", "VerFindFileA", "VerFindFileW", "VerInstallFileA",
            "VerInstallFileW", "VerLanguageNameA", "VerLanguageNameW", "VerQueryValueA", "VerQueryValueW")


def _c_bytes(data: bytes) -> str:
    return "{" + ",".join(f"0x{b:02x}" for b in data) + "}"


def header_text(patches: list[Patch]) -> str:
    lines = ["/* GENERADO por 'kit rt build' desde runtime/patches.json: no editar */",
             "typedef struct { const char *name; unsigned rva; const unsigned char *expect; unsigned n;",
             "                 const unsigned char *patch; unsigned m; int enabled; } Patch;"]
    rows = []
    for i, p in enumerate(patches):
        lines.append(f"static const unsigned char E{i}[] = {_c_bytes(p.expect_bytes())};")
        lines.append(f"static const unsigned char P{i}[] = {_c_bytes(p.patch_bytes())};")
        rows.append(f'    {{"{p.name}", 0x{p.rva:X}, E{i}, sizeof E{i}, P{i}, sizeof P{i}, {int(p.enabled)}}}')
    lines.append("static const Patch PATCHES[] = {\n" + ",\n".join(rows) + "\n};")
    lines.append(f"#define PATCH_COUNT {len(patches)}")
    # proxy: cada export salta a la dirección real en la version.dll del sistema (g_real lo rellena DllMain)
    lines.append(f"#define EXPORT_COUNT {len(_EXPORTS)}")
    lines.append("void *g_real[EXPORT_COUNT];")
    lines.append("static const char *EXPORT_NAMES[] = {" + ",".join(f'"{n}"' for n in _EXPORTS) + "};")
    for i, name in enumerate(_EXPORTS):
        lines.append(f'__asm__(".text\\n.globl {name}\\n{name}:\\n\\tjmp *g_real+{8 * i}(%rip)\\n");')
    return "\n".join(lines) + "\n"


def def_text() -> str:
    return "EXPORTS\n" + "\n".join(f"    {n}" for n in _EXPORTS) + "\n"


class RuntimeDll:
    def __init__(self, config: Config):
        self._c = config
        self.store = PatchStore(config.runtime_dir)
        self._out = config.work / "runtime"
        self._dll = self._out / "version.dll"
        self._game_dll = config.game / "version.dll"
        self._game_ini = config.game / "afopkit.ini"

    # ---------- construir ----------
    def build(self) -> Path:
        log = get()
        patches = self.store.all()
        if not patches:
            raise LookupError("no hay parches en runtime/patches.json (añade uno con 'kit rt add')")
        for p in patches:
            p.validate()
        gcc = shutil.which("gcc")
        if not gcc:
            raise FileNotFoundError("falta gcc (WinLibs): instálalo con winget (BrechtSanders.WinLibs.POSIX.UCRT)")
        self._out.mkdir(parents=True, exist_ok=True)
        (self._out / "patches.h").write_text(header_text(patches), encoding="utf-8")
        (self._out / "version.def").write_text(def_text(), encoding="utf-8")
        cmd = [gcc, "-shared", "-O2", "-s", "-static", "-o", str(self._dll), str(self._c.runtime_dir / "dll" / "afopkit.c"),
               str(self._out / "version.def"), "-I", str(self._out)]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError("fallo al compilar la DLL:\n" + result.stderr[-1500:])
        if MARK not in self._dll.read_bytes():
            raise RuntimeError("la DLL compilada no lleva la marca AFOPKIT")
        self.build_mod()
        log.ok("DLL construida: %s (%d parche(s))", self._dll, len(patches))
        return self._dll

    def build_mod(self) -> Path:
        """Solo la logica recargable (rda_mod.dll): el juego abierto la recoge sola, sin reiniciar."""
        self._out.mkdir(parents=True, exist_ok=True)
        (self._out / "patches.h").write_text(header_text(self.store.all()), encoding="utf-8")
        out, tmp = self._out / "rda_mod.dll", self._out / "rda_mod.tmp"
        r = subprocess.run([shutil.which("gcc") or "gcc", "-shared", "-O2", "-s", "-static", "-o", str(tmp),
                            str(self._c.runtime_dir / "dll" / "rda_mod.c"), "-I", str(self._out)], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("fallo al compilar rda_mod.dll:\n" + r.stderr[-1500:])
        tmp.replace(out)
        get().ok("modulo recargable construido: %s", out)
        return out

    # ---------- instalar ----------
    def _ours(self) -> bool:
        return self._game_dll.exists() and MARK in self._game_dll.read_bytes()

    def sync_ini(self) -> None:
        """Escribe afopkit.ini con el estado activado/desactivado de cada parche (no hace falta recompilar)."""
        rows = ["[patches]"] + [f"{p.name}={int(p.enabled)}" for p in self.store.all()]
        self._game_ini.write_text("\n".join(rows) + "\n", encoding="utf-8")

    def install(self) -> None:
        log = get()
        if game_running():
            raise FileExistsError("el juego está abierto: ciérralo antes de instalar la DLL")
        if not self._dll.exists():
            self.build()
        if self._game_dll.exists() and not self._ours():
            raise FileExistsError(f"{self._game_dll} existe y no es de AFOPKit: no lo piso")
        shutil.copy2(self._dll, self._game_dll)
        self.sync_ini()
        self.store.history("DLL INSTALADA con " + ", ".join(f"{p.name}={int(p.enabled)}" for p in self.store.all()))
        log.ok("DLL instalada en %s (registro en afopkit_log.txt dentro de la carpeta del juego)", self._game_dll)

    def uninstall(self) -> None:
        log = get()
        if game_running():
            raise FileExistsError("el juego está abierto: ciérralo antes de desinstalar la DLL")
        if self._game_dll.exists():
            if not self._ours():
                raise FileExistsError(f"{self._game_dll} no es de AFOPKit: no lo borro")
            self._game_dll.unlink()
        self._game_ini.unlink(missing_ok=True)
        log.ok("DLL desinstalada")

    def status(self) -> str:
        installed = self._ours()
        rows = [f"DLL construida: {'sí' if self._dll.exists() else 'no'}   instalada en el juego: {'sí' if installed else 'no'}"]
        for p in self.store.all():
            rows.append(f"  [{'x' if p.enabled else ' '}] {p.name:28} base+0x{p.rva:X}  {p.status:10} {p.note[:70]}")
        return "\n".join(rows)
