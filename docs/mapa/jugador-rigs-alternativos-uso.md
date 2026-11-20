# Mapa: quién elige el rig del jugador, otros rigs y soldados RDA

Complementa `jugador-rigs-alternativos.md`. `GO` = `blue/graph objects`. Medido con `kit indice buscar`, `kit bv2`, `requested_paths.txt`.

## 1. Quién referencia el rig del niño y del bebé
| Elemento | Ruta | Qué hace | Editable | Estado |
|---|---|---|---|---|
| Vista previa niño / bebé | `GO/gear/player_{child,infant}_visualgeneration_preview.mgraphobject` | `filepath` -> `p_{child,infant}_character_01`; selector `CharacterNodeGraphSelector` -> `p_{child,infant}_body_01` | Cadenas | comprobado |
| Secuencias del prólogo | `blue/sequence/mq120_*` (6: classroom, comfort_teylon, songcord, escape, bunk_escape_plan, first_classroom) y `mq110_*` (5: sarentu_attack, mother_songcord, examination, moot_script x2) | Actor `PLAYER CHILD`: `p_child_character_01` + `p_child_body_01` + preview; clips `*_Player_FPP/TPP.anim`. El adulto: actor `PLAYER` con `previewVisualGenerationFile` = `player_visualgeneration_preview` + `PlayerAdult_VisualPreview_body_male_01` | Cadenas (BV2) | comprobado en `mq120_sseq_a0007`; resto por búsqueda |
| Preview adulto | `GO/gear/player_visualgeneration_preview.mgraphobject` | `filepath` -> `p_body_01_m_rig`; lo referencian 1.285 secuencias y `navi_fake_player.mnpc` | Cadenas | comprobado |
| Registro de carga | `work/requested_paths.txt` | En partida abre `player_visualgeneration_preview`, `p_body_01_m_rig`, `PlayerAdult_VisualPreview_body_male_01`; ningún `p_child_*`/`p_infant_*` (prólogo no jugado) | n/a | comprobado |
| `*.mcharacterdatabase` (19) | `blue/gameplay/character/databases/` | Solo ficha (nombre, edad, sexo, rol, tipo); sin ruta de rig | Texto | comprobado en `rda_characters` |
| `playergameplaysettings.juice` | `blue/game system data/juice/player/` | Sin cadenas child/infant/rig/visualgeneration | Sí | comprobado |
| Campos `PlayerBodyType` / `PlayerRig` / `CharacterType` | búsqueda en el índice | Solo coinciden en binarios (no texto de datos); no hay campo conocido | — | no comprobado |

Conclusión: el rig se elige por actor de secuencia (cinemáticas) y por el preview cargado al arrancar; selector del rig en gameplay no encontrado en datos (posible lógica del exe: no comprobado).

## 2. Otros grafos `GO/character/*` con rig completo
| Grafo | Esqueleto / animsys / reflex | Estado |
|---|---|---|
| `p_character_remote_01` | Copia del rig adulto (21 KB); nadie lo referencia | comprobado |
| `paperdoll_navi_assembly` (4 KB) | `p_body_01_m.mmb` + `player_third_person_animsystem` + `Player_Third_Person_Reflex` + `p_head_01_f.mmb`: rig mínimo con animsys del jugador | comprobado |
| `meshpreview_characterobject_thirdandfirst_person` (9 KB) | 3ª `p_body_01_m.mmb` + 1ª `p_body_01_fp_m.mmb`, ambos animsys del jugador, reflex `Navi_Third_Person_Reflex` / `Player_First_Person_Reflex` | comprobado |
| `rnf_character_01`, `rnf_gen_character_01`, `rnf_elder_character_01_f` | `rnf_body_01_m.mmb`, `npc_navi_body_animsystem`, `Player_/Navi_Third_Person_Reflex` | comprobado |
| `rnf_{child,infant}_character_01` | `rnf_child_body_01_m.mmb` / `rnf_infant_body_01.mmb`, animsys `Npc_Navi_{Child,Infant}_Body`, reflex del jugador niño/bebé | comprobado |
| `avtr_character_01` | `avtr_body_01_f.mmb`, `npc_navi_body_animsystem`, `Avatar_Reflex` | comprobado |
| Montura | `wildlife_character_{banshee,direhorse}_friendly_with_rider`: animsys de la montura + jinete Na'vi (`rnf_body_01_m`, `Player_Third_Person_Reflex`) | comprobado (direhorse) |
| Amp suit | `ampsuite_character`, `rda_ampsuit_*_character`: `Ampsuit_AnimSystem` + `rda_animsystem` + `Ampsuit_Reflex_01` + `hmn_body_01_m.mmb`; mallas `vh_amp_*` | comprobado; jugable: no comprobado |
| `p_kinglorqueen_character` | `wildlife_kinglore.mmb` + `wildlife_kinglore.manimsys` (criatura, no humanoide) | comprobado |
| Coop | `p_character_remote_01` es el único candidato; sin uso comprobado | no comprobado |

## 3. Soldados RDA NPC (`GO/gear/rda_soldier_{a,c,d,e}_{m,f}_npc.mgraphobject`, 2,2-2,6 KB)
| Elemento | Hecho | Estado |
|---|---|---|
| Grafo de personaje | Los 8 usan `character/human_character_01.mgraphobject` (el sexo `f` también: mismo rig `hmn_body_01_m`) | comprobado |
| Esqueleto / reflex / animsys | `human_character_base_skeleton_01`: `hmn_body_01_m.mmb` (290), `Human_Reflex.mreflex`, `rda_animsystem` | comprobado |
| Ragdoll / solver | `rda_animsystem` referencia 8 `human_ragdoll_rda_*.partialragdollprofile`; `Human_Ragdoll.mragdoll`, `human_bionik_solver_rig` | comprobado (perfiles); `.mragdoll` y solver vía `jugador.md` |
| Cabeza / pelo | `hmn_head_{mid,sas,his,afr,eas}_{m,f}_01`, `hmn_hair_*`, máscara `g_hmn_mask_04`: gear, no rig | comprobado |
| Cuerpo | a: `g_rda_tro_upperbody_04_m` + `lowerbody_01`; c: `upperbody_03_{m,f}` + `lowerbody_02_m`; d: `upperbody_02_{m,f}` + `lowerbody_02_m`; e: `upperbody_01` + `lowerbody_01`; todos con `g_rst_upperbody_01_*` y `g_rda_tro_flashlight_01` | comprobado |
| Compartido con el jugador | Nada del rig adulto; el reemplazo por rig humano al crear (mod retirado) cuelga la carga; el soldado va como tipo 6 (`jugador/tipo-rda.md`) | comprobado |
| Sin equivalente RDA | PBD de trenza/cola, `C_tail_*`, `C_hair_*`, cabeza con `.rlcdc` | comprobado (nodos ausentes en `hmn_body_01_m`) |
