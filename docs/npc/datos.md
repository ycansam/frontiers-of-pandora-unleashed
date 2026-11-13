# NPC: el archivo `.mnpc`

`*/game system data/juice/ai/npc/<nombre>.mnpc` (binjuice). Hereda por `include`; los campos efectivos se
ven con `python -I tools\kit.py npc <npc> [otro]` (herencia resuelta y tabla de diferencias).
Cadena del soldado Ash: `default_npc > human_base > … > rda_soldier_grunt > ash_elite_base > … > male1`.

## Los cinco bloques (lista de verificación antes de probar en juego)
| Bloque | Campos | Síntoma si está mal |
|---|---|---|
| Animación | `myBehaviorPlannerAnimations`, `myBehaviorPlannerBindings`, `myBehaviorPlannerControlGraph`, `myAnimSystemType`, `myAnimSpecialization` | Teletransportes o tirones (estados que el sistema no tiene); estatua (sin locomoción) |
| Modelo | `myVisualGenerationFile`, `myUseSessionConstantGraphObject`, `myUseOnlyBaseGraphObject`, `myGender`, `myArchetype` | Arma invisible, disparo desde la cabeza, aspecto sin cambiar |
| Equipo | `myPrimaryTool` / `mySecondaryTool` (con `include`), `myArmorType`, `myNPCGearCamoSelection` | Sin arma, o cierre al cargar |
| Comportamiento | `myBehavior`, `myBehaviorModules`, `myPersonalityPackageFile`, `myBase/ActionThreatProfile`, `myFocusProfile`, `mySensorProfile`, `myAimProfile`, `myIsCombatant` | No reacciona, no ataca, no apunta |
| Cuerpo en el mundo | `myHitbox`, `myTargetableDataUID`, `myNavigationConfig`, `myAgentLODSettingsUID`, `myMaximumAllowedAILOD`, `myCullingMode`, `myDefaultFaction`, `myDefaultImmortalityStatus` | Inmortal, no apuntable, desaparece, facción mal |

- Copiar **los cinco** del NPC de referencia, coherentes entre sí. `kit npc <destino> <origen> --clonar <mod>`
  genera el mod. Orden: cuerpo + modelo + animación -> equipo -> comportamiento -> facción.
- No mezclar bloques de esqueletos distintos. Vale también para el jugador.
- `myUseSessionConstantGraphObject TRUE` (civiles) fija un modelo precocinado e ignora
  `myVisualGenerationFile`. Poner solo el visual no cambia nada.

## Reglas de carga (lo que cierra el juego)
| Causa | Forma correcta |
|---|---|
| `include` de un archivo que ya llega por herencia (`focussystem.juice`, `threatprofiles.juice`) | Referencia `= Nombre` con `insert_field`, sin include |
| `replace_token` de un nombre de perfil (renombra también su definición) | `replace_token` solo del padre |
| `myPrimaryTool` sin el `include` del archivo del arma | `insert_include` de `…/blueitem/<arma>.blueitemtype` |
| Quitar `navi_base` de la herencia de `navi_gen_*` | Parchear `navi_base` y los hijos |
| Copiar o redirigir un NPC con el uid de otro | No hacerlo |

- Dar un arma: `myPrimaryTool < uid=X > = <arma> <uid del arma>` + `include` del arma.
- Buscar a mano: los tokens van separados por NUL (`replace('\0',' ').split()`); `grep` con espacios no encuentra.

## Na'vi: civil frente a combatiente
- Civil (`navi_base`): `navi_settlements.mbehavior`, `Immune`, `CAPNPCType Navi_Unarmed`,
  `IgnoreZoneChecks`, personalidad `navi_base`, foco `FriendlyNPCFocusProfile`, sin `myBehaviorModules`.
- Compañero DLC3 (`navi_companion_base`): `myIsCombatant TRUE`, `myIsCompanion TRUE`, tres arcos,
  `navi_companion.mbehavior`, `animdata_navi_companion`, `myAimProfile Companion_HighPrecision`.
- Hostiles: solo en el DLC3, los Ash (`navi_ash_*`, `ash_grunt_*`, facción RDA). Armas Na'vi de NPC
  como objeto (arcos y fusiles): solo DLC3.

## Puestos de población (aparición)
- Los Na'vi de aldea son entidades de capa `LandmarkNPCSlot` (`resource` = `.mnpc`) atadas a huecos
  `type = "CAP"` con `.mcapscript`. 596 capas; Árbol Madre = 49 capas (`Hometree` en la ruta), 140 puestos,
  21 tipos (sobre todo `navi_gen_m_02` / `f_02`). 86 hijos de `navi_base` fijan su propio `myBehavior`.
- **El juego no pide `layerdata.mlayer` como archivo suelto**: cambiar `resource` no llega a la partida.
- Son agentes «ligeros» / virtuales (`mySwitchToLightweightNPC` en los módulos de actividades).
- El `.mnpc` se pide por ruta muchas veces: es carga de definiciones, no creación de instancia.
- `SpawnNPCNode` y `AgentSpawnedFromVirtualListener` (~1.400/s) no son su creación; función sin localizar.
- Sustituir un NPC por otro de distinto uid con `afop_redirect.ini` cierra el juego.
