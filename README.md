# avatar-fop-mod — mini Creation Kit para Avatar: Frontiers of Pandora

Herramienta casera para modificar datos de *Frontiers of Pandora* (solo un jugador). Los cambios se describen en un `mod.json` y el kit los extrae, parchea e instala en el juego.

Estado, objetivos y qué falta: `docs/estado.md`.

## Uso rápido
- Ventana visual: doble clic en `kit-gui.bat` (mods, buscador de assets con vista previa y registro en vivo).
- Consola (todo lo de la ventana tiene comando): `python -I tools\kit.py -h`. Flujo: `items`/`kinds` (buscar) -> `show` (ver campos) -> `new`, `set` (con `--scope`), `addblock` (crear celdas/bloques), `rename` (cambiar) -> `diff` (revisar) -> `apply` (construir e instalar) -> `uninstall`. Objetos por ruta, id o nombre exacto.
- Ventana: elige tipo/nombre, doble clic en un objeto -> lista de campos -> "Editar campo" / "Renombrar" guardan el cambio en el mod destino; luego Construir e Instalar.
- `npc <nombre> [otro]` compara NPC resolviendo su herencia; `indice buscar <palabras>` busca en todo lo extraído sin volver a extraer.
- `probar <mod>` cierra el juego, instala el mod, lo lanza y dice si sigue vivo; `--sin clave1,clave2` localiza la operación que lo cierra. `tools/exe.py` analiza el exe sobre el volcado (cadenas, referencias, desensamblado).
- `doctor` comprueba herramientas, modloader, mods instalados y copia de la partida. `diff <mod>` muestra qué cambia.
- Registro de todo lo que hace el kit: `work/kit_log.txt` (INFO / OK / WARN / ERROR, con trazas de errores).
- Cada mod: `mods/<nombre>/mod.json` con `patches` (ops `set`, `scale`, `replace` sobre texto Juice) y/o `files` (archivos propios). Ejemplo: `mods/health_x100`.
- Los cambios se aplican al **reiniciar el juego**. `uninstall` borra solo lo que instaló el mod.

## Parches de memoria del ejecutable (`kit rt`)
Para lo que los datos no alcanzan (lógica nativa, p. ej. zonas seguras). No se modifica `afop.exe` en disco: una DLL proxy (`version.dll`, generada y compilada por el kit con gcc) aplica los parches en memoria al arrancar el juego.
- Catálogo: `runtime/patches.json` (nombre, `rva` desde la base del módulo, bytes `expect` originales, bytes `patch`, estado `probado | sin probar | inutil`, `enabled`). El parche solo se aplica si los bytes coinciden; si el juego se actualiza y no coinciden, no hace nada y lo registra.
- Comandos: `rt list`, `rt add <nombre> --rva 0x… --expect "…" --patch "…"`, `rt enable|disable <nombre>` (surte efecto al reiniciar el juego, sin recompilar), `rt mark <nombre> --state …`, `rt build`, `rt install` / `rt uninstall` (juego cerrado), `rt status`, `rt script <nombre>` (guion Frida para probar en vivo con REA antes de instalar). La ventana tiene el mismo panel.
- En la carpeta del juego quedan `version.dll`, `afopkit.ini` (activaciones) y `afopkit_log.txt` (qué se aplicó). `rt uninstall` solo borra lo suyo.
- Historial: `runtime/historial.md` (lo escribe el kit solo: parche añadido, cambiado, DLL instalada). Instalada por defecto: `rt install` deja `version.dll` en la carpeta del juego.
- Flujo para un parche nuevo: encontrarlo (ver `docs/hallazgos/zona-segura.md`) -> probarlo en vivo con `rt script` -> `rt add` -> `rt build` -> `rt install`.

## Cómo funciona
1. `tools/fop-extract` (C#, sobre Galanthus) lee el índice cifrado `sdf.sdftoc` con la clave de `work/key.txt` (no compartir) y extrae assets. Oodle vía `tools/oodle-shim` (ooz, código abierto).
2. `tools/creationkit/` (Python): `extractor` (búsqueda/extracción), `juice` (parcheo de texto Juice), `mods` (build/install/uninstall con manifiesto), `log`, `cli`, `gui`.
3. El juego carga archivos sueltos gracias a un `dbgcore.dll` proxy (modloader compilado desde `_descargas/modloader`, con indicador verde en pantalla). El original está en `dbgcore_old.dll` en la carpeta del juego.

## Límites actuales
- Solo se editan archivos Juice de **texto**. Los `binjuice` (p. ej. `.mreward`) se detectan pero no se parchean aún.
- No se pueden añadir tipos de contenido que el juego no tenga (personajes, vehículos nuevos).
- El modloader es de 2023 (funciona con la versión actual); un parche del juego podría romperlo.

## Juego
`C:\Program Files (x86)\Steam\steamapps\common\AFOP` (Steam, `afop.exe`, Denuvo/VMProtect). Nunca se tocan los originales; no versionar ni copiar archivos del juego.

## Estructura
`tools/` herramientas · `mods/` mods propios · `runtime/` parches de memoria (`patches.json`, fuente C de la DLL) · `docs/` hallazgos · `work/` datos locales (clave, extracciones, índice; ignorado) · `_descargas/` código de terceros revisado (ignorado).
