# Jugador RDA: grafo `samson_gunner` (cara humana) y componentes nulos

Estado: **funciona**. El tipo 6 usa `rda_jugador_gunner1` (copia de `samson_gunner_character` con ruta nueva): soldado RDA con
gorra, cara humana, chaleco y esqueleto de cabeza propio; CharacterPhantom; controlable y estable. Mod `rda_gunner`; DLL y ini en `tipo-rda.md`.

## Por qué el piloto no tiene cara
- `rda_amp_pilot_01_m` es un solo `.mmb` (`rda_cus_trooper_01_m`, ~95 huesos) con casco, torso, piernas y brazos; no tiene malla ni ranura de cabeza.
- Las cabezas son grafos de equipo (`gear/`): tienen su propio `prefab:Skeleton` y reciben del cuerpo los huesos por nombre
  (`navi_body_head_skeleton_compound_01`: `C_spine_03/04`, `C_neck_01/02`, `C_head`, hombros). Las `*amppilot*` llevan
  `amppilot_visibility` (depende de `Blue:NPC`): en el jugador no se ven. Con `poke 0x36a833d 02` el equipo Na'vi sí se dibuja sobre el piloto, a tamaño Na'vi.
- Cambiar la ruta de la ranura `p_head_` (item 16, vtable+0x10) no basta: el motor carga el rig de cabeza pero no se ve.

## Grafos probados con cabeza
| Grafo | Resultado |
|---|---|
| `samson_gunner_character` (`rda_jugador_gunner1`) | **Sí.** Cara humana correcta; necesita el manejador de nulos (abajo). Hay linterna y visor `Upperbody_Glass` propios del NPC |
| `meshpreview_characterobject_rda_male` + piel `hmn_head_01_d` (`rda_cara5a`) | Cara visible pero con costuras y tono naranja (UV de pieza de equipo con `px_basic`); el visor `Upperbody_Glass` se ve como cono |
| ídem con `Upperbody_Glass` -> `Upperbody_Accessories` (`rda_cara5c`) | Quita el cono; la piel sigue mal |
| `human_character_01` | Cierra el juego (`0x43143c9`, nodo `Agent:*` ausente) |

## Componentes de agente ausentes (DLL `veh_nulo`)
Un grafo de NPC lee componentes que el jugador no tiene. El manejador (`AddVectoredExceptionHandler`, solo estas dos direcciones):
- `0x36f355c`: lee `[[obj+0x28]+0x690]` sin comprobar nulo; se salta a la salida del propio código (`0x36f35ad`).
- `0x1c75493`: lee `[[obj+0x740]+0x3e50]` cada fotograma; se apunta `[obj+0x740]` a un bloque de ceros y se reintenta (el código ya trata 0).
- Un manejador que salta la instrucción cada vez no vale: el segundo fallo se repite por fotograma y agota cualquier tope.

## Herramientas (`tools/`)
- `salta_nulo.js` (mismo manejador por Frida, registra en `work/salta_nulo.txt`), `excepcion.js` (registra dirección y pila del fallo).
- `trace_piezas.js` y `cabeza_fake.js`: mediciones del registro de piezas (0x3737d40); cada `SetCharacterType` repite 18 registros y un `aplicar`.
