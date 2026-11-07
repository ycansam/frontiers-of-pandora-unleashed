# Galanthus (lector SDF de Snowdrop)

- Repo clonado (sin ejecutar) en `_descargas/galanthus` (CosmicDreamsOfCode/Galanthus, GPL, último commit 2024-09-02).
- Barrido de seguridad: sin ofuscación ni scripts de instalación. Incluye DLL/so de terceros en `Galanthus/ThirdParty` (crypto, lz4, zlib, zstd): compilar solo con las propias o descargarlas de fuente oficial.
- Soporta el código `rogue` (= carpeta de AFOP) con compresión **zlib**, así que no necesita Oodle para este juego.
- Uso: `GalanthusCli load <carpeta juego> [--platform] [--key] [--iv]`. Puede necesitar clave AES/DES (no incluida).
- Lee `rogue/sdf/pc/data/sdf.sdftoc` (60 MB) y los `sdf-A-NNNN.sdfdata`.
- Pendiente: compilar (no hay .NET SDK instalado, solo runtime) o portar `SdfToc.cs` (715 líneas) a Python.

## Estado (2026-11-06)
- .NET 8 SDK instalado; Galanthus compila. Extractor propio en `tools/fop-extract` (list/dump) usando la librería.
- Resultado en AFOP: `Toc failed to decrypt!` -> el `sdf.sdftoc` está cifrado (AES) y hace falta clave + IV.
- Siguiente: localizar clave/IV dentro de `afop.exe` (REA, binario nativo) y pasarla a `--key/--iv`.

## Clave del índice (2026-11-06)
- Cifrado confirmado: XTEA solo en el primer bloque (clave fija ya en Galanthus) + DES-PCBC con key/IV de 8 bytes. Comprobación OpenSSL exige paridad impar (DES la ignora; `fop-extract` la corrige).
- `afop.exe` está empaquetado (secciones .xtext/.xcode/.sbss de ~170 MB que se descomprimen en ejecución). Ghidra no termina el análisis en 330 s.
- `tools/fop-keyfind` prueba ventanas de 8 bytes del exe como key (paso 1) con IV en offsets ±8/16/24 o igual a key, validando 16 KB descifrados contra zlib (exigiendo bloque Huffman, no almacenado). Resultado: **sin coincidencias** -> la clave no está en claro en el exe en disco.
- Falsos positivos descartados: `010000664421D666`/`5B564152668BB134` y `084909D4488D9709`/`E249C1E43848C1EA` (bloques "stored" de zlib casuales).
- Siguiente vía: sacar clave/IV de la memoria del juego en ejecución (el exe ya desempaquetado), o buscar el IV/clave con otra relación de offsets.
- Nota: `Read(**/*.log)` está denegado globalmente; guardar salidas en .txt.

## Hito: lectura completa (2026-11-07)
- Clave del índice obtenida del proceso en ejecución (volcado en solo lectura) y guardada solo en `work/key.txt` (no compartir). Pasar por env `FOP_KEY` / `FOP_IV`.
- Galanthus parcheado localmente: copias frescas de clave/IV por llamada (el IV se actualiza in situ y corrompía páginas).
- Oodle: `tools/oodle-shim` compila `ooz` (GPL, abierto) como `oo2core.dll` (WinLibs GCC instalado con winget). Copiar a `tools/fop-extract/bin/Release/net8.0/ThirdParty/`.
- Resultado: 2.322.420 assets legibles; .mreward (3746) y .blueitemtype (4716) extraídos sin fallos.
- Formato de datos = **Juice**: texto (`.juice`, `.blueitemtype`: `BlueItemTypeWeapon nombre < uid=... > { campos }`, con `include`) o binario (`binjuice`, p. ej. `.mreward`). Declarativo -> base ideal para el mini Creation Kit.
- Pendiente: parser/escritor de binjuice, y comprobar si el modloader carga archivos sueltos modificados (Denuvo/.hash).
- Usar filtro no vacío en `fop-extract` desde PowerShell 5.1 (los argumentos vacíos se pierden).
