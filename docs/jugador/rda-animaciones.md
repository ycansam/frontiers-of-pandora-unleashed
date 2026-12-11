# Animaciones del jugador RDA (tipo 6)

El soldado RDA se mueve con el sistema por capas del jugador Na'vi (mismos clips, mismas transiciones) sobre el esqueleto humano
`hmn_body_01_m`. Estado: mejor resultado hasta ahora; quedan manos (dedos Na'vi), algunos brazos y algunas transiciones.

## Piezas
| Pieza | Qué hace | Dónde |
|---|---|---|
| Animsys `rda_jugador_animsystem` | Copia de `player_third_person_animsystem` con maestro de esqueleto, solver IK y perfiles de ragdoll humanos (19 `replace_string`), `FlinchAngle`→`StrafeAngle`, ruta interna propia y `CameraMarker`→`Do_Not_Delete` | `mods/rda_animsys` |
| Bloque de esqueleto | Las traslaciones locales del bloque `transforms` (K10) pasan a las del humano (258 componentes) | `tools/retarget_animsys.py` (tras `kit build`) |
| Compuesto `_codex` | `human_character_base_skeleton_01_codex` apunta al animsys propio; el grafo del jugador lo cita por **nombre**, así que `rda_gunner` cambia también la cadena `human_character_base_skeleton_01`; los soldados NPC siguen con `rda_animsystem` | `mods/rda_gunner`, `mods/rda_animsys` |
| Clips humanizados | La DLL cambia en memoria el bloque ACL (+0x80) de cada clip `tpp*` residente por una versión con traslaciones humanas al pasar a tipo 6 y lo restaura al volver a Na'vi (1267 clips, 0 incoherentes en el log) | `runtime/dll/afopkit.c` (`rda_clips_swap`), paquete `work/rda_clips_humanos.bin` de `tools/gen_rda_animsys.py` |
| Ini | `[rda] clips_humanos=<ruta del .bin>` activa el cambio (`kit rt install` borra la sección `[rda]`: restaurarla) | `afopkit.ini` |

## Construir
`python -I tools/rda_anim_build.py --v1` con el juego cerrado: tabla sin clips → `kit build rda_animsys` → retarget → `kit install`.
Después arrancar el juego: el RDA entra solo (3 s + 16 s) y el log (`afopkit_log.txt`) debe decir `clips: 1267 cambiados a humano, 0 no registrados, 0 incoherentes`.
El animsys de la copia no puede cambiar nombres de clip: un nombre no registrado en el registro de clips cierra el juego.

## No funciona o es peor
| Intento | Resultado |
|---|---|
| Sustituir las ~1329 rutas de clip Na'vi por ~85 clips RDA (`rda_anim_build.py` sin `--v1`, `tools/rda_anim_tabla.py`) | Mejora marginal: el árbol mezcla decenas de clips por ángulo, velocidad y fase de pisada; con 3-4 clips distintos las piernas se deslizan, el agachado se levanta, no hay salto. Con `tools/rda_animdatas.py` mejora el ritmo (ver `formatos/animdatas.md`) |
| Animsys RDA nativo pilotado desde Frida (`tools/anim_piloto.js`: valores en `tb+0x98`, 0x20 B por variable, valor en +0) | Idle, correr y apuntar andando; arma 2 (fusil) da pose en T; sin salto, caída ni agachado |
| Proveedores inyectados en el mapa del controlador (`ctrl+0x10d8`) | No se consultan: el animsys lee los valores de la tabla de variables |
| Forzar `MovementSpeed` en la tabla | El motor lo reescribe cada fotograma |
| Bajar velocidades del jugador (`rda_velocidad`, `rda_marcha`) | Con clips Na'vi el ritmo de pasos va a la velocidad original: se desinstalan |

Animación Dunia del soldado RDA original: `docs/jugador/rda-dinamico.md`, `docs/jugador/rda-retarget-dunia.md`. Intentos fallidos: `docs/jugador/rda-intentos-fallidos.md`.

## Medir sin pedir pruebas
- `tools/grabar.py` y `tools/guion_grabar.py` graban la ventana del juego con las teclas pulsadas (solo leen teclas) y montan hojas de contacto; `tools/trocear.py` parte volcados grandes.
- `tools/rda_anim_medidas.py`: desplazamiento, velocidad y ángulo de la pelvis de cada clip (calibrado contra `animDatas`: mediana 1,000).
- Cambiar a RDA sin teclas: `frida_vivo.js` con `grafo <ruta>` y `tipo 6` en `work/frida_vivo_cmd.txt`.

## Pendiente
- Manos: los dedos de los clips son del Na'vi (4 dedos); el humano tiene `*_fingerRing*` y `*_fingerThumbBase_01` sin pista.
- Brazos: reposo y agarre de arma con medidas Na'vi (`C_weaponMain`, IK de manos).
- Transiciones: agachado↔de pie, aterrizaje, arranque/parada.
- Aura naranja nocturna y linterna: `rda-luces.md`.

## Piernas del soldado en el grafo Na'vi (en vivo)
`python -I tools/rda_trasplante.py --locomocion --familias "reposo,reposo arma,atras" --seg --fop-ciclo --pelvis-fk
--solo-rot --huesos-fop` -> `work/rda_total.bin` (`[rda] clips_humanos=`, `motor=0`). 68 clips; sin ver en juego.
Volver: `clips_humanos=work/rda_clips_humanos.bin` y `python -I tools/rda.py aplicar`.

## Soldado RDA en la DLL (`rda_mod.dll`, al arrancar, sin teclas)
`afopkit.ini [rda]`: `grafo=...samson_gunner_character`, `tecla_rda=0`, `tecla_navi=0`.
- `rda_piloto.c` (`piloto=1`): variables del animsys según las teclas; tabla captada con un desvío de `0x3e2b5f0`.
- `rda_velocidad.c` (`velocidad=1`, `vel_normal/sprint/rapido/andar`): `mySpeed`, aceleración y frenada en memoria.
- `rda_bando.c` (`pacifico=1`): soldados RDA aliados (desvío de la hostilidad `0x1dabab0`).
`jugar.bat`: vigilante de cuelgues y juego.

## Sistema propio del soldado en el jugador (en vivo)
`[rda] grafo=blue/graph objects/character/samson_gunner_character.mgraphobject` y `remontar=1` -> `rda.py aplicar`:
el jugador usa `rda_animsystem`. Velocidad de autor de sus clips (m/s): andar 1,29; trote 2,63; carrera 5,69;
esprint 7,07; desplazamiento con arma en cualquier dirección 2,50.

Variables que en un NPC pone la IA: `tools/anim_piloto.js` (Frida) las escribe según las teclas; engancha el enlazador
`0x3e2b5f0` y capta la tabla al montar el personaje (`remontar=1` con el script ya cargado). El piloto de la DLL
(`runtime/dll/rda_piloto.c`, `[rda] piloto=1`) no encuentra la tabla buscando desde el personaje (60.000 objetos).
Arranques, paradas y giros del NPC son estados que pide el planificador (`animdata_human.bpanimations`): sin vía.
Visto en el jugador con `work/piloto_teclas.js` (Frida): reposo, correr, esprintar, apuntar y desplazamiento lateral
usan el sistema del soldado. `NPC Position` = 1 es agachado quieto. Teclas: botón derecho apunta, C agacha.
