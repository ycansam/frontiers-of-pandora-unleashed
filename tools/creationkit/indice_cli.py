"""Comando `kit indice`: índice de todo lo extraído (build | buscar | contar | stats)."""
from .config import Config
from .indice import Indice


def add_parser(sub) -> None:
    p = sub.add_parser("indice", help="índice de lo extraído (work/indice.db): búsqueda instantánea sin volver a extraer")
    p.add_argument("action", choices=["build", "buscar", "contar", "stats"])
    p.add_argument("terms", nargs="*", help="palabras (todas deben aparecer); termina en * para prefijo")
    p.add_argument("--ext", default="", help="solo ese tipo de archivo, p. ej. .mlayer")
    p.add_argument("--rehacer", action="store_true", help="build: borra y reindexa todo")
    p.add_argument("-n", type=int, default=30)
    p.add_argument("--ctx", action="store_true", help="buscar: muestra un fragmento del archivo")


def run(config: Config, args) -> int:
    idx = Indice(config)
    if args.action == "build":
        idx.actualizar(args.rehacer)
    elif args.action == "buscar":
        rows = idx.buscar(args.terms, args.ext, args.n)
        for asset, size in rows:
            print(f"{size:9d}  {asset}")
            if args.ctx and args.terms:
                print("           ", idx.contexto(asset, args.terms[0]))
        print(f"({len(rows)} resultado(s); límite {args.n})")
    elif args.action == "contar":
        print(idx.contar(args.terms, args.ext))
    elif args.action == "stats":
        for ext, n in idx.stats():
            print(f"{n:7d}  {ext or '(sin extensión)'}")
    return 0
