"""Comando `kit rt`: parches de memoria del ejecutable (catálogo + DLL proxy)."""
import argparse

from .config import Config
from .runtime_dll import RuntimeDll
from .runtime_patches import Patch, frida_script

ACTIONS = ("list", "add", "enable", "disable", "mark", "build", "mod", "install", "uninstall", "status", "script")


def add_parser(sub) -> None:
    rt = sub.add_parser("rt", help="parches de memoria del exe (DLL proxy): rt list|add|enable|disable|mark|build|install|uninstall|status|script")
    rt.add_argument("action", choices=ACTIONS)
    rt.add_argument("name", nargs="?", help="nombre del parche")
    rt.add_argument("--rva", help="add: dirección relativa al módulo (hex, p. ej. 0x2831320)")
    rt.add_argument("--expect", help="add: bytes originales esperados (hex)")
    rt.add_argument("--patch", help="add: bytes nuevos (hex, no más largos que --expect)")
    rt.add_argument("--note", default="", help="add/mark: nota")
    rt.add_argument("--state", help="mark: probado | sin probar | inutil")


def _need(args, *fields) -> None:
    missing = [f"--{f}" for f in fields if not getattr(args, f)]
    if missing:
        raise LookupError("faltan: " + " ".join(missing))


def run(config: Config, args: argparse.Namespace) -> int:
    dll = RuntimeDll(config)
    store, action = dll.store, args.action
    if action in ("add", "enable", "disable", "mark", "script") and not args.name:
        raise LookupError(f"'rt {action}' necesita el nombre del parche")
    if action in ("list", "status"):
        print(dll.status())
    elif action == "add":
        _need(args, "rva", "expect", "patch")
        store.add(Patch(args.name, int(args.rva, 16), " ".join(args.expect.lower().split()),
                        " ".join(args.patch.lower().split()), args.note))
    elif action in ("enable", "disable"):
        store.update(args.name, enabled=action == "enable")
        if dll._ours():
            dll.sync_ini()  # surte efecto en el próximo arranque del juego
    elif action == "mark":
        _need(args, "state")
        store.update(args.name, status=args.state, **({"note": args.note} if args.note else {}))
    elif action == "mod":
        dll.build_mod()
    elif action == "build":
        dll.build()
    elif action == "install":
        dll.install()
    elif action == "uninstall":
        dll.uninstall()
    elif action == "script":
        print(frida_script(store.get(args.name)))
    return 0
