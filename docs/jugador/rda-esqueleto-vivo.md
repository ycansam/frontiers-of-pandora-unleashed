# Esqueleto que dibuja FOP (jugador RDA)

Es la referencia de verdad: lo que el simulador o la DLL calculan se compara contra esto.

## Dónde está
| Dato | Ruta desde el personaje `P` | Formato |
|---|---|---|
| 290 huesos (orden de la malla humana) | `*(P+1b8,910,898,818,48)+65b0` | matrices 4x4 de 64 B; X/Z con origen de sector, Y de mundo |
| Cabeza, pecho, cadera sueltos | `*(P+1b8,910,1a58)+1990 / 16f0 / 1840` | matriz 4x4 de mundo |
| Pose que escribe la DLL | memoria compartida `Local\rda_pose` | ver `rda_motor.c` |
| Tabla de clips cargados | `afop.exe+8de3ae8` | `tools/rda_clips_tabla.py`; hash = SuperFastHash(ruta) en `clip+0c` |

## Herramientas (solo leen)
| Comando | Qué hace |
|---|---|
| `python -I tools/rda_fop_grabar.py 60` | Graba esqueleto, pose escrita y teclas mientras se juega; % del tiempo que FOP obedece |
| `python -I tools/rda_fop_analisis.py` | Desvío por hueso y tramos sin obedecer |

## Qué hace FOP con la pose escrita
- Cuando suena un clip cambiado, columna, brazos, muñecas y cuello salen igual (<6°), con ~40 ms de retraso.
- `fingerThumb_01` la toma como hija de la **mano** (el Na'vi no tiene `ThumbBase`): la DLL escribe `base*q`.
- Anular: los clips Na'vi no tienen sus pistas; queda en el reposo de la malla.
- Piernas: mediana 2–9°, con picos de 30–48° (en parado y en pendiente).

## Reposo sin arma
El animsys del jugador usa `navi_un_st_cas_idle_01.anim`, compartido con los aldeanos. La DLL redirige solo el nodo del
jugador (`{vtable +5bdfa40, clip}` en `*(P+d8,4c8,f28)`, nodos de 96 B) a un clip con la pose del motor.
Un reposo que ya está sonando conserva su referencia hasta que vuelve a entrar.

## Paquete de clips
`gen_rda_animsys.py` solo toma los que empiezan por `tpp`: de los 1328 del animsys quedan 34 fuera (reposo y colas
`navi_un_*`, `fpp_*`, `pdp_*`, interacciones). 39 clips de reposo del paquete no llegan a cargarse en memoria.
La búsqueda de clips del motor distingue mayúsculas: el reposo de pie está registrado como `TPP_ST_Idle_01.anim`
(`REGISTRADOS` en `tools/gen_rda_animsys.py`). El nodo del reposo compartido no está en todas las sesiones.

## No funciona
| Intento | Resultado |
|---|---|
| Buscar la pose por longitudes de hueso o rotaciones locales | No está en memoria así: está en matrices de mundo |
| Sobrescribir `navi_un_st_cas_idle_01` | Lo comparten los aldeanos |
| Medir la obediencia con la pose congelada y el juego en reposo sin arma | FOP no lee los clips: no mide nada |
