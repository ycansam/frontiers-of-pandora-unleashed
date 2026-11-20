# Mapa: rigs de jugador alternativos (niño, bebé) y receta de un rig

Rutas: `GO` = `blue/graph objects`, `BC` = `blue/baked/characterart`, `BA` = `blue/baked/Animation/Rigs/Player`.
Rig adulto (no se repite): `jugador-modelo.md`, `jugador-esqueletos.md`. Quién los elige y otros rigs: `jugador-rigs-alternativos-uso.md`.
Mecanismos medidos con `kit bv2` (cadenas) y `mmb_huesos.py listar` sobre lo extraído en `work/originals`.

## 1. Grafos de personaje del jugador (2,5 KB cada uno frente a 21 KB del adulto)
| Elemento | Ruta | Contenido (solo estas referencias) | Estado |
|---|---|---|---|
| Niño | `GO/character/p_child_character_01.mgraphobject` | AnimSys 3ª `Player_Third_Person_Child_AnimSystem`, AnimSys 1ª `Player_First_Person_Child`, Reflex 3ª y 1ª, esqueleto 3ª y 1ª, `Agent:AgentLOD` | comprobado |
| Bebé | `GO/character/p_infant_character_01.mgraphobject` | Igual con `Infant`; sin ragdoll ni solver en su animsys 3ª | comprobado |
| Pieza niño | `GO/gear/p_child_body_01.mgraphobject` | Cabeza `p_child_head_01_m.mmb`, brazos 1ª, cuerpo 3ª (`rnf_child_body_01_m.mmb`), shaders `px_character_skin_player*`, pelo `Tailhair` | comprobado |
| Pieza bebé | `GO/gear/p_infant_body_01.mgraphobject` | Cuerpo `rnf_infant_body_01.mmb`, brazos 1ª `p_infant_body_01_fp.mmb`; sin nodo de cabeza | comprobado |

El grafo del niño/bebé NO tiene: cabeza ni `.rlcdc`, cápsulas por postura, PBD de trenza/cola ni `ClothCollisionCapsule`.
El adulto los tiene en el propio rig (`Capsule`, `blue:PBDBraidBoneCapsule`, `blue:PBDSimulatedBraid`, cabeza + `.rlcdc`).

## 2. Esqueletos (nodos con `mmb_huesos.py listar`)
| Esqueleto | Ruta | Nodos | Cola / pelo | Estado |
|---|---|---|---|---|
| Niño 3ª | `BC/npc/rnf/child/body/male/rnf_child_body_01_m/workfiles/rnf_child_body_01_m.mmb` (MMB v0x11) | 417 | `C_tail_01-16+End` y `C_hair_01-16+End`; 261 `driver/expand/twist` | comprobado |
| Niño 1ª | `BC/player/body/child/p_child_body_01_fp_m/p_child_body_01_fp_m.mmb` | 221 | sin cola ni pelo; 150 secundarios | comprobado |
| Niño cabeza | `BC/player/head/child/p_child_head_01_m/p_child_head_01_m.mmb` | 36 | solo cuello, hombros, cabeza | comprobado |
| Bebé 3ª | `BC/player/body/infant/p_infant_body_01/p_infant_body_01.mmb` (v0x0f) | 400 | `C_tail_01-15+End`, `C_hair_01-16+End`; 247 secundarios | comprobado |
| Bebé 3ª NPC | `BC/npc/rnf/infant/body/rnf_infant_body_01.mmb` | 401 | mismos nombres que el del jugador (+1 nodo) | comprobado |
| Bebé 1ª | `BC/player/body/infant/p_infant_body_01/p_infant_body_01_fp.mmb` | 225 | sin cola ni pelo; 154 secundarios | comprobado |
| Adulto (ref.) | `rnf_body_01_m.mmb` 424 / fp 211 | | hair 24, tail 16 | `jugador-esqueletos.md` |

El esqueleto 3ª del niño es el del NPC niño (`rnf_child_character_01` usa el mismo `.mmb` y el mismo reflex del jugador niño).

## 3. Animación, reflex, solver, ragdoll
| Elemento | Ruta | Estado |
|---|---|---|
| AnimSys 3ª niño (14 KB) | `blue/animation/player_third_person_child_animsystem.manimsys` (+ `baked_animsys/.../*.manimsysbin`) | comprobado |
| Dentro del animsys niño | `Player_Third_Person_Child_Skeleton_Master.anim`, `BA/third_person_child/Player_Third_Person_Child_{Ragdoll.mragdoll,Solver_Rig.biksolver}`, 3 `partialragdollprofile` (`full_dynamic`, `kuru_full_ragdoll`, `kuru_motors`), `Player_UnevenTerrain_Bionik.manimsubsys`, nodos `ragdoll_*` incl. `ragdoll_C_tail_15` | comprobado (cadenas) |
| AnimSys 3ª bebé (12 KB) | `…/player_third_person_infant_animsystem.manimsys` | solo `Third_Person_Infant_Skeleton_Master.anim` y un nodo `Animation:Ragdoll` sin perfil; sin `.mragdoll`/`.biksolver` en cadenas; resto no comprobado |
| AnimSys 1ª niño / bebé (7,8 KB) | `…/player_first_person_{child,infant}.manimsys` | solo `First_Person_{Child,Infant}_Skeleton_Master.anim` |
| Reflex | `BA/{Third_Person_Child/Player_Third_Person_Child_Reflex,First_Person_Child/First_Person_Child_Reflex,Third_Person_Infant/Third_Person_Infant_Reflex,First_Person_Infant/First_Person_Infant_Reflex}.mreflex` | existen en assets; contenido no comprobado |
| Clips propios | 25 `.anim` con child/infant en el nombre (cinemáticas mq110/mq120) | comprobado (conteo) |

## 4. Conclusión (rig de jugador completo)
- Receta mínima del niño (comprobada en el grafo): esqueleto 3ª + esqueleto 1ª + AnimSys 3ª + AnimSys 1ª + Reflex 3ª + Reflex 1ª. Cabeza y pelo van en el grafo `gear` (`p_child_body_01`), no en el rig.
- Rig adulto además: cabeza con `.rlcdc`, cápsulas por postura, PBD de trenza/cola, `ClothCollisionCapsule`. El niño/bebé no los definen en su grafo.
- Cola: el esqueleto del niño (16+End) y del bebé (15+End) conserva `C_tail_*`; el ragdoll del niño nombra `ragdoll_C_tail_15`. PBD de cola: solo en cinemáticas (`navi_child_kuru_pbd_cinematic_default`); no comprobado fuera.
- Ragdoll de 142 huesos del adulto: el niño tiene su propio `.mragdoll` (nº de huesos no comprobado); el bebé no referencia ninguno; el RDA usa `Human_Ragdoll.mragdoll`.
- Selector del rig del jugador editable: sin evidencia de campo en datos (ver `jugador-rigs-alternativos-uso.md`).
