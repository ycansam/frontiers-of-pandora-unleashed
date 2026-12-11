# Avatar: The Game (2009) — desempaquetado y mapa

Origen de material (armas, mecánicas) para Frontiers. Motor Dunia (el de Far Cry 2).

## Instalación y herramienta
- Juego: `C:\Games\Avatar The Game\Data_Win32\` (`data.pak`, `patch.pak`, `data_<idioma>.pak`,
  `sound*.pak`, `shadersobj.pak`).
- PAK v4 (cabecera `PAK!`), compresión LZO. Herramienta: *PAK archive tool v1.0* (H84Gabor, Nexus mod 5),
  revisada y limpia, en `_descargas/pak_tool/ext/Avatar_Dunia_PAK_archive_tool/`.
- Desempaquetar: `Avatar_Dunia_PAK_archive_tool.exe <archivo.pak> <carpeta_destino> -s`.
  Empaquetar: `<carpeta> <archivo.pak> -c`.
- Salidas en `work/avatar_pak/<nombre>/`. Nunca dentro de la carpeta del juego.
- Un `patch.pak` propio sobrescribe archivos de los demás `.pak` con la misma ruta: así se hace un mod.

## Paquetes
| Paquete | Estado | Contenido |
|---|---|---|
| `patch.pak` | extraído (2.724 archivos, 79 MB) | `.fcb`, `.xbt`, `.nvm`, `.lua`, `.rml`, `.xml`, `.gfx`; sin modelos |
| `data.pak` | extraído (89.904 archivos, 3 GB) | 2.354 modelos `.xbg`, 17.857 texturas `.xbt`, 22.835 datos `.fcb`, `.lua`, animaciones, misiones, UI |
| `data_english.pak`, `data_spanish.pak` | pendiente | textos y voces |
| `sound*.pak`, `shadersobj.pak` | sin tocar | audio y shaders |

## Dónde está qué (`work/avatar_pak/data/`)
| Carpeta | Contenido |
|---|---|
| `graphics/av_weapons/corp/{small,medium,large,emulator,flashlight}` | Armas RDA: pequeñas (13 modelos), medianas (42), grandes y torretas (28), emulador, linterna |
| `graphics/av_weapons/navi/{melee,long_range,medium_range}` | Armas Na'vi: cuerpo a cuerpo (27), arcos y largo alcance (32) |
| `graphics/av_weapons/ampsuit` | Arma y cuchillo del traje AMP |
| `graphics/weapons` | Balas, machete, granada |
| `graphics/av_vehicles_corp` | Vehículos RDA |
| `animations/avatar/weapons`, `animations/corporation/weapons` | Animaciones de armas |
| `missions`, `scripts`, `databases` | Misiones, scripts y datos (por analizar) |

## Formatos (Dunia)
| Extensión | Qué es | Conversión |
|---|---|---|
| `.fcb` | Datos binarios (entidades, armas, configuración) | Gibbed `ConvertBinary`: `.fcb` <-> `.xml` |
| `.rml` | XML binario | Gibbed `ConvertXml`: `.rml` <-> `.xml` |
| `.xbt` | Textura: `.dds` con cabecera XBT | Separar la cabecera |
| `.xbg` | Modelo 3D por bloques con etiquetas de 4 letras al revés | Sin lector |
| `.lua` | Scripts | Texto |
| `.mab`, `.skeleton` | Animación y esqueleto (994 `.mab` del RDA) | `tools/mab.py`; `docs/formatos/mab.md` |

Bloques de `.xbg`: `HSEM` = MESH, `LTMR` = materiales (rutas a `.xbm`), `EDON` = nodos, `DIKS` / `DNKS` =
esqueleto, `SULC` = clústeres, `SDOL` = LOD, `XOBB` = caja envolvente.

## Llevar modelos a Frontiers
El `.mmb` de Snowdrop empieza por `MMB` + versión `11` y guarda nombres de malla con otra estructura.
Convertir `.xbg` -> `.mmb` exige entender búferes de vértices y materiales de los dos formatos; no hay
conversor conocido. Formatos de Frontiers: `docs/formatos/otros.md`.
