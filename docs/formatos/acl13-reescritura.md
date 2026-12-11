# ACL 1.3: conservar segmentos y reescribir con seguridad

Código: `tools/acl13_trans.py` (`parse`, `build`, `a_raw`, `a_const`); biseccion: `tools/rda_bisec.py`.

## Transcodificador que conserva segmentos
- `parse(bloque)` -> `Disposicion` (segmentos, bit rates, rangos, relleno); `build(disp)` la vuelve a escribir.
- Identidad byte a byte en los 1267 clips `tpp*`.
- La tabla de inicios de segmento tiene `nseg + 1` entradas; la última es un centinela `0xFFFFFFFF`.
- `a_raw(disp, pistas, dec)` pasa pistas `(hueso, t)` a bruto (t 0 rotación, 1 traslación); `a_const` las fija a un valor.

## Locomoción: los segmentos importan
| Paquete (`tools/rda_bisec.py`) | Contenido | Resultado en juego |
|---|---|---|
| P1 `work/rda_bis_loco_raw.bin` | `encode_raw` (1 segmento) en clips de locomoción | Personaje bajo el suelo y juego colgado |
| P2 `work/rda_bis_loco_seg.bin` | pistas en bruto, **segmentos conservados** | Sin hundimiento |
| P3 `work/rda_bis_loco_raiz.bin` | como P2, pistas raíz copiadas bit a bit | Sin resultado registrado |

- Causa del cuelgue: un hilo recorre la rejilla espacial (`0x1da5780`) con una caja AABB no finita;
  `cvttss2si` devuelve `0x80000000`. Se da con locomoción re-codificada en 1 segmento.
- Los clips de reposo de 1 segmento sí funcionan reescritos con `encode_raw`.
- Los fallos de acceso `0x36f355c` y `0x1c75493` que muestra Frida son los manejadores esperados (`veh_nulo`),
  no la causa del cuelgue.

## Estado
Regla vigente: en locomoción, conservar segmentos. Fila: `docs/mapa/rda-animaciones.md`.
