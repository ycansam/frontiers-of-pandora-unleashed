"""Tabla de funciones del motor identificadas (runtime/funciones.json) y generador del registrador de Frida.
El registrador cuenta llamadas por función (hooks de solo conteo, seguros) y escribe un archivo cada 5 s; se carga con REA
(`load_frida_script` con `path`) sobre el proceso de afop.exe, con la partida cargada."""
import json
import re
from pathlib import Path

from .config import Config

_NAME = re.compile(r"[A-Za-z0-9_]+")


class Funciones:
    def __init__(self, config: Config):
        self._file = config.runtime_dir / "funciones.json"
        self._work = config.work

    def todas(self) -> list[dict]:
        return json.loads(self._file.read_text(encoding="utf-8"))["funciones"] if self._file.exists() else []

    def _guardar(self, filas: list[dict]) -> None:
        self._file.write_text(json.dumps({"funciones": filas}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    def anadir(self, nombre: str, rva: str, nota: str = "", caliente: bool = False) -> None:
        if not _NAME.fullmatch(nombre):
            raise ValueError("nombre: solo letras, números y _")
        int(rva, 16)
        filas = [f for f in self.todas() if f["nombre"] != nombre]
        fila = {"nombre": nombre, "rva": rva, "nota": nota}
        if caliente:
            fila["caliente"] = True
        self._guardar(filas + [fila])

    def script(self, nombres: list[str], con_calientes: bool = False) -> Path:
        """Escribe work/medir.js con hooks de conteo; sin nombres usa todas las funciones no calientes."""
        filas = self.todas()
        if nombres:
            por_nombre = {f["nombre"]: f for f in filas}
            faltan = [n for n in nombres if n not in por_nombre]
            if faltan:
                raise LookupError("funciones desconocidas: " + ", ".join(faltan) + " (kit fn list)")
            elegidas = [por_nombre[n] for n in nombres]
        else:
            elegidas = [f for f in filas if con_calientes or not f.get("caliente")]
        mapa = ",".join(f"'{f['nombre']}':{f['rva']}" for f in elegidas)
        salida = str(self._work / "medir_resultado.txt").replace("\\", "\\\\")
        js = (
            "var base=Process.enumerateModules()[0].base, F={%s}, C={}, t0=Date.now();\n"
            "Object.keys(F).forEach(function(n){ C[n]=0; try{ Interceptor.attach(base.add(F[n]),{onEnter:function(){ C[n]++; }}); }catch(e){ C[n]='err'; } });\n"
            "function dump(){ try{ var f=new File('%s','w'); f.write('t='+Math.round((Date.now()-t0)/1000)+'s '+JSON.stringify(C)+'\\n'); f.close(); }catch(e){} }\n"
            "setInterval(dump,5000); dump(); send('registrador activo: %d funciones');\n"
        ) % (mapa, salida, len(elegidas))
        destino = self._work / "medir.js"
        destino.write_text(js, encoding="utf-8")
        return destino
