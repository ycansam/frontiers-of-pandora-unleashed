# Arquero Ash: ficha de referencia (NPC, arco y flecha)

Referencia: `dlc3/…/ai/npc/ash_grunt_bow_dlc3_veteran_v1_male1.mnpc`, herencia `ash_elite_base > ash_grunt_bow_dlc3_base
(archivo ash_elite_test_female_bow.mnpc) > veteran_base > v1 > male1`. Solo árbol, animsys y arco se toman de él; vida,
puntería y daño, del soldado base (`dano-y-vida.md`, `punteria.md`). Lo que copia el mod: `docs/mods/navi-hostiles.md`.

## Campos del `.mnpc`
| Campo | Valor del arquero |
|---|---|
| `myBehavior` | `dlc3/…/ai/behavior/asj_grunt_dlc3_01.mbehavior` |
| `myBehaviorModules` | `blue/…/ai/npc/rda_soldier_rifleman.mbehaviormodules` |
| `myAimProfile` | `Ash_LongRangeAim` |
| `myAshEliteLongRangeConfig` | `dlc3/…/ashelite/ash elite long range configs/dlc3_ash_elite_long_range_config_base.mashelitelongrangeconfig` (`myHeavyAttackArrowNumber 1`; `_v1` añade `myCanSpecialAttack TRUE`) |
| `myAshEliteConfig` | `…/ash elite configs/ash_elite_config_ambush_base.masheliteconfig` (`myWillEnterInAmbush TRUE`, hereda de `ash_elite_config_base`) |
| `myAllowCoverUseOnSpawn`, `myClaimsPositionsDuringMovement`, `myEquipToolOnSpawn` | `TRUE` |
| `myAgentRadius` | `0.75` |
| `myPrimaryTool` | `wpn_ash_elite_bow_weakened_bow` `42A5C8C568BAE6BE00013B719B9DBC0E` |
| `mySecondaryTool` / `myTertiaryTool` | `dlc3_navi_ashelite_longrange_explosive_bow` / `dlc3_ash_elite_special_explosive_bow` (grafo `wpn_npc_max_tribow_01`, malla DLC3) |
| `myAnimationMetrics` | `metrics_ash_dlc3` (`dlc3/…/animation/metrics_ash_dlc3.manimmetrics`) |
| `myAttributeProgression` | `ash_elite_long_range_dlc3_attribute_progression` |
| `myNavigationConfig` | `DLC3NaviNavigationConfig` |
| `myMotionPatternProfile` | `dlc3/gameplay/ai/motion/motionpatternprofiles/pattern_profile_navi_ash.mmotionpatternprofile` |
| `myHitbox`, `myArmorType` | `ash_elite_base_hitboxstates.juice`, `RDA_AshNavi_Grunts` |
| `myServerScripts` | `dlc3/scripts/server/DLC3_svscr_ash_combat_autofill_rage.mserverscript` |

## Arco (`BlueItemTypeAIToolProjectileLauncher`, bloque `myAIToolProjectileLauncherData`)
Campos del arma de NPC: `myPuppetAttachmentId NpcWeaponPuppet`, `myWeaponGroup Bow`, `myMuzzle`, `myMuzzleOffset`,
`myProjectileType`, `myImpactDamage`, `myAimMode`. Arcos de NPC del juego base: `wpn_npc_rnf_longbow_01`,
`wpn_npc_tmp_shortbow_01`, `wpn_npc_vlt_heavybow_01` (`kit find "weapon/wpn_npc"`).

| Campo | `dlc3_navi_companion_bow` | `wpn_ash_elite_bow_weakened_bow` |
|---|---|---|
| `myAimMode` | `DistanceBasedArc` | `Simple` |
| `myGravity` | sin definir | `3.0` |
| `myInitialSpeed` | `115.0` | `100.0` |
| `myCooldown` | sin definir | `0.0` (la cadencia la pone el árbol) |
| `myImpactDamage` | `50.0` | `0.5*MaxAsh_Damage_Grunt_Longbow_Scaling` (`dano-y-vida.md`) |
| `myMuzzle` | `myIsUsingMuzzleOffset TRUE`, `0.0;1.6;0.5` | `0.0;2.0;0.5` |
| `myProjectileType` | `item_projectile_ammo_heavybow_default` | `dlc3_item_projectile_ammo_ashelite_bow_default` `D8A8C4846821C2530000F289E61E1E5F` |
| `myGearGraphFilename` | `dlc3/…/wpn_npc_max_longbow_01` | `dlc3/…/wpn_npc_max_tribow_01` |

- Con `myIsUsingMuzzleOffset TRUE` la flecha nace en un punto fijo respecto al agente (alto;…;delante), no en el títere del arco.
- `dlc3_navi_ashelite_longrange_bow` es igual al `weakened` con `myImpactDamage MaxAsh_Damage_Grunt_Longbow_Scaling` (sin el 0.5).

## Flecha (`BlueItemTypeProjectile`, `myProjectileData`)
- `dlc3_item_projectile_ammo_ashelite_bow_default`: `myAirboneLifetime 20.0`, `myBreakType AlwaysBreak`,
  `myHitResultProfile arrow_hitresult_default`, `myHitParticleEffect FX_MiDes_BasicArrow_AllMaterials`, audio propio; grafo
  `dlc3/graph objects/weapon/wpn_npc_max_ammo_shortbow_hunting_01.mgraphobject`.
- Mismo esquema que la flecha del jugador (`wpn_p_ammo_bow_hunting_01_weapon`): `projectile_state_base`,
  `arrow_rotation_based_on_speed`, estela `wpn_b_basic01_arrowtrail.mparticles`, animsys `bow_basic_animsystem`. Su malla
  y 6 texturas son DLC3 (cambiarlas: `docs/mods/navi-hostiles.md`). El daño está en el arma, no en la flecha.

## Árbol `asj_grunt_dlc3_01.mbehavior` (BV2; nombres de nodo)
`Primary Weapon Shoot Sequence`, `First Shoot Aiming Time`, `Wait for the Release Animation`, `Normal Attack Miss?`
(`ash_elite_accuracycheck.mcompoundnode`), `Min LOS Time`, `DLC3_MoveCompound`, `Weapon Index`; compuestos
`ash_combat_state_evaluator`, `ash_side_step_dlc3`, `dlc3_ash_elite_avoid_hazard`, `dlc3_ash_combat_shared_actions`.

## No funciona
| Combinación | Resultado |
|---|---|
| Arco del compañero (`DistanceBasedArc`, 115 m/s) + módulos de fusil, sin configs AshElite | Atacan; la flecha aparece clavada sin vuelo y disparan sin pausa |
| Flecha pesada (`heavybow`) | Flechas enormes |
