# Formato `.mab` (animación Dunia) y esqueleto `.skeleton`

Avatar: The Game (`docs/juegos/avatar-the-game.md`). 994 `.mab` del soldado RDA en `work/avatar_pak/data/animations/corporation/`.
Lector: `tools/mab.py` (`python -I tools/mab.py info <mab>`, `barrido`); reimplementado a partir de la descripción
del importador de Blender de Quiet-Joker (sin licencia: solo se tomó la descripción, no el código).

## `.mab`
| Campo | Contenido |
|---|---|
| Byte 0 | `0x4C` |
| `0x84` | float `animlen` (segundos) |
| `0x88` | tabla de 9 secciones, i32 cada una (+16) |
| Máscaras | 20 B por hueso: `0x10` pistas constantes, `0x24` animadas, `0x38` traslación |
| Rotación | cuaternión «smallest three» de 6 B (`K = 4,315969e-05`); rotaciones locales **absolutas**, no deltas |
| Keyframes | `fc+1` fotogramas (el `fc` cierra el bucle) en grupos de 8; byte de máscara por pista, bit `sf-1` = clave en el subfotograma `sf` |
| fps | `fc / animlen`: 15 o 30 en la mayoría |

- El orden inverso (bit `7-sf`, el de blender-io-dunia) **no funciona**: marca fotogramas inexistentes en 518 clips.

- Traslaciones (máscara `0x38`, sección sin descifrar): **no se leen**; la pelvis no avanza con un `.mab`.
- Bit `i` de las máscaras = hueso `i` del `.skeleton`.

## `.skeleton` (LKS)
`work/avatar_pak/data/graphics/av_characters/corp/original_template/pelvis_ref.skeleton`: 93 huesos; nombres como
`Pelvis`, `Spine`, `Spine1`, `Spine2`. Por hueso: nombre, índice de padre, cuaternión y posición de reposo.
El mapa a los huesos de Snowdrop está en `docs/jugador/rda-retarget-dunia.md`.

## Estado
Lector validado en los 994 clips (`avatar_idle_pod_01` usa huesos fuera del esqueleto RDA). Sin escritor. Fila: `docs/mapa/rda-animaciones.md`.
