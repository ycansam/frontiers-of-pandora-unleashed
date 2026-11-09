# Mapa del juego

Una fila por elemento. Estado: `visto` / `extraído` / `editable` / `probado`.

| Elemento | Ruta / patrón | Formato | Qué controla | Se puede cambiar | Estado |
|---|---|---|---|---|---|
| Índice de paquetes | `rogue/sdf/pc/data/sdf.sdftoc` | SDF cifrado (XTEA + DES-PCBC), zlib | Lista de todos los assets | No | extraído |
| Datos de juego (objetos) | `*/game system data/juice/blueitem/*.blueitemtype` | Juice texto | Tipos de objeto y su modelo | Sí (texto) | extraído |
| Estadísticas de objeto | `blue/gameplay/item/stats/*.mstat` | Juice texto | Valores de estadísticas de equipo | Sí (texto) | probado |
| Recompensas | `blue/gameplay/reward/*.mreward` | binjuice | Recompensas y moneda | Sí (`set`, `scale`) | probado |
| Progresión del jugador | `blue/game system data/juice/attribute/progression/*.mattrib` | binjuice | Atributos y progresión | Sí (`set`, `scale`) | catalogado |
| Textos / nombres | `blue/localization/packages/<idioma>/menus.locpackbin` | locpackbin (binario) | Nombres y descripciones visibles | Sí (kit: `label_prefix`, `strings`) | probado |
| Armas del jugador (bases) | `*/game system data/juice/blueitem/item_*weapon_base_*.blueitemtype` | Juice texto | Arma base y su modelo | Sí (texto) | probado |
| NPC | `blue/game system data/juice/ai/npc/*.mnpc` | binjuice | Definición de personajes y enemigos | Sí (`set`, `scale`) | probado |
| Talentos | `*.mtalent`, `*.mtalentrules` | binjuice | Talentos del jugador | Sí (`set`, `scale`) | catalogado |
| Misiones | `*.mquest`, `*.mquestobjective` | binario BV2 (`ff425632`) | Misiones y objetivos | Solo lectura de cadenas y relaciones por ruta | catalogado |
| Secuencias | `blue/sequence/*.msequence` | binario BV2 | Escenas y eventos | Solo lectura de cadenas | catalogado |
| Diálogos | `*.mdialoguescript`, `*.mdialoguegraph` | binario BV2 | Diálogos | Solo lectura de cadenas | catalogado |
| Scripts | `*.mscript`, `*.mcapscript`, `*.mcompoundnode` | binario BV2 | Lógica de juego | Solo lectura de cadenas | catalogado |
| Bytecode | `*.mbytecode`, `*.mcache` | binario (`8702bcda`) | Lógica compilada | Por analizar | visto |
| Recetas de crafteo | `*.mcraftingrecipe` | Juice texto | Recetas | Sí (texto) | visto |
| Efectos de juego | `*.mgameplayeffectgroup` | Juice texto | Efectos y habilidades | Sí (texto) | catalogado |
| Modelos | `*.mmb`, `*.mgraphobject` | Snowdrop | Mallas y objetos gráficos | Por comprobar | visto |
| Texturas | `*.dds` | DDS con cabecera STF | Texturas | Por comprobar | visto |
| Zona segura: arma ignora la zona | `afop.exe` en memoria: objeto de datos del arma, byte `+0xd6` (`myShouldIgnoreSafeZone`); getter `base+0x2831320` | byte en el objeto del arma cargado | Si vale 0, dentro de zonas seguras no se puede apuntar ni disparar; si vale 1, sí. Lo leen varios sitios directamente, no solo el getter | Sí: parche de memoria `ignorar_zona_segura` (`kit rt`). El mod de datos `weapons_ignore_safezone` no llega a aplicarse al arma en ejecución | probado |
| Zona segura: contador en la entidad | `afop.exe` en memoria: entidad `+0x5d8..+0x5de` (bytes por tipo de volumen); `base+0x1daabd0` = `IsInSafeZone`; entrada/salida `base+0x1e0b750` / `base+0x1e0e670` | bytes | Cuenta en cuántos volúmenes de ese tipo está la entidad (jugador y NPC). NO es lo que impide disparar | Poner a 0 no desbloquea el disparo | probado (descartado) |
| Entidad: lista de volúmenes | `afop.exe` en memoria: entidad `+0x5f0` (puntero), `+0x5f8` (nº), `+0x5fc` (capacidad) | lista de punteros | Volúmenes que contienen a la entidad (4 en una aldea, 1 fuera); la rellena `base+0x1e09040` | Vaciarla no desbloquea el disparo | probado (descartado) |
| NPC: módulos de comportamiento | `…/ai/npc/<nombre>.mbehaviormodules` (campo `myBehaviorModules` del `.mnpc`; 459 archivos) | Juice texto | Combate, alerta, reacción, objetivo, cobertura, granadas, melé y actividades de un NPC (`RDAModuleCombat/Alert/Reaction…`) | Sí: `navi_base` no lo tiene; con `ash_navi_ar_rookie` los Na'vi atacan | probado |
| Perfiles de foco | `blue/game system data/juice/ai/focussystem/focussystem.juice` | Juice texto | A dónde mira un NPC; `RDAGroundFocusProfile` tiene el punto `Hostile`, `FriendlyNPCFocusProfile` (civiles) no | Sí (heredar el perfil RDA) | probado |
| Perfiles de amenaza y detección | `…/ai/threatprofiles/threatprofiles.juice`, `…/ai/detectionprofiles/*.juice` | Juice texto | Cómo un NPC puntúa objetivos (`RusherThreatProfile`) y umbrales de detección | Sí (referencia `= Nombre`, sin include extra) | probado |
| Puestos de población de aldea | capas `blue/templates/<id>/entities/<uid>/layerdata.mlayer` (`LandmarkNPCSlot`, `CAP`) | Lua-table texto | Qué NPC aparece en cada puesto (`resource` = `.mnpc`) y su actividad | No: el juego no pide las capas como archivos sueltos | visto |
| Protection Cry | `blue/game system data/juice/battlecry/godmode.mbattlecry` | Juice texto | Grito de batalla que hace invulnerable 10 s (cooldown 10 s) | Sin forma de activarlo | visto |
| Audio | `*.wem`, `*.bnk` | Wwise | Sonidos | Por comprobar | visto |

Conteos totales de assets por tipo: `work/assets.txt` (índice completo, se regenera con `kit index`).
