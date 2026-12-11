# ACL 1.3 de los `.anim`: lectura y escritura completa

Cabecera y bloques: `docs/formatos/anim.md`. Código: `tools/acl13.py` (formato según el ACL público, licencia MIT;
bloque versión 5: +0 tamaño, +4 hash FNV-1a, +8 `0xAC10AC10`, +12 versión, +14 algoritmo, `ClipHeader` en +16).

## `decode(clip)`
Devuelve huesos, muestras, frecuencia, `rot[h][t]` (xyzw), `tra[h][t]` y el tipo de cada pista (`default`, `const`, `anim`).
- **Pistas de 18 bits (`br18`):** también consumen 6 B de rango de segmento. `rango18=True` es el valor por defecto;
  sin ello 466 de 1267 clips salían incoherentes frente a 202 legítimos.
- Comprobado contra el ACL 1.3.5 de referencia sin discrepancias. `tools/acl13_chequeo.py` mide la coherencia (norma xyz, saltos, pelvis) con y sin `rango18`.

## `encode_raw(clip, dec)`
Reescribe un clip con todas las pistas animadas en bruto.
| Decisión | Motivo |
|---|---|
| 1 segmento, `br18` | Formato simple; **hunde la locomoción**: `docs/formatos/acl13-reescritura.md` |
| Rangos de clip identidad `(0,0,0,1,1,1)` | El valor real = mínimo + extensión × muestra |
| Hash original conservado | El motor no lo comprueba |
| Clamp `|xyz|² <= 0.999998` | El motor reconstruye `w`; un valor mayor da NaN |

## Uso en el juego
La DLL cambia el puntero `obj+0x80` del clip por el bloque reescrito (`docs/jugador/rda-dinamico.md`). El tamaño del
bloque es libre; debe empezar alineado a 16 B respecto al inicio del archivo del paquete.

## ACL 1.3.5 oficial
- Los bloques nativos se leen con la librería oficial: `tools/acl_ref/refdec.cpp` (referencia para validar fuera del juego).
- `acl_compressor` 1.3.5 (`_descargas/acl`, compilar con `-DACL_USE_SJSON`) recomprime locomoción con error <= 0,22 grados.
- `acl13.decode` **no sirve** para bloques del compresor oficial: validarlos con `refdec`. Aceptación en el juego: sin probar.

## Estado
Decodificador y codificador propios validados solo sobre clips nativos y `encode_raw`. Filas: `docs/mapa/rda-animaciones.md`.
