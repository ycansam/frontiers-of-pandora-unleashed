# Animación del RDA: lo que no funciona

Cada fila es un dato descartado. Mecanismo vigente: `docs/jugador/rda-dinamico.md`, `docs/jugador/rda-animaciones.md`.

| Intento | Resultado y cómo se descartó |
|---|---|
| Trasplantar la traslación de la pelvis de clips RDA a contenedores Na'vi | Cuerpo bajo el suelo y cuelgue; se pasó a rotaciones solo y altura por FK (`tools/rda_pelvis_fk.py`) |
| Rellenar clips direccionales (`bw`, `bwd`, `h±90`) con el ciclo frontal | No hay clip RDA equivalente a los direccionales; rellenar con el ciclo frontal no sirve |
| Filtro `--frontal` de `tools/rda_trasplante.py` | Dejaba Na'vi clips que sí avanzan; mezcla de estilos |
| Paquete re-codificado con el `acl13.decode` antiguo (sin `rango18`) | 466 de 1267 clips incoherentes; se corrigió el decodificador (`docs/formatos/acl13.md`) |
| Re-codificar locomoción con `encode_raw` (1 segmento) | Personaje bajo el suelo y cuelgue; segmentos conservados lo evitan (`docs/formatos/acl13-reescritura.md`) |
| Pruebas de torsión por familia de clips | No concluyentes: huesos tapados por IK y capas (p. ej. `L_upperArm` con IK de mano) |
| Trasplantar rotaciones solo a 77-119 clips de reposo con el bloque ACL viejo | Sin efecto visible: el clip activo no era de esas familias |
| Piernas RDA en los portadores de idle mientras la locomoción sigue Na'vi | Las piernas «saltan»: mezcla de dos estilos de caminar |
| Bloque dinámico en un solo clip (`tppl_ar_st_idle_01`) | No se vio: no era el clip activo del jugador |
| Animsys RDA de NPC en el jugador | Sin salto, caída ni agachado (`docs/jugador/rda-animaciones.md`) |

## Reglas que salen de esto
- Medir qué clip está activo antes de concluir que una familia «no funciona».
- En locomoción re-codificada, conservar segmentos; la traslación de pelvis la manda el esqueleto Na'vi.
- Hueso tapado por IK o capas: la prueba por familia no es concluyente.
