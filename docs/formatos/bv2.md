# Formatos: binario BV2 (`ff 42 56 32`)

Extensiones: `.msequence`, `.mdialoguescript`, `.mdialoguegraph`, `.mquest`, `.mquestobjective`, `.mscript`,
`.mcapscript`, `.mgraphobject`, `.mlayer` (las de `blue/maps`), `.manimevent`, `.mcompoundnode`,
`.menvironment`, `.mparticles`, `.mmaterial`, `.manimsubsys`, `.manimsysbin`, `.mbehavior`,
`.mconstructiongraph`, `.mshadergraph`, `.muigraph`.

## Qué se puede hacer hoy
- **Leer** todas las cadenas: nombres de campo, valores de texto y rutas completas a otros archivos
  (misión -> objetivos, grafo -> malla, animsys -> clips).
- **Cambiar cadenas**, también alargándolas: la cola las referencia por índice. Probado en juego con
  `.mgraphobject`.
- **Sustituir el archivo entero** por otro.
- **No se puede** añadir nodos, estados ni capas: faltan UID y referencias de la cola.
- `tools/creationkit/bv2.py` reescribe idéntico 5.000 de 5.000 muestras.

## Uso
- `python -I tools\kit.py bv2 <asset> [filtro] [--cambiar vieja=nueva --salida f]`; en la ventana, panel
  Análisis, botón «Cadenas BV2».
- En un mod: ops `replace_string` (cadena exacta) y `replace_in_strings` (subcadena);
  `"to"` instala el resultado en otra ruta (`docs/herramientas/mods.md`).

## Estructura
1. Magia `ff 42 56 32`, byte `10`.
2. **Enteros:** los 2 bits bajos dan el tamaño (1 / 2 / 4 / 8 bytes); valor = `>> 2`.
3. Prefijo de 5 enteros: nº de cadenas `n`, X, 0, Y, Z (X, Y, Z = cabecera de plantillas, sin descifrar).
4. `n` descripciones de cadena: `(longitud << 1) | es_clave` (clave = nombre de campo; si no, valor).
5. Las `n` cadenas, acabadas en NUL.
6. Cola binaria con la estructura.

## Cola (descifrada en parte con 893 pares `.manimsubsys` + `.manimsubsyslight`)
Tokens de 1 byte, o de 2 (little-endian) si el bit 0 vale 1.

| Tipo | Codificación | Ejemplo |
|---|---|---|
| Entero | `zigzag(n) << 3` | 1 -> `10`; 2 -> `20`; 100 -> `41 06` |
| Booleano | falso `2c`, verdadero `1c` | — |
| Cadena como valor | `(índice << 5) \| 9`, 2 bytes | índice 32 -> `09 04` |
| Decimal | etiqueta `03` + 4 bytes LE de `rotl32(bits_float32, 2) ^ 0xC0000001` | 0,25 -> `01 00 00 3A`; 0,32 -> `29 5C 8F 3A` |
| Mapa o lista vacíos | `3c` | `{}` |

- Orden: primero **plantillas de claves** (listas de referencias a nombres de campo, p. ej.
  `lastId, pins, type`); después los valores de cada nodo en el orden de su plantilla.
- **Sin descifrar:** UID (no van en las cadenas, ni como 16 bytes crudos, ni troceados en palabras de
  32 bits), referencias entre nodos, listas con longitud y la cabecera de plantillas.

## Notas
- `.manimsysbin` es el `.manimsys` cocinado (ver `docs/npc/animaciones.md`).
- Las capas con volúmenes y puestos no son BV2 sino texto (`docs/formatos/juice.md`).
- Scripts de exploración del formato: `work/bv2_*.py`.
