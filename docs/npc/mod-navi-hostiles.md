# Mod `navi_hostiles`: Na'vi arqueros que atacan

`mods/navi_hostiles/mod.json`. Clon del arquero Ash (`arquero-ash.md`) sobre `navi_base.mnpc` y sus
87 hijos con comportamiento propio. Mecanismos: `acciones.md`, `animaciones.md`, `facciones.md`.
Comprobado en juego: atacan con arco, tensan, apuntan, sueltan y corren con el arco; flechas de
tamaño normal; matan al jugador; mueren con la vida de soldado base. Sin comprobar: lo marcado «hipótesis».
Valores numéricos de soldado RDA base; del Ash solo árbol, animsys, arco y lo marcado «imprescindible».

## Receta (campos de `navi_base.mnpc` salvo indicación)
| Bloque | Cambio |
|---|---|
| Facción | `factionrelationtable.juice`: Navi<->Player `Aggressive` |
| Vida, daño recibido y muerte | `myDefaultImmortalityStatus Unprotected` (como el soldado); `myArmorType RDA_Flesh`; `myStaggerGaugeTypeName EasyTestStagger`; `myFullRagdollOnDeath FALSE`, `myIsClientDrivenOnDeath TRUE`; barra de vida `myDisplayHealthbar TRUE`, `Head`, `0;3;0`; `myTargetableDataUID 09D2C6895E8C74D700004988A27B98A5` |
| Hitbox (imprescindible) | `myHitbox ash_elite_base_hitboxstates.juice`: única de tamaño Na'vi sin partes `Player_*` |
| IA cercana | `myMaximumAllowedAILOD AI_LOD_0_IMMEDIATE_COMBAT_FOCUS`; `myMinimumForcedAILOD AI_LOD_2_RESPONSIVE_CLOSE_BY`; `myCullingMode NeverCulled`; `myAgentLODSettingsUID 9D1F35FC6177C4A000004443712BD1D5` |
| Combate | `myIsCombatant TRUE`; `mySensorProfile default_hostile_npc.juice`; amenazas `RusherThreatProfile`/`RusherActionThreatProfile`; padre de `naviDefaultFocusProfile` `FriendlyNPCFocusProfile` -> `RDAGroundFocusProfile` |
| Módulos y carácter | `myBehaviorModules rda_soldier_rifleman.mbehaviormodules`; `myPersonalityPackageFile ash_elite.blueaipersonality` |
| Árbol | `myBehavior asj_grunt_dlc3_01.mbehavior` en `navi_base` y en los 87 hijos |
| Puntería (hipótesis) | `myAimProfile RDA_Grunt_Starter` (`814C097864F58C38000183ECC59DAB35`, novato de `blue`; `punteria-y-dano.md`) |
| Config del arquero | `myAshEliteLongRangeConfig` base; `myAshEliteConfig ash_elite_config_base`; `myAllowCoverUseOnSpawn`, `myClaimsPositionsDuringMovement`, `myEquipToolOnSpawn` `TRUE`; `myAgentRadius 0.75` |
| Arma | `myPrimaryTool wpn_ash_elite_bow_weakened_bow` (+ include); `CAPNPCType Navi_Unarmed -> Human_Rifle`; item: `myGearGraphFilename` -> `wpn_npc_max_longbow_01`, `myInitialSpeed 50.0`, `myImpactDamage 10.0` (hipótesis: 5-10 % de la vida) |
| Grafo del arco y flecha | `replace_string` en `wpn_npc_max_longbow_01.mgraphobject` y en el grafo de la flecha: malla y texturas DLC3 -> `blue/baked/weapon/...` (`arquero-ash.md`) |
| Animación | `myBehaviorPlannerAnimations animdata_navi_ash_grunt.bpanimations`; archivos sueltos `baked_animsys/blue/animation/npc_navi_body_animsystem.{manimsysbin,mbakedaniminfo}` = animsys del Ash (`files/ash_body.*`) |
| Navegación | `myNavigationConfig DLC3NaviNavigationConfig`; `myMotionPatternProfile pattern_profile_navi_ash`; métricas `metrics_navi` -> `metrics_ash_dlc3` |
| Progresión (hipótesis; imprescindible por el arco) | `ash_elite_long_range_dlc3_attribute_progression` (+ include) parcheada: `Health 8.0*RankMultSoldierHealthFinal`, `PoisonMod 10.0` (los de `human_soldier_attribute_progression`); conserva `BowSpecialization` (alcances del arco, `punteria-y-dano.md`) |

