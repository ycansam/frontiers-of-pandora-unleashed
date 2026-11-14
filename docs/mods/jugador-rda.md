# Mods `jugador_rda` y `jugador_humano`

Mecanismo: `docs/jugador/modelo.md`. `jugador_rda` lo genera `python -I tools\gen_jugador_rda.py [--sin bloques]`
(clips `tpp*` y `mod.json`); tras generar, `kit build` y `kit install` (sin build, el install usa la copia anterior).
`kit probar` mide solo arranque: **no abre la partida**, así que no prueba la carga del mundo.

## Bloques (estado)
| Bloque (`--sin`) | Qué cambia | Estado |
|---|---|---|
| clips | ~1.267 clips `tpp*` con traslaciones humanas y pista de cámara renombrada a `Do_Not_Delete`; 4 compartidos con el Ash intactos | generados (`falta` 0, `error` 0, `otro_rig` 0, `camara_sin_hueco` 0) |
| rig (siempre) | `p_body_01_m_rig`: esqueleto y reflex humanos; animsys de 3ª persona: `CameraMarker` -> `Do_Not_Delete` | carga en menú y arranque |
| cuerpo | `p_body_01_{f,m}`: mallas del tronco RDA | arranca; carga de partida no confirmada |
| hitbox, camara3 | `playerhitboxstates.juice` y `camerapresetsettings.juice` escalados al factor 0,635 | arrancan (`[OVERRIDE]` visto) |
| cabeza | `p_head_NN`: cabeza humana + facial humano en el rig | arranca (`[OVERRIDE]` de `p_head_01_f`) |
| pelo, equipo | grafos de equipo por ranura: `_torso_`/`_arm_` -> torso RDA, `_legs_`/`_waist_`/resto -> piernas RDA, `_hair_`/`_head_` -> `hmn_hair_04`; `equipo_parcial` quita el resto | arranca; carga de partida no confirmada |
| `jugador_humano` | `controllersettings.juice`: cápsula y velocidad humanas | instalado |

## Carga de partida
El usuario confirma que con el mod completo «Continuar» se queda en la pantalla de carga. Bisecar por variantes
con «Continuar» (el log debe seguir avanzando tras `player_third_person_animsystem`).
