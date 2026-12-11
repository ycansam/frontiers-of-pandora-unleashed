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
  Las capturas de la ventana del juego (`tools/captura.ps1`, funciona en segundo plano) están permitidas para comprobar el aspecto;
  las pruebas de juego las hace el usuario: dile qué observar y qué hipótesis descarta.
- **El juego no se cierra ni se reinicia (regla obligatoria, todo el proyecto).** Todo cambio entra en vivo por DLL: `python -I tools/rda.py aplicar`
  (`rda_mod.dll`: código, parches, paquetes y `[rda]`). Si algo exige reiniciar, pídelo antes y espera. Lo que solo exista como mod de datos, llévalo a la DLL.
- **Logger de cuelgues siempre activo:** cada vez que el juego se inicie (yo o el usuario) en una sesión de desarrollo, `tools\colgado.py vigilar` (`colgado.bat`) debe estar abierto antes; si lo lanzo yo, lo arranco primero en segundo plano. Capturas en `work\colgado_*.txt`.
- **Frida para el jugador RDA:** engancha solo `tools/frida_vivo.js` (REA `start_frida_session` attach + `load_frida_script`); los registradores pesados bajan los fps (`docs/jugador/vivo.md`). Rutas con `/` y `File` en modo `'w'`.
- Un «no funciona» es un dato: hipótesis y siguiente prueba; si piden algo grande, investiga y avanza.

## Reglas
- **Solo un jugador. No tocar `afop.exe` en disco.** Lógica nativa: probar con `kit rt script`, registrar con `kit rt add`.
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
- No compartir `work/key.txt` ni versionar archivos del juego. Registro del kit: `work/kit_log.txt`.
- Código de terceros: en `_descargas/`, con barrido de seguridad. No editar `runtime/historial.md`.

## Si vas a hacer X, lee Y
| Tarea | Leer |
|---|---|
| Empezar o retomar | `docs/estado.md` |
| Algo no responde; decidir mod o DLL | `docs/metodo.md` |
| Buscar qué archivo controla algo | `docs/mapa/datos.md`, `docs/mapa/npc.md`, `docs/mapa/memoria.md` |
| Cambiar la conducta o el combate de un NPC | `docs/npc/acciones.md` |
| Animación del RDA con clips Dunia, ACL, poses dinámicas | `docs/jugador/rda-dinamico.md`, `docs/jugador/rda-retarget-dunia.md`, `docs/formatos/acl13.md`, `docs/jugador/rda-intentos-fallidos.md` |
| Animación, arma visible o postura de un NPC | `docs/npc/animaciones.md` |
| Arco, flecha y campos de un arquero (ficha Ash) | `docs/combate/arquero-ash.md` |
| Puntería de un NPC | `docs/combate/punteria.md` |
| Daño, vida, armadura y muerte de un NPC | `docs/combate/dano-y-vida.md` |
| Bandos y hostilidad; mod `navi_hostiles` | `docs/npc/facciones.md`, `docs/mods/navi-hostiles.md` |
| Crear, clonar o convertir un NPC; cierre al cargar | `docs/npc/datos.md` |
| Jugador como soldado RDA, cambio de tipo en vivo | `docs/jugador/tipo-rda.md`, `docs/jugador/rda-cara.md`, `docs/jugador/montaje.md`, `docs/jugador/vivo.md` |
| Zonas seguras, armas y munición, vida del jugador | `docs/jugador/zona-segura.md`, `docs/jugador/armas-y-municion.md`, `docs/jugador/vida.md` |
| Analizar el exe, Frida, parches de memoria, consola | `docs/motor/exe.md`, `docs/motor/parches-memoria.md`, `docs/motor/consola-y-atajos.md` |
| Extraer assets, clave, modloader, override | `docs/formatos/paquetes.md` |
| Juice, BV2, textos y otros binarios | `docs/formatos/juice.md`, `docs/formatos/bv2.md`, `docs/formatos/otros.md` |
| Comandos del kit, índice, `mod.json`, `kit probar` | `docs/herramientas/kit.md`, `docs/herramientas/mods.md` |
| Avatar: The Game | `docs/juegos/avatar-the-game.md` |
