"""Panel de la ventana con las herramientas de análisis: probar mod, comparar NPC, buscar en el índice y funciones del motor."""
import io
import threading
import tkinter as tk
from contextlib import redirect_stdout
from tkinter import ttk

from . import bv2_cli
from .config import Config
from .extractor import Extractor
from .funciones import Funciones
from .indice import Indice
from .log import get
from .npc_efectivo import mostrar


class HerramientasPanel(ttk.LabelFrame):
    def __init__(self, parent, config: Config, probar_mod):
        super().__init__(parent, text="Análisis", padding=6)
        self._c = config
        self._probar = probar_mod  # callable(nombre) -> None: kit probar
        self._entry = tk.StringVar()
        ttk.Entry(self, textvariable=self._entry, width=28).pack(fill="x")
        for texto, accion in (("Buscar en índice", self._buscar), ("Comparar NPC (a b)", self._npc),
                              ("Funciones del motor", self._funciones), ("Cadenas BV2 (asset [filtro])", self._bv2),
                              ("Probar mod (nombre)", self._probar_mod)):
            ttk.Button(self, text=texto, command=lambda a=accion: self._en_hilo(a)).pack(fill="x", pady=1)
        self._salida = tk.Text(self, width=38, height=8, font=("Consolas", 9))
        self._salida.pack(fill="both", expand=True, pady=(4, 0))

    def _mostrar(self, texto: str) -> None:
        self._salida.delete("1.0", "end")
        self._salida.insert("1.0", texto)

    def _en_hilo(self, accion) -> None:
        def trabajo() -> None:
            try:
                texto = accion()
            except Exception as error:
                get().error("%s: %s", type(error).__name__, error)
                texto = f"{type(error).__name__}: {error}"
            self.after(0, lambda: self._mostrar(texto or ""))

        threading.Thread(target=trabajo, daemon=True).start()

    def _buscar(self) -> str:
        terminos = self._entry.get().split()
        filas = Indice(self._c).buscar(terminos, "", 30)
        return "\n".join(f"{a}" for a, _ in filas) or "(sin resultados)"

    def _npc(self) -> str:
        buf = io.StringIO()
        with redirect_stdout(buf):
            mostrar(self._c, self._entry.get().split())
        return buf.getvalue()

    def _funciones(self) -> str:
        filtro = self._entry.get().lower()
        return "\n".join(f"{f['rva']:>10} {f['nombre']}" for f in Funciones(self._c).todas()
                         if filtro in (f["nombre"] + f["nota"]).lower())

    def _bv2(self) -> str:
        asset, _, filtro = self._entry.get().strip().partition(" ")
        if "." not in asset.rsplit("/", 1)[-1] and filtro:  # rutas con espacios: el filtro es la última palabra
            asset, _, filtro = self._entry.get().strip().rpartition(" ")
        return "\n".join(bv2_cli.cadenas(self._c, Extractor(self._c), asset, filtro)) or "(sin cadenas)"

    def _probar_mod(self) -> str:
        self._probar(self._entry.get().strip())
        return "probar: ver el registro"
