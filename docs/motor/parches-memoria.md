# Motor: parches de memoria (`kit rt`)

Para la lógica nativa que los datos no alcanzan. `afop.exe` no se modifica en disco: una DLL proxy
(`version.dll`, fuente `runtime/dll/afopkit.c`, generada y compilada por el kit con gcc) aplica los
parches en memoria al arrancar el juego.

## Catálogo `runtime/patches.json`
Por parche: nombre, `rva` desde la base del módulo, bytes `expect` originales, bytes `patch`, estado
(`probado` / `sin probar` / `inutil`) y `enabled`. **Solo se aplica si los bytes coinciden**: si el juego
se actualiza, no hace nada y lo registra.

| Parche | RVA | Activo | Qué hace |
|---|---|---|---|
| `ignorar_zona_segura` | `0x2831320` | sí | El getter escribe `arma+0xd6 = 1` y devuelve 1 |
| `zona_segura_falso` | `0x1daabd0` | sí | `IsInSafeZone` -> 0 |
| `balas_reserva_real` | `0x27bec0c` | sí | Reserva de munición sin `min` |
| `balas_cargador_real` | `0x27a8ce2` | sí | El cargador devuelve 30 |
| `balas_reserva` | `0x27beb1d` | no | Descartado (solo HUD) |
| `balas_cargador` | `0x27a8d4d` | no | Descartado (solo HUD) |
| `balas_contador` | `0x1d1601e` | no | Descartado |
| `vida_cueva` | `0x7ffffe` | no | Inútil |
| `vida_infinita` | `0x9a5ea4` | no | Inútil |
| `tipo6_limite` | `0x3819fdf` | sí | `SetCharacterType`: `cmp eax,5` -> 6 (sin probar tras reiniciar) |
| `tipo6_tabla` | `0x381a03c` | sí | Entrada 6 de la tabla de saltos = `0x3819ffd` (sin probar tras reiniciar) |
| `tipo6_equipo` | `0x36a833d` | sí | La bandera «es Polilla» del constructor de apariencia pasa a tipo 6: oculta el equipo Na'vi |
| `tipo2_*`, `tipo6_cueva`, `tipo6_sitio` | varias | no | Inútiles: forzaban tipo 2 al crear (el juego arrancaba como Polilla) |

Los `tipo6_*` y el jugador RDA: `docs/jugador/tipo-rda.md`. Detalle: `docs/jugador/zona-segura.md`, `docs/jugador/armas-y-municion.md`, `docs/jugador/vida.md`.

## Comandos (`python -I tools\kit.py rt …`; la ventana tiene el mismo panel)
| Comando | Qué hace |
|---|---|
| `rt list` / `rt status` | Catálogo / qué hay instalado |
| `rt add <nombre> --rva 0x… --expect "…" --patch "…" [--note …]` | Registra un parche |
| `rt enable` / `rt disable <nombre>` | Surte efecto al reiniciar el juego, sin recompilar |
| `rt mark <nombre> --state …` | Cambia el estado |
| `rt build` | Genera y compila la DLL |
| `rt install` / `rt uninstall` | Con el juego cerrado; `uninstall` solo borra lo suyo |
| `rt script <nombre>` | Guion Frida para probar el parche en vivo antes de instalar |

## Archivos en la carpeta del juego
`version.dll`, `afopkit.ini` (activaciones), `afopkit_log.txt` (qué se aplicó).

## Flujo de un parche nuevo
1. Localizar la función: `tools/exe.py` (`docs/motor/exe.md`).
2. Confirmar que el juego la usa: conteo con `kit fn script`.
3. Probar en vivo: `rt script`.
4. `rt add` (bytes con `exe.py sig`) -> `rt build` -> `rt install`.
5. Documentar: fila en `docs/mapa/memoria.md` y el tema que corresponda.

Historial automático: `runtime/historial.md` (lo escribe el kit; no editar).
