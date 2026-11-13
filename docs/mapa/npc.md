# Mapa: NPC, IA, facciones y animación

Una fila por elemento. `…` = `*/game system data/juice`. Mecanismos: `docs/npc/`, `docs/combate/`.

| Elemento | Ruta / patrón | Formato | Qué controla | Se puede cambiar | Estado |
|---|---|---|---|---|---|
| NPC | `…/ai/npc/*.mnpc` | binjuice | Definición de personajes y enemigos (con herencia) | Sí (`set`, `scale`, `insert_*`) | probado |
| Módulos de comportamiento | `…/ai/npc/*.mbehaviormodules` (459) | Juice texto | Combate, alerta, reacción, objetivo, cobertura, granadas, melé | Sí | probado |
| Árboles de comportamiento | `…/ai/behavior/*.mbehavior` | BV2 | IA del NPC (nodos `BT:*`) | Solo cadenas o sustituir | extraído |
| Nodos compuestos | `*/nodes/compounds/*.mcompoundnode` | BV2 | Subárboles y poses (`comp_weapon_pose`) | Solo cadenas | visto |
| Perfiles de foco | `…/ai/focussystem/focussystem.juice` | Juice texto | A dónde mira un NPC | Sí (cambiar el padre) | probado |
| Perfiles de amenaza | `…/ai/threatprofiles/threatprofiles.juice` | Juice texto | Cómo puntúa objetivos | Sí (referencia `= Nombre`) | probado |
| Perfiles de detección | `…/ai/detectionprofiles/*.juice` | Juice texto | Umbrales de detección; no combatientes | Sí | probado |
| Personalidad | `…/blueaipersonality/*.blueaipersonality` | — | Percepción y carácter (`navi_base`, `ash_elite`) | Referencia desde el `.mnpc` | probado |
| Perfiles de puntería | `*/gameplay/ai/aimprofiles/aimprofiles{main,dlc3}.maiaimprofile` | Juice texto | Precisión, curvas y radio de fallo (`RDA_Grunt_*`, `Ash_*`) | Referencia; `main` ya incluido | probado |
| Estados de hitbox | `…/agentcollision/*hitboxstates.juice` | binjuice | Cajas de impacto por estado y parte del cuerpo (`myHitbox`) | Referencia | probado |
| Armaduras | `blue/gameplay/armor/armorsettings.juice` | binjuice | Multiplicadores de daño por `myArmorType` | Referencia | visto |
| Arquetipos | `…/ai/archetypes/npcarchetypes.juice` | binjuice | `myArchetype` y su `myLegacyArchetype` (`Civilian`, `Grunt`) | Referencia | visto |
| Atributos | `blue/…/attribute/dictionary/base_dictionary.mdict` | binjuice | Fórmulas de vida y daño (`HealthBase`, `MaxSoldier_*`, `RankMult*`) | Sí | visto |
| Progresión de atributos | `*/…/attribute/progression/*.mattrib` | binjuice | Vida (`Health`) y alcance por arma (`mySpecializations`) de un NPC (`myAttributeProgression`) | Sí (`set` con `scope`) | probado |
| Tabla de relaciones | `blue/…/faction/factionrelationtable.juice` | binjuice | Relación entre 13 bandos | Sí (celdas con `scope`, `insert_field`) | probado |
| Facciones | `blue/…/faction/factions.juice` | binjuice | Bandos; `myIsPlayerFaction` | Sí; moverla no cambia nada | probado |
| UID de facciones | `blue/uiddata/factions/alluids.factionsinfo` | — | Registro de uid de facciones | — | visto |
| Puestos de aldea | `blue/templates/<id>/entities/<uid>/layerdata.mlayer` (`LandmarkNPCSlot`) | texto Lua-table | Qué `.mnpc` aparece en cada puesto y su actividad CAP | No (no se pide suelto) | visto |
| Tablas del planificador | `*/behaviorplanner/animations/*.bpanimations` | Juice texto | Punto de ejecución -> estado de animación | Sí | probado |
| Enlaces del planificador | `default_binding.bpbindings`, `default_control_graph.bpcontrolgraph` | — | Comunes a todos (`default_npc`) | No hizo falta | visto |
| Sistemas de animación | `baked_animsys/<paquete>/animation/*.manimsysbin` (+ `.mbakedaniminfo`) | BV2 cocinado | Estados, capas, títeres y clips de un cuerpo o arma | Sustituir entero o cadenas | probado |
| Subsistemas | `*.manimsubsys` / `*.manimsubsyslight` | BV2 / texto | Estructura de un subsistema | Solo lectura | visto |
| Grafos de personaje | `*/graph objects/character/*.mgraphobject` | BV2 | Malla, esqueleto y `prefab:AnimSys` del cuerpo | Cadenas (`replace_string`) | extraído |
| Grafos de equipo | `*/graph objects/gear/*_npc.mgraphobject` | BV2 | `myVisualGenerationFile` -> grafo de personaje | Cadenas | visto |
| Grafos de arma de NPC | `*/graph objects/weapon/wpn_npc_*.mgraphobject` | BV2 | Malla, texturas y animsys del arma | Cadenas (probado: `wpn_npc_max_longbow_01`) | probado |
| Armas de NPC | `…/blueitem/*.blueitemtype` (`BlueItemTypeAIToolProjectileLauncher`) | Juice texto | Grafo, títere, grupo, proyectil, daño | Sí | probado |
| Clips | `blue/baked/snowdrop/animation/*.anim` (+ `.serveranim`, `.manimevent`) | binario | Animaciones; incluye `ash_bow_st_*` | No | visto |
| Mallas de arma Na'vi | `blue/baked/weapon/npc/navi/wpn_npc_*/*.mmb` + `_d/_n/_m.dds` | MMB / DDS | Arcos base de NPC | No | probado |
| Flechas de NPC | `…/blueitem/*projectile_ammo*.blueitemtype` (`BlueItemTypeProjectile`) + `graph objects/weapon/wpn_npc_max_ammo_*.mgraphobject` | Juice texto / BV2 | Vida en vuelo, rotura, efectos y malla de la flecha (el daño va en el arma) | Sí; grafo por cadenas | probado |
| Configuración Ash | `dlc3/…/ashelite/**/*.masheliteconfig`, `*.mashelitelongrangeconfig` | Juice texto | Emboscada, ataque especial y flechas del ataque pesado del arquero | Sí | probado |
