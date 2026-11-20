# Mapa: matrices de bind de huesos comunes (Na'vi, humano, torso RDA)

Fuente: nodos de `rnf_body_01_m.mmb`, `hmn_body_01_m.mmb` y `g_rda_tro_upperbody_02_m.mmb` (rutas en `jugador-esqueletos.md`),
leídos con `tools/animclip.py skeleton` (16 float por nodo, tras el nombre; traslación = floats 12-14, orden fila).
Son **matrices locales** (respecto al padre): `C_spine_01` vale Y 0,10 m y la pelvis Y 1,61 m (la pelvis es raíz).
Escala 1 en todas (filas ortonormales). Los 16 floats se imprimen como `r0 r1 r2 0 | r3 r4 r5 0 | r6 r7 r8 0 | tx ty tz 1`.

## Matrices (4 cifras)
| Hueso | Na'vi (rnf) | Humano (hmn) = RDA |
|---|---|---|
| `C_pelvis` | I; t (0, 1,614, 0) | I; t (0, 1,025, -0,029) |
| `C_spine_01` | I; t (0, 0,1037, 0) | I; t (0, 0,0684, 0,0325) |
| `C_spine_02` | I; t (0, 0,1259, 0) | I; t (0, 0,0833, 0) |
| `C_spine_03` | I; t (0, 0,1931, 0) | I; t (0, 0,1088, 0) |
| `C_spine_04` | I; t (0, 0,132, -0,0221) | I; t (0, 0,0956, 0) |
| `L_upperArm` | 0,7653 0,6052 -0,219 / -0,6171 0,7867 0,0176 / 0,183 0,1216 0,9756; t (-0,2345, 0, 0) | 0,3997 0,9092 -0,1171 / -0,8509 0,4155 0,3215 / 0,341 -0,0289 0,9396; t (-0,1416, 0, 0) |
| `L_lowerArm` | 0,9036 0 -0,4283 / 0 1 0 / 0,4283 0 0,9036; t (-0,4739, 0, 0) | 0,9328 0 -0,3604 / 0 1 0 / 0,3604 0 0,9328; t (-0,2996, 0, 0) |
| `L_hand` | 0,9945 0,1045 0 / -0,1045 0,9945 0 / 0 0 1; t (-0,4877, 0, 0) | I; t (-0,2765, 0, 0) |
| `L_upperLeg` | 0,999 -0,0437 0 / 0,0437 0,9986 -0,0301 / 0,0013 0,0301 0,9995; t (-0,1053, 0, 0) | 1 0 0 / 0 0,9998 0,0211 / 0 -0,0211 0,9998; t (-0,0969, 0, 0) |
`I` = identidad. Filas de 3x3 separadas por `/`. Los 16 floats completos salen de `tools/animclip.py skeleton <mmb>`.

## Cociente de traslaciones Na'vi / humano (eje del hueso)
| Pelvis Y | spine_01 Y | spine_02 Y | spine_03 Y | spine_04 Y | upperArm X | lowerArm X | hand X | upperLeg X |
|---|---|---|---|---|---|---|---|---|
| 1,574 | 1,515 | 1,511 | 1,775 | 1,381 | 1,656 | 1,582 | 1,764 | 1,087 |
Sin factor único: va de 1,09 (muslo) a 1,78 (mano).

## Lectura
- **Escala**: ninguna (todas 1); la diferencia de tamaño está solo en las traslaciones.
- **Rotación**: pelvis y columna son identidad en ambos. Difieren los brazos (`L_upperArm` muy distinta: fila 1 a 38° del eje X en Na'vi frente a 66° en humano; `L_lowerArm` 25,4° vs 21,1° en Y; `L_hand` 6° en Z vs identidad) y la pierna (pocos grados, signos distintos).
  Con la misma orientación de articulaciones solo en pelvis y columna, un clip Na'vi sobre el humano exige cambiar traslaciones y
  revisar rotaciones de brazos y piernas (ver `docs/jugador/modelo.md`).
- **RDA = humano**: de 169 nodos del torso RDA, 167 coinciden con `hmn_body_01_m` (|Δ|<1e-4); `L_hand` y otro difieren ~3e-5.
  Todos los nombres del torso RDA existen en el humano.
