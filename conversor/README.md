# Conversor de animaciones Avatar: The Game -> Snowdrop

Escrito aparte de `tools/`. Comandos: `python -I conversor/convertir.py` (sin argumentos muestra la ayuda).

| Archivo | Qué hace |
|---|---|
| `convertir.py` | Orden de línea de comandos |
| `config/huesos.py` | Correspondencia de huesos |
| `lectura/esqueleto.py`, `lectura/mab.py` | `.skeleton`, `.mmb`, `.mab` |
| `lectura/movimientos.py` | `movemgrnamed.bin`: variables, nombres de estado, animaciones y las 1120 condiciones (anidamiento sin descifrar) |
| `retarget/algebra.py`, `retarget/conversor.py` | Conversión de rotaciones y traslaciones |
| `verificacion/exactitud.py` | Error de posición y de dirección frente al original |

## Estado
- Convierte rotaciones y proporciones de los `.mab` del soldado; salida `.npz` por clip.
- Mezcla piernas y torso y construye el paquete; falta comprobarlo en pantalla.
- El `.mab` no aporta el avance del cuerpo (sus traslaciones no se leen).

## Meterlo en el juego
| Archivo | Que hace |
|---|---|
| `entrega/paquete.py` | recetas JSON (clip del juego <- `.mab` inferior y superior) -> paquete RDAC para la DLL |
| `verificacion/paquete.py` | relee el paquete y compara piernas y brazos con la pose Dunia |
| `recetas/correr.json` | trote y esprint hacia delante |

`python -I conversor/entrega/paquete.py conversor/recetas/correr.json work/rda_conversor_correr.bin`; en el juego: `[rda] clips_humanos=<paquete>` y `tools/rda.py aplicar`.
Medido en correr.json: piernas hasta 1,9 grados, brazos hasta 0,6. Sin probar en pantalla.
