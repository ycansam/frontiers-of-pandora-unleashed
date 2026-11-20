# Mapa: esqueletos del jugador Na'vi, humano y RDA (familias de huesos)

Rutas bajo `blue/baked/characterart`. Nodos = lista del `.mmb` (`tools\mmb_huesos.py listar`). Longitudes y clips:
`jugador-rig.md`. Matrices de bind: `jugador-esqueletos-bind.md`.

## 6. Esqueletos y nodos
| Esqueleto | Ruta | Nodos | Estado |
|---|---|---|---|
| Na'vi 3ª (m) | `npc/rnf/default/body/male/rnf_body_01_m/rnf_body_01_m.mmb` | 424 | comprobado |
| Na'vi 3ª (f) | `npc/rnf/default/body/female/rnf_body_01_f/rnf_body_01_f.mmb` | 424; mismos nombres que m | comprobado (nombres) |
| Jugador 1ª (m / f) | `player/body/{male/p_body_01_m,female/p_body_01_f}/p_body_01_fp_{m,f}.mmb` | 211 / 211 | comprobado |
| Humano | `npc/human/body/male/hmn_body_01_m/hmn_body_01_m.mmb` | 290 | comprobado |
| Torso RDA | `gear/npc/rda/trooper/upperbody/g_rda_tro_upperbody_02/g_rda_tro_upperbody_02_m.mmb` | 169, todos con nombre humano | comprobado |
| Maestro 3ª | `baked/snowdrop/animation/player_third_person_skeleton_master.anim` | 192 huesos con pose (1 pose, no es `.mmb`) | comprobado |
| Maestro 1ª | `…/player_first_person_skeleton_master.anim` | 90 huesos | comprobado |
| `hmn_body_01_m.anim` | bindpose humana | El lector `animclip` falla (bloque sin etiqueta ACL) | no comprobado |

## Familias (cuenta por subcadena en el nombre, primera coincidencia; `driver`/`expand`/`twist` son huesos secundarios)
| Familia | rnf 424 | hmn 290 | fp 211 |
|---|---|---|---|
| pelvis / spine / neck | 1 / 6 / 3 | 1 / 5 / 3 | 2 / 2 / 1 |
| shoulder / upperarm / lowerarm / hand | 2 / 4 / 2 / 10 | 2 / 4 / 2 / 10 | 4 / 4 / 2 / 11 |
| finger / upperleg / lowerleg | 38 / 4 / 2 | 48 / 4 / 2 | 38 / 0 / 0 |
| foot / toe | 12 / 28 | 2 / 6 | 0 / 0 |
| head / weapon / marker | 2 / 3 / 2 | 3 / 3 / 1 | 2 / 3 / 2 |
| hair / tail | 24 / 16 | 0 / 0 | 0 / 0 |
| driver / expand / twist | 71 / 161 / 29 | 57 / 109 / 26 | 44 / 82 / 14 |
| otros (`Body_LOD`, `animation_meta_data_joint`, helpers; hmn `Do_Not_Delete`, `_bone_Male_BakingPose`) | 4 (lod incl.) | 2 | 0 |

## Diferencias de nombres (resumen por familia)
- **Solo Na'vi** (frente a humano): hair 24, tail 16, expand 71, toe 26, foot 10, driver 28, twist 7, finger 10 (`fingerThumb_03`,
  `*_toeIndex/…`), hand 4, spine 1 (`C_spine_03_Target`), `CameraMarker`, `Body_LOD`, head 1.
- **Solo humano**: finger 20 (`fingerRingBase_01`, `fingerRing_*`, `fingerThumbBase_01`, `*_target`), expand 19, driver 14 (`C_neck_driver01/02`),
  twist 4, toe 4, hand 4, head 2 (`C_head_End`, `C_head_expand01/02`, `C_head_target`), `Do_Not_Delete`, `_bone_Male_BakingPose`.
- **1ª persona frente a Na'vi**: faltan hair, tail, toe, foot, piernas, 79 expand, 27 driver, 15 twist, 4 spine y 2 neck;
  añade 2 shoulder (`*_shoulderRotateOffset`), 1 hand, 1 pelvis (`C_pelvisRotateOffset`).
- **Maestro 3ª frente a `rnf_body_01_m.mmb`**: tiene 12 que el `.mmb` no (`C_helperBone_01..04`, `C_kuruOffset_03..05`,
  `CameraMarker_Alt`, `L/R_palm`, `L/R_toe_End`); le faltan 244 del `.mmb` (161 expand, 71 driver, 8 hair, 4 otros).
