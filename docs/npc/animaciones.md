# NPC: cadena de animación, arma y títere

De la decisión al hueso. Si una capa no cuadra con la de debajo: teletransportes, estatuas o armas mal puestas.

| Capa | Dónde | Qué hace |
|---|---|---|
| Planificador | `myBehaviorPlannerAnimations` -> `*.bpanimations` (texto) | Por punto de ejecución (`ep_idle`, `ep_start`, `ep_stop`, `ep_turn`, `ep_moveturn`, `ep_customanimation`, `ep_animationlayer`, `ep_sequenceentry`) lista `AnimationDatabaseEntry` con `myState` = **estado del sistema de animación** (`Ready`, `StartLope`, `StaticTurn`, `HeavyFlinch`, `Reload`…). No nombra clips |
| Grafo de personaje | `myVisualGenerationFile` (`graph objects/gear/*_npc`) -> `filepath` -> `graph objects/character/*` | Nodo `prefab:AnimSys` con `assetname` y `filename` = sistema del cuerpo; malla (`MMAFile` `.mmb`), cabeza, huesos |
| Sistema de animación | `X/animation/N.manimsys` -> el juego pide `baked_animsys/X/animation/N.manimsysbin` (+ `.mbakedaniminfo`) | Estados (`NPCState`), capas, subsistemas, IK, títeres (`puppetId`) y rutas de clips. **Aquí viven apuntar, tensar y soltar**: los activan variables del arma y del agente |
| Clips | `blue/baked/snowdrop/animation/*.anim` | Espacio de nombres plano; los del Ash (`ash_bow_st_*`, `ash_rifle_st_*`) están en `blue/` |
| Arma | `myPrimaryTool` -> `.blueitemtype` -> `myGearGraphFilename` | El grafo del arma trae su propio `prefab:AnimSys` y `animGroups` (`Bow` -> `BowLong_01`) |

Campos del arma de NPC: `myPuppetAttachmentId NpcWeaponPuppet`, `myWeaponGroup Bow`, `myMuzzle`,
`myMuzzleOffset`, `myProjectileType`, `myImpactDamage`, `myAimMode`.

## Sistemas del cuerpo Na'vi (mismo esqueleto: `Player_Third_Person_Skeleton_Master.anim`)
| Sistema | Contenido |
|---|---|
| `blue/animation/npc_navi_body_animsystem` (civil) | Subsistemas `NPC_Navi_Idle/Locomotion/Stops/CAP_Transitions…`, 166 clips, **ningún estado de combate** |
| `dlc3/animation/npc_navi_ash_body_animsystem` (Ash) | 384 clips: `ash_bow_st_normalshoot_pull/aimhold/aimrelease/reload`, `sweep`, `strafe`, saltos, golpes; incluye los subsistemas civiles de CAP y paseo |
| `player_third_person_animsystem` (jugador) | `animGroups` Bow / ShortBow |
| `npc_navi_child_body_animsystem` (niños) | Sin animación de arco |

Al compartir esqueleto, el sistema del Ash funciona sobre el cuerpo civil.
- Grafos con el sistema civil: `rnf_character_01`, `rnf_gen_character_01`, `navi_npc_character_low_01`,
  `avtr_character_01`. El Ash usa `dlc3/graph objects/character/ash_npc_character_01` (malla ausente).
- El `.manimsys` suelto (30 KB) es una versión recortada; manda el `.manimsysbin` (0,5-1,5 MB).

## Arma y títere
- **La postura del arma la da el sistema del arma.** `dlc3/animation/wpn_npc_bow` (títere
  `MAN_AnimEvalNodeDrivenPuppetAnimation`, clips `wpn_p_long_bow_limb_01/06`) coloca el arco en la mano.
  `blue/animation/bow_basic_animsystem` (el del jugador, usado por `wpn_npc_rnf_longbow_01`) lo deja mal.
- Pose de fusil: `dlc3/nodes/compounds/comp_weapon_pose.mcompoundnode` (clips `COMP_AssaultRifle_*`).
- Arma «desde la cabeza»: el cuerpo no tiene el atache; es problema de modelo, no de puntería.
- Arcos de NPC del juego base: `wpn_npc_rnf_longbow_01`, `wpn_npc_tmp_shortbow_01`,
  `wpn_npc_vlt_heavybow_01` (`kit find "weapon/wpn_npc"`).

## DLC3 sin comprarlo
Están en disco: datos, comportamientos, `.manimsysbin`, clips `.anim` (también
`dlc3/baked/snowdrop/animation/`) y grafos. **Faltan mallas y texturas** (`dlc3/baked/art/**.mmb/.dds`:
`kit get` falla). Un grafo DLC3 funciona si sus rutas de malla y textura se cambian a `blue/`.

## Inspeccionar y parchear
- Cadenas de un BV2: `kit bv2 "baked_animsys/dlc3/animation/npc_navi_ash_body_animsystem.manimsysbin" "\.anim$"`.
- Estados de una tabla: buscar `myState` en el `.bpanimations`. Estructura de un subsistema: `.manimsubsyslight`.
- Cambiar una ruta de un grafo: op `replace_string`; sustituir un sistema entero: `files` del `mod.json`
  (`docs/herramientas/mods.md`). `[OVERRIDE]` funciona para `baked_animsys/**` y `graph objects/**`.
- El animsys se pide al cargar la partida, no en el menú.
- No se pueden añadir estados ni capas: la cola de BV2 no está descifrada del todo (`docs/formatos/bv2.md`).
- Limitar el cambio a un cuerpo: `replace_string` del `filename`/`assetname` del `prefab:AnimSys` en su
  grafo de personaje, en vez de sustituir el `.manimsysbin` compartido.

## No funciona
| Combinación | Resultado |
|---|---|
| Planificador del Ash sobre el animsys civil | Teletransportes: pide estados inexistentes (`StartStrafeLope`, `HeavyFlinch`…) |
| Planificador del jefe (`animdata_navi_ash_beast_master`) | Estatuas |
| Planificador del compañero (`animdata_navi_companion`) | Algunos corren muy rápido |
| Planificador civil + receta de combate | Movimiento normal y atacan; sin posturas de arquero |
| Arma del Ash con malla DLC3 (fusil, fusil del jefe) | Invisible; sin animación de disparo |
| Arco con grafo base `wpn_npc_rnf_longbow_01` | Visible, mal colocado, sin tensar (animsys del jugador, sin títere) |
