# Formatos: localización y otros binarios

## Textos visibles (localización)
- **No están en los archivos de datos.** El texto inline de `myUIName` / `myUIDescription` se ignora; el
  juego busca el GUID (`guid = #…`) en los paquetes de localización.
- Paquete: `blue/localization/packages/<idioma>/menus.locpackbin` (nombres y menús). El juego pide
  también `blue/localization/patches/<idioma>/…`, que no existe en el original.
- Idiomas con variante: `spanish_Default_M`, `spanish_N`, `spanish_F`. El índice los lista en minúsculas;
  el juego los pide con esas mayúsculas.
- **`.locpackbin`:** u32 versión, u32 nº de líneas; por línea: GUID (2 × u64 little-endian), u32, u32,
  u16 longitud, texto UTF-8. `.locpack` es la versión CSV (`GUID,a,b,texto`).
- Lector y escritor exactos: `tools/creationkit/locpack.py`.
- Renombrar un objeto desde un mod: `label_prefix` en el parche (usa el GUID de `myUIName`) o
  `strings.set` por GUID; genera paquetes completos solo para los idiomas de `strings.langs`
  (`docs/herramientas/mods.md`). Comando: `kit rename <mod> <objeto> <nombre>`.

## Otros binarios
| Extensión | Magia / tipo | Estado |
|---|---|---|
| `.mbytecode`, `.mcache` | `8702bcda` | Lógica compilada; por analizar |
| `.dds` | cabecera STF `53544602` + DDS | Visto |
| `.mmb` | `4d4d4211` (`MMB` + versión 11); guarda nombres de malla (p. ej. `Polygon`) | Visto; sin lector |
| `.wem`, `.bnk` | Wwise | Visto |
| `.anim`, `.fanimrl`, `.serveranim` | Clips de animación | Visto; no editables |
| `.mphys`, `.mbvh`, navmesh | Física y navegación | Visto |
| `.mbakedaniminfo` | Acompaña a cada `.manimsysbin` | Se copia junto a él |
| `.blueaipersonality`, `.maiaimprofile` | Personalidad y puntería de IA | Solo referenciados |
| `.bpbindings`, `.bpcontrolgraph` | Enlaces y grafo de control del planificador | Vistos |
| `.factionsinfo` | Registro de uid de facciones | Visto |

## Límites
- No hay conversor de modelos: `.xbg` (Avatar: The Game) -> `.mmb` exige entender búferes de vértices y
  materiales de los dos formatos (`docs/juegos/avatar-the-game.md`).
- No se pueden añadir tipos de contenido que el juego no tenga.
