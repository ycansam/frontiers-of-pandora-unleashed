# Mapa: modelo 3D visible del jugador Na'vi (rig y cuerpo)

Qué hay que sustituir por un RDA: rig + cuerpo + cabeza + pelo + equipo. Rutas bajo `blue/`; `GO` = `graph objects`.
Cabeza y pelo: `jugador-modelo-cabeza-pelo.md`. Equipo y armas: `jugador-modelo-equipo.md`. Carga real: `jugador-modelo-carga.md`.
Esqueletos y bind: `jugador-esqueletos.md`. Mecanismo: `docs/jugador/modelo.md`. Estado: comprobado = leído del archivo extraído.

## 1. Rig `GO/character/p_body_01_m_rig.mgraphobject` (21 KB, BV2; no existe `_f`: vale para los dos sexos)
| Prefab | Campos clave | Valor | Estado |
|---|---|---|---|
| `prefab:Skeleton` 3ª | `MMAFile` | `baked/characterart/npc/rnf/default/body/male/rnf_body_01_m/rnf_body_01_m.mmb` (424 nodos) | comprobado |
| `prefab:AnimSys` 3ª | `animSlot` Main, `filename` | `animation/player_third_person_animsystem.manimsys` (`Player_Third_Person_Animsystem`); `animGroups` por arma: `Generic{AerialBomb,AssaultRifle,Blowpipe,Bow,Catapult,Handgun,MachineGun,PrecisionRifle,Scanner,ShortBow,Shotgun,Sling,Throwable}` | comprobado |
| `prefab:Reflex` 3ª | `reflexFile`, `maskedBones` | `baked/animation/rigs/player/Third_Person/Player_Third_Person_Reflex.mreflex`; enmascara `C_hair_01..22` | comprobado |
| `prefab:Skeleton` 1ª | `MMAFile`, `animSlot` FirstPerson | `baked/characterart/player/body/male/p_body_01_m/p_body_01_fp_m.mmb` (211 nodos) | comprobado |
| `prefab:AnimSys` / `Reflex` 1ª | `filename`, `reflexFile` | `animation/Player_First_Person_Animsystem.manimsys`; `Player_First_Person_Reflex.mreflex` | comprobado |
| Cabeza | compuesto, `MMAFile`, `AnimSysFilename` | `nodes/compounds/navi_body_head_skeleton_compound_01.mcompoundnode` (solo `SkeletonBoneSelector` de `C_head`); `player/head/male/p_head_01_m/p_head_01_m.mmb` (899 nodos); `animation/Player_Head_animsystem_01.manimsys` | comprobado |
| Facial | `prefab:RigLogicControlDriver` | `gameplay/animation/facialanimation/control_driver_config_player.rlcdc` | comprobado |
| Físicas | `ClothCollisionCapsule`, `CollisionPrimitiveNode` `Capsule`, `blue:PBDBraidBoneCapsule` | Cápsulas de colisión de tela y trenza; sin cápsulas de movimiento (están en `controllersettings.juice`) | comprobado (nombres) |
| Entrada de equipo | `prefab:GraphObjectInputs` / `native:GearInputs_Outside` | El rig **no cita ningún `.mgraphobject` de cuerpo, cabeza, pelo ni equipo** (0 cadenas); las piezas se cuelgan por el sistema de equipo | comprobado; cómo se cuelgan: no comprobado |
Prefabs no vistos en el rig: `prefab:MeshSkinned` (el rig no dibuja nada por sí mismo).

## 2. Grafos de cuerpo y 1ª persona (`GO/gear`)
| Grafo | Malla (`MeshName`) | `ModelFile` | Sombreador | Texturas / extra | Nodos .mmb |
|---|---|---|---|---|---|
| `p_body_01_m` | `Body` | `npc/rnf/default/body/male/rnf_body_01_m/rnf_body_01_m.mmb` | `px_character_skin_player` + vértices `VX_PlayerShearing` | `player/body/male/p_body_01_m/textures/p_body_01_m_{d,n,m,detail_n}.dds`, `rnf_body_01_m_workbench_m.dds`, pintura de guerra (`CustomizationWarpaintPatternBodyTexture`) | 424 |
| `p_body_01_m` | `Tailhair` | `…/female/rnf_body_01_f/rnf_body_01_f.mmb` (por orden de cadenas) | `px_hair2_3color_tousle` | `player/hair/p_rnf_hair_01/p_rnf_hair_01_{m,dir,ao}.dds` | 424 |
| `p_body_01_m` | `KuruLowpoly` | `player/hair/shared/kuru_lowpoly_01.mmb` | `px_basic` | grises genéricos de snowdrop | 16 (`C_head`…) |
| `p_body_01_f` | `Body`, `Tailhair`, `KuruLowpoly` | `rnf_body_01_f.mmb` (Body y Tailhair), igual kuru | igual que m | `player/body/female/p_body_01_f/textures/p_body_01_f_{d,n,m}.dds` | 424 |
| `p_body_01_fp_m` | `Body_FP` | `player/body/male/p_body_01_m/p_body_01_fp_m.mmb` | `px_character_skin_player_arms` | `p_body_01_fp_m_{w1_m,w2_m,extended_n,contracted_n}.dds` | 211 |
| `p_body_01_fp_f` | `Body_FP` | `player/body/female/p_body_01_f/p_body_01_fp_f.mmb` | igual | las mismas texturas `fp_m` | 211 |
Los dos grafos de cuerpo incluyen el compuesto `nodes/compounds/third person visibility.mcompoundnode` (oculta el
cuerpo en 1ª persona). Ranura de equipo: existe la cadena `Blue Equipment Slot Enum`, valor numérico no leído (no comprobado).
Qué dibuja: `Body` es el cuerpo Na'vi entero (piel, sin ropa) skinned al esqueleto de 424 nodos; en `rnf_body_01_m.mmb` el
único nombre tras los nodos es `Tailhair`; la lista de mallas del `.mmb` no está volcada (no comprobado).
