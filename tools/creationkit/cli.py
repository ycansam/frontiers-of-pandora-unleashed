"""Interfaz de línea de comandos del mini Creation Kit."""
import argparse
import traceback

from . import bv2_cli, catalog, config, doctor, fields, formats, funciones_cli, indice_cli, refs, runtime_cli
from .diff import mod_diff
from .graph import Graph
from .indice import Indice
from .juice import PatchError, read_text
from .editor import ModStore, parse_fields
from .extractor import Extractor
from .localization import item_name_guid
from .log import setup
from .mods import ModManager


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="kit", description="Mini Creation Kit de Avatar: Frontiers of Pandora")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("index", help="(re)crea el índice de assets")
    sub.add_parser("gui", help="abre la ventana visual")
    cat = sub.add_parser("catalog", help="construye el catálogo de objetos con nombres reales")
    cat.add_argument("--no-extract", action="store_true", help="reutiliza lo ya extraído (rápido)")
    schema = sub.add_parser("schema", help="campos que tiene un tipo de objeto, con su tipo de valor y ejemplos")
    schema.add_argument("kind")
    refs_cmd = sub.add_parser("refs", help="qué usa un objeto y quién lo usa (relaciones directas)")
    refs_cmd.add_argument("ref")
    graph = sub.add_parser("graph", help="relaciones indirectas en cadena: graph <objeto> [--depth N] [--up]")
    graph.add_argument("ref")
    graph.add_argument("--depth", type=int, default=2)
    graph.add_argument("--up", action="store_true", help="sigue quién lo usa (en vez de lo que usa)")
    sub.add_parser("doctor", help="comprueba el estado de todo (herramientas, modloader, mods, copias)")
    sub.add_parser("kinds", help="tipos del catálogo con su número de objetos")
    formats_cmd = sub.add_parser("formats", help="clasifica cada tipo de archivo del juego (texto / binjuice / binario)")
    formats_cmd.add_argument("--per", type=int, default=3, help="muestras por extensión")
    formats_cmd.add_argument("--refresh", action="store_true", help="vuelve a extraer las muestras")
    formats_cmd.add_argument("-n", type=int, default=60, help="filas a mostrar")
    show = sub.add_parser("show", help="muestra nombre, modelo y campos de un objeto (asset, id o nombre)")
    show.add_argument("ref")
    show.add_argument("--raw", action="store_true", help="imprime el archivo completo")
    new = sub.add_parser("new", help="crea un mod vacío")
    new.add_argument("mod")
    setcmd = sub.add_parser("set", help="añade a un mod el cambio de un campo: set <mod> <objeto> <campo> <valor>")
    for arg in ("mod", "ref", "key", "value"):
        setcmd.add_argument(arg)
    setcmd.add_argument("--scope", default="", help="bloques que contienen el campo, de fuera a dentro, separados por ' > '")
    block = sub.add_parser("addblock", help="crea un bloque nuevo (p. ej. una celda) copiando otro: addblock <mod> <objeto> --into 'A > B' --from 'C > D'")
    for arg in ("mod", "ref"):
        block.add_argument(arg)
    block.add_argument("--into", required=True, help="bloque padre, cabeceras de fuera a dentro separadas por ' > '")
    block.add_argument("--from", dest="source", required=True, help="bloque que se copia como modelo")
    block.add_argument("--set", dest="sets", action="append", default=[], help="clave=valor dentro del bloque nuevo (repetible)")
    block.add_argument("--rename", dest="renames", action="append", default=[], help="pieza=pieza (repetible)")
    rename = sub.add_parser("rename", help="renombra un objeto en el juego: rename <mod> <objeto> <nombre>")
    for arg in ("mod", "ref", "name"):
        rename.add_argument(arg)
    sub.add_parser("mods", help="lista los mods con sus cambios y su estado")
    mark = sub.add_parser("mark", help="marca un mod (p. ej. inutil): mark <mod> <estado> [nota]")
    mark.add_argument("mod")
    mark.add_argument("status")
    mark.add_argument("note", nargs="?", default="")
    prune = sub.add_parser("prune", help="elimina los mods marcados como inutil (sin --yes solo los lista)")
    prune.add_argument("--yes", action="store_true")
    apply = sub.add_parser("apply", help="construye e instala un mod de una vez")
    apply.add_argument("mod")
    diff = sub.add_parser("diff", help="muestra qué cambia un mod respecto al original")
    diff.add_argument("mod")
    used = sub.add_parser("usedby", help="qué archivos mencionan un id, modelo o GUID")
    used.add_argument("needle")
    items = sub.add_parser("items", help="busca objetos del catálogo por nombre o id")
    items.add_argument("text", nargs="?", default="")
    items.add_argument("--kind", default="")
    items.add_argument("-n", type=int, default=30)
    find = sub.add_parser("find", help="busca assets por texto")
    find.add_argument("text")
    find.add_argument("-n", type=int, default=40)
    get = sub.add_parser("get", help="extrae un asset a work/originals y muestra su ruta")
    get.add_argument("asset")
    for name, text in (("build", "construye el mod"), ("install", "instala el mod en el juego"),
                       ("uninstall", "quita el mod del juego")):
        cmd = sub.add_parser(name, help=text)
        cmd.add_argument("mod")
    probe = sub.add_parser("probar", help="cierra el juego, instala el mod, lo lanza y dice si sigue vivo")
    probe.add_argument("mod")
    probe.add_argument("--espera", type=int, default=90, help="segundos a esperar (90)")
    probe.add_argument("--sin", default="", help="omite operaciones por clave u op (p. ej. myPrimaryTool,insert_field) para localizar un fallo")
    probe.add_argument("--cargar", action="store_true", help="tras arrancar, pulsa Continuar y dice si la carga termina")
    cont = sub.add_parser("continuar", help="cierra el juego, lo lanza, pulsa Continuar y dice si la carga terminó")
    cont.add_argument("--sin-lanzar", action="store_true", help="usa el juego ya abierto en el menú")
    cont.add_argument("--vigilar", type=int, default=150, help="segundos vigilando la carga (150)")
    sub.add_parser("status", help="mods instalados")
    runtime_cli.add_parser(sub)
    indice_cli.add_parser(sub)
    funciones_cli.add_parser(sub)
    bv2_cli.add_parser(sub)
    npc = sub.add_parser("npc", help="valores efectivos de uno o dos NPC (.mnpc) recorriendo su herencia; con dos, sus diferencias")
    npc.add_argument("nombres", nargs="+")
    npc.add_argument("--clonar", metavar="MOD", help="con dos NPC (destino origen): genera mods/MOD copiando al destino el comportamiento del origen")
    npc.add_argument("--campos", default="", help="con --clonar: campos a copiar separados por comas (por defecto, los de comportamiento)")
    return p


