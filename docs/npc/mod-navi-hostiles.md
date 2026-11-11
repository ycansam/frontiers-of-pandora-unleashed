# Mod `navi_hostiles`: Na'vi arqueros que atacan (vigente: v32)

`mods/navi_hostiles/mod.json` (respaldo `%TEMP%\navi_hostiles_v32.json`). Clon del soldado Ash
`ash_grunt_ar_dlc3_veteran_v1_male1` sobre `navi_base.mnpc`. Probado en el Árbol Madre: tensan, apuntan,
sueltan, corren con el arco, flechas de tamaño normal; `[OVERRIDE]` del animsys, del grafo y del item;
juego vivo más de 100 s. Mecanismos: `docs/npc/acciones.md`, `docs/npc/animaciones.md`.

## Receta
| Bloque | Cambio |
|---|---|
| Facción | `factionrelationtable.juice`: Navi<->Player `Aggressive` |
| Cuerpo | `myDefaultImmortalityStatus Unprotected`; `myHitbox` `npchitboxstates.juice`; `myTargetableDataUID 09D2C6895E8C74D700004988A27B98A5` |
| IA cercana | `myMaximumAllowedAILOD AI_LOD_0_IMMEDIATE_COMBAT_FOCUS`; `myMinimumForcedAILOD AI_LOD_2_RESPONSIVE_CLOSE_BY`; `myCullingMode NeverCulled`; `myAgentLODSettingsUID 9D1F35FC6177C4A000004443712BD1D5` |
| Combate | `myIsCombatant TRUE`; `mySensorProfile` `default_hostile_npc.juice`; amenazas `RusherThreatProfile` / `RusherActionThreatProfile` (insertadas, sin include); padre de `naviDefaultFocusProfile`: `FriendlyNPCFocusProfile` -> `RDAGroundFocusProfile` |
| Módulos y carácter | `myBehaviorModules` `dlc3/…/ai/npc/ash_navi_ar_rookie.mbehaviormodules`; `myPersonalityPackageFile` `dlc3/…/blueaipersonality/ash_elite.blueaipersonality` |
| Árbol | `myBehavior` `dlc3/…/ai/behavior/asj_grunt_dlc3_01.mbehavior` en `navi_base` y en los 87 hijos que fijan el suyo |
| Puntería | `myAimProfile` `Ash_MidRangeAim` + include `dlc3/gameplay/ai/aimprofiles/aimprofilesdlc3.maiaimprofile` |
| Arma | `myPrimaryTool` `dlc3_navi_companion_bow` + include del item; `CAPNPCType Navi_Unarmed -> Human_Rifle`; `myImpactDamage 150.0`; proyectil `item_projectile_ammo_bow_default` (uid `4CE36DAC5FA2C2AD0001622171EC1464`); `myMuzzleOffset` 0;1.6;0.5 |
| Grafo del arco | `dlc3/graph objects/weapon/wpn_npc_max_longbow_01.mgraphobject` con `replace_string` a la malla `blue/baked/weapon/npc/navi/wpn_npc_rnf_longBow_01/wpn_npc_rnf_longbow_01.mmb` y sus `_d/_n/_m.dds` |
| Planificador | `myBehaviorPlannerAnimations` `dlc3/behaviorplanner/animations/animdata_navi_ash_grunt.bpanimations` |
| Sistema de animación | Archivos sueltos `baked_animsys/blue/animation/npc_navi_body_animsystem.manimsysbin` y `.mbakedaniminfo` = copia de los del Ash (`mods/navi_hostiles/files/ash_body.*`) |

## Combinaciones probadas -> síntoma (no repetir)
| Combinación | Resultado |
|---|---|
| Planificador del Ash sobre el animsys civil | Teletransportes: pide estados inexistentes (`StartStrafeLope`, `HeavyFlinch`…) |
| Planificador del jefe (`animdata_navi_ash_beast_master`) | Estatuas |
| Planificador del compañero (`animdata_navi_companion`) | Algunos corren muy rápido |
| Planificador civil (`animdata_navi`) + receta de combate | Movimiento normal y atacan; sin posturas de arquero |
| Todo humano (`animdata_human`, `human_infantry_flanker`, `rda_soldier_rifleman`, `wpn_rda_human_rifle_soldier`) | Arranca; dejan de atacar |
| Armas del Ash (`wpn_ash_elite_AR_weakened_rifle`, `dlc3_navi_ash_beast_master_assault_rifle`) | Invisibles (malla DLC3); sin animación de disparo |
| Arco con grafo base `blue/graph objects/weapon/wpn_npc_rnf_longbow_01` | Visible, mal colocado, sin tensar (animsys del jugador, sin títere) |
| Árbol `ash_elite_midrange_dlc3` en vez del arquero | Atacan; funciona, menos específico |
| Flecha pesada | Flechas enormes |

## Pendiente
1. **Daño sin medir.** `health_x100` multiplica la vida de equipo y la barra casi no baja: desinstalarlo y
   mirar, o contar `0x9a5e60` con `kit fn script`. Referencia: el arquero Ash hace
   `0.5*MaxAsh_Damage_Grunt_Longbow_Scaling` (45 a 450 según nivel de mundo).
2. **Niños** (`navi_child_*`): tienen el árbol de combate y no animación de arco. Opción: quitar sus
   parches para que vuelvan a `navi_settlements.mbehavior`.
3. **Efecto global:** todo Na'vi adulto (también de misión) usa el animsys del Ash. Cómo limitarlo:
   `docs/npc/animaciones.md`.
4. Otros tipos de Na'vi que no heredan de `navi_base` ni están entre los 87 hijos.
5. Sin probar: `Ash_LongRangeAim`; módulos `rda_soldier_rifleman`; `mySecondaryTool` explosivo del
   arquero original; `myMuzzleOffset` 0;2.0;0.5 del Ash; arcos `wpn_npc_tmp_shortbow_01` y
   `wpn_npc_vlt_heavybow_01` con el mismo parche de grafo; si la cuerda se tensa; `myUseSessionConstantGraphObject
   FALSE` + visual `ash_cus_127_npc`; cobertura, flanqueo y reacciones a golpes.
