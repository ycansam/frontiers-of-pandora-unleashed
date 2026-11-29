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

## Medir sin pedir pruebas
- `tools/grabar.py` y `tools/guion_grabar.py` graban la ventana del juego con las teclas pulsadas (solo leen teclas) y montan hojas de contacto; `tools/trocear.py` parte volcados grandes.
- `tools/rda_anim_medidas.py`: desplazamiento, velocidad y ángulo de la pelvis de cada clip (calibrado contra `animDatas`: mediana 1,000).
- Cambiar a RDA sin teclas: `frida_vivo.js` con `grafo <ruta>` y `tipo 6` en `work/frida_vivo_cmd.txt`.

## Pendiente
- Manos: los dedos de los clips son del Na'vi (4 dedos); el humano tiene `*_fingerRing*` y `*_fingerThumbBase_01` sin pista.
- Brazos: reposo y agarre de arma con medidas Na'vi (`C_weaponMain`, IK de manos).
- Transiciones: agachado↔de pie, aterrizaje, arranque/parada.
- Aura naranja nocturna del grafo `samson_gunner` (la linterna se conserva): candidatos `fx_gameplay_HearViz_Soldier`, `npc_status_effect_visualization`.
