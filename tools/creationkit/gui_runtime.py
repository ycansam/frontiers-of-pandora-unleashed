"""Panel de la ventana del kit para los parches de memoria (equivale a `kit rt`)."""
import threading
import tkinter as tk
from tkinter import ttk

from .config import Config
from .log import get
from .runtime_dll import RuntimeDll


class RuntimePanel(ttk.LabelFrame):
    def __init__(self, parent, config: Config):
        super().__init__(parent, text="Parches de memoria (DLL)", padding=6)
        self._dll = RuntimeDll(config)
        self._list = tk.Listbox(self, width=28, height=6, exportselection=False)
        self._list.pack(fill="x")
        for text, action in (("Activar / desactivar", self._toggle), ("Construir DLL", self._dll.build),
                             ("Instalar DLL", self._dll.install), ("Desinstalar DLL", self._dll.uninstall)):
            ttk.Button(self, text=text, command=lambda a=action: self._run(a)).pack(fill="x", pady=1)
        self.refresh()

    def refresh(self) -> None:
        self._list.delete(0, "end")
        for p in self._dll.store.all():
            self._list.insert("end", f"[{'x' if p.enabled else ' '}] {p.name}")

    def _toggle(self) -> None:
        selection = self._list.curselection()
        if not selection:
            get().warning("elige un parche de la lista")
            return
        name = self._list.get(selection[0])[4:]
        patch = self._dll.store.get(name)
        self._dll.store.update(name, enabled=not patch.enabled)
        if self._dll._ours():
            self._dll.sync_ini()

    def _run(self, action) -> None:
        def work() -> None:
            try:
                action()
            except Exception as error:  # el registro lo muestra; la ventana no se cae
                get().error("%s: %s", type(error).__name__, error)
            self.after(0, self.refresh)

        threading.Thread(target=work, daemon=True).start()
