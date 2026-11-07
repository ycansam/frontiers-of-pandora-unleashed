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
| Audio | `*.wem`, `*.bnk` | Wwise | Sonidos | Por comprobar | visto |

Conteos totales de assets por tipo: `work/assets.txt` (índice completo, se regenera con `kit index`).
