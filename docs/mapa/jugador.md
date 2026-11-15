# Mapa: cuerpo, rig y animación del jugador

Una fila por elemento. `GO` = `blue/graph objects`. Mecanismo: `docs/jugador/modelo.md`. Huesos, clips y
formatos `.mmb` / `.anim`: `docs/mapa/jugador-rig.md`.

| Elemento | Ruta / patrón | Formato | Qué controla | Se puede cambiar | Estado |
|---|---|---|---|---|---|
| Rig del jugador | `GO/character/p_body_01_m_rig.mgraphobject` | BV2 | Esqueletos 3ª y 1ª persona, sus `prefab:AnimSys` y `prefab:Reflex`, cabeza, cápsulas por postura, trenza y cola (PBD). Vale para los dos sexos | Cadenas | extraído |
| Rig remoto | `GO/character/p_character_remote_01.mgraphobject` | BV2 | Mismo contenido que el rig; nadie lo referencia en lo extraído | Cadenas | visto |
| Rig de niño / bebé | `GO/character/p_child_character_01`, `p_infant_character_01` | BV2 | Jugador del prólogo (otro esqueleto, animsys y reflex) | Cadenas | visto |
| Generación visual | `GO/gear/player_visualgeneration_preview.mgraphobject` | BV2 | `filepath` -> rig + piezas de vista previa; lo usan secuencias y `navi_fake_player.mnpc` | Cadenas | visto |
| Cuerpo 3ª persona | `GO/gear/p_body_01_{m,f}.mgraphobject` | BV2 | Mallas `Body`, `Tailhair`, `KuruLowpoly`; piel, pintura, visibilidad en 3ª persona | Cadenas o archivo entero | extraído |
| Brazos 1ª persona | `GO/gear/p_body_01_fp_{m,f}.mgraphobject` | BV2 | Malla `Body_FP` (`p_body_01_fp_m.mmb`), sombreador `px_character_skin_player_arms` | Cadenas | extraído |
| Cabezas | `GO/gear/p_head_NN_{m,f}.mgraphobject` (01-10) | BV2 | Malla y rig facial; animsys `player_head_animsystem_01` | Cadenas | extraído |
| Pelo | `GO/gear/p_{res,rnf,tmp,vlt}_hair_NN[_hg,_lq].mgraphobject` | BV2 | Pelo y trenza | Cadenas | visto |
| Equipo del jugador | `GO/gear/g_{res,rnf,tmp,vlt,sar,utility,mtx…}_{torso,arm,waist,legs,head}_*` (438 mallas en `characterart/gear/player`) | BV2 | Piezas equipadas, mallas con huesos Na'vi | Cadenas | visto |
| Realización | `GO/playerrealization/player_realization_final.mgraphobject` | BV2 | Efectos, luces y audio del jugador; nombra los dos animsys | Cadenas | visto |
| Animsys 3ª persona | `baked_animsys/blue/animation/player_third_person_animsystem.manimsysbin` (11,7 MB) | BV2 cocinado | Estados del cuerpo; 4.334 cadenas, 1.329 clips | Cadenas o entero | extraído |
| Animsys 1ª persona | `…/player_first_person_animsystem.manimsysbin` (5,3 MB) | BV2 cocinado | Brazos y cámara; 593 clips `fpp_*` | Cadenas o entero | extraído |
| Animsys remoto / niño / bebé | `…/player_third_person_remote_animsystem`, `…_child_animsystem`, `player_first_person_child` | BV2 cocinado | Variantes del jugador | — | visto |
| Dependencias cocinadas | `…/*.mbakedaniminfo` | texto | Lista `filename` / `filesize` / `filetime` de lo que entró en el cocinado | — | visto |
| Reflex | `blue/baked/animation/rigs/player/{third_person,first_person}/*_reflex.mreflex` | binario | Huesos secundarios (`expand`, `driver`, `twist`) | Solo sustituir la ruta | visto |
| Solver IK | `…/rigs/player/third_person/player_bionik_solver_rig.biksolver`; 1ª: `player_first_person_rig.biksolver` | binario | IK del animsys | Ruta (cadena del animsys) | visto |
| Ragdoll | `…/rigs/player/third_person/player_third_person_ragdoll.mragdoll` + `blue/animation/player_third_person_ragdoll_*.partialragdollprofile` | binario | Ragdoll parcial, cola, trenza | Ruta | visto |
| Controlador | `blue/game system data/juice/controller/controllersettings.juice` | binjuice | `myStandHeight` 2.8 (y un segundo bloque 4.0), `myCrouchHeight` 1.6, `myCharacterRadius` 0.38, velocidades `my…MovementSpeedSettings` | Sí (mod `jugador_humano`) | probado |
| Hitbox del jugador | `blue/game system data/juice/agentcollision/playerhitboxstates.juice` | binjuice | Cajas de impacto (cabeza, torso, piernas) y alturas de vista/puntería de la IA por estado | Sí (vectores `x;y;z`) | carga probada |
| Hitbox de NPC | `…/agentcollision/npchitboxstates.juice` | binjuice | Lo mismo para humanos NPC (cabeza en Y 1,65; ojos 1,3) | Sí | visto |
| Cámaras de 3ª persona | `blue/gameplay/camerapreset/camerapresetsettings.juice` | binjuice | 119 `UnmountedThirdPersonCameraPreset`, 15 `GroundMount…`, 27 `FlyingMount…`: `myAnchorOffset`, `myCameraDistance` | Sí | carga probada |
| Ajustes de cámara | `blue/game system data/juice/camera/camera_settings.juice` | binjuice | Tipos de cámara y mezclas (`FirstPersonSetting`, umbrales) | Sí | visto |
| Ajustes de juego | `blue/game system data/juice/player/playergameplaysettings.juice` | binjuice | `mySimulatedThirdpersonCameraBoneOffset` (de pie y agachado) y miles de ajustes del jugador | Sí | visto |

