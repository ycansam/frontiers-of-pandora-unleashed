# Combate de NPC: daño, alcance, vida y muerte

Daño que hace un arma de NPC y qué hace que un NPC reciba daño, reaccione y muera. Referencias: soldados base.
Campos del `.mnpc`: `docs/npc/datos.md`. Vida del jugador: `docs/jugador/vida.md`. Puntería: `punteria.md`.

## Daño y alcance del arma
- Lo fija el arma (`myImpactDamage`, número o fórmula de `blue/…/attribute/dictionary/base_dictionary.mdict`), no la flecha.
- Soldado base: fusil `wpn_rda_human_rifle_soldier` 1.5-2.0 × `RankMultSoldierDamageFinal` por bala (1 en rango 1;
  1.5, 2.25, 2.75 en rangos 2-4). Arquero Ash: `0.5*MaxAsh_Damage_Grunt_Longbow_Scaling` (45 / 85 / 120 / 145 por
  `World.MaximusWorldLevel` 1-4, daño 22,5 a 72,5): demasiado para el mod.
- Alcance: `RangeOptimalFinal`, `RangeLongFinal` (`Weapon.Range*`), `RangeMaxFinal = MAX(Weapon.RangeMax,10)`
  (`weapon_dictionary.mdict`); la progresión del NPC los fija por arma en `mySpecializations`:
  `ash_elite_long_range_dlc3_attribute_progression` > `BowSpecialization` = óptimo 50, largo 100, máx. 100.
- Con la progresión de soldado (sin especialización) el arco no hace daño y dispara sin pausa (comprobado); que
  la causa sea el alcance de 10 m es hipótesis.

## Vida (`myAttributeProgression` -> `*.mattrib`, atributo `Health`)
| NPC | `Health` | Valor |
|---|---|---|
| Soldado RDA (`human_soldier_attribute_progression`) | `8.0 * RankMultSoldierHealthFinal` | 8 (rango 1-6; 10 en 7, 14 en 8; NG+ 96) |
| Soldado novato (`human_soldier_starter…`) | `4.0 * RankMultSoldierHealthFinal` | 4 |
| Ash arquero (`ash_elite_long_range_dlc3…`) | `1*MaxAsh_Health_Grunt_Scaling` | 300 / 475 / 750 / 1000 por nivel de mundo 1-4: 37-125 veces el soldado, parece inmortal |
| Na'vi civil (`navi_base_attribute_progression`) | `30000.0` + 300 por nivel | — |

## Apuntar, armadura, aturdimiento, inmortalidad y muerte (campos del `.mnpc`)
- Apuntable: `myTargetableDataUID 09D2C6895E8C74D700004988A27B98A5` y un `myHitbox`; sin ellos sale la X de «no puedes dañar».
- `myHitbox`: defecto `playerHitboxStates.juice` (tamaño Na'vi, partes `Player_*`); `npchitboxstates.juice` (humano, cabeza
  a 1,65 m); `dlc3/…/ash_elite_base_hitboxstates.juice` (tamaño Na'vi, sin partes). Se cargan todos los
  `agentcollision/*hitboxstates.juice` al arrancar.
- `myArmorType` (defecto `NONE`): fila de `blue/gameplay/armor/armorsettings.juice`. `RDA_Flesh` físico ×1, explosión,
  sangrado y fuego ×2; `RDA_AshNavi_Grunts` físico ×1, explosión ×0.25, toxina ×0.6, sangrado ×0.5, fuego ×0.4.
- Aturdimiento: `myStaggerGaugeTypeName` (defecto `DefaultStaggerGauge`), `myHitReactionAnimTiming` (250),
  `myStaggerShouldTriggerHardInterrupt`, cooldowns de stagger y `HeavyFlinch`.
- `myDefaultImmortalityStatus`: `Unprotected` (defecto; soldados RDA mueren), `Protected`, `Protected_NoDowned`,
  `Immune` (`navi_base`). Ash y jefes `Protected_NoDowned`: a 0 de vida quedan de rodillas en bucle
  (`ash_downed_kneeled_cycle_01`) esperando el remate (`tppl_ash_player_st_finisher_*`) y siguen en el radar (probado).
  `VirtualAgentSetImmortalityStatus`: solo misiones.
- Muerte: `myIsClientDrivenOnDeath` (defecto `FALSE`; soldado `TRUE`), `myFullRagdollOnDeath` (defecto `TRUE`; soldado y
  Ash `FALSE`: lo controla el animsys), `myRagdollInducingDamageTypes`.
- `myArchetype`: `NPCA_Navi` (legado `Civilian`), `NPCA_Ash_Navi`, `NPCA_Soldier` (`8FE52D4561AF5083000057D15CB25503`,
  legado `Grunt`) en `…/ai/archetypes/npcarchetypes.juice`; efecto en el daño sin comprobar.
- `myIncomingDamageBalanceConfig` (`blue/gameplay/incomingdamagebalanceconfig/`): multiplica el daño entre NPC según el
  arquetipo del atacante; no afecta al jugador.

## No funciona
| Combinación | Resultado |
|---|---|
| `playerhitboxstates.juice` + `Unprotected`, sin armadura ni aturdimiento | No reciben daño, no reaccionan, siguen disparando |