def main() -> int:
    args = _parser().parse_args()
    cfg = config.load()
    log = setup(cfg.work, console=args.cmd != "gui")
    extractor = Extractor(cfg)
    mods = ModManager(cfg, extractor)
    log.debug("comando: %s", args)
    try:
        if args.cmd == "gui":
            from .gui import KitWindow  # import perezoso: tkinter solo si se usa
            KitWindow(cfg, extractor, mods).run()
        elif args.cmd == "doctor":
            return doctor.run(cfg)
        elif args.cmd == "formats":
            samples = cfg.work / "samples"
            if args.refresh or not samples.exists():
                extractor.sample_each_extension(args.per, samples)
            if not cfg.index_file.exists():
                extractor.build_index()
            counts: dict[str, int] = {}
            for line in cfg.index_file.read_text(encoding="utf-8").splitlines():
                ext = "." + line.rsplit(".", 1)[-1].lower() if "." in line.rsplit("/", 1)[-1] else ""
                counts[ext] = counts.get(ext, 0) + 1
            rows = formats.survey(samples, counts)
            report = "\n".join(f"{r.ext:24} {r.count:>8}  {r.kind:16} {r.editable:26} {r.detail[:60]}" for r in rows)
            (cfg.work / "formatos.txt").write_text(report, encoding="utf-8")
            print("\n".join(report.splitlines()[:args.n]))
            print(f"\n{len(rows)} extensiones; informe completo en work/formatos.txt")
        elif args.cmd == "kinds":
            entries = catalog.load(cfg) or catalog.build(cfg, extractor)
            counts: dict[str, int] = {}
            for e in entries:
                counts[e.kind] = counts.get(e.kind, 0) + 1
            print("\n".join(f"{n:6d}  {k}" for k, n in sorted(counts.items(), key=lambda kv: -kv[1])))
        elif args.cmd == "show":
            entry = catalog.resolve(catalog.load(cfg) or catalog.build(cfg, extractor), args.ref)
            text = read_text(extractor.extract(entry.asset, cfg.work / "originals").read_bytes())
            print(f"asset:  {entry.asset}\ntipo:   {entry.kind}\nid:     {entry.ident}\nnombre: {entry.name or '(sin nombre)'}\nmodelo: {entry.model or '-'}")
            print(text if args.raw else "campos:\n" + "\n".join(f"  {k} [{fields.classify(v)}] = {v[:120]}" for k, v in parse_fields(text)))
        elif args.cmd == "new":
            ModStore(cfg).create(args.mod)
        elif args.cmd == "set":
            entry = catalog.resolve(catalog.load(cfg) or catalog.build(cfg, extractor), args.ref)
            scope = [s.strip() for s in args.scope.split(">")] if args.scope else None
            ModStore(cfg).set_field(args.mod, entry.asset, args.key, args.value, scope)
        elif args.cmd == "addblock":
            entries = catalog.load(cfg) or []
            try:
                asset = catalog.resolve(entries, args.ref).asset
            except LookupError:
                if "/" not in args.ref:
                    raise
                asset = args.ref  # ruta directa de un asset que no está en el catálogo
            split = lambda text: [s.strip() for s in text.split(">")]
            pairs = lambda items: dict(i.split("=", 1) for i in items)
            op = {"op": "insert_block", "into": split(args.into), "from": split(args.source)}
            if args.sets:
                op["set"] = pairs(args.sets)
            if args.renames:
                op["rename"] = pairs(args.renames)
            ModStore(cfg).add_op(args.mod, asset, op)
        elif args.cmd == "rename":
            entry = catalog.resolve(catalog.load(cfg) or catalog.build(cfg, extractor), args.ref)
            text = read_text(extractor.extract(entry.asset, cfg.work / "originals").read_bytes())
            guid = item_name_guid(text)
            if not guid:
                raise LookupError(f"{entry.ident} no tiene nombre localizable")
            ModStore(cfg).set_string(args.mod, guid, args.name)
        elif args.cmd == "mark":
            ModStore(cfg).set_status(args.mod, args.status, args.note)
            if args.status == "inutil" and args.mod in mods.status():
                mods.uninstall(args.mod)  # un mod inútil no debe quedar instalado
        elif args.cmd == "prune":
            store = ModStore(cfg)
            doomed = store.useless()
            print("\n".join(f"  {m}" for m in doomed) or "(ningún mod inútil)")
            if doomed and args.yes:
                import shutil
                for m in doomed:
                    if m in mods.status():
                        mods.uninstall(m)
                    shutil.rmtree(cfg.mods / m)
                    log.ok("mod '%s' eliminado", m)
            elif doomed:
                print("Añade --yes para eliminarlos.")
        elif args.cmd == "mods":
            print(ModStore(cfg).describe() or "(sin mods)")
        elif args.cmd == "apply":
            mods.build(args.mod)
            mods.install(args.mod)
        elif args.cmd == "diff":
            print(mod_diff(cfg, args.mod))
        elif args.cmd == "usedby":
            hits = refs.used_by(cfg.work / "originals", args.needle)
            print("\n".join(hits) or "(sin coincidencias)")
            log.info("usedby '%s': %d archivo(s)", args.needle, len(hits))
        elif args.cmd == "catalog":
            catalog.build(cfg, extractor, extract=not args.no_extract)
        elif args.cmd == "schema":
            entries = catalog.load(cfg) or catalog.build(cfg, extractor)
            rows = fields.schema(entries, cfg.work / "originals", args.kind)
            if not rows:
                raise LookupError(f"tipo '{args.kind}' sin objetos (mira 'kinds')")
            print(f"{'campo':34} {'veces':>11}  {'tipo':14} ejemplos")
            for r in rows:
                kinds_seen = "/".join(sorted(r["types"], key=lambda t: -r["types"][t]))
                print(f"{r['field']:34} {r['count']:>5}/{r['of']:<5}  {kinds_seen:14} " + " | ".join(r["examples"])[:100])
        elif args.cmd in ("refs", "graph"):
            entries = catalog.load(cfg) or catalog.build(cfg, extractor)
            entry = catalog.resolve(entries, args.ref)
            graph_ = Graph(entries, cfg.work / "originals")
            names = {e.asset: e for e in entries}
            label = lambda asset: (f"{names[asset].ident} [{names[asset].kind}]" + (f' "{names[asset].name}"' if names[asset].name else "")) if asset in names else f"(archivo) {asset}"
            if args.cmd == "refs":
                print(f"{entry.ident}  ->  usa:")
                for edge in graph_.out(entry.asset):
                    print(f"  {edge.field:26} {label(edge.target)}")
                incoming = graph_.incoming(entry.asset)
                print(f"\nlo usan ({len(incoming)}):")
                for asset, field in incoming[:40]:
                    print(f"  {field:26} {label(asset)}")
                if len(incoming) > 40:
                    print(f"  ... y {len(incoming) - 40} más")
            else:
                print(f"{entry.ident}  ({'quién lo usa' if args.up else 'lo que usa'}, profundidad {args.depth})")
                for level, field, asset in graph_.walk(entry.asset, args.depth, up=args.up):
                    print(f"{'  ' * level}{field}: {label(asset)}")
        elif args.cmd == "items":
            entries = catalog.load(cfg) or catalog.build(cfg, extractor)
            for e in catalog.search(entries, args.text, args.kind, args.n):
                print(f"{e.name or '(sin nombre)':40} {e.ident:50} [{e.kind}]")
        elif args.cmd == "index":
            log.ok("%d assets indexados", extractor.build_index())
        elif args.cmd == "find":
            hits = extractor.find(args.text, args.n)
            print("\n".join(hits))
            log.info("búsqueda '%s': %d resultado(s)", args.text, len(hits))
        elif args.cmd == "get":
            path = extractor.extract(args.asset, cfg.work / "originals")
            Indice(cfg).agregar(path)  # todo lo extraído queda en work/indice.db
            print(path)
        elif args.cmd == "build":
            mods.build(args.mod)
        elif args.cmd == "install":
            mods.install(args.mod)
        elif args.cmd == "uninstall":
            mods.uninstall(args.mod)
        elif args.cmd == "probar":
            from .probar import probar
            skip = {s for s in args.sin.split(",") if s}
            return 0 if probar(cfg, mods, args.mod, args.espera, skip or None, args.cargar) else 2
        elif args.cmd == "continuar":
            from .continuar import cargar
            from .probar import _stop_game
            if not args.sin_lanzar:
                _stop_game()
            return 0 if cargar(cfg, not args.sin_lanzar, vigilar=args.vigilar)["estado"] == "TERMINO" else 2
        elif args.cmd == "indice":
            return indice_cli.run(cfg, args)
        elif args.cmd == "fn":
            return funciones_cli.run(cfg, args)
        elif args.cmd == "bv2":
            return bv2_cli.run(cfg, extractor, args)
        elif args.cmd == "npc":
            from .npc_efectivo import clonar, mostrar
            if args.clonar:
                if len(args.nombres) != 2:
                    raise SystemExit("--clonar necesita dos NPC: destino y origen")
                return clonar(cfg, args.nombres[0], args.nombres[1], args.clonar, [c for c in args.campos.split(",") if c])
            return mostrar(cfg, args.nombres)
        elif args.cmd == "rt":
            return runtime_cli.run(cfg, args)
        elif args.cmd == "status":
            status = mods.status()
            print("\n".join(f"{m}: {len(f)} archivo(s)" for m, f in status.items()) or "ningún mod instalado")
    except (PatchError, FileNotFoundError, FileExistsError, LookupError) as error:
        log.error("%s", error)
        return 1
    except Exception:  # error inesperado: queda con traza completa en el registro
        log.error("fallo inesperado:\n%s", traceback.format_exc())
        return 2
    return 0