## Equivalentes del soldado RDA (cuerpo humano)
| Elemento | Ruta | Qué es |
|---|---|---|
| Grafo de personaje | `GO/character/human_character_01.mgraphobject` | Hitboxes (`rda_human_hitboxes`), cabeza y compuesto de esqueleto |
| Compuesto de esqueleto | `blue/nodes/compounds/human_character_base_skeleton_01.mcompoundnode` | `prefab:Skeleton` (`hmn_body_01_m.mmb`), `prefab:Reflex` (`Human_Reflex`), `prefab:AnimSys` (`RDA_Soldier`) |
| Generación visual | `GO/gear/rda_soldier_d_m_npc.mgraphobject` | `filepath` -> `human_character_01` + `g_rda_tro_upperbody_02_m`, `g_rda_tro_lowerbody_02_m`, `g_rst_upperbody_01_*_m`, `hmn_hair_*`, `g_hmn_mask_04_forced` |
| Animsys | `baked_animsys/blue/animation/rda_animsystem.manimsysbin` (1,9 MB) | 533 clips `rda_*`; solver `human_bionik_solver_rig`, ragdoll `Human_Ragdoll.mragdoll` |
| Reflex | `blue/baked/Animation/Rigs/human/Human_Reflex.mreflex` | Huesos secundarios del humano |
| Mallas | `blue/baked/characterart/gear/npc/rda/trooper/{upperbody,lowerbody}/…_m.mmb`, `…/npc/human/head/female/hmn_head_01_f/hmn_head_01_f.{mmb,mdna}` (existe también `g_rda_tro_upperbody_02_f.mmb`, sin `Body_mesh`) | Torso: `Body_mesh`, `Vest_Mesh`, `Accesories`; piernas: `g_rda_tro_lowerbody_02`; pelo: `hmn_hair_04` |

## Medición
`modloader_log.txt` (carpeta del juego) registra **cada archivo que abre el juego**, no solo los `[OVERRIDE]`:
sirve para ver qué grafos, mallas, animsys y clips pide el jugador. Los grafos de equipo se abren todos al
arrancar (t≈17 s); el animsys y las mallas del jugador, al cargar la partida.
