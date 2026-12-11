# Mapa: animaciones Dunia del RDA y su paso a Snowdrop

Rutas desde la raíz del proyecto. Mecanismo: `docs/jugador/rda-dinamico.md`, `docs/jugador/rda-retarget-dunia.md`.

| Elemento | Ruta / patrón | Formato | Qué controla | Se puede cambiar | Estado |
|---|---|---|---|---|---|
| Animaciones RDA de Avatar: The Game | `work/avatar_pak/data/animations/corporation/` (994 `.mab`) | `.mab` Dunia | Poses del soldado RDA original (locomoción, apuntar, reposo) | Solo lectura (`tools/mab.py`); sin traslaciones | 993/994 leen |
| Esqueleto LKS | `work/avatar_pak/data/graphics/av_characters/corp/original_template/pelvis_ref.skeleton` | `.skeleton` | 93 huesos Dunia (`Pelvis`, `Spine`…) | Solo lectura | leído |
| Retarget | `tools/dunia_retarget.py` | Python | Rotaciones Dunia -> `hmn_body_01_m` | Mapa de nombres y rellenos | autoprueba 0,0000 ° |
| Decodificador ACL | `tools/acl13.py` | Python | Lee pistas de los `.anim` (`rango18=True`) | — | validado (ACL 1.3.5) |
| Codificador crudo | `tools/acl13.py` `encode_raw` | Python | 1 segmento, `br18`, rango identidad | Valen idle; **no locomoción** | parcial |
| Transcodificador | `tools/acl13_trans.py` | Python | Conserva segmentos; identidad en 1267 clips | Pistas a bruto o const | validado |
| Paquete V1 de clips | `work/rda_clips_humanos.bin` | `RDAC` | Bloque ACL que la DLL pone en `obj+0x80` | Regenerar con `tools/gen_rda_animsys.py` | en uso |
| Paquete de locomoción | `work/rda_bis_loco_seg.bin` | `RDAC` | Locomoción reescrita con segmentos conservados | `tools/rda_bisec.py` | sin hundimiento |
| Flujos de pose | `work/rda_poses.bin` | `RDPS` | Cuaternión por hueso y fotograma de reposo, apuntar y fidget | `tools/rda_poses.py` | pose de quieto correcta |
| Portadores | `work/rda_portadores.bin` + `.idx` | `RDAC` + `RDPY` | Clips con pistas const reescritas por la DLL | `tools/rda_portadores.py` | en uso |
| Prueba de aleteo | `work/rda_dinamico_todos.bin` + `.idx` | `RDAC` + `RDYN` | Constantes de 4 huesos escritas por fotograma | `tools/rda_dinamico_todos.py` | prueba |
| DLL, bloque dinámico | `runtime/dll/rda_dyn.c`, `afopkit.c` | C | Escribe las constantes; claves `[rda] poses=`, `portadores_idx=`, `dinamico_idx=` | Ini | activa |
| Locomoción RDA por velocidad | — | — | `MovementSpeed` en `tb+0x98` | — | pendiente |
| Salto y agachado RDA | — | — | Sin equivalente Dunia usado | — | pendiente |
| Luces del jugador RDA (linterna, aura naranja) | grafo `rda_jugador_gunner1` | mgraphobject | Relleno `Filler`, cono, destello, disco emisivo | Apagar o sustituir cada pieza (`../jugador/rda-luces.md`) | aura quitada (`Filler`) |
