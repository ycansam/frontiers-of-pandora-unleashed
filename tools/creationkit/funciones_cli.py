"""Comando `kit fn`: tabla de funciones del motor y generador del registrador de Frida (list | add | script)."""
from .config import Config
from .funciones import Funciones


def add_parser(sub) -> None:
    p = sub.add_parser("fn", help="funciones del motor identificadas (runtime/funciones.json) y registrador de Frida")
    p.add_argument("action", choices=["list", "add", "script"])
    p.add_argument("names", nargs="*", help="list: filtro; add: nombre; script: funciones a medir (todas las no calientes si no hay)")
    p.add_argument("--rva", default="", help="add: dirección relativa a la base del módulo, p. ej. 0xcceeb0")
    p.add_argument("--nota", default="")
    p.add_argument("--caliente", action="store_true", help="add: función con decenas de miles de llamadas/s (no medir por defecto)")
    p.add_argument("--calientes", action="store_true", help="script: incluir también las calientes")


def run(config: Config, args) -> int:
    fn = Funciones(config)
    if args.action == "list":
        filtro = " ".join(args.names).lower()
        for f in fn.todas():
            if filtro in (f["nombre"] + f["nota"]).lower():
                marca = " (caliente)" if f.get("caliente") else ""
                print(f"{f['rva']:>10}  {f['nombre']}{marca}  {f['nota']}")
    elif args.action == "add":
        if not args.names or not args.rva:
            raise SystemExit("uso: kit fn add <nombre> --rva 0x... [--nota ...] [--caliente]")
        fn.anadir(args.names[0], args.rva, args.nota, args.caliente)
        print("función registrada")
    elif args.action == "script":
        path = fn.script(args.names, args.calientes)
        print(f"script en {path}\nCárgalo con REA: load_frida_script (source_kind=file, path) tras start_frida_session sobre el pid de afop.exe.\n"
              f"Resultado cada 5 s en {config.work / 'medir_resultado.txt'}")
    return 0
