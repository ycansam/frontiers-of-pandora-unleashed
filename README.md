# avatar-fop-mod — mini Creation Kit para Avatar: Frontiers of Pandora

Herramienta casera para modificar *Frontiers of Pandora* (solo un jugador). Dos vías:
- **Mods de datos:** un `mod.json` describe los cambios; el kit extrae, parchea e instala archivos
  sueltos que el juego carga gracias a un modloader.
- **Parches de memoria:** una DLL proxy aplica parches al ejecutable en memoria (nunca en disco).

Estado y pendientes: `docs/estado.md`. Índice de la documentación: `docs/README.md`.

## Uso rápido
- Ventana: doble clic en `kit-gui.bat` (mods, buscador de assets con vista previa, análisis, parches de
  memoria y registro en vivo).
- Consola (todo lo de la ventana tiene comando): `python -I tools\kit.py -h`.
- Flujo de un mod: `items` / `kinds` (buscar) -> `show` (ver campos) -> `new`, `set`, `addblock`,
  `rename` (cambiar) -> `diff` (revisar) -> `apply` (construir e instalar) -> `uninstall`.
- `probar <mod>` instala, lanza el juego y dice si sigue vivo. `doctor` comprueba el entorno.
- Los cambios de datos se aplican al **reiniciar el juego**.
- Comandos por tarea: `docs/herramientas/kit.md`. Formato de `mod.json`: `docs/herramientas/mods.md`.

## Parches de memoria (`kit rt`)
`rt list`, `rt add`, `rt enable|disable`, `rt build`, `rt install|uninstall`, `rt script` (prueba en
vivo). Catálogo en `runtime/patches.json`; solo se aplica un parche si los bytes originales coinciden.
Detalle y flujo: `docs/motor/parches-memoria.md`. Análisis del exe: `docs/motor/exe.md`.

## Cómo funciona
1. `tools/fop-extract` (C#, sobre Galanthus) lee el índice cifrado `sdf.sdftoc` con la clave de
   `work/key.txt` (no compartir) y extrae assets. Oodle vía `tools/oodle-shim`.
2. `tools/creationkit/` (Python): extracción, editores de formato (Juice, binjuice, BV2, localización),
   construcción e instalación de mods con manifiesto, índice de lo extraído, ventana y consola.
3. El juego carga archivos sueltos con un `dbgcore.dll` proxy (modloader, indicador verde en pantalla).
4. `version.dll` proxy (generada por el kit) aplica los parches de memoria al arrancar.

Detalle: `docs/formatos/paquetes.md`.

## Límites
- BV2 (misiones, guiones, grafos, animsys): solo cambiar cadenas o sustituir el archivo entero.
- Las capas del mapa no se cargan como archivos sueltos.
- No se pueden añadir tipos de contenido que el juego no tenga.
- El modloader es de 2023; un parche del juego podría romperlo y los RVA dejarían de valer.

## Juego
`C:\Program Files (x86)\Steam\steamapps\common\AFOP` (Steam, `afop.exe`, Denuvo/VMProtect). Nunca se
tocan los originales; no se versionan ni copian archivos del juego.

## Estructura
| Carpeta | Contenido |
|---|---|
| `tools/` | `kit.py` (consola), `creationkit/` (paquete), `exe.py` (análisis del exe), `fop-extract`, `oodle-shim`, `check_docs.py`, `puente/` (enlace en vivo con Avatar: The Game, en pruebas) |
| `mods/` | Un mod por carpeta: `mod.json` (+ `files/`, `out/` sin versionar) |
| `runtime/` | Parches de memoria: `patches.json`, `funciones.json`, `dll/afopkit.c`, `historial.md` (automático) |
| `docs/` | Documentación por tema: `mapa/`, `npc/`, `combate/`, `mods/`, `jugador/`, `motor/`, `formatos/`, `herramientas/`, `juegos/` |
| `work/` | Datos locales: clave, extracciones, índice, volcado (ignorado) |
| `_descargas/` | Código de terceros revisado (ignorado) |
