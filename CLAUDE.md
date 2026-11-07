# CLAUDE.md — avatar-fop-mod

## Documentación obligatoria
- Documenta **lo que hay en el juego**, no lo que se hace.
- Cada vez que modifiques, extraigas o descubras algo, añade o corrige su fila en `docs/mapa-del-juego.md` en el mismo cambio.
- Una fila por elemento: qué es, ruta, formato, qué controla, qué se puede cambiar, estado.
- Directo y claro. Sin explicaciones ni historia.
- Vale para los **dos juegos**: Frontiers (`docs/mapa-del-juego.md`) y Avatar: The Game (`docs/avatar-the-game.md`). Cada desempaquetado o descubrimiento del otro juego se documenta igual.
- Documenta solo si es necesario: un descubrimiento real (formato, mecanismo, límite, error resuelto). Nada de crónica de lo que se hizo.
- Hallazgos técnicos: una línea en `docs/hallazgos.md`, con qué es y cómo usarlo.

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
- Hallazgos y mecanismos: `docs/hallazgos.md`
- Avatar: The Game (desempaquetado y tabla): `docs/avatar-the-game.md`

## Reglas
- Toda función de la ventana del kit debe existir también como comando de consola (y viceversa). Usa la consola: `python -I tools\kit.py -h`.
- Solo un jugador. No tocar los originales del juego; todo va por mods.
- No compartir ni subir `work/key.txt`.
- Registro de la herramienta: `work/kit_log.txt`.
- Código de terceros: barrido de seguridad antes de usarlo, en `_descargas/`.
