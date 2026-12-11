# Herramientas de animación del RDA

Ejecutar con `python -I tools/<x>.py`; sin `kit`. Documentan formatos y mecanismos enlazados.

| Herramienta | Qué hace | Doc |
|---|---|---|
| `mab.py` | Lector de `.mab` y `.skeleton` LKS (`info`, `barrido`) | `formatos/mab.md` |
| `dunia_retarget.py` | Retarget Dunia -> Snowdrop (`prueba`, `fuente`) | `jugador/rda-retarget-dunia.md` |
| `rda_pelvis_fk.py` | Altura de `C_pelvis` por FK de las piernas | `jugador/rda-retarget-dunia.md` |
| `acl13.py`, `acl13_chequeo.py` | `decode`, `encode_raw`; chequeo de coherencia | `formatos/acl13.md` |
| `acl13_trans.py` | Transcodificador que conserva segmentos | `formatos/acl13-reescritura.md` |
| `rda_trasplante.py` | Paquete `RDAC` con bloques reescritos (`--identidad`, `--reglas`, `--fuente-mab`) | `formatos/acl13.md` |
| `rda_bisec.py` | Paquetes P1/P2/P3 de locomoción | `formatos/acl13-reescritura.md` |
| `rda_poses.py`, `rda_portadores.py` | `rda_poses.bin` y `rda_portadores.bin/.idx` | `jugador/rda-dinamico.md` |
| `rda_dinamico.py`, `rda_dinamico_todos.py` | Pruebas del bloque dinámico (un clip, aleteo) | `jugador/rda-dinamico.md` |
| `sim/` (`servidor.py`, `medir.py`, `render.py`) | Simulador sin juego del motor: teclado, visor 3D, medidas y PNG | `jugador/rda-simulador.md` |

Registros de lo que no funcionó: `jugador/rda-intentos-fallidos.md`.
