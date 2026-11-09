"""`kit npc <nombre>`: valores EFECTIVOS de un NPC (.mnpc) recorriendo su herencia por `include`.
Cada archivo hijo sobrescribe a sus padres; sirve para ver de dónde viene cada campo y comparar NPC (p. ej. un civil Na'vi frente a un soldado)."""
from pathlib import Path

from .config import Config

CAMPOS = ("myBehavior", "myBehaviorPlannerAnimations", "myBehaviorModules", "myPersonalityPackageFile", "myDefaultFaction",
          "myPrimaryTool", "mySecondaryTool", "myAimProfile", "myFocusProfile", "myBaseThreatProfile", "myActionThreatProfile",
          "myIsCombatant", "myIgnoreThreats", "myMaximumAllowedAILOD", "myMinimumForcedAILOD", "myNavigationConfig", "mySensorProfile",
          "myBehaviorPlannerControlGraph", "myCullingMode", "myArmorType", "myAgentLODSettingsUID", "myDefaultImmortalityStatus",
          "myHitbox", "myTargetableDataUID", "myVisualGenerationFile", "myCAPTypes", "myActivityQueryFlags")


class Herencia:
    def __init__(self, config: Config):
        root = config.work / "originals"
        self._idx: dict[str, Path] = {}
        for pack in ("blue", "dlc1", "dlc2", "dlc3"):
            base = root / pack / "game system data" / "juice" / "ai" / "npc"
            if base.exists():
                for p in base.glob("*.mnpc"):
                    self._idx.setdefault(p.stem, p)  # el del juego base manda si hay nombre repetido

    @staticmethod
    def _tokens(path: Path) -> list[str]:
        return [x.decode("latin-1") for x in path.read_bytes().split(b"\0") if x]

    def padres(self, nombre: str) -> list[str]:
        t = self._tokens(self._idx[nombre])
        return [t[i + 1].strip('"').split("/")[-1].rsplit(".", 1)[0] for i, x in enumerate(t[:-1])
                if x == "include" and t[i + 1].strip('"').endswith(".mnpc")]

    def cadena(self, nombre: str, visto: list[str] | None = None) -> list[str]:
        visto = visto if visto is not None else []
        if nombre in visto or nombre not in self._idx:
            return []
        salida: list[str] = []
        for padre in self.padres(nombre):
            salida += self.cadena(padre, visto)
        visto.append(nombre)
        return salida + [nombre]

    def efectivo(self, nombre: str) -> dict[str, tuple[str, str]]:
        """campo -> (valor, archivo del que viene)."""
        eff: dict[str, tuple[str, str]] = {}
        for n in self.cadena(nombre):
            t = self._tokens(self._idx[n])
            for i, x in enumerate(t):
                if x in CAMPOS:
                    eff[x] = (" ".join(t[i + 1:i + 8])[:100], n)
        return eff

    def _tokens_valor(self, nombre: str, campo: str) -> list[str]:
        """Piezas del valor de `campo` en el último archivo de la herencia que lo define (hasta la siguiente clave `my…`)."""
        for n in reversed(self.cadena(nombre)):
            t = self._tokens(self._idx[n])
            for i, x in enumerate(t):
                if x == campo:
                    fin = i + 1
                    while fin < len(t) and not (t[fin].startswith("my") and t[fin][2:3].isupper()):
                        fin += 1
                    primero = t[i + 1:i + 2]
                    if primero == ["<"]:       # referencia con uid propio: < uid X > = Nombre hash
                        return t[i + 1:i + 8]
                    if primero == ["="]:       # referencia por nombre: = Nombre
                        return t[i + 1:i + 3]
                    return primero
        return []

    def existe(self, nombre: str) -> bool:
        return nombre in self._idx


CLONABLES = ("myBehavior", "myBehaviorPlannerAnimations", "myBehaviorModules", "myPersonalityPackageFile", "myBaseThreatProfile",
             "myActionThreatProfile", "myIsCombatant", "mySensorProfile", "myPrimaryTool", "myAimProfile",
             "myMaximumAllowedAILOD", "myMinimumForcedAILOD", "myAgentLODSettingsUID")


