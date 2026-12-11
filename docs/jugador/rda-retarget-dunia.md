# Retarget de animaciones Dunia al esqueleto humano de Snowdrop

Código: `tools/dunia_retarget.py` (`prueba`, `fuente(lowbody, upbody, huesos)` -> diccionario para
`tools/rda_trasplante.py`). Origen: `.mab` (`docs/formatos/mab.md`); destino: `hmn_body_01_m.mmb`.

## Convenciones medidas
| | Dunia | Snowdrop |
|---|---|---|
| Rotación | cuaternión xyzw = matriz columna; `G_hijo = G_padre · R_hijo` sin conjugar | rotación local = `M3^T` de la matriz 4x4 del `.mmb` (va en orden de fila) |
| Mundo | X delante, Y izquierda, Z arriba | X derecha, Y arriba, Z delante |

El cuaternión de las pistas constantes de los `.anim` nativos iguala `m2q(M3^T)` (932 pistas contra 0 con `M3`).

## Pasos
1. Matriz de cambio de base `C` (det −1, reflexión) calculada con las poses de reposo; `R' = C R C^T` sigue siendo rotación.
2. Reposo alineado por cadenas de huesos.
3. Corrección de rumbo de la pelvis por clip.
4. Mapa de nombres: `Pelvis`->`C_pelvis`, `Spine`->`C_spine_01`, `Spine1`->`C_spine_03`, `Spine2`->`C_spine_04`, etc.
5. Huesos sin origen Dunia: `C_spine_02`, `C_neck_02` y `*Base_01` se rellenan.
6. Altura de pelvis por cinemática directa de las piernas (`tools/rda_pelvis_fk.py`): el punto más bajo de pies y dedos no baja de su altura de reposo (salto máximo 0,04 m); X y Z siguen siendo Na'vi.

## Estado
Autoprueba `dunia_retarget.py prueba`: 0,0000 °. Sin traslaciones (no se leen del `.mab`).
Longitudes: los clips usan las del `.mmb` humano, 12-16 % más largas que las de Dunia (brazos y manos se ven mal).
Uso en vivo: `docs/jugador/rda-dinamico.md`. Fila: `docs/mapa/rda-animaciones.md`.
