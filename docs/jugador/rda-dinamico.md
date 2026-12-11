# Bloque ACL dinámico: poses RDA reescritas en vivo

Mecanismo para que el RDA use animación Dunia (`docs/jugador/rda-retarget-dunia.md`) sobre el animsys del Na'vi
(`docs/jugador/rda-animaciones.md`). Código: `runtime/dll/afopkit.c` (`rda_clips_swap`) y `runtime/dll/rda_dyn.c`.

## Cambio de bloque
- La DLL sustituye `obj+0x80` de cada clip por un bloque ACL propio (paquete `RDAC`, `[rda] clips_humanos=`).
- Solo si el clip actual y el nuevo tienen firma `0xac10ac10`, mismo nº de huesos y mismo nº de muestras. El tamaño es libre.
- El bloque nuevo va alineado a 16 B respecto al inicio del archivo del paquete.
- Al volver a Na'vi se restauran los punteros originales. Log: `clips: N cambiados a humano, 0 incoherentes`.

## Constantes reescritas cada fotograma
Un clip cuyas pistas son CONST puede cambiar de pose en vivo: **el motor no cachea las constantes**; la DLL
escribe el valor de cada rotación en el bloque cada fotograma.
| Clave `[rda]` | Archivo | Generador |
|---|---|---|
| `poses=` | `work/rda_poses.bin` (`RDPS`: huesos y flujos de cuaternión xyzw, w=0 = sin dato) | `tools/rda_poses.py` |
| `portadores_idx=` | `work/rda_portadores.idx` (`RDPY`: por clip, flujo y offsets de cada constante) + `work/rda_portadores.bin` | `tools/rda_portadores.py` |
| `dinamico_idx=` | `work/rda_dinamico_todos.idx` (`RDYN`, prueba de aleteo) | `tools/rda_dinamico_todos.py` |

- Portadores: clips de reposo, reposo con arma, apuntar y fidget (las familias estáticas); la locomoción y los `_add`
  no se tocan. `fidget` comparte flujo con reposo. `tools/rda_poses_png.py` dibuja las poses.
- Prueba de viabilidad de un solo clip: `tools/rda_dinamico.py` (`tppl_ar_st_idle_01`, hueso `C_head`).

## Estado
- Pose de quieto del RDA de Avatar: The Game vista correcta en juego.
- Falta locomoción dinámica por velocidad: leer `MovementSpeed` desde `tb+0x98` y elegir el flujo.
- Los clips de locomoción siguen siendo Na'vi: mezclarlos con piernas RDA falla (`docs/jugador/rda-intentos-fallidos.md`).
Filas: `docs/mapa/rda-animaciones.md`.

## Motor alojado en el sistema del soldado
`tools/rda_soldado_pack.py` -> `work/rda_motor_soldado.bin/.idx` (529 clips). `[rda] motor=1`, `motor_soldado=1`
(sin el ajuste del pulgar), grafo `rda_jugador_gunner6`. Los soldados NPC copian la pose del jugador. Sin ver en juego.