## No funciona (combinación -> síntoma)
| Combinación | Resultado |
|---|---|
| `myAimProfile Ash_LongRangeAim` (hereda `Ash_BossSniperAim`, precisión mínima 100) | Aciertan casi siempre |
| `myImpactDamage 0.5*MaxAsh_Damage_Grunt_Longbow_Scaling` (22,5 a 72,5) | Demasiado daño por flecha |
| `myHitbox playerhitboxstates.juice` + `Unprotected`, sin armadura ni aturdimiento | No reciben daño, no reaccionan, siguen disparando |
| `Protected_NoDowned` (Ash) | A 0 de vida quedan de rodillas en bucle esperando el remate (`facciones.md`); siguen en el radar |
| Progresión `ash_elite_long_range…` sin parchear (`MaxAsh_Health_Grunt_Scaling` 300-1000) | Parecen inmortales: 37-125 veces la vida del soldado |
| Progresión `human_soldier_attribute_progression` (sin `BowSpecialization`) | Mueren bien, pero las flechas no hacen daño y disparan sin pausa |
| Planificador del Ash sobre el animsys civil | Teletransportes: pide estados inexistentes (`StartStrafeLope`, `HeavyFlinch`…) |
| Planificador del jefe (`animdata_navi_ash_beast_master`) | Estatuas |
| Planificador del compañero (`animdata_navi_companion`) | Algunos corren muy rápido |
| Planificador civil + receta de combate | Movimiento normal y atacan; sin posturas de arquero |
| Todo humano (`animdata_human`, `human_infantry_flanker`, fusil RDA) | Arranca; dejan de atacar |
| Armas del Ash con malla DLC3 (fusil, fusil del jefe) | Invisibles; sin animación de disparo |
| Arco con grafo base `wpn_npc_rnf_longbow_01` | Visible, mal colocado, sin tensar (animsys del jugador, sin títere) |
| Flecha pesada (`heavybow`) | Flechas enormes |
| Arco del compañero (`DistanceBasedArc`, 115 m/s) + módulos de fusil, sin configs AshElite | Atacan; la flecha aparece clavada sin vuelo y disparan sin pausa |

## Hipótesis abiertas (la lista de pendientes está en `../estado.md`)
- Arquetipo: `NPCA_Navi` (legado `Civilian`); si hiciera falta, el del soldado `NPCA_Soldier`
  (`8FE52D4561AF5083000057D15CB25503`, legado `Grunt`), no el del Ash.
- Si con la `BowSpecialization` siguen sin pausa: `myAshEliteLongRangeConfig` deja por defecto
  `myCanHeavyAttack` y `myCanSpecialAttack` `TRUE` sin arma secundaria; probar a ponerlos `FALSE`.
- Personalidad `ash_elite` (hereda `Navi_Base` + grupos de amenaza) y movimiento `pattern_profile_navi_ash`
  se mantienen porque el arquero funciona con ellos; el Ash arquero base usa `pattern_profile_navi` (`blue`).
- Si siguen acertando mucho: el árbol tiene su propio fallo (`Normal Attack Miss?`, `punteria-y-dano.md`).
- Sin pausa entre disparos y sin desplazarse ni cubrirse: cadencia en el árbol y configs AshElite.
