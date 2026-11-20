# Jugador: tipos de personaje y perfiles

Cómo elige el juego el cuerpo del jugador. Cambio de tipo y carga: `montaje.md`; el tipo RDA: `tipo-rda.md`. RVA: volcado `work/afop_mem.bin`.

## Enum `PlayerCharacterType` (comprobado, cadena `0x5c3b560`)
`Invalid`=0, `Adult`=1, `Moth`=2, `Solek`=3, `SolekYoung`=4. Valor por defecto del registro: 1 (`0x1edb703`).
Lo cambian solo los nodos `CharacterTypeSetter` (`myCharacterType`, `myReturnCharacterType`) de mq325 y dlc3 mqc010/mqc090.
Nombres de audio aparte: `Switch_PlayerCharacterType{Adult,Moth}`, `Switch_Gender{Male,Female,Neutral,Solek}`; variable de animación `IsSolek`.

## Selector de perfil (comprobado: `0xf594650`, trampolín `0x2a6e240`, 27 llamadores)
```
perfil(ajustes, esHombre, *tipo):
    si !esHombre y *tipo == 1 -> ajustes + 0xc88          (myPlayerFemaleSettings)
    si no                     -> ajustes + 8 + *tipo * 0x280
```
- No valida el rango: 5 -> `+0xc88` (Female), 6 -> `+0xf08` (`myNPCMaleSettings`), 7 -> `+0x1188` (`myNPCFemaleSettings`).
- `ajustes` = `[[0x98adbb8]+0xd0]` (`[0x98adbc0]` en el otro contexto de hilo). Lo carga `0xf5e2410` desde
  `blue/gameplay/class/global_character_settings.juice` (binjuice; el mod lo sustituye: `[OVERRIDE]` visto).
- `tipo` y `esHombre` viven en el objeto de apariencia del jugador: `+0x5e8` (int) y `+0x5ec` (byte). Constructor `0x36a8110`
  (`mov eax,[r14]` en `0x36a81e6`), copia `0x36a7ef0`. Quién guarda el tipo en la partida: no comprobado.

## `GlobalCharacterSettings` (perfiles de 0x280 bytes, mismo tipo de estructura)
| Campo | Desplazamiento | `myGraphObject` | Nota |
|---|---|---|---|
| `myPlayerMaleSettings` | `+0x288` | `character/p_body_01_m_rig` | tipo 1, hombre |
| `myPlayerMothSettings` | `+0x508` | `character/p_kinglorqueen_character` | tipo 2 |
| `myPlayerSolekSettings` | `+0x788` | `dlc3/.../p_character_solek` | tipo 3 |
| `myPlayerSolekYoungSettings` | `+0xa08` | `dlc3/.../p_character_solek` | tipo 4 |
| `myPlayerFemaleSettings` | `+0xc88` | `character/p_body_01_m_rig` | tipo 1, mujer (y tipo 5) |
| `myNPCMaleSettings` / `myNPCFemaleSettings` | `+0xf08` / `+0x1188` | `character/ca_rda_trp_01` | tipos 6 y 7: soldado RDA antiguo (`rda_cus_trooper_01_m.mmb` + `rda_animsystem`, sin reflex) |
| `myBansheeSettings` / `myDLC3BansheeSettings` | `+0x1408` / `+0x1458` | — | otra estructura (0x50) |

## Campos de un perfil (registro `0x2bb8800`; desplazamiento dentro del perfil)
Tabla y consumidores: `perfil-consumidores.md`. `myGraphObject` +0x260 · `myAssemblyGraphObject` +0x0 · `myAdditionalGraphObjects` +0x30.

## Qué rellena cada tipo (comprobado en el `.juice`)
| Tipo | Grafo de personaje | Piezas (`myAdditionalGraphObjects`) | Resto |
|---|---|---|---|
| Adult | Rig completo: esqueleto 3ª+1ª, animsys, reflex, cabeza+RigLogic, PBD de trenza, `CharacterPhantom`, colisión | `Body` p_body_01, `Body` fp, `EyeExpression` | FE, songcord, rumble, realización, remoto, texturas |
| Moth | Criatura: `prefab:Skeleton` + `prefab:AnimSys` + mallas + `CharacterPhantom` + `CollisionPrimitiveNode`. **Sin** reflex, cabeza, 1ª persona ni PBD | `Body` vacío | Solo `myRumbleGraphObject` (`moth_haptics`); todo lo demás vacío |
| Solek / SolekYoung | Rig adulto con esqueleto y reflex `dlc3/baked/art/character/navi/player/body/p_body_dlc3_solek/*.{mmb,mreflex}` | cuerpos `dlc3/graph objects/gear/p_body_dlc3_solek*` | Como el adulto + `myProgressionTextures` |

- Mínimo que acepta el motor para un tipo (por el perfil Moth): `myGraphObject` con esqueleto, animsys, fantasma y colisión.
  Reflex, cabeza, RigLogic, PBD, 1ª persona, FE, songcord y realización son opcionales por datos (no comprobado en juego con un humano).
- Solek sin DLC3: `p_body_dlc3_solek.mmb` y `.mreflex` no están en `work/assets.txt`; el esqueleto del rig no existe y el
  jugador no se monta. Redirigir Male/Female a `p_character_solek` no puede cargar sin el DLC3 (comprobado por ausencia del asset).

## Tipo 6 (RDA)
- El selector no valida el rango: el 6 devuelve `ajustes+0xf08` (`myNPCMaleSettings`). Con los parches `tipo6_*` y su grafo
  (`rda_amp_pilot_01_m`), `SetCharacterType(6)` cambia el jugador a soldado RDA. Receta y límites: `tipo-rda.md`.
- Los tipos 3, 4 y 5 no se han probado como estado del jugador.
