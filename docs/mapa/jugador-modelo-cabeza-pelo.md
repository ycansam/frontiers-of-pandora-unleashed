# Mapa: cabeza y pelo del jugador Na'vi

Rutas bajo `blue/`; `GO` = `graph objects`. Visión general: `jugador-modelo.md`.

## 3. Cabeza
| Elemento | Ruta | Campos clave | Estado |
|---|---|---|---|
| Grafos | `GO/gear/p_head_NN_{m,f}.mgraphobject`, NN = 01..10 (20 grafos) + `p_head_01_f_dlc_cin_only` | `prefab:MeshSkinned` `ModelFile` = `baked/characterart/player/head/{male,female}/p_head_NN_{m,f}/p_head_NN_{m,f}.mmb`; `prefab:Skeleton`; `AnimSysFilename` = `animation/player_head_animsystem_01.manimsys`; `prefab:CullingOverride` | comprobado (01 completo; 02..10 solo `ModelFile`) |
| Sombreadores 01 | m y f | `px_character_navi_Face` + `VX_PlayerShearing`; `PX_Character_Teeth`, `PX_Eye2`, `PX_Character_Eye_Shadow`, `PX_Character_Eye_Shell`, `PX_Character_Workbench` | comprobado |
| Texturas 01 | m | `player/head/shared/{eyes,mouth,skin,scar}/p_eyes_*`, `p_mouth_01_*`, `p_rnf_head_01_workbench_m.dds`, `p_head_sarentu_scar_n.dds` | comprobado |
| Texturas 01 | f | piel de `npc/rnf/default/head/female/rnf_head_01_f/textures/rnf_head_01_f_d.dds` y `p_head_01_m_{n,m}.dds` (f reutiliza m) + las compartidas | comprobado |
| Malla `.mmb` | `player/head/male/p_head_01_m/p_head_01_m.mmb`, `…/female/p_head_01_f/p_head_01_f.mmb` | 899 nodos cada una (empieza por `head_LOD`; nombre tras nodos: `head`); 3,4 MB | comprobado |
| `.mmb` 02..10 | `player/head/{male,female}/p_head_NN_*/` | No extraídos | no comprobado |
| `.mdna` | `player/head/male/p_head_01_m/p_head_01_m.mdna`, `…/female/…/p_head_01_f.mdna` | Se abren al cargar (t=53,0 y 55,7 s); no extraídos; el grafo no los cita (los lleva el `.mmb`/animsys) | abiertos: sí; contenido: no |
| `.rlcdc` | `gameplay/animation/facialanimation/control_driver_config_player.rlcdc` | RigLogic del rig; abierto t=53,1 s | comprobado (ruta) |
| Animsys de cabeza | `baked_animsys/blue/animation/player_head_animsystem_01.manimsysbin` | Faciales `*_p_head_01_m_head_rig.fanimrl` (voz) | comprobado (ruta) |
Cabeza de equipo: `GO/gear/g_{tmp,rnf}_head_*` y `g_tmp_head_base_01`: casco/máscara; no es la cabeza visible.

## 4. Pelo
| Elemento | Ruta | Campos clave | Estado |
|---|---|---|---|
| Grafos | `GO/gear/p_{rnf,res,tmp,vlt}_hair_NN[_hg,_lq].mgraphobject`, `p_hair_01`; en lo extraído: rnf 01..06, res 01..06, tmp 02/05/06, vlt 01/03/05/07 | Dos `prefab:MeshSkinned`: `…/p_X_hair_NN.mmb` y `…/p_X_kuru_NN.mmb` (trenza kuru); `prefab:Reflex`; `prefab:TransformSkeleton` | comprobado |
| Sombreadores | `px_hair2_3color_tousle`, `vx_wind_hair`, `px_basic`; `p_hair_01`: `PX_Character_Hair_NaVi` | Color por `GetCustomizationSlotColorData` | comprobado |
| Mallas `.mmb` | `characterart/player/hair/<id>/` | Nodos: `p_res_hair_01` 11, `_02` 16, `_05` 27, `_06` 35; `p_rnf_hair_01` 22, `_02` 20, `_03` 33, `_04` 34, `_06` 64; `p_tmp_hair_02` 16; `p_vlt_hair_01` 5. Kuru: `p_res_kuru_01` 23, `_05` 24; `p_rnf_kuru_02` 20. Nombres de malla: `Hair`, `Accessories`, `HairAccessories`, `Kuru` | comprobado |
| `.mmb` raros | `p_hair_01/p_hair_01.mmb`, `p_kuru_02/p_kuru_02.mmb` | El lector de nodos falla (tamaño distinto al esperado) | no comprobado |
| Variantes | `_hg` (alta), `_lq` (baja), `p_rnf_hair_01_trailer` | Mismo reparto de mallas | visto |
| `.mreflex` | `p_rnf_hair_01_v10_c_head`, `p_rnf_hair_02_c_head`, `p_rnf_hair_04_C_head`, `p_res_hair_05/workfiles/maya/p_res_hair_05` | Huesos secundarios del pelo | comprobado (rutas) |
| Esqueleto del pelo | Primer nodo del `.mmb` | `C_head` (casi todos), `C_pelvis` (`p_res_hair_01`, `p_res_kuru_05`), `C_spine_04` (`p_rnf_hair_02`) | comprobado |
Elección del peinado: `blueitem/item_customization_player_hair_style_NNN[_hg]`, `…hair_color_NNN_{rnf,tmp,vlt}`,
`…hair_cap_NNN`, `…kuru_color_001` y `customisation/haircapmappingdata`; hay `cus_NN_hair` para NPC con nombre.
Peinados con `ModelFile` de otro NN: no comprobado.
