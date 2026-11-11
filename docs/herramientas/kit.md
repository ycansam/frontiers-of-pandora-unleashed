# Herramientas: el kit por tarea

Consola: `python -I tools\kit.py <comando>` (`-h` lista todo). Ventana: `kit-gui.bat`. Todo comando tiene
panel en la ventana y viceversa. Registro: `work/kit_log.txt` (INFO / OK / WARN / ERROR).

| Tarea | Comando |
|---|---|
| Comprobar el entorno | `doctor` (herramientas, modloader, mods instalados, copia de la partida) |
| Buscar un asset por ruta | `find <texto>`; `index` regenera `work/assets.txt` |
| Extraer un asset | `get <asset>` -> `work/originals` (y lo indexa) |
| Buscar en lo ya extraído | `indice buscar <palabras…> [--ext .mnpc] [--ctx]`; `palabra*` = prefijo |
| Objetos con nombre real | `catalog` (construye), `kinds`, `items <nombre>`, `show <objeto>` |
| Campos de un tipo | `schema <tipo>` |
| Relaciones | `refs <objeto>`, `graph <objeto> [--depth N] [--up]`, `usedby <id\|modelo\|GUID>` |
| Clasificar formatos | `formats` -> `work/formatos.txt` |
| Cadenas de un BV2 | `bv2 <asset> [filtro] [--cambiar vieja=nueva --salida f]` |
| Comparar NPC | `npc <a> [b]`; `npc <destino> <origen> --clonar <mod> [--campos a,b]` |
| Crear y editar un mod | `new`, `set` (con `--scope`), `addblock`, `rename`, `diff` |
| Instalar | `apply` (= `build` + `install`), `uninstall`, `status`, `mods` |
| Probar un mod en el juego | `probar <mod> [--sin clave,op] [--espera N]` |
| Descartar un mod | `mark <mod> inutil "motivo"`, `prune` |
| Parches de memoria | `rt …` (`docs/motor/parches-memoria.md`) |
| Medir funciones del motor | `fn list\|add\|script` (`docs/motor/exe.md`) |
| Analizar el exe | `python -I tools\exe.py …` (`docs/motor/exe.md`) |

Objetos por ruta, id o nombre exacto. Formato de `mod.json` y operaciones: `docs/herramientas/mods.md`.

## Índice de lo extraído (`work/indice.db`, SQLite FTS5)
- Indexa `work/originals` (≈90.000 archivos, 2 GB): por archivo, sus palabras distintas (sin números ni
  geometría).
- **Consultarlo antes de extraer o barrer.** `indice build` tras cada extracción masiva (incremental;
  `--rehacer` reconstruye); `indice contar`, `indice stats`.
- Datos con estructura propia: tabla SQLite en `work/` con comando de consola, y documentarla aquí.
- `work/capas.db`: tabla antigua de capas, sustituida por el índice.

## `kit npc`
Valores efectivos de un `.mnpc` (herencia por `include` resuelta, con el archivo del que viene cada
campo). Con dos, tabla de diferencias. `--clonar` genera `mods/<mod>/mod.json` copiando al destino el
comportamiento efectivo del origen (`set` / `insert_field`, referencias con uid nuevo e `include` del
objeto si está extraído). Requiere los `.mnpc` extraídos.

## Módulos (`tools/creationkit/`)
`extractor` · `juice`, `binjuice`, `bv2`, `locpack` (formatos) · `mods`, `probar`, `diff` · `catalog`,
`refs`, `graph`, `fields`, `formats` · `indice`, `npc_efectivo`, `funciones` · `runtime_patches`,
`runtime_dll` · `doctor`, `log`, `cli`, `gui*`.
Fuera del paquete: `tools/exe.py`, `tools/dump_module.py`, `tools/fop-extract`, `tools/oodle-shim`,
`tools/fop-keyfind`, `tools/check_docs.py` (enlaces y tamaños de la documentación).

## Entorno
- PowerShell 5.1: los argumentos vacíos no llegan a los ejecutables; no existe `Encoding.Latin1`.
- Lectura de `*.log` denegada en la configuración global: guardar salidas en `.txt`.
- Compiladores: .NET 8 SDK (extractor), WinLibs GCC (DLL, Oodle, modloader).
- Código de terceros: en `_descargas/`, con barrido de seguridad antes de usarlo.
- Guardados reales: `Ubisoft Game Launcher\savegames\…`; copia en `work/backup_partida_*`.
