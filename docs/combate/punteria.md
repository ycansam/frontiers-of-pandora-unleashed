# Combate de NPC: puntería

Cómo acierta un NPC tirador. Referencias: soldados base (`blue/`), nunca jefes ni élites. Daño: `dano-y-vida.md`.
Valor que usa el mod: `docs/mods/navi-hostiles.md`.

## Perfil (`myAimProfile`)
- Definiciones: `blue/gameplay/ai/aimprofiles/aimprofilesmain.maiaimprofile` (lo incluye `default_npc` vía
  `npcincludes.juice`) y `aimprofilesdlc3.maiaimprofile` (exige `insert_include`).
- Precisión (0-100) = curva por distancia + bonificación por segundo con línea de visión, limitada a
  `myMaxAccuracy`; el fallo cae en un radio de hasta `myAccuracyModifierRadiusMax` m.

| Perfil | Valores |
|---|---|
| `RDA_Grunt_Starter` (novato, `814C097864F58C38000183ECC59DAB35`) | máx. 80, radio 1.5, +17.5/s, curva 50 hasta 20 m y 0 a 40 m, sin predecir el movimiento |
| `RDA_Grunt_Aim` | máx. 100, +45/s; veterano y élite suben la bonificación |
| `Ash_LongRangeAim` (`2D92BCDA67D7F51000029E583972711D`) | Hereda `Ash_BossSniperAim` (`myMinAccuracy 100`, radio máx. 0.1): puntería de jefe |
| `Ash_MidRangeAim`, `Companion_HighPrecision` | Sin medir |

## Fallo propio del árbol
`Normal Attack Miss?` (`dlc3/nodes/compounds/ash_elite_accuracycheck`) compara `RandomFloat01` con las
constantes `NormalAttack Distance-Accuracy Curve` y `NormalAttack PlayerSpeed-Accuracy Curve` y, si falla,
apunta a `Miss position` (`MissAttackOffsetInShootDirection`). Sus claves no están como decimales sueltos
en la cola del BV2 (`docs/formatos/bv2.md`).

## No funciona
| Combinación | Resultado |
|---|---|
| `myAimProfile Ash_LongRangeAim` | Aciertan casi siempre |
