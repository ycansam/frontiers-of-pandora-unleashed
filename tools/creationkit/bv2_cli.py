"""Comando `kit bv2`: cadenas de un archivo BV2 (rutas a otros archivos, nombres de nodo) y sustitución de cadenas."""
import re
from pathlib import Path

from . import bv2
from .config import Config
from .extractor import Extractor


def add_parser(sub) -> None:
    p = sub.add_parser("bv2", help="cadenas de un BV2 (mgraphobject, manimsysbin, mbehavior...) y sustitución: bv2 <asset> [filtro]")
    p.add_argument("asset", help="ruta del asset del juego o de un archivo en disco")
    p.add_argument("filtro", nargs="?", default="", help="expresión regular (sin distinguir mayúsculas)")
    p.add_argument("--cambiar", action="append", default=[], metavar="VIEJA=NUEVA", help="sustituye una cadena entera")
    p.add_argument("--salida", default="", help="archivo de salida de --cambiar")


def _leer(config: Config, extractor: Extractor, asset: str) -> bytes:
    path = Path(asset)
    if not path.is_file():
        path = extractor.extract(asset, config.work / "originals")
    return path.read_bytes()


def cadenas(config: Config, extractor: Extractor, asset: str, filtro: str = "") -> list[str]:
    patron = re.compile(filtro, re.I)
    doc = bv2.parse(_leer(config, extractor, asset))
    return [("campo  " if flag else "valor  ") + text for text, flag in doc.strings if patron.search(text)]


def run(config: Config, extractor: Extractor, args) -> int:
    if args.cambiar:
        if not args.salida:
            raise SystemExit("--cambiar necesita --salida <archivo>")
        ops = [{"op": "replace_string", "old": c.split("=", 1)[0], "new": c.split("=", 1)[1]} for c in args.cambiar]
        Path(args.salida).write_bytes(bv2.apply_ops(_leer(config, extractor, args.asset), ops))
        print(f"escrito {args.salida} ({len(ops)} cambio[s])")
    else:
        print("\n".join(cadenas(config, extractor, args.asset, args.filtro)))
    return 0
