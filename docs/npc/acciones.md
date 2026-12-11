# NPC: comportamiento, IA y combate

Qué decide lo que hace un NPC. Campos del `.mnpc`: `docs/npc/datos.md`. Animación: `docs/npc/animaciones.md`.

## Piezas
| Pieza | Campo del `.mnpc` | Qué aporta |
|---|---|---|
| Árbol de comportamiento | `myBehavior` (`.mbehavior`, BV2, nodos `BT:*`) | Decide moverse, `BT:UseTool` (disparar), esperar animación. El disparo es lógica: sale proyectil aunque no haya animación |
| Módulos | `myBehaviorModules` (`.mbehaviormodules`) | `RDAModuleCombat/Alert/Reaction/Target/Cover…`, granadas, melé, actividades. Sin ellos no hay combate ni alerta |
| Personalidad | `myPersonalityPackageFile` | `navi_base` solo define percepción; `ash_elite` hereda `Navi_Base` y añade grupos de amenaza |
| Amenaza | `myBaseThreatProfile`, `myActionThreatProfile` | Cómo puntúa objetivos (`RusherThreatProfile`, `RusherActionThreatProfile`) |
| Foco | `myFocusProfile` | A dónde mira. Solo ataca si el perfil tiene punto `Hostile` |
| Sensor / detección | `mySensorProfile` | `default_hostile_npc.juice` para hostiles |
| Puntería | `myAimProfile` | `Ash_MidRangeAim`, `Ash_LongRangeAim`, `Companion_HighPrecision` |
| Combatiente | `myIsCombatant TRUE` | Habilita el combate |
| Nivel de IA | `myMaximumAllowedAILOD`, `myMinimumForcedAILOD`, `myAgentLODSettingsUID`, `myCullingMode` | Que la IA completa corra cerca del jugador |

## Perfiles de foco (`focussystem.juice`)
- `FriendlyNPCFocusProfile` (civiles): sin punto `Hostile`; no miran al enemigo.
- `RDAGroundFocusProfile`: `HostileTarget`, 300 m, ignora conos de visión.
- También `SettlementGuardFocusProfile` y `NaviCompanionFocusProfile`.
- No combatientes: `…/ai/detectionprofiles/noncombatantdetectionprofiles.juice`, `fruit/ai/noncombatant*.fruit`.

## Árboles conocidos
- `navi_settlements` (civil): selector de órdenes de «agente virtual» (`VAHasPlayCAPOrder` /
  `VAHandlePlayCAPOrder`, `MoveBase` con `SetDressingState Passive` y `ClearHostileTarget`, `DoNothing`,
  `BehaviorSuppressed`) y después ocio (patrulla, interactuar, «Notice Player & Bark»). Sin combate.
  Lo usan también `navi_resistance*` (`myIsCombatant FALSE`): el juego base no trae Na'vi que combatan.
- `dlc3/…/ai/behavior/asj_grunt_dlc3_01` (arquero Ash): `Primary Weapon Shoot Sequence`,
  `First Shoot Aiming Time`, `Wait for the Release Animation`.
- `dlc3/…/ai/behavior/ash_elite_midrange_dlc3` (soldado Ash a media distancia): ataca con arco.
- `navi_companion.mbehavior` (compañero DLC3), `human_infantry_flanker.mbehavior` (soldado RDA base).

## Qué hace falta para que un civil ataque
`IsHostile` ya da verdadero con las facciones en `Aggressive`; lo que bloquea es la falta de **módulos de
combate y alerta**, de **perfil de foco con punto `Hostile`** y de **personalidad de soldado**. Con solo
comportamiento, arma, LOD o personalidad no reaccionan. Receta completa: `docs/mods/navi-hostiles.md`.
- No poner `myIgnoreThreats TRUE` (es del jefe Ash; salta el sistema de amenazas del soldado).

## Medición en el motor (Frida, conteos, partida cargada)
| Función | Civil sin mod | Con el mod |
|---|---|---|
| `VAHasPlayCAPOrder` | 34.930 en 200 s | 118 |
| `VAHasAnyMoveBaseOrders` | 17.820 en 200 s | 0 |
| `AgentGetClosestValidHostile` | 0 | ≈50/s |
| `DetectionHitRegistered`, `HasAgentTarget`, `SetAlertLevel` | 0 | > 0 |
| `IsHostile` (`0x1dabab0`) | 331.469 verdadero / 12.549 falso en 120 s | igual |

Un mod de datos **sí cambia el árbol que corre el motor**. RVA y uso: `docs/motor/exe.md`.

## No funciona
- Parchear `AgentIsHostile`, `ClearHostileTarget` o `SetAlertLevel` en memoria.
- Nodos de aparición de guion (`SpawnNPCNode` y similares): no se ejecutan para los puestos de aldea.
- Zona segura: no es lo que impide que los civiles ataquen (ver `docs/jugador/zona-segura.md`).
- Todo humano (`animdata_human`, `human_infantry_flanker`, fusil RDA) sobre un Na'vi: arranca, pero dejan de atacar.
