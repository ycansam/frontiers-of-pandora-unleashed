# Mapa: equipo (ropa y armadura) y armas del jugador

Rutas bajo `blue/`; `GO` = `graph objects`. Visión general: `jugador-modelo.md`.

## 5. Equipo
Todos los grafos `GO/gear/g_*`: `prefab:MeshSkinned` (sombreador `px_character_gear` + `VX_PlayerShearing`), `prefab:Locator`
con `Attachment Gear Slot`, `prefab:Reflex` (si lleva huesos secundarios) y a veces `SkeletonBoneSelector[ByName]`.
Mallas en `baked/characterart/gear/player/<facción>/<ranura>/base/<id>/`. Las piezas traen el **esqueleto completo o parcial
con nombres Na'vi** (primer nodo `C_pelvis`); la malla se une por nombre de hueso. 438 mallas en `gear/player`.
| Ranura | Pieza (grafo = `GO/gear/<id>.mgraphobject`) | `.mmb` | Nodos | `.mreflex` | Estado |
|---|---|---|---|---|---|
| Torso | `g_res_torso_base_02_f` (res) | `…/res/torso/base/g_res_torso_base_02/g_res_torso_base_02_f.mmb` | 416 | sin | comprobado |
| Torso | `g_rnf_torso_base_03_m` (rnf) | `…/rnf/torso/base/g_rnf_torso_base_03/…_03_m.mmb` | 122 | `…_03_reflex.mreflex` | comprobado |
| Brazos | `g_rnf_arm_base_02_f` (rnf) | `…/rnf/arm/base/g_rnf_arm_base_02/…_02_f.mmb` | 40 | sin; `SkeletonBoneSelectorByName` | comprobado |
| Brazos | `g_rnf_arm_base_04_m` (rnf) | `…/rnf/arm/base/g_rnf_arm_base_04/…_04_m.mmb` | 90 | `…_04_reflex.mreflex` | comprobado |
| Cintura | `g_res_waist_base_01_f` (res) | `…/res/waist/base/g_res_waist_base_01/…_01_f.mmb` | 72 | `…_01_f_reflex.mreflex` | comprobado |
| Cintura | `g_rnf_waist_base_03_m` (rnf) | `…/rnf/waist/base/g_rnf_waist_base_03/…_03_m.mmb` | 58 | `…_03_reflex.mreflex` | comprobado |
| Cintura | `g_tmp_waist_loincloth_00_f` (tmp) | `…/tmp/waist/base/g_tmp_waist_loincloth_00/…_00_f.mmb` | 75 | usa el de `g_res_waist_base_01_f`; `.mcloth` + `mcloth_wind` | comprobado |
| Cintura | `g_utility_waist_03` | `…/utility/waist/g_utility_waist_03/g_utility_waist_03.mmb` | 24 | `g_utility_waist_03.mreflex`; `TransformSkeleton`, `Matrix44Combine` | comprobado |
| Piernas | `g_rnf_legs_base_02_f`, `_03_m` (rnf) | `…/rnf/legs/base/g_rnf_legs_base_0N/…_0N_{f,m}.mmb` | 21 (f), 75 (m) | no vistos | `.mmb` comprobado; grafo de piernas: no extraído |
| Songcord | `rnf_songcord_01_f` | `…/songcord/base/rnf_songcord_01_f.mmb` | 77 (malla `songcord_base`) | `rnf_songcord_01.mreflex`; `px_character_gear_simple` y `_mtx`; ranuras `songcord_slot_{1,2}_DLC[_bead_DLC1,2]` | comprobado |
| Cuentas | `blue/gameplay/songcord/beads/item_songcord_bead_NNN.msongcordbead` | `…/gear/player/songcord/beads/{simple,medium,complex}/<tipo>_bead_NN/*.mmb` | 1 (`simple_bead_01`, 3 KB) | sin | comprobado (1); resto visto |
Cabeza de equipo (casco, máscara): `g_{tmp,rnf}_head_*`, ver `jugador-modelo-cabeza-pelo.md`. Facciones: `rnf`, `res`, `tmp`,
`vlt`, `sar`, `utility`, `mtx` (tienda); sufijos `_m`/`_f` por sexo. Ranura numérica (`Attachment Gear Slot`): no leída.

## 7. Armas del jugador y de 1ª persona
| Elemento | Ruta | Campos clave | Estado |
|---|---|---|---|
| Armas modulares | `GO/weapon/wpn_p_<tipo>_<parte>_NN.mgraphobject` (frame, barrel, guts, grip, string, root) | `MeshSkinned`/`MeshNormal` con `.mmb` en `baked/weapon/player/<tipo>/<parte>/…`; sombreador `px_character_weapon` o `PX_Character_Weapon_RDA`; sin `AnimSys` en las partes | comprobado (arco grip_06, fusil barrel_01) |
| Arma completa | `GO/weapon/wpn_p_rocket_launcher_01.mgraphobject` | `prefab:AnimSys` `animation/wpn_p_missile_launcher_01_animSystem.manimsys`; `prefab:Skeleton` `…/rocket_launcher/wpn_p_rocket_launcher_01.mmb`; `px_character_weapon_rda`, `px_weapon_hologram` | comprobado |
| Munición | `GO/weapon/wpn_p_ammo_*` | Flechas y cargas | visto |
| Animsys de arma | `baked_animsys/blue/animation/wpn_p_maximus_heavymachinegun_01.manimsysbin` | Cargado en «Continuar» (t=52,9 s) | comprobado |
| 1ª persona | mismas mallas de arma + brazos `Body_FP` y clips `fpp_*` | Mallas de arma propias de 1ª persona: no vistas | no comprobado |
Mecanismo de armas y munición: `docs/jugador/armas-y-municion.md`.
