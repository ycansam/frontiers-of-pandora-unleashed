# NPC: puntería y daño que hacen

Cómo acierta un NPC tirador y cuánto daño hace. Valores de referencia: soldados base (`blue/`), nunca jefes.
Arco y flecha del arquero: `arquero-ash.md`. Daño que reciben: `facciones.md`.

## Puntería (`myAimProfile`)
- `Ash_LongRangeAim` hereda de `Ash_BossSniperAim` (`myMinAccuracy 100`, `myAccuracyModifierRadiusMax 0.1`):
  puntería de jefe. Perfiles de soldado en `blue/gameplay/ai/aimprofiles/aimprofilesmain.maiaimprofile`
  (lo incluye `default_npc` vía `npcincludes.juice`). Precisión en puntos 0-100 = curva por distancia
  + bonificación por segundo con línea de visión, limitada a `myMaxAccuracy`; el fallo se aplica en un
  radio de hasta `myAccuracyModifierRadiusMax` m.
- `RDA_Grunt_Starter` (novato): máx. 80, radio 1.5, +17.5/s, curva 50 hasta 20 m y 0 a 40 m, sin
  predecir el movimiento. `RDA_Grunt_Aim`: máx. 100, +45/s. Los de veterano y élite suben la bonificación.
- El árbol tiene su propio fallo: `Normal Attack Miss?` (`dlc3/nodes/compounds/ash_elite_accuracycheck`)
  compara `RandomFloat01` con las constantes `NormalAttack Distance-Accuracy Curve` y
  `NormalAttack PlayerSpeed-Accuracy Curve` y, si falla, apunta a `Miss position`
  (`MissAttackOffsetInShootDirection`). Sus claves no están como decimales sueltos en la cola del BV2.

## Daño
- Lo fija el arma: `myImpactDamage` (número o fórmula de atributos de `base_dictionary.mdict`).
- Daño de soldado base: fusil `wpn_rda_human_rifle_soldier` 1.5-2.0 × `RankMultSoldierDamageFinal` por
  bala (1 en rango 1; 1.5, 2.25, 2.75 en rangos 2-4). Vida del jugador: `HealthBase` 40 (200 en NG+) +
  vida de equipo por pieza 15 / 40 / 60 / 200 / 280 (tier 1-5, `stat_core_base_tier*_health_gear`).


## Alcance del arma de NPC
- `RangeOptimalFinal`, `RangeLongFinal` (`Weapon.Range*`) y `RangeMaxFinal = MAX(Weapon.RangeMax,10)`
  (`weapon_dictionary.mdict`). La progresión del NPC los fija por tipo de arma en `mySpecializations`:
  `ash_elite_long_range_dlc3_attribute_progression` > `BowSpecialization` = óptimo 50, largo 100, máx. 100.
- Con la progresión de soldado (sin especialización) el arco del Ash no hace daño y dispara sin pausa
  (comprobado); que la causa sea el alcance de 10 m es hipótesis.

## Vida del NPC (`myAttributeProgression` -> `*.mattrib`, atributo `Health`)
| NPC | `Health` | Valor |
|---|---|---|
| Soldado RDA (`human_soldier_attribute_progression`) | `8.0 * RankMultSoldierHealthFinal` | 8 (rango 1-6; 10 en 7, 14 en 8; NG+ 96) |
| Soldado novato (`human_soldier_starter…`) | `4.0 * RankMultSoldierHealthFinal` | 4 |
| Ash arquero (`ash_elite_long_range_dlc3…`) | `1*MaxAsh_Health_Grunt_Scaling` | 300 / 475 / 750 / 1000 por `World.MaximusWorldLevel` 1-4 |
| Na'vi civil (`navi_base_attribute_progression`) | `30000.0` + 300 por nivel | — |
- Armadura (`armorsettings.juice`): `RDA_Flesh` físico ×1, explosión, sangrado y fuego ×2;
  `RDA_AshNavi_Grunts` físico ×1, explosión ×0.25, toxina ×0.6, sangrado ×0.5, fuego ×0.4.
