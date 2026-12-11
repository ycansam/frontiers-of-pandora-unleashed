# Actualización del juego: qué se rompe y cómo reubicar

Una actualización de Steam cambia `afop.exe` aunque la versión siga diciendo 1.0.2.2: el código se desplaza (±0x20 en la de diciembre de 2026)
y todas las direcciones de la DLL y de `runtime/patches.json` dejan de valer. Síntomas: parches que no se aplican nunca («intento» sin fin
en `afopkit_log.txt`) y cierre al cambiar el tipo de personaje.

## Reubicar
1. `python -I tools\kit.py rt uninstall` (guardar antes la sección `[rda]` de `afopkit.ini`: se borra).
2. Abrir el juego sin la DLL y cargar la partida.
3. `python -I tools\reubicar.py volcar`, `buscar` y `aplicar` (compara con `work/afop_mem.bin`, el volcado de la versión anterior).
4. Comprobar a mano las filas con pocos votos o empate: gana la que conserve más bytes iguales desde el principio de la función.
5. **Revisar los parches que escriben una dirección** (no código): `tipo6_tabla` escribe un RVA absoluto y hay que recalcularlo.
6. Reinstalar la DLL, restaurar `[rda]` y sustituir `work/afop_mem.bin` por el volcado nuevo (y `BASE` en `tools/exe.py`).

Las direcciones de datos (`0x98adbb8`, `0x8de3ae8`) y la vtable del personaje (`0x6193a80`) no se movieron.
Las direcciones citadas en otros documentos de este repo son las anteriores a la actualización salvo que se diga otra cosa.
