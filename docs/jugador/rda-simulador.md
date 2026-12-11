# Simulador del jugador RDA (`tools/sim/`)

Ejecuta sin el juego el mismo C que la DLL: entrada (`rda_motor_pos.c`: matriz del personaje + teclas) y pose (`rda_motor_core.c`, `rda_motor_ik.c`).

| Uso | Comando |
|---|---|
| Jugar con teclado | `python -I tools/sim/servidor.py` y abrir `/jugar` |
| Partida y simulador lado a lado, mismas teclas e instante | `/comparar` (botón grabar) |
| Batería de acciones (cada tecla, cambios, apuntar, salto, azar) | `python -I tools/sim/teclado.py [filtro]` |
| Comparación con el original Dunia | `python -I tools/sim/medir.py`, visor en `/` |

El servidor tiene abierto `work/sim/nucleo_vivo.exe`: párelo antes de recompilar el núcleo.

## Cápsula (medida en la traza real de la partida)
| Acción | m/s |
|---|---|
| Alt (andar) | 1,45 |
| W | 5,3 |
| Lados y atrás | 4,8 |
| W + Mayús | ~9,5 |

Arranca y frena al 90 % en ~0,15 s (`capsula.py`).

## Fidelidad: qué no reproduce
- Dibuja los 290 huesos del `.mmb`; los clips del juego llevan 151. Torsión, auxiliares y anular/base del pulgar son supuestos.
- Que el juego lea `vh_master.anim` para anular y base del pulgar no está comprobado (casilla en `/jugar`).
- Sin terreno ni capas del animsys (`Human_Reflex`).

## Rumbo de las piernas
La marcha usa un solo clip de dirección (0, ±90, 180) y la pelvis gira el resto hasta el rumbo real, con el pecho repuesto; cambia de clip al apartarse más de 55°.

## Patinaje pendiente en marcha estable (m/s del pie de apoyo)
Adelante andando 0,08; resto de direcciones andando 0,4–0,9; corriendo ~0,9, y atrás 2,0.

## Arma y giro
- F6 guarda o saca el arma (`G` en el simulador); apuntar o disparar la saca. Guardada: familia `nowep` completa de Avatar: The Game y fusil a la espalda.
- El arma se da por enfundada cuando FOP gira el cuerpo más de 100°; además F6, y apuntar o disparar la sacan.
- Ctrl o C alternan agachado (no hay clips: cadera 34 cm abajo, tronco inclinado, pies quietos por IK); Mayús y salto levantan.
- El paso de giro pide 0,25 s girando seguido; mientras se gira es una sola animación.

## Cuerpo dibujado frente a la matriz
Con el arma guardada FOP retrocede ~1 s y da la vuelta al modelo sin girar la matriz del personaje.
Transformadas vivas en `*(*(*(P+0x1b8)+0x910)+0x1a58)`: cabeza `+0x1990`, pecho `+0x16f0`, cadera `+0x1840`.
El motor lee el yaw de la cabeza (de frente no pasa de ~26°) y calcula el rumbo de las piernas respecto a ella;
va en los bits 16-31 de las teclas grabadas, así que el simulador lo repite.

## En el aire
- Entra con espacio y subida, o cayendo a más de 4,5 m/s y acelerando. Sale al dejar de caer: correr cuesta abajo (1–2 m/s constantes) es suelo.
- La animación de caída libre (brazos en alto) solo tras 1,1 s en el aire.

## Entrada grabada
La DLL añade a `work/rda_entrada.rde.cap2` matriz, teclas, `dt` y hora de cada lectura (juego en primer plano, tope 60 MB).

## No funciona
| Intento | Resultado |
|---|---|
| Buscar la pose final en memoria por traslaciones o por las rotaciones escritas (`rda_pose_buscar.py`, `rda_pose_rot.py`) | Solo coincidencias sueltas, ningún bloque de esqueleto |
| Giro del cuerpo = cadera viva menos cadera escrita | Ruido de hasta 83° corriendo de frente |
| Salir del aire solo con velocidad vertical casi nula | En pendiente nunca llega: el personaje corre con los brazos en alto |
| Probar solo en el suelo plano del simulador | No salen los fallos de pendiente ni de ratón: comparar con una grabación (`/comparar`) |
| Piernas `medwep` primero para retroceder | Patina menos (atrás 0,11 andando) pero gira las caderas 74° |
| Quitar o acelerar los clips de arranque y parada | Patinaje en transiciones casi igual (1,75–2,05) |
