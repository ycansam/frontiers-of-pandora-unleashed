# CLAUDE.md — avatar-fop-mod

## Documentación obligatoria
- Documenta **lo que hay en el juego**, no lo que se hace.
- Cada vez que modifiques, extraigas o descubras algo, añade o corrige su fila en `docs/mapa-del-juego.md` en el mismo cambio.
- Una fila por elemento: qué es, ruta, formato, qué controla, qué se puede cambiar, estado.
- Directo y claro. Sin explicaciones ni historia.
- Vale para los **dos juegos**: Frontiers (`docs/mapa-del-juego.md`) y Avatar: The Game (`docs/avatar-the-game.md`). Cada desempaquetado o descubrimiento del otro juego se documenta igual.
- Documenta solo si es necesario: un descubrimiento real (formato, mecanismo, límite, error resuelto). Nada de crónica de lo que se hizo.
- Hallazgos técnicos: una línea en el archivo de su tema dentro de `docs/hallazgos/` (`docs/hallazgos.md` es solo el índice), con qué es y cómo usarlo.
- **Documentos cortos:** ningún `.md` pasa de ~60 líneas ni ~6 KB. Al acercarse al límite, divídelo por tema en una subcarpeta (`docs/<nombre>/<tema>.md`), deja el original como índice de enlaces de una línea y apunta el nuevo archivo en el Índice de este CLAUDE.md. Hecho en `hallazgos`; aplícalo igual a `mapa-del-juego.md` y al resto.
- Los archivos de datos con líneas enormes también cuentan: una entrada de hallazgo larga se parte en varias líneas o en un archivo propio.

## Proactividad
- Si algo no funciona (atajos, consola, menú de desarrollo, un cambio que no se nota), **busca tú cómo activarlo**: analiza el binario o la memoria, los datos y los comandos. No lo des por imposible ni dejes la solución en manos de pruebas del usuario.
- Pide una prueba al usuario solo cuando no haya forma de comprobarlo desde aquí, y di qué hipótesis descarta.
- Un "no funciona" es un dato: cámbialo por una hipótesis y la siguiente prueba, hasta lograrlo o demostrar por qué es imposible.

## Mods inútiles
- Si deduces o compruebas que un mod no funciona (sin efecto, o rompe el juego), **márcalo como inútil**: `python -I tools\kit.py mark <mod> inutil "motivo"`. No lo dejes instalado.
- Los marcados se eliminan después con `kit prune` (pide confirmación). Un mod "inútil" que solo es una prueba fallida también cuenta.
- Al descartar una hipótesis, apunta el motivo en `docs/hallazgos.md` si aporta algo.

## Índice
- Estructura y uso: `README.md`
- Tabla del juego: `docs/mapa-del-juego.md`
- Lectura de paquetes y modloader: `docs/galanthus.md`
- Hallazgos y mecanismos (índice): `docs/hallazgos.md` → `docs/hallazgos/`: `datos-y-formatos.md`, `herramientas.md`, `consola-y-atajos.md`, `npcs-y-facciones.md`, `navi-hostiles.md`, `jugador.md`, `zona-segura.md`, `municion.md`
- Avatar: The Game (desempaquetado y tabla): `docs/avatar-the-game.md`
- Parches de memoria del exe (lógica nativa que los datos no alcanzan): sección «Parches de memoria» del `README.md`; catálogo `runtime/patches.json`; historial automático `runtime/historial.md`; método de análisis en vivo en `docs/hallazgos/zona-segura.md`.

## Tablas de lo extraído (no volver a extraer ni barrer a mano)
- Todo lo extraído (`work/originals`) está indexado en `work/indice.db` (SQLite, búsqueda de texto completo, incremental). **Antes de extraer o recorrer archivos, consulta la tabla:** `python -I tools\kit.py indice buscar <palabra> [palabra2] [--ext .mnpc] [--ctx]`, `indice contar`, `indice stats`. Termina un término en `*` para prefijo.
- **Cada vez que extraigas algo nuevo** (un barrido, un `kit get`, un script con el extractor), **actualiza el índice**: `python -I tools\kit.py indice build` (solo indexa lo nuevo; `--rehacer` reconstruye). `kit get` ya indexa el archivo que extrae; los barridos masivos requieren `indice build` al terminar.
- Para datos con estructura propia (p. ej. tablas de capas, facciones, NPC) crea tablas SQLite en `work/` con comando de consola, no listas sueltas en el chat. Documenta la tabla en `docs/hallazgos/herramientas.md`.

## Cuando un NPC no hace lo que debe (método que funcionó con los Na'vi hostiles)
- Compara con uno que sí lo hace: `python -I tools\kit.py npc <npc_que_falla> <npc_que_funciona>` da los campos efectivos (herencia resuelta) y la tabla de diferencias; copia **todo** el conjunto, no piezas sueltas (comportamiento + animación + módulos `.mbehaviormodules` + personalidad + amenaza + foco + arma con su `include`).
- Comprueba en el motor si el cambio llega: registrador de Frida con hooks de conteo, con y sin el mod, **con la partida cargada** (en el menú todo da cero). Ver `docs/hallazgos/navi-hostiles.md`.
- Un cierre del juego al arrancar: `kit probar <mod> --sin clave`; casi siempre es un `include` duplicado o ausente, o un `replace_token` que renombra una definición.

## Mod o DLL: cuál usar (decidir antes de empezar)
- **Mod (datos, `kit apply`/`probar`)**: valores, textos, tablas y definiciones que el juego lee tal cual de los archivos: estadísticas, nombres, recetas, relaciones de facción, equipo de un NPC (con el `include` de su archivo), hitbox/objetivo. Se prueba reiniciando.
- **DLL (`kit rt`, parche en memoria)**: **comportamiento del motor**: zonas seguras, IA y árbol de comportamiento (hostilidad, ataque, percepción), estado del jugador, funciones y getters nativos, valores vivos (munición, inventario, vida) y todo lo que mandan guiones BV2 sin escritor.
- **Señal para pasar a DLL**: el log del modloader muestra `[OVERRIDE]` del archivo y aun así el juego no cambia de conducta, o el dato se reescribe en ejecución. Si dos variantes de datos no lo cambian, **no insistas: DLL**. Para IA, zonas y estado del jugador ve a la DLL desde el principio.
- Mezclar vale: lo que es dato (facción, hitbox) por mod; la conducta por DLL. Un fallo al cargar un mod: `kit probar <mod> --sin clave` localiza la operación.
- Antes de buscar a mano en el exe, usa `tools/exe.py`.

## Reglas
- Lógica nativa del juego: no tocar `afop.exe` en disco. Probar en vivo con `kit rt script <parche>` (Frida/REA), registrar el parche con `kit rt add`, y documentarlo (hallazgos + mapa).
- Análisis del exe: usa `python -I tools\exe.py` (str, to, fn, dis, vt, hex) sobre el volcado; no barras la memoria viva con Frida (lento, bloquea el juego). Frida solo para confirmar una función concreta.
- Frida: hooks de conteo y escrituras de datos sí; Stalker no (cierra el juego).
- Toda función de la ventana del kit debe existir también como comando de consola (y viceversa). Usa la consola: `python -I tools\kit.py -h`.
- Solo un jugador.
- No compartir ni subir `work/key.txt`.
- Registro de la herramienta: `work/kit_log.txt`.
- Código de terceros: barrido de seguridad antes de usarlo, en `_descargas/`.
