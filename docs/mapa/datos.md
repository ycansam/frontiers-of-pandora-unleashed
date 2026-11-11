# Mapa: datos, textos, guiones y arte

Una fila por elemento. Estado: `visto` / `catalogado` / `extraído` / `probado`.
Conteos por tipo: `work/assets.txt` (`kit index`). Formatos: `docs/formatos/`.

| Elemento | Ruta / patrón | Formato | Qué controla | Se puede cambiar | Estado |
|---|---|---|---|---|---|
| Índice de paquetes | `rogue/sdf/pc/data/sdf.sdftoc` | SDF cifrado | Lista de todos los assets (2.322.420) | No | extraído |
| Objetos | `*/game system data/juice/blueitem/*.blueitemtype` | Juice texto | Tipos de objeto y su modelo | Sí | extraído |
| Armas del jugador | `…/blueitem/item_*weapon_base_*.blueitemtype` | Juice texto | Arma base, modelo, `myShouldIgnoreSafeZone` | Sí | probado |
| Munición recogida | `…/blueitem/item_projectile_ammo_*.blueitemtype` | Juice texto | `myDefaultPickupAmmo` (mod `rifle_ammo`) | Sí | probado |
| Estadísticas de equipo | `blue/gameplay/item/stats/*.mstat` | Juice texto | Valores de estadísticas (mod `health_x100`) | Sí | probado |
| Recompensas | `blue/gameplay/reward/*.mreward` | binjuice | Recompensas y moneda | Sí (`set`, `scale`) | probado |
| Progresión | `blue/game system data/juice/attribute/progression/*.mattrib` | binjuice | Atributos del jugador | Sí (`set`, `scale`) | catalogado |
| Talentos | `*.mtalent`, `*.mtalentrules` | binjuice | Talentos del jugador | Sí (`set`, `scale`) | catalogado |
| Recetas | `*.mcraftingrecipe` | Juice texto | Crafteo | Sí | visto |
| Efectos de juego | `*.mgameplayeffectgroup` | Juice texto | Efectos, habilidades, `*_factionflip` | Sí | catalogado |
| Protection Cry | `blue/game system data/juice/battlecry/godmode.mbattlecry` | Juice texto | Invulnerable 10 s (cooldown 10 s) | Sin forma de activarlo | visto |
| Textos | `blue/localization/packages/<idioma>/menus.locpackbin` | locpackbin | Nombres y descripciones visibles | Sí (`label_prefix`, `strings`) | probado |
| Variables de pizarra | `blue/blackboard/variables/<uid>.mblackboardvariable` | texto Lua | Valor por defecto de variables de mundo y encuentro | Sí; sin efecto en zona segura | probado |
| Capas con volúmenes | `blue/templates/<id>/entities/<uid>/layerdata.mlayer` | texto Lua-table | Zonas seguras, puestos de NPC | No: no se piden como archivo suelto | probado |
| Capas de mapa | `blue/maps/<mapa>/entities/<uid>/layerdata.mlayer` (31.051) | BV2 | Entidades del mundo | No | visto |
| Misiones | `*.mquest`, `*.mquestobjective` | BV2 | Misiones y objetivos | Solo cadenas y rutas | catalogado |
| Secuencias | `blue/sequence/*.msequence` | BV2 | Escenas y eventos | Solo cadenas | catalogado |
| Diálogos | `*.mdialoguescript`, `*.mdialoguegraph` | BV2 | Diálogos | Solo cadenas | catalogado |
| Guiones | `*.mscript`, `*.mcapscript`, `*.mcompoundnode` | BV2 | Lógica de juego | Solo cadenas | catalogado |
| Montaje de encuentros | `blue/nodes/compounds/encounter setup - pre-spawning setup.mcompoundnode` | BV2 | Escribe las variables de zona segura del encuentro | Solo cadenas | visto |
| Bytecode | `*.mbytecode`, `*.mcache` | binario `8702bcda` | Lógica compilada | Por analizar | visto |
| Menú de trampas | `blue/debugimgui/cheat_menu.juice`, `fruit/cheat_menu.fruit` | binjuice / texto | Botones que lanzan comandos de consola | No se abre en la versión comercial | visto |
| Atajos de desarrollo | `snowdrop/faceman/keybinds.mkeybinds` | texto | 168 atajos (mod `dev_keys`) | Sí; no responden | probado |
| Modelos | `*.mmb`, `*.mgraphobject` | `MMB` v11 / BV2 | Mallas y objetos gráficos | Grafos: cadenas. Mallas: no | visto |
| Texturas | `*.dds` | DDS con cabecera STF | Texturas | Por comprobar | visto |
| Audio | `*.wem`, `*.bnk` | Wwise | Sonidos | Por comprobar | visto |
