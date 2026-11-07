# Avatar: The Game (2009) — desempaquetado y mapa

Origen del material para llevar armas y mecánicas a Frontiers. Motor Dunia (el de Far Cry 2).

## Instalación y herramienta
- Juego: `C:\Games\Avatar The Game\Data_Win32\` (`data.pak`, `patch.pak`, `data_<idioma>.pak`, `sound*.pak`, `shadersobj.pak`).
- PAK v4 (cabecera `PAK!`), compresión LZO. Herramienta: *PAK archive tool v1.0* (H84Gabor, Nexus mod 5), revisada y limpia, en `_descargas/pak_tool/ext/Avatar_Dunia_PAK_archive_tool/`.
- Uso: `Avatar_Dunia_PAK_archive_tool.exe <archivo.pak> <carpeta_destino> -s` (desempaquetar) o `<carpeta> <archivo.pak> -c` (empaquetar).
- Salidas en `work/avatar_pak/<nombre>/`. Nunca se desempaqueta dentro de la carpeta del juego.
- Un `patch.pak` propio sobrescribe archivos de los demás `.pak` con la misma ruta (así se hace un mod).

## Desempaquetado
| Paquete | Estado | Contenido |
|---|---|---|
| `patch.pak` | extraído (2.724 archivos, 79 MB) | datos `.fcb`, texturas `.xbt`, `.nvm`, `.lua`, `.rml`, `.xml`, `.gfx`; sin modelos |
| `data.pak` | extraído (89.904 archivos, 3 GB) | 2.354 modelos `.xbg`, 17.857 texturas `.xbt`, 22.835 datos `.fcb`, `.lua`, animaciones, misiones, UI |
| `data_english.pak`, `data_spanish.pak` | pendiente | textos y voces del idioma |
| `sound*.pak`, `shadersobj.pak` | sin tocar | audio y shaders |

## Dónde está qué (en `work/avatar_pak/data/`)
| Carpeta | Contenido |
|---|---|
| `graphics/av_weapons/corp/{small,medium,large,emulator,flashlight}` | armas RDA: pequeñas (13 modelos), medianas (42), grandes/torretas (28), emulador, linterna |
| `graphics/av_weapons/navi/{melee,long_range,medium_range}` | armas Na'vi: cuerpo a cuerpo (27), arcos y largo alcance (32) |
| `graphics/av_weapons/ampsuit` | arma y cuchillo del traje AMP |
| `graphics/weapons` | balas, machete, granada |
| `graphics/av_vehicles_corp` | vehículos RDA |
| `animations/avatar/weapons`, `animations/corporation/weapons` | animaciones de armas |
| `missions`, `scripts`, `databases` | misiones, scripts y datos (por analizar) |

## Formatos (Dunia)
| Extensión | Qué es | Conversión |
|---|---|---|
| `.fcb` | datos binarios (entidades, armas, configuración) | Gibbed `ConvertBinary`: `.fcb` <-> `.xml` |
| `.rml` | datos en XML binario | Gibbed `ConvertXml`: `.rml` <-> `.xml` |
| `.xbt` | textura: `.dds` con cabecera XBT | separar cabecera y `.dds` |
| `.xbg` | modelo 3D | por bloques con etiquetas de 4 letras escritas al revés: `HSEM`=MESH, `LTMR`=materiales (rutas a `.xbm`), `EDON`=nodos, `DIKS`/`DNKS`=esqueleto, `SULC`=clústeres, `SDOL`=LOD, `XOBB`=caja envolvente. Sin lector aún |

Comparación con Frontiers: el `.mmb` de Snowdrop empieza por `MMB` + versión `11` y guarda nombres de malla (p. ej. `Polygon`) con otra estructura. La conversión `.xbg` -> `.mmb` exige entender los búferes de vértices y los materiales de los dos formatos; no hay conversor conocido.
| `.lua` | scripts | texto |
