# CLAUDE.md — avatar-fop-mod

Modding de *Avatar: Frontiers of Pandora* (un jugador). Uso: `README.md`; índice: `docs/README.md`; estado y pendientes: `docs/estado.md`.

## Documentación obligatoria
- Documenta **lo que hay en el juego** (qué es, cómo funciona, estado vigente), no lo que se hizo.
  Solo hechos reales y comprobados; sin crónica ni versiones.
- Cada elemento descubierto o modificado: su fila en `docs/mapa/` (qué es, ruta, formato, qué controla,
  qué se puede cambiar, estado) y el mecanismo en el archivo de su tema, en el mismo cambio.
- Un archivo = un tema del sistema del juego, no un episodio. Un intento fallido solo se conserva como
  fila «No funciona» o como regla en `docs/metodo.md`.
- Vale para los dos juegos (Avatar: The Game en `docs/juegos/`).
- Ningún `.md` pasa de ~60 líneas ni ~6 KB; sin líneas enormes. Si crece, se divide por subtema en su
  carpeta y se añade su línea a `docs/README.md`.
- Tras tocar la documentación: `python -I tools\check_docs.py` (enlaces y tamaños).

## Proactividad
- Si algo no funciona, **busca tú cómo**: datos, exe, memoria, comandos. No lo des por imposible.
- No pidas pruebas al usuario si se puede medir: `kit probar`, conteos de Frida, log `[OVERRIDE]`.
  **No hagas capturas de pantalla** para comprobar: las pruebas visuales y de juego las hace el usuario;
  al entregar, dile exactamente qué observar y qué hipótesis descarta.
- Un «no funciona» es un dato: hipótesis y siguiente prueba. Si piden algo grande, investiga y avanza.

## Reglas
- **No tocar `afop.exe` en disco.** Lógica nativa: probar con `kit rt script`, registrar con `kit rt add`.
- **Solo un jugador.**
- **Mallas, texturas y animaciones: `blue/`.** Sin DLC3 faltan sus mallas y texturas; sus datos, animsys y
  clips sí cargan.
- **Referencias de NPC: soldados base, nunca jefes ni élites** (vida, atributos, armadura, aturdimiento,
  puntería, daño). Del Ash solo lo que no tiene equivalente base (árbol, animsys, arco).
- **Mods inútiles:** sin efecto o que rompe el juego -> `python -I tools\kit.py mark <mod> inutil "motivo"`
  y desinstalar; `kit prune` los borra.
- **Mod o DLL:** datos que el juego lee tal cual -> mod; conducta del motor, estado del jugador y valores
  vivos -> DLL. `[OVERRIDE]` en el log y el juego no cambia tras dos variantes -> DLL.
- **Exe:** analiza el volcado con `python -I tools\exe.py`; no barras la memoria viva.
- **Frida:** hooks de conteo y escrituras sí; Stalker no (cierra el juego). Medir con la partida cargada.
- **Lo extraído está indexado:** antes de extraer o barrer, `kit indice buscar`; tras extraer en masa,
  `kit indice build`.
- Toda función de la ventana existe como comando y viceversa (`python -I tools\kit.py -h`).
- No compartir ni subir `work/key.txt`. No versionar archivos del juego.
- Código de terceros: en `_descargas/`, con barrido de seguridad antes de usarlo.
- No editar `runtime/historial.md` (lo escribe el kit). Registro del kit: `work/kit_log.txt`.

## Si vas a hacer X, lee Y
| Tarea | Leer |
|---|---|
| Empezar o retomar | `docs/estado.md` |
| Algo no responde; decidir mod o DLL | `docs/metodo.md` |
| Buscar qué archivo controla algo | `docs/mapa/datos.md`, `docs/mapa/npc.md`, `docs/mapa/memoria.md` |
| Cambiar la conducta o el combate de un NPC | `docs/npc/acciones.md` |
| Animación, arma visible o postura de un NPC | `docs/npc/animaciones.md` |
| Arco, flecha y campos de un arquero (ficha Ash) | `docs/combate/arquero-ash.md` |
| Puntería de un NPC | `docs/combate/punteria.md` |
| Daño, vida, armadura y muerte de un NPC | `docs/combate/dano-y-vida.md` |
| Bandos y hostilidad | `docs/npc/facciones.md` |
| Crear, clonar o convertir un NPC; cierre al cargar | `docs/npc/datos.md` |
| Tocar el mod `navi_hostiles` | `docs/mods/navi-hostiles.md` |
| Zonas seguras | `docs/jugador/zona-segura.md` |
| Armas o munición del jugador | `docs/jugador/armas-y-municion.md` |
| Vida o modo dios | `docs/jugador/vida.md` |
| Analizar el exe o medir con Frida | `docs/motor/exe.md` |
| Crear o instalar un parche de memoria | `docs/motor/parches-memoria.md` |
| Consola, trampas, atajos | `docs/motor/consola-y-atajos.md` |
| Extraer assets, clave, modloader, override | `docs/formatos/paquetes.md` |
| Editar Juice, binjuice o capas | `docs/formatos/juice.md` |
| Leer o parchear un BV2 | `docs/formatos/bv2.md` |
| Textos visibles y otros binarios | `docs/formatos/otros.md` |
| Comandos del kit, índice, entorno | `docs/herramientas/kit.md` |
| Escribir un `mod.json`, `kit probar` | `docs/herramientas/mods.md` |
| Avatar: The Game | `docs/juegos/avatar-the-game.md` |
