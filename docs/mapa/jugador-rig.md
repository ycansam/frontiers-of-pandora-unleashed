# Mapa: esqueletos, huesos, clips y formatos del rig

Rutas bajo `blue/baked/characterart`. Elementos del jugador: `docs/mapa/jugador.md`.

## Esqueletos (el esqueleto es la lista de nodos del `.mmb` que nombra `prefab:Skeleton` -> `MMAFile`)
| Esqueleto | `.mmb` | Nodos | Pelvis (Y) | Propio |
|---|---|---|---|---|
| Na'vi 3ª persona | `npc/rnf/default/body/male/rnf_body_01_m/rnf_body_01_m.mmb` | 424 | — | `C_hair_01..22`, `C_tail_01..15`, `*_toeIndex/Middle/Ring/Pinky`, `C_spine_03_Target`, nodo `CameraMarker` |
| Jugador 1ª persona | `player/body/male/p_body_01_m/p_body_01_fp_m.mmb` | 211 | 1,613 m | Solo pelvis, `C_spine_04`, cuello, cabeza y brazos; `C_pelvisRotateOffset`, `*_shoulderRotateOffset`; **`CameraMarker` en Y = 2,718 m** |
| Humano | `npc/human/body/male/hmn_body_01_m/hmn_body_01_m.mmb` | 290 | 1,030 m | Dedo anular (`*_fingerRing_*`), `*_fingerThumbBase_01`; sin pelo, cola ni dedos del pie; sin `CameraMarker` |

Huesos comunes (mismo nombre en Na'vi y humano): `C_pelvis`, `C_spine_01..04`, `C_neck_01/02`, `C_head`,
`L/R_shoulder`, `upperArm`, `lowerArm`, `hand`, `handWeapon`, dedos `Thumb/Index/Middle/Pinky`, `upperLeg`,
`lowerLeg`, `foot`, `toeBase`, `C_weaponMain`, `C_weaponAttachmentChest/World`, `L/R_weaponAttachmentHand`.
Solo Na'vi: pelo, cola, `fingerThumb_03`, dedos del pie. Solo humano: anular, `C_head_expand*`.

## Nodos raíz y longitudes (m)
| Nodo | Na'vi | Humano | Nota |
|---|---|---|---|
| `C_pelvis` (altura) | 1,614 | 1,025 | Factor humano/Na'vi = 0,635 |
| `CameraMarker` | 2,719 | no existe | Hueso de cámara (`cameraBoneID` del animsys de 3ª persona) |
| `Marker`, `C_weaponAttachmentWorld` | raíz | raíz | Espacio de la entidad |
| `Do_Not_Delete`, `_bone_Male_BakingPose` | — | raíz | Nodos libres del humano |
| `L_lowerLeg` / `L_foot` | 0,765 / 0,727 | 0,495 / 0,434 | Muslo y pantorrilla |
| `L_lowerArm` / `L_hand` | 0,474 / 0,488 | 0,300 / 0,277 | Brazo y antebrazo |
| Columna (`spine_01..04`) | 0,104 · 0,126 · 0,193 · 0,132 | 0,068 · 0,083 · 0,109 · 0,096 | — |
| `C_weaponMain` | hijo de `C_spine_04`, (0, −2,168, 0,022) | hijo de `C_spine_04`, (0, 0, 0) | Animado en casi todos los clips |

Padres distintos entre los dos: `*_fingerThumb_01` (humano: bajo `fingerThumbBase_01`) y huesos `expand` /
`driver` / `twist`. Formatos `.mmb` y `.anim`: `docs/formatos/anim.md`.

## Clips por sistema (prefijo `_`-separado: arma, postura, estado)
| Sistema | Familias de clips |
|---|---|
| Jugador 3ª | `tppl_*` / `tppr_*` / `tpp_*`: `st_idle`, `st_walk`, `st_jog`, `st_sprint`, `st_runstrafe`, `cr_*` (agachado), `st_hit`, `st_lift`, `st_land*`, `st_fall`, `jump_walljump`, `mantle_*`, armas `ar`, `bow`, `sling`, `rl`, `stg`, `spr`, `multi`, `knife`; monturas `mt_ban` (≈210), `mt_dir` (≈30) |
| Jugador 1ª | `fpp_*`: mismas armas (`bow`, `ar`, `sg`, `mg`, `hg`, `pr`, `rl`), `st_idle`, `st_sprint`, `st_melee`, `mimetic_*`, `inter_*`, `meditation_*` |
| RDA | `rda_{rif,un,rpg,psl,snip,sniper}_{st,cr}_{cas,com,alert}_*`: `idle`, `walk`, `jog`, `run`, `sprint`, `strafe_{fw,bw,left,right}`, `idle_to_walk/jog`, `*_to_idle`, `standturn`, `crouchturn`, `flinch`, `hitreact`, `death`, `reload`, `traversal_ladder*`; salto solo `sam_deployment_soldier_*_jump_01`. **Sin** caída, aterrizaje, nado, deslizamiento, trepar ni andar agachado |

Bindpose: `player_third_person_skeleton_master.anim`, `player_first_person_skeleton_master.anim`,
`hmn_body_01_m.anim`.
