# Mapa: qué carga el juego para el jugador en 3ª persona al «Continuar»

Fuente: `work/modloader_base.txt` (carga buena; `t` en ms desde el arranque; mayúsculas = apertura de malla). Se lista solo lo
del jugador; los grafos de equipo/pelo se abren todos al arrancar (t=15,9-16,8 s) y no se repiten. Resumen: `jugador-modelo.md`.

## Arranque (t≈16 s, todos los grafos)
| t (ms) | Archivo |
|---|---|
| 16265 | `GO/character/p_body_01_m_rig.mgraphobject` |
| 16062-16093 | `GO/gear/p_res_hair_01`, `p_rnf_hair_01`, `p_tmp_hair_02`, `p_vlt_hair_01` |
| 16047 | `GO/gear/*_hair_NN_hg` |
| 16687 | `GO/gear/p_hair_01` |

## Tras «Continuar» (partida base; el jugador de esta partida es mujer)
| t (ms) | Archivo | Qué es |
|---|---|---|
| 52531 | `player_third_person_animsystem.manimsysbin` | Animsys 3ª |
| 52875 | `player_first_person_animsystem.manimsysbin` | Animsys 1ª |
| 53031 | `P_BODY_01_FP_M.MMB`, `player_head_animsystem_01.manimsysbin`, compuesto `navi_body_head_skeleton_compound_01` | Esqueleto 1ª y cabeza (del rig) |
| 53047 | `p_head_01_m.mdna` | Facial de la cabeza del rig |
| 53140 | `control_driver_config_player.rlcdc`, `P_HEAD_01_M.MMB` | RigLogic y malla de cabeza del rig |
| 53156 | `RNF_BODY_01_M.MMB` | Esqueleto 3ª del rig |
| 53156 | `GO/gear/p_body_01_f.mgraphobject` + `RNF_BODY_01_F.MMB` | **Cuerpo visible** (malla `Body`) |
| 53500 | `KURU_LOWPOLY_01.MMB` | `KuruLowpoly` de `p_body_01_f` |
| 53562 | `GO/gear/p_body_01_fp_f.mgraphobject` + `P_BODY_01_FP_F.MMB` | Brazos 1ª persona |
| 53718 | `GO/gear/p_eyeexpression.mgraphobject` | Expresión ocular |
| 53734 | `G_RES_TORSO_BASE_02_F.MMB` | Torso (res) |
| 53890-53906 | `g_tmp_waist_loincloth_00_f` (+ `.mcloth` t=54000) | Taparrabos |
| 54062 | `G_RES_WAIST_BASE_01_F.MMB` | Cintura (res) |
| 54172 | `G_UTILITY_WAIST_03.MMB` | Cintura (utility) |
| 54281 | `RNF_SONGCORD_01_F.MMB` | Songcord |
| 54672 | `G_RNF_ARM_BASE_02_F.MMB` | Brazos (rnf) |
| 54875 / 55125 | `P_RES_KURU_05.MMB` / `P_RES_HAIR_05.MMB` | Pelo `p_res_hair_05` |
| 55265 | `GO/gear/p_head_01_f.mgraphobject` + `P_HEAD_01_F.MMB`, `.mdna` (55703) | **Cabeza visible** |
| 55718-55765 | `Player_Third_Person_Reflex`, `Player_First_Person_Reflex`, reflex de cintura, songcord y pelo | Huesos secundarios |
No aparecen en el registro: `p_body_01_m.mgraphobject` ni ningún `p_head_NN_m` (salvo el `.mmb` del rig). `p_body_01_m_rig`
solo se abre en el arranque (no se repite). Tras t=60 s llegan piezas `g_rnf_*`, `p_rnf_hair_*` y cabezas `rnf_head_*`:
NPC Na'vi (hay `[OVERRIDE]` de `npc_navi_body_animsystem` en t=60750); no se atribuyen al jugador.

## Lectura
- Cuerpo visible en 3ª = `p_body_01_{f,m}` (malla `Body` de `rnf_body_01_{f,m}.mmb`) + cabeza `p_head_01_*` + pelo + equipo.
- Sustituir el cuerpo por un RDA exige tocar esos grafos de pieza, no solo el rig. Cabezas NN>01 y peinados del jugador
  distintos de `p_res_hair_05`: no medidos en esta partida.
