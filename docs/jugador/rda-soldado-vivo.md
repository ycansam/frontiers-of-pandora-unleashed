# Sistema del soldado en el jugador: variables

El jugador monta el grafo `samson_gunner_character` (`rda_animsystem`). Su tabla de variables tiene la misma forma
(84 entradas) que la de los NPC soldado; las suyas se hallan por esa huella (`work/sonda_busca.js`).
Piloto en vivo: `work/piloto_teclas.js` (Frida). Teclas: botón derecho apunta, C agacha.

Índice = orden de `variables` en `rda_animsystem.manimsyslight`.

| Índice | Variable | Valor |
|---|---|---|
| 0, 4 | `AimVector`, `LookAtVector` | casi (0, 0, 1) en el NPC |
| 5 | `MovementSpeed` | en el jugador la escribe el motor |
| 6 | `NPCState` | 0 también corriendo; en el jugador, correr con 0 abre los brazos |
| 8 | `NPC Position` | 1 = agachado quieto |
| 9, 22, 30 | `TurnAngle`, `ExitSpeed`, `EntrySpeed` | al arrancar y parar |
| 15, 18 | `CanStrafe`, `StrafeAngle` | piernas independientes del torso; ángulo positivo = izquierda |
| 19 | `NPC Weapon` | 1, 2 o 3 según el soldado |
| 35 | `DistanceToLocalPlayer` | en el jugador, 0 |
| 36 | `MotionWarpTargetHeading` | rumbo: no escribirlo |
| 40 | `AimDistanceToTarget` | 5-7 |
| 54-57 | IK de brazos (`Disable*`, `Blend*`) | los calcula el animsys |

Arma, brazos y pies: capas `Global Look At`, `Weapon IK` y `Bionik Uneven Terrain` del propio animsys.
El arma del NPC es una entidad aparte (`wpn_npc_assaultrifle_human_01.mgraphobject`) que el jugador no tiene.
El soldado no tiene salto, caída, deslizamiento ni andar agachado.

## Órdenes de animación (arranque, parada, giro)

No van en la tabla. Pista en el exe: nodo de script `Agent:RClient_AgentPlayAnimStateNode` (registro en `0x37d5a47`,
tabla virtual `0x61ef7a0`, solo accesores y creación). La función que reproduce el estado está sin localizar.

Giro en el sitio (`RDA_Soldier_StaticTurn`, orden `Turn`) y cambio de arma (`RDA_Soldier_WeaponSwitch`, capa
«Called by Code») son capas que pone en marcha el código, no las variables. Clips de cambio hallados: de fusil o
lanzacohetes a pistola; ninguno de guardar el arma.

## Clips de movimiento del soldado

Con rifle: tranquilo quieto, andar, trotar; alerta andar, trotar; combate quieto, correr y de lado (delante, atrás,
izquierda, derecha); agachado solo quieto. No hay estrafe con el rifle bajado ni andar agachado.
