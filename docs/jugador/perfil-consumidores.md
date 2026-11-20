# Jugador: campos del perfil y quién los lee

Perfil = bloque de 0x280 bytes de `GlobalCharacterSettings` (`tipos-de-personaje.md`). RVA del volcado `work/afop_mem.bin`.
Cada consumidor obtiene el perfil con el selector `0xf594650` (trampolín `0x2a6e240`) y lee el campo en la instrucción
siguiente; medido con `exe.py dis` en cada llamada al trampolín (comprobado salvo donde se indica).

## Campos (registro `0x2bb8800`: nombre -> desplazamiento, comprobado)
| Campo | Desp. | Consumidores (función: llamada al selector) |
|---|---|---|
| `myAssemblyGraphObject` | +0x0 | sin lector visto |
| `myHeadGraphObject` | +0x20 | sin lector visto |
| `myAdditionalGraphObjects` (piezas) | +0x30 | `0x381b510` (`0x381b650`) y `0x4207320` (`0x42073cc`) -> recorre la lista `0x36f09d0` y luego `0x3817e60` |
| `myCharacterDisplaySettingsList` | +0x40 | jugador en +0x50, banshee en +0x90: `0x4173b20` (`0x4173e54`, elige +0x90 si `[+0x124]==2`) y `0x420a4d0` (+0x60/+0x70). Paperdoll de menús (no comprobado qué menú) |
| `myFEDefault{Chest,Shirt,Pants,Shoes,Hands}` | +0xc0..+0x100 | +0xf0: `0x42065c0`, `0x4247770` (no comprobado que el registro sea el perfil) |
| `myMinimalPants` / `myMinimalShirt` | +0x110 / +0x120 | `0x3708460` (`0x3708687`), `0x3738580` (`0x37385e5`) |
| `mySongcordGraphObject` | +0x130 | no localizado (búsqueda por `+0x130` sin resultado claro) |
| `myExtraEquipmentSlotGraphObjects` | +0x140 | no localizado |
| `myRumbleGraphObject` | +0x150 | `0x372df40` (`0x372e1ad`) |
| `myPlayerRealization{VFX,Audio,ClothSim}` | +0x160/+0x170/+0x180 | `0x3708460` (`0x37087e3`, `0x3708862`, `0x37088e1`) y `0x372df40` (`0x372e230`, `0x372e2b3`, `0x372e336`) |
| `myHead/HairCustomization`, `myFEDefaultHead` | +0x190/+0x1a0/+0x1b0 | no localizado |
| `myDefaultCustomizationTextures` | +0x1c0 | getter `0x2a6e7b0` (índice de progresión en +0x250/+0x258, si no +0x1c0): `0x36a8230`, `0x381a770`, `0x3818250` -> `0x3817c80` |
| `myProgressionTextures` | +0x250 | mismo getter (elementos de 0x90) |
| `myGraphObject` | +0x260 | getter `0x2a68f60`: `0x3708460` (`0x3708760`), `0x372df40` (`0x372e09d`), `0x3819ef0` (`0x3819f77`), `0x381b510` (`0x381b583` -> carga `0x3299560` en `[obj+0x980]`) |
| `myRemotePlayerGraphObject` | +0x270 | sin lector visto |

## Funciones del montaje (lectura del código; nombres propuestos)
- `0x3708460` crea la entidad jugador (`cmp [..],2`: tipo de entidad 2 = jugador, ver `mapa/memoria.md` `+0x514`): pide
  `myGraphObject`, ropa mínima y los tres grafos de realización. `0x372df40` hace lo mismo con rumble (otra vía de creación).
- `0x381b510` monta el visual: carga `myGraphObject` y adjunta `myAdditionalGraphObjects`.
- `0x381a770` / `0x3818250` / `0x36a8230` aplican texturas del perfil a la apariencia (`+0x5f0` vía `0x36c1fb0`).
- Los grafos de realización y rumble se piden al crear la entidad, pero el log solo los abre al final del montaje
  (`montaje.md`): se resuelven cuando el grafo de personaje queda listo (deducción, no comprobado en código).

## Qué más depende del esqueleto del jugador (cadenas, comprobado con `kit bv2`)
- Rig adulto: 72 nombres de hueso; con `hmn_body_01_m` faltan 41: `C_hair_01..22,End`, `C_tail_01..15` (PBD de trenza y cola,
  cápsulas) y `L/R_hand_Target`. La pieza songcord usa `L_lowerArm_twist04`, que sí existe en el humano.
- Animsys de 3ª: ragdoll `Player_Third_Person_Ragdoll.mragdoll` (Na'vi) y 14 perfiles `player_third_person_ragdoll_*` (cola,
  kuru, trenza); 184 de sus 273 nombres de hueso no existen en el humano (incluye utilería de subsistemas).
- Humano disponible: `blue/baked/animation/rigs/human/human_ragdoll.mragdoll` y `human_ragdoll_rda_{full_motor,partial_motor,ragdoll,zero_motor}`.
- Armas: anclajes `C_weaponMain`, `*_handWeapon`, `*_weaponAttachmentHand/Chest/World` existen en los dos esqueletos (`mapa/jugador-rig.md`).
