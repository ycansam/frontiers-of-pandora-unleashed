# Formatos: clip `.anim` y esqueleto `.mmb`

Lector y escritor: `tools/animclip.py` (`parse`, `vec`, `set_vec`, `skeleton`). Probado con 1.358 clips
`tpp*` y 630 `fpp*` (versiones 17, 18 y 19): las traslaciones constantes leídas coinciden con el esqueleto.

## `.anim` (`*/baked/snowdrop/animation/*.anim`; el juego los abre como archivo y admite `[OVERRIDE]`)
| Bloque | Contenido |
|---|---|
| `ANIM` | u32 versión (17-19; 14 y el bindpose `hmn_body_01_m.anim` tienen otra estructura), float fps, float duración; u32 en +36 = nº de pistas |
| `TYPE` | 1 byte por pista |
| `PRNT`, `TRAI`, `ROTI`, `SCAI` | u16 por pista: padre e índices de traslación, rotación y escala (`0x8000` = constante, `0xffff` = sin pista) |
| Bloque de poses | u32 tamaño + **clip comprimido de ACL 1.x** (u32 tamaño, u32 hash, etiqueta `10 ac 10 ac`, u16 versión) |
| `NAME` | Nombres de hueso acabados en NUL, en orden de pista: **el clip se enlaza al esqueleto por nombre** |
| `PART` / `PTTP` | Segunda parte con su propio `TYPE…NAME` (títere del arma: `C_root`, `C_bowString`…) |
| `EVCH` | Ruta del `.manimevent` |

### Cabecera ACL (`ClipHeader`, a +20 del u32 de tamaño del bloque)
| Desplazamiento | Campo |
|---|---|
| +0 / +2 | u16 nº de huesos / nº de segmentos |
| +4..+9 | u8 formato de rotación (0 = cuaternión completo, 16 bytes; resto, 12), de traslación y de escala; u8 reducción de rango del clip (bit 0 rotación, 1 traslación, 2 escala) y de segmento; u8 `has_scale` |
| +12 / +16 | u32 nº de muestras / float frecuencia |
| +20.. | u16 × 6, relativos a la cabecera: índices de inicio de segmento, cabeceras de segmento, **bits de pistas por defecto**, **bits de pistas constantes**, **datos constantes**, **rangos del clip** |

- Bits: 2 por hueso (rotación, traslación; 3 con escala); bit `i` = palabra `i/32`, máscara `1 << (31 - i%32)`.
- Datos constantes: por hueso y en orden, rotación (12 bytes) y traslación (3 float) de las pistas constantes
  que no son «por defecto».
- Rangos: por hueso, mínimo y extensión (3 + 3 float) de cada pista animada. El valor real es
  `mínimo + extensión × muestra normalizada`: **multiplicar mínimo y extensión escala la pista entera**.
- El hash del bloque no se comprueba al cargar (clips reescritos cargan).

### Qué significa para el contenido
- Cada clip trae la traslación local de **todos** sus huesos (constante = longitud del hueso): un clip
  Na'vi lleva proporciones Na'vi y uno `rda_*`, humanas. Los `*_add_*` también son poses completas.
- Animadas casi siempre: `C_pelvis` (incluye el avance: hasta 13 m en un trote), `C_weaponMain`,
  `C_weaponAttachmentChest/World`, `L/R_weaponAttachmentHand`, `CameraMarker`.
- Se pueden cambiar en el sitio: valores constantes, rangos y nombres (misma longitud total de `NAME`).
  No se pueden añadir pistas ni cambiar rotaciones animadas (habría que recomprimir ACL).

## `.mmb` (cabecera y nodos; el resto, mallas, sin descifrar)
| Campo | Codificación |
|---|---|
| Magia | `MMB` + versión (`0x0f` humano, `0x10` brazos de 1ª persona, `0x11` Na'vi) |
| Cabecera | 3 × u32; el tercero = nº de nodos |
| Nodo | u16 longitud + nombre, matriz local 4×4 (float 13-15 = traslación), i16 padre (`ffff` = raíz) |
| Mallas | Nombres tras los nodos = `MeshName` de `prefab:MeshSkinned` (vacío = la primera) |

Las articulaciones de Na'vi y humano tienen rotación local identidad y la misma orientación de ejes (brazo
en −X, pierna en −Y): una rotación de un clip Na'vi vale tal cual en el esqueleto humano.
