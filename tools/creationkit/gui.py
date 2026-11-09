"""Ventana del Creation Kit: mods, buscador de assets y registro en vivo."""
import threading
import tkinter as tk
from tkinter import ttk

from tkinter import simpledialog

from . import catalog, refs
from .config import Config
from .editor import ModStore, parse_fields
from .juice import read_text
from .localization import item_name_guid
from .extractor import Extractor
from .gui_herramientas import HerramientasPanel
from .gui_runtime import RuntimePanel
from .log import get
from .mods import ModManager

_COLORS = {"OK": "#2e9e4f", "ERROR": "#d64545", "WARN": "#c98a00", "INFO": "#444444"}


class KitWindow:
    def __init__(self, config: Config, extractor: Extractor, mods: ModManager):
        self._c, self._x, self._m = config, extractor, mods
        self._store = ModStore(config)
        self._asset: str | None = None
        self._guid: str | None = None
        self._log_pos = 0
        self._root = tk.Tk()
        self._root.title("Avatar FoP - Mini Creation Kit")
        self._root.geometry("1100x720")
        self._build_ui()
        self._refresh_mods()
        self._target_box["values"] = self._store.names()
        self._poll_log()

    # ---------- construcción de la interfaz ----------
    def _build_ui(self) -> None:
        top = ttk.Frame(self._root, padding=8)
        top.pack(fill="both", expand=True)
        left = ttk.LabelFrame(top, text="Mods", padding=6)
        left.pack(side="left", fill="y")
        self._mod_list = tk.Listbox(left, width=28, height=14, exportselection=False)
        self._mod_list.pack(fill="y")
        for text, action in (("Construir", self._m.build), ("Instalar", self._m.install),
                             ("Desinstalar", self._m.uninstall)):
            ttk.Button(left, text=text, command=lambda a=action: self._run_on_mod(a)).pack(fill="x", pady=2)
        self._state = ttk.Label(left, text="", wraplength=200)
        self._state.pack(pady=8)
        RuntimePanel(left, self._c).pack(fill="x", pady=(8, 0))
        HerramientasPanel(left, self._c, self._probar_mod).pack(fill="both", expand=True, pady=(8, 0))

        mid = ttk.LabelFrame(top, text="Buscar assets", padding=6)
        mid.pack(side="left", fill="both", expand=True, padx=8)
        self._query = tk.StringVar()
        bar = ttk.Frame(mid)
        bar.pack(fill="x")
        self._kind = tk.StringVar(value="(todos los tipos)")
        self._kind_box = ttk.Combobox(bar, textvariable=self._kind, state="readonly", width=34)
        self._kind_box.pack(side="left")
        self._kind_box.bind("<<ComboboxSelected>>", lambda _e: self._search())
        entry = ttk.Entry(bar, textvariable=self._query)
        entry.pack(side="left", fill="x", expand=True, padx=4)
        entry.bind("<Return>", lambda _e: self._search())
        ttk.Button(bar, text="Reconstruir catálogo", command=self._rebuild_catalog).pack(side="left")
        self._load_catalog()
        self._results = tk.Listbox(mid, height=12, exportselection=False)
        self._results.pack(fill="x", pady=4)
        self._results.bind("<Double-Button-1>", lambda _e: self._preview())
        target = ttk.Frame(mid)
        target.pack(fill="x", pady=(6, 2))
        ttk.Label(target, text="Mod destino:").pack(side="left")
        self._target = tk.StringVar()
        self._target_box = ttk.Combobox(target, textvariable=self._target, width=26)
        self._target_box.pack(side="left", padx=4)
        for text, command in (("Editar campo", self._edit_field), ("Renombrar", self._rename), ("Usado por", self._used_by)):
            ttk.Button(target, text=text, command=command).pack(side="left", padx=2)
        self._fields = ttk.Treeview(mid, columns=("key", "value"), show="headings", height=9)
        self._fields.heading("key", text="Campo")
        self._fields.heading("value", text="Valor")
        self._fields.column("key", width=190, stretch=False)
        self._fields.column("value", width=520)
        self._fields.pack(fill="x")
        self._fields.bind("<Double-Button-1>", lambda _e: self._edit_field())
        self._preview_box = tk.Text(mid, wrap="none", font=("Consolas", 10), height=8)
        self._preview_box.pack(fill="both", expand=True, pady=(4, 0))

        log_frame = ttk.LabelFrame(self._root, text="Registro (work/kit_log.txt)", padding=6)
        log_frame.pack(fill="both", padx=8, pady=(0, 8))
        self._log_box = tk.Text(log_frame, height=12, font=("Consolas", 10), state="disabled")
        self._log_box.pack(fill="both", expand=True)
        for level, color in _COLORS.items():
            self._log_box.tag_config(level, foreground=color)

    # ---------- acciones ----------
    def _selected_mod(self) -> str | None:
        selection = self._mod_list.curselection()
        return self._mod_list.get(selection[0]).split("  ")[0] if selection else None

    def _probar_mod(self, name: str) -> None:
        from .probar import probar
        if name:
            probar(self._c, self._m, name)

    def _run_on_mod(self, action) -> None:
        name = self._selected_mod()
        if not name:
            get().warning("elige un mod de la lista")
            return

        def work() -> None:
            try:
                action(name)
            except Exception as error:  # el registro lo muestra; la ventana no se cae
                get().error("%s: %s", type(error).__name__, error)
            self._root.after(0, self._refresh_mods)

        threading.Thread(target=work, daemon=True).start()

    def _load_catalog(self) -> None:
        self._entries = catalog.load(self._c) or []
        self._shown: list[str] = []
        kinds = sorted({e.kind for e in self._entries})
        self._kind_box["values"] = ["(todos los tipos)"] + kinds

    def _rebuild_catalog(self) -> None:
        def work() -> None:
            try:
                catalog.build(self._c, self._x)
            except Exception as error:
                get().error("%s: %s", type(error).__name__, error)
            self._root.after(0, self._load_catalog)

        get().info("construyendo catálogo (puede tardar un par de minutos)...")
        threading.Thread(target=work, daemon=True).start()

    def _search(self) -> None:
        text = self._query.get().strip()
        self._results.delete(0, "end")
        if self._entries:  # modo catálogo: nombres reales y filtro por tipo
            kind = self._kind.get()
            hits = catalog.search(self._entries, text, "" if kind.startswith("(") else kind)
            self._shown = [e.asset for e in hits]
            for e in hits:
                self._results.insert("end", f"{e.name or '(sin nombre)'}  —  {e.ident}")
            get().info("catálogo '%s' [%s]: %d resultado(s)", text, kind, len(hits))
            return
        if not text:
            return
        self._shown = self._x.find(text, 200)
        for name in self._shown:
            self._results.insert("end", name)
        get().info("búsqueda '%s': %d resultado(s)", text, len(self._shown))

    def _preview(self) -> None:
        selection = self._results.curselection()
        if not selection:
            return
        asset = self._shown[selection[0]]

        def work() -> None:
            try:
                path = self._x.extract(asset, self._c.work / "originals")
                data = path.read_bytes()
                text = read_text(data)[:6000]
            except Exception as error:
                get().error("%s: %s", type(error).__name__, error)
                return
            self._root.after(0, lambda: self._set_preview(text, asset))

        threading.Thread(target=work, daemon=True).start()

    def _set_preview(self, text: str, asset: str | None = None) -> None:
        self._asset = asset
        self._guid = item_name_guid(text)
        self._preview_box.delete("1.0", "end")
        self._preview_box.insert("1.0", text)
        self._fields.delete(*self._fields.get_children())
        for key, value in parse_fields(text):
            self._fields.insert("", "end", values=(key, value))

    # ---------- edición ----------
    def _destination(self) -> str | None:
        name = self._target.get().strip()
        if not name or not self._asset:
            get().warning("elige un objeto (doble clic en la lista) y escribe el nombre del mod destino")
            return None
        return name

    def _after_save(self) -> None:
        self._target_box["values"] = self._store.names()
        self._refresh_mods()

    def _edit_field(self) -> None:
        mod, selection = self._destination(), self._fields.selection()
        if not mod or not selection:
            return
        key, value = self._fields.item(selection[0], "values")
        new = simpledialog.askstring("Editar campo", f"{key}", initialvalue=value, parent=self._root)
        if new is None or new == value:
            return
        self._store.set_field(mod, self._asset, key, new)
        self._fields.item(selection[0], values=(key, f"{new}   ← cambiado"))
        self._after_save()

    def _rename(self) -> None:
        mod = self._destination()
        if not mod or not self._guid:
            get().warning("este objeto no tiene nombre localizable")
            return
        new = simpledialog.askstring("Renombrar", "Nuevo nombre visible en el juego:", parent=self._root)
        if new:
            self._store.set_string(mod, self._guid, new)
            self._after_save()

    def _used_by(self) -> None:
        if not self._asset:
            return
        needle = self._asset.rsplit("/", 1)[-1].rsplit(".", 1)[0]

        def work() -> None:
            hits = refs.used_by(self._c.work / "originals", needle)
            text = f"Archivos que mencionan '{needle}' ({len(hits)}):\n" + "\n".join(hits)
            self._root.after(0, lambda: (self._preview_box.delete("1.0", "end"), self._preview_box.insert("1.0", text)))

        threading.Thread(target=work, daemon=True).start()

    # ---------- refresco ----------
    def _refresh_mods(self) -> None:
        installed = self._m.status()
        self._mod_list.delete(0, "end")
        for mod_json in sorted(self._c.mods.glob("*/mod.json")):
            name = mod_json.parent.name
            self._mod_list.insert("end", f"{name}  [{'INSTALADO' if name in installed else 'no instalado'}]")
        self._state.config(text=f"{len(installed)} mod(s) instalado(s). Reinicia el juego para aplicar cambios.")

    def _poll_log(self) -> None:
        path = self._c.work / "kit_log.txt"
        if path.exists():
            with path.open("r", encoding="utf-8", errors="replace") as f:
                f.seek(self._log_pos)
                chunk = f.read()
                self._log_pos = f.tell()
            if chunk:
                self._log_box.config(state="normal")
                for line in chunk.splitlines():
                    level = next((l for l in _COLORS if f"[{l}" in line), "INFO")
                    self._log_box.insert("end", line + "\n", level)
                self._log_box.see("end")
                self._log_box.config(state="disabled")
        self._root.after(500, self._poll_log)

    def run(self) -> None:
        get().info("Creation Kit abierto")
        self._root.mainloop()
