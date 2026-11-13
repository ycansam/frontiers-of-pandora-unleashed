# Mod `navi_hostiles`: Na'vi arqueros que atacan

`mods/navi_hostiles/mod.json`: `navi_base.mnpc` y 86 hijos que fijan su `myBehavior`, tabla de facciones, arco, flecha y
progresión; el animsys del Ash va como archivo suelto. Valores de soldado RDA base; del Ash solo árbol, animsys, arco y lo
marcado «imprescindible» (ficha: `docs/combate/arquero-ash.md`). Estado y pruebas: `docs/estado.md`.

## Receta (campos de `navi_base.mnpc` salvo indicación)
| Bloque | Cambio |
|---|---|
| Facción | `factionrelationtable.juice`: Navi<->Player `Aggressive` (`docs/npc/facciones.md`) |
| Vida, daño recibido y muerte | `myDefaultImmortalityStatus Unprotected`; `myArmorType RDA_Flesh`; `myStaggerGaugeTypeName EasyTestStagger`; `myFullRagdollOnDeath FALSE`, `myIsClientDrivenOnDeath TRUE`; barra `myDisplayHealthbar TRUE`, `Head`, `0;3;0`; `myTargetableDataUID 09D2C6895E8C74D700004988A27B98A5` (`docs/combate/dano-y-vida.md`) |
| Hitbox (imprescindible) | `myHitbox ash_elite_base_hitboxstates.juice`: única de tamaño Na'vi sin partes `Player_*` |
| IA cercana | `myMaximumAllowedAILOD AI_LOD_0_IMMEDIATE_COMBAT_FOCUS`; `myMinimumForcedAILOD AI_LOD_2_RESPONSIVE_CLOSE_BY`; `myCullingMode NeverCulled`; `myAgentLODSettingsUID 9D1F35FC6177C4A000004443712BD1D5` |
| Combate | `myIsCombatant TRUE`; `myIsCoverThreatOnSpawn FALSE`; `mySensorProfile default_hostile_npc.juice`; amenazas `RusherThreatProfile`/`RusherActionThreatProfile`; padre de `naviDefaultFocusProfile` `FriendlyNPCFocusProfile` -> `RDAGroundFocusProfile`; `IgnoreZoneChecks -> IgnoreFireteamChecks` |
| Módulos y carácter | `myBehaviorModules rda_soldier_rifleman.mbehaviormodules`; `myPersonalityPackageFile ash_elite.blueaipersonality` (se mantiene porque el arquero funciona con ella) |
| Árbol | `myBehavior asj_grunt_dlc3_01.mbehavior` en `navi_base` y en los 86 hijos |
| Puntería (hipótesis) | `myAimProfile RDA_Grunt_Starter` (`docs/combate/punteria.md`) |
| Config del arquero | `myAshEliteLongRangeConfig` base (`myCanHeavyAttack`/`myCanSpecialAttack` quedan `TRUE` por defecto, sin arma secundaria); `myAshEliteConfig ash_elite_config_base`; `myAllowCoverUseOnSpawn`, `myClaimsPositionsDuringMovement`, `myEquipToolOnSpawn` `TRUE`; `myAgentRadius 0.75` |
| Arma | `myPrimaryTool wpn_ash_elite_bow_weakened_bow` (+ include); `CAPNPCType Navi_Unarmed -> Human_Rifle`; item: `myGearGraphFilename` -> `wpn_npc_max_longbow_01`, `myInitialSpeed 50.0`, `myImpactDamage 10.0` (hipótesis: 5-10 % de la vida del jugador) |
| Grafo del arco y flecha | `replace_string` de malla y texturas DLC3 -> `blue/baked/weapon/npc/navi/wpn_npc_rnf_longBow_01/` (arco) y `blue/baked/weapon/player/ammo/bow/wpn_p_ammo_bow_hunting_01/` (flecha, `textures/`) en `wpn_npc_max_longbow_01.mgraphobject` y `wpn_npc_max_ammo_shortbow_hunting_01.mgraphobject` |
| Animación | `myBehaviorPlannerAnimations animdata_navi_ash_grunt.bpanimations`; archivos sueltos `baked_animsys/blue/animation/npc_navi_body_animsystem.{manimsysbin,mbakedaniminfo}` = animsys del Ash (`files/ash_body.*`) |
| Navegación | `myNavigationConfig DLC3NaviNavigationConfig`; `myMotionPatternProfile pattern_profile_navi_ash` (el Ash base usa `pattern_profile_navi`); métricas `metrics_navi` -> `metrics_ash_dlc3` |
| Progresión (hipótesis; imprescindible por el arco) | `ash_elite_long_range_dlc3_attribute_progression` (+ include) parcheada: `Health 8.0*RankMultSoldierHealthFinal`, `PoisonMod 10.0`; conserva `BowSpecialization` (`docs/combate/dano-y-vida.md`) |

## Combinaciones que no funcionan
Viven en el doc de su tema: puntería (`docs/combate/punteria.md`), daño, vida y muerte (`docs/combate/dano-y-vida.md`),
arco y flecha (`docs/combate/arquero-ash.md`), planificador y animsys (`docs/npc/animaciones.md`), árbol y módulos
(`docs/npc/acciones.md`).
