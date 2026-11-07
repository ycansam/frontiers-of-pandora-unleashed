# avatar-fop-mod — mini Creation Kit para Avatar: Frontiers of Pandora

Herramienta casera para modificar datos de *Frontiers of Pandora* (solo un jugador). Los cambios se describen en un `mod.json` y el kit los extrae, parchea e instala en el juego.

## Uso rápido
- Ventana visual: doble clic en `kit-gui.bat` (mods, buscador de assets con vista previa y registro en vivo).
- Consola (todo lo de la ventana tiene comando): `python -I tools\kit.py -h`. Flujo: `items`/`kinds` (buscar) -> `show` (ver campos) -> `new`, `set` (con `--scope`), `addblock` (crear celdas/bloques), `rename` (cambiar) -> `diff` (revisar) -> `apply` (construir e instalar) -> `uninstall`. Objetos por ruta, id o nombre exacto.
- Ventana: elige tipo/nombre, doble clic en un objeto -> lista de campos -> "Editar campo" / "Renombrar" guardan el cambio en el mod destino; luego Construir e Instalar.
- `doctor` comprueba herramientas, modloader, mods instalados y copia de la partida. `diff <mod>` muestra qué cambia.
- Registro de todo lo que hace el kit: `work/kit_log.txt` (INFO / OK / WARN / ERROR, con trazas de errores).
- Cada mod: `mods/<nombre>/mod.json` con `patches` (ops `set`, `scale`, `replace` sobre texto Juice) y/o `files` (archivos propios). Ejemplo: `mods/health_x100`.
- Los cambios se aplican al **reiniciar el juego**. `uninstall` borra solo lo que instaló el mod.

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
`tools/` herramientas · `mods/` mods propios · `docs/` hallazgos · `work/` datos locales (clave, extracciones, índice; ignorado) · `_descargas/` código de terceros revisado (ignorado).
