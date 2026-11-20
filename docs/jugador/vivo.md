# Jugador: pruebas en vivo con Frida y capturas

Método para cambiar el jugador con el juego abierto y comprobar el resultado sin reiniciar. Resultados: `tipo-rda.md`, `montaje.md`.

## Herramientas (`tools/`)
- `frida_vivo.js`: se carga con REA (`start_frida_session` en modo attach sobre `afop.exe` + `load_frida_script`). Órdenes: una línea en
  `work/frida_vivo_cmd.txt` (se lee cada segundo y se vacía); resultado en `work/frida_vivo.txt`.
| Orden | Efecto |
|---|---|
| `localizar` | engancha los métodos de la vtable `0x6193a80` y captura el personaje jugador (tipo 1, 2 o 6) |
| `tipo N` | `SetCharacterType(personaje, N)` en el hilo del juego |
| `estado` | tipo, grafo actual `+0x9d0` y apariencia `+0xa88` |
| `piel` | pone texturas de cabeza humana en el perfil y llama `0x381a770(apariencia, 0)` (sin efecto visible con el grafo del piloto) |
| `navi on/off` | restaura o reaplica los 8 bytes de `0x3819efa` (parche `tipo2_set` ya retirado) |
- `captura.ps1 [-Salida ruta.png]`: captura la ventana del juego con `PrintWindow`, aunque esté en segundo plano o tapada.
- `snap_jugador.js`: vuelca el objeto personaje y los objetos a los que apunta, para comparar tipos (`NOMBRE` en el nombre de archivo).
- Cambiar el perfil del tipo 6 en vivo: escribir una cadena del motor (`0x32906c0`) en `ajustes+0xf08+0x260`, con
  `ajustes = [[0x98adbb8]+0xd0]`; la lista de piezas es `+0x30` (puntero) y `+0x38` (recuento).

## Procedimiento
1. Con la DLL del tipo 6 instalada, abrir el juego, cargar la partida y enganchar Frida.
2. `localizar`, mover al jugador, `estado`.
3. `tipo 1` (espera ~14 s) y `tipo 6` (espera ~20 s). El aspecto cambia por carga diferida.
4. Capturar con `captura.ps1`; mirar el log de aperturas (`modloader_log.txt`): una línea `[OVERRIDE]` confirma que se sirvió un archivo del mod.
- Para volver: `tipo 1`. Si el aspecto no cambia, el motor rechazó el grafo (comprobar nombres de malla y ruta no usada antes).

## Reglas
- Descargar los scripts pesados tras medir: el registrador del montaje, un manejador de excepciones y ganchos de funciones calientes (`0x3299560`)
  bajan los fps. Dejar solo `frida_vivo.js`.
- Los ganchos no ven llamadas hechas desde un trabajo que ya corre dentro de otro gancho.
- Las lecturas de punteros del personaje van con `try/catch`; un error de JS no cierra el juego, una violación de acceso en código del juego sí puede.
- Parches de memoria escritos con `Memory.protect` + `writeByteArray` persisten aunque se descargue el script.
