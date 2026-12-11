# Método: problema -> técnica

Ante un bloqueo parecido, aplica la misma idea antes de variar campos.

| Bloqueo | Error de enfoque | Qué lo resuelve |
|---|---|---|
| Un cambio de datos no se nota | Probar campo tras campo | Preguntar **quién decide** y bajar de capa (p. ej. el `.manimsysbin`, no el planificador) |
| «No carga, es imposible» | Generalizar desde un dato | **Comprobar en disco** qué existe (`kit find`, `kit get`); sustituir solo lo que falta |
| Formato binario «intocable» | Darlo por imposible | **Construir la herramienta** con ida y vuelta idéntica (`kit bv2`, `bv2.py`) |
| «¿Lo ves en la partida?» | Depender del usuario | **Verificarse solo lo medible**: log `[OVERRIDE]`, juego vivo N s, conteos; lo visual lo prueba el usuario (sin capturas) |
| Cierre a ~10 s tras cada prueba | Bisectar un mod válido | Falso cierre: relanzar justo tras cerrar mata el juego; `kit probar` espera 25 s |
| Cambiar una pieza no mejora | Copiar piezas sueltas | Copiar el **conjunto** coherente del objeto de referencia (`kit npc a b`) |
| El mod carga y el juego no cambia | Seguir variando datos | **Medir en el motor** con y sin el mod (`kit fn script`), partida cargada |
| El juego se cierra al arrancar | Revisar todo a mano | `kit probar <mod> --sin clave`; el último `[OVERRIDE]` del log es el archivo que rompe |
| No se sabe qué dato manda en memoria | Parchear muchos sitios | Comparar la memoria del objeto en los dos estados y escribir **un solo dato** en vivo |

## Mod o DLL (decidir antes de empezar)
- **Mod de datos** (`kit apply` / `probar`): valores, textos, tablas y definiciones que el juego lee tal cual:
  estadísticas, nombres, recetas, relaciones de facción, equipo de un NPC, hitbox. Se prueba reiniciando.
- **DLL** (`kit rt`): comportamiento del motor: zonas seguras, estado del jugador, getters nativos,
  valores vivos (munición, vida) y lo que mandan guiones BV2 sin escritor.
- **Señal para pasar a DLL:** el log muestra `[OVERRIDE]` y la conducta no cambia, o el dato se reescribe
  en ejecución. Si dos variantes de datos no lo cambian, no insistir.
- Mezclar vale: lo que es dato por mod, la conducta por DLL.

## Reglas
- Una observación no es una ley: antes de descartar, comprobar que el archivo existe, que el override
  carga y que el juego vive.
- Un «no funciona» es un dato: convertirlo en hipótesis y en la siguiente prueba.
- Un cambio = una hipótesis; probar de uno en uno. Si hay que preguntar al usuario, pedir tres
  observaciones fijas: movimiento, arma visible / de dónde sale el disparo, comportamiento.
- Medir en el menú da ceros: siempre con la partida cargada (60-90 s tras arrancar; entra sola).
- La historia de variantes la guarda git; dejar instalada la última que funciona.
- No barrer la memoria viva ni extraer en masa: índice (`kit indice`), volcado (`tools/exe.py`),
  extracción puntual (`kit get`).
- Un clip reescrito que hunde o cuelga: comparar con el original **conservando su estructura** (segmentos) antes de culpar al contenido; medir qué clip está activo antes de concluir (`jugador/rda-intentos-fallidos.md`).
- Antes de programar un extractor, buscar si ya existe para el juego, el motor o el formato.
- Trabajo largo e iterativo: agente con prompt completo (objetivo, estado, hechos, reglas, entrega).

## Verificación sin el usuario
- Imagen: no se usa; las pruebas visuales y de juego las hace el usuario (decisión suya). Técnica disponible
  si cambia: `PrintWindow(hwnd, dc, 2)` sobre la ventana de clase `AFOPClass`.
- Carga: `modloader_log.txt` con `[OVERRIDE]` de cada archivo del mod.
- Motor: conteos de Frida en `work/medir_resultado.txt` (ver `motor/exe.md`).
- Estabilidad: juego vivo más de 100 s con la partida cargada.
