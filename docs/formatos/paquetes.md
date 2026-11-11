# Formatos: paquetes SDF, extractor y modloader

## Paquetes
- Índice `rogue/sdf/pc/data/sdf.sdftoc` (60 MB) + datos `sdf-A-NNNN.sdfdata`. `rogue` = código de AFOP.
- 2.322.420 assets legibles. Compresión zlib y Oodle.
- Cifrado del índice: XTEA solo en el primer bloque (clave fija, ya en Galanthus) + DES-PCBC con clave e
  IV de 8 bytes. OpenSSL exige paridad impar en la clave (`fop-extract` la corrige).
- **Clave e IV:** no están en claro en el exe en disco (`tools/fop-keyfind` probó ventanas de 8 bytes
  validando contra zlib: sin coincidencias reales). Se obtuvieron del proceso en ejecución (volcado en
  solo lectura) y viven solo en `work/key.txt`. **No compartir ni subir.** Se pasan por `FOP_KEY` / `FOP_IV`.

## Lector y extractor
| Pieza | Qué es |
|---|---|
| `_descargas/galanthus` | Galanthus (CosmicDreamsOfCode, GPL): lector SDF de Snowdrop. Barrido de seguridad limpio; trae DLL de terceros en `Galanthus/ThirdParty` |
| Parche local | Copias frescas de clave e IV por llamada: el IV de DES-PCBC se actualiza in situ y corrompía páginas |
| `tools/fop-extract` | Extractor propio en C# (.NET 8) sobre la librería: `list` / `dump` |
| `tools/oodle-shim` | Compila `ooz` (GPL) como `oo2core.dll` con WinLibs GCC; copiar a `tools/fop-extract/bin/Release/net8.0/ThirdParty/` |
| `tools/creationkit/extractor.py` | Búsqueda y extracción desde el kit (`kit find`, `kit get`) |

- Lo extraído va a `work/originals` y se indexa en `work/indice.db` (`docs/herramientas/kit.md`).
- PowerShell 5.1 pierde los argumentos vacíos: usar siempre un filtro no vacío con `fop-extract`.

## Modloader (`dbgcore.dll` proxy)
- Compilado desde `_descargas/modloader` / `_descargas/mlbuild` (`g++ -msse4.2`). El original queda en
  `dbgcore_old.dll` y el cargador anterior en `dbgcore_prev.dll`, en la carpeta del juego. Indicador
  verde en pantalla. Es de 2023; un parche del juego podría romperlo.
- **Override:** el juego usa un archivo suelto de su carpeta, con la misma ruta relativa que el asset, en
  vez del empaquetado. Prueba: línea `[OVERRIDE]` en `modloader_log.txt`.
- Funciona para Juice, binjuice, `baked_animsys/**`, `graph objects/**`, localización.
- **No funciona para capas** (`layerdata.mlayer`): el juego no las pide como archivo suelto.
- Cuándo se piden: `.blueitemtype`, facciones y atajos al arrancar; animsys y NPC de la partida al
  cargarla (60-90 s).
- **`afop_redirect.ini`** (`_descargas/mlbuild/src/dllmain.cpp`, hook de `open_file_stream`): líneas
  `ruta pedida=ruta entregada`. Sirve para archivos sin identificadores propios; redirigir un NPC a otro
  de distinto uid cierra el juego. Hoy vacío.

## Juego
`C:\Program Files (x86)\Steam\steamapps\common\AFOP`. Nunca se tocan los originales ni se versionan
archivos del juego. Guardados: `Ubisoft Game Launcher\savegames\…` (no `Documents\My Games\AFOP`).
