# Mods `jugador_rda` y `jugador_humano`

Mecanismo: `docs/jugador/modelo.md`. `jugador_rda` lo genera `python -I tools\gen_jugador_rda.py [--sin bloques]`
(clips `tpp*` y `mod.json`); tras generar, `kit build` y `kit install` (sin build, el install usa la copia anterior).
`kit probar` mide solo arranque: **no abre la partida**, así que no prueba la carga del mundo.

## Bloques (estado)
| Bloque (`--sin`) | Qué cambia | Estado |
|---|---|---|
| clips | ~1.267 clips `tpp*` con traslaciones humanas y pista de cámara renombrada a `Do_Not_Delete`; 4 compartidos con el Ash intactos | generados (`falta` 0, `error` 0, `otro_rig` 0, `camara_sin_hueco` 0) |
| rig (siempre) | `p_body_01_m_rig`: esqueleto y reflex humanos (`--sin reflex` quita el reflex) | carga la partida (medido) |
| animsys | animsys de 3ª persona: `CameraMarker` -> `Do_Not_Delete` y solver IK humano | solo con `Do_Not_Delete`, carga la partida (medido); con solver humano, sin medir |
| cuerpo | `p_body_01_{f,m}`: mallas del tronco RDA (`Body_mesh`, `Vest_Mesh`, `Accesories`) | clips + rig medido hasta V3 sin colgar; cuerpo sin medir |
| hitbox, camara3 | `playerhitboxstates.juice` y `camerapresetsettings.juice` escalados al factor 0,635 | arrancan (`[OVERRIDE]` visto) |
| cabeza | `p_head_NN`: cabeza humana FEMENINA (`hmn_head_01_f`) + facial humano en el rig; ni el rig ni `p_head_NN` citan un `.mdna` (el `.mdna` hermano de la malla lo abre el motor) | arranca; carga sin medir |
| pelo, equipo | grafos de equipo por ranura (mallas `Body_mesh`/`Vest_Mesh`): `_torso_`/`_arm_` -> torso RDA, `_legs_`/`_waist_`/resto -> piernas RDA, `_hair_`/`_head_` -> `hmn_hair_04`; `equipo_parcial` quita el resto | arranca; carga de partida no confirmada |
| `jugador_humano` | `controllersettings.juice`: cápsula y velocidad humanas | instalado |

## Carga de partida
Con el mod completo «Continuar» se quedaba en la carga. Variantes (`--sin`), siempre `gen` -> `kit build` -> `kit install`:
V1 `clips,animsys,cuerpo,cabeza,pelo,equipo,hitbox,camara3`; V2 `clips,cuerpo,cabeza,pelo,equipo,hitbox,camara3`;
V3 `cuerpo,cabeza,pelo,equipo,hitbox,camara3`; V4 `cabeza,pelo,equipo,hitbox,camara3`; V5 `pelo,equipo,hitbox,camara3`;
V6 `equipo,hitbox,camara3`; V7 `hitbox,camara3`; V8 sin `--sin`. V8 se queda al 18 %. Corrección: de V1/V2 solo se midió el log hasta el reflex, sin verificar que cargaran la partida.
El jugador es una chica: la cabeza es `hmn_head_01_f` (el log de V8 no abría ningún `.mdna` de cabeza del jugador). El torso f RDA
(`g_rda_tro_upperbody_02_f.mmb`) solo tiene `Body`, `Vest_Mesh`, `Accesories` (sin `Body_mesh`): se sigue con el torso `_m`.
Variantes de aislamiento (siempre gen -> build -> install): P1 `--sin cuerpo,cabeza,pelo,equipo` (si no carga, `--sin clips,cuerpo,cabeza,pelo,equipo`);
P2 `--sin cabeza,pelo,equipo` (+cuerpo); P3 `--sin cabeza` (+pelo y equipo; si no carga, `--sin cabeza,equipo`); P4 sin `--sin` (cabeza f).
Comprobación sin arrancar: `python -I tools\check_jugador_rda.py` (mallas, huesos, clips, animsys, ragdoll, cabeza).
Secuencia de aislamiento del cuelgue al 18 % (P2 cuelga; el hilo principal sondea y nadie carga): P1 `--sin cuerpo,cabeza,pelo,equipo`
-> si carga, P2a `--sin cabeza,pelo,equipo,cuerpo_mat` (`cuerpo_mat` deja la malla del cuerpo y quita `.mshader`/`.dds`):
carga = el material del cuerpo es el culpable, cuelga = la malla. Después, shader frente a texturas.
Si P1 cuelga, el culpable es clips/hitbox/camara3: probar `--sin clips,cuerpo,cabeza,pelo,equipo` y `--sin hitbox,camara3,cuerpo,cabeza,pelo,equipo`.
Idea N (rig/animsys Na'vi intactos, clips con proporciones humanas, cuerpo Na'vi invisible, RDA encima): todo cambio del rig del
jugador dejaba «Continuar» al 18 %. `--navi` quita los parches del rig y del animsys y deja los nombres de hueso Na'vi
(`camara_ok` 0); `--invisible` deja en `p_body_01_{f,m}` solo los shaders `px_invisible.mshader`. Variantes (gen -> build -> install):
N1 `--navi --invisible --sin cabeza,pelo,equipo` (instalada); N2 `--navi --sin cabeza,pelo,equipo`; N3 `--navi --sin cabeza,pelo,equipo,cuerpo_mat`
(N2 y N3 generan sin error). Veredicto de carga sin arrancar nada: `python -I tools\colgado.py marcas [--log RUTA]` (LISTO / ATASCADO tras X);
`serie` y `comparar` para capturas de hilos.
