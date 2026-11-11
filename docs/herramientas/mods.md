# Herramientas: `mod.json`, operaciones y pruebas

`mods/<nombre>/mod.json`. Los cambios se aplican al reiniciar el juego. `uninstall` borra solo lo que
instaló el mod. Ejemplo mínimo: `mods/health_x100`.

```json
{"patches": [{"asset": "blue/…", "ops": [ … ], "to": "ruta de destino opcional"}],
 "files":   {"ruta/en/el/juego": "files/archivo_del_mod"},
 "strings": {"set": {"<GUID>": "texto"}, "langs": ["spanish_Default_M"]},
 "nota": "qué hace"}
```

## Operaciones (`ops`)
| Op | Formato | Qué hace |
|---|---|---|
| `set` | Juice, binjuice | Fija el valor de un campo (`scope` para elegir bloque o celda) |
| `scale` | Juice, binjuice | Multiplica un valor numérico |
| `replace` (`find`, `with`) | Solo texto | Sustitución literal |
| `replace_token` | Solo binjuice | Sustituye una pieza; ojo: también renombra definiciones |
| `insert_field` | binjuice | Añade un campo (p. ej. tras `myFaction`); referencias `= Nombre` |
| `insert_include` | binjuice | Añade `include "ruta` tras el último include de la cabecera |
| `insert_block` (`addblock`) | binjuice | Copia un bloque (`--from`) al final de otro (`--into`), regenera los UID que define, conserva referencias; `--set clave=valor`, `--rename`. Solo en bloques que ya tienen hijos |
| `replace_string` / `replace_in_strings` | BV2 | Cambia una cadena exacta / una subcadena |
| `deactivate_volume_type` / `remove_volume_modifier` | Capas Lua | Desactiva o borra volúmenes de un tipo (sin efecto en juego) |
| `label_prefix` (clave del parche) | Localización | Prefijo al nombre visible del objeto |

- `"to"`: instala el resultado del parche en otra ruta del juego.
- `"files"`: copia un archivo propio (p. ej. un `.manimsysbin` entero). `mods/*/files/` no se versiona.

## `kit probar <mod> [--sin clave,op] [--espera N]`
- Construye, cierra el juego, espera 25 s, instala, lanza y dice si sigue vivo, con el final de
  `modloader_log.txt` y `afopkit_log.txt`.
- `--sin` prueba una copia sin esas operaciones (por clave de campo o tipo de op) para localizar la que
  cierra el juego. El último `[OVERRIDE]` del log es el archivo que lo rompe.
- `afop.exe` aparece un instante como lanzador: solo cuenta como cierre si falta más de 8 s.
- **Falso cierre:** lanzar justo tras cerrar mata el juego a ~10 s (`modloader_log` con 2 líneas). Un
  cierre a 10 s no es evidencia contra un mod.
- `conflicto: … ya existe` tras una instalación a medias: borrar el archivo suelto huérfano de la carpeta
  del juego.

## Errores de carga frecuentes
`include` duplicado o ausente, `replace_token` que renombra una definición, uid copiado de otro objeto,
`insert_block` en la tabla de facciones. Tabla completa: `docs/npc/datos.md`.

## Mods inútiles
Mod sin efecto o que rompe el juego: `kit mark <mod> inutil "motivo"` y desinstalarlo; `kit prune` los
elimina (pide confirmación). El motivo queda en `kit mods`; si enseña algo, una fila en la tabla
«No funciona» del tema.

## Límites
- Las capas (`layerdata.mlayer`) no se cargan como archivo suelto.
- En BV2 solo cadenas o archivo entero (`docs/formatos/bv2.md`).
- Modelos, armas y animaciones: usar `blue/`; del DLC3 faltan mallas y texturas.