def clonar(config: Config, destino: str, origen: str, mod: str, campos: list[str]) -> int:
    """Genera mods/<mod>/mod.json que copia al NPC `destino` los campos de comportamiento efectivos de `origen`.
    Valores simples: `set` si destino ya tiene el campo, `insert_field` si no. Referencias a objetos (`< uid=… > = Nombre hash`)
    y su `include` (si el archivo del objeto está extraído). Después: `kit probar <mod>` (y `--sin campo` si cierra el juego)."""
    import json
    h = Herencia(config)
    for n in (destino, origen):
        if not h.existe(n):
            print(f"{n}: no está extraído (kit get …/ai/npc/{n}.mnpc)")
            return 1
    eff_o, eff_d = h.efectivo(origen), h.efectivo(destino)
    path_d = h._idx[destino].relative_to(config.work / "originals").as_posix()
    own = {x for x in h._tokens(h._idx[destino])}
    ops, includes = [], []
    for campo in (campos or CLONABLES):
        if campo not in eff_o:
            continue
        piezas = h._tokens_valor(origen, campo)
        if not piezas:
            continue
        if piezas[0] == "<":  # referencia con uid propio: se crea uno nuevo, no se repite el del origen
            import secrets
            piezas = ["<", "uid", secrets.token_hex(16).upper(), ">"] + piezas[4:]
            nombre = piezas[5] if len(piezas) > 5 else ""
            for pack in ("blue", "dlc1", "dlc2", "dlc3"):
                f = config.work / "originals" / pack / "game system data" / "juice" / "blueitem" / f"{nombre.lower()}.blueitemtype"
                if f.exists():
                    includes.append(f'"{pack}/game system data/juice/blueitem/{f.name}')
                    break
        valor = piezas if len(piezas) > 1 else piezas[0]
        if campo in own:
            ops.append({"op": "set", "key": campo, "value": valor} if not isinstance(valor, list) else
                       {"op": "insert_field", "into": [f"NPC {destino}"], "after": campo, "key": campo, "value": valor})
        else:
            ops.append({"op": "insert_field", "into": [f"NPC {destino}"], "after": "myIsCoverThreatOnSpawn", "key": campo, "value": valor})
    ops = [{"op": "insert_include", "path": i} for i in dict.fromkeys(includes)] + ops
    carpeta = config.mods / mod
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / "mod.json").write_text(json.dumps({"patches": [{"asset": path_d, "ops": ops}],
                                                  "nota": f"{destino} clonado de {origen} (kit npc --clonar)"}, indent=2, ensure_ascii=False),
                                      encoding="utf-8")
    print(f"mods/{mod}/mod.json: {len(ops)} operaciones sobre {destino}. Prueba: kit probar {mod}")
    return 0


def mostrar(config: Config, nombres: list[str]) -> int:
    h = Herencia(config)
    for nombre in nombres:
        if not h.existe(nombre):
            print(f"{nombre}: no está extraído (kit get 'blue/game system data/juice/ai/npc/{nombre}.mnpc')")
            continue
        print(f"== {nombre} | herencia: {' > '.join(h.cadena(nombre))}")
        for campo, (valor, origen) in sorted(h.efectivo(nombre).items()):
            print(f"  {campo:30} {valor}   <- {origen}")
    if len(nombres) == 2 and all(h.existe(n) for n in nombres):
        a, b = h.efectivo(nombres[0]), h.efectivo(nombres[1])
        print(f"== diferencias {nombres[0]} frente a {nombres[1]}")
        for campo in sorted(set(a) | set(b)):
            va, vb = a.get(campo, ("(no definido)", ""))[0], b.get(campo, ("(no definido)", ""))[0]
            if va.split()[:4] != vb.split()[:4]:
                print(f"  {campo:30} {va[:55]:55} | {vb[:55]}")
    return 0
