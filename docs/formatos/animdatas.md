# `animDatas` del animsys (BV2)

Cada clip del animsys lleva una estructura `animDatas` en la cola del `.manimsysbin` (1294 en el animsys del jugador). 24 claves seguidas de 24 valores.

| tok | clave | Contenido |
|---|---|---|
| 0 | `animation` | cadena: payload = v>>2 con (payload&7)==6; índice global de la tabla de cadenas = payload>>3 (el clip) |
| 1-4 | `AnchorBlendTime*`, `AnchorStartTime*` | 0 / 0,42 |
| 5-8 | `IsMirror`, `IsOverrideAnimLength`, `IsRetarget`, `IsSteppedSampling` | booleanos (`2c` falso, `1c` verdadero) |
| 9-10, 13, 20 | `RetargetScale`, `anchorTransl`, `direction`, `myAnchorRot` | referencias compartidas de 2 B |
| **11, 12** | `animLength`, `currAnimLength` | segundos; son la duración del `.anim` original |
| **14** | `distance` | desplazamiento horizontal de la pelvis del clip (m) |
| 15, 19, 23 | `endCyclePos`, `loopStartCyclePos`, `startCyclePos` | ciclo normalizado |
| **22** | `speed` | `distance / animLength` |

## Valores
- `03` + u32 LE: float positivo. Decodificar `bits = rotr32(v,2) - 0x10000000` (válido si `v&3==1`); codificar `v = rotl32(bits+0x10000000, 2)`. Los negativos no están cubiertos.
- `04` = 0 (1 B). Resto: entero LE de 1/2/4/8 B según los 2 bits bajos del primer byte.
- Cambiar un float por otro no mueve ids; cambiar el tamaño de un token sí puede romper listas de longitud sin descifrar: no se cambia.

## Comprobado
Sobre el animsys original, `animLength` coincide con la duración del clip en 1257/1257 entradas y `distance`/`speed` con la medida de la pelvis (mediana 1,000). `tools/rda_animdatas.py verificar` repite la prueba; `parchear` ajusta duración, distancia, velocidad y ciclos cuando se sustituyen clips (variante sin clips humanizados).
