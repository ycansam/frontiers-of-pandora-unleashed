# Documentación — índice

Un archivo = un tema, con su estado vigente, sin crónica. Límite ~60 líneas y ~6 KB (`python -I tools\check_docs.py`).

## General
- [estado.md](estado.md) — objetivos, qué está instalado y qué falta (todos los pendientes). Leer al empezar una sesión.
- [metodo.md](metodo.md) — problema -> técnica que lo resolvió; mod o DLL; cómo medir. Leer cuando algo no responde.
## Mapa del juego (tabla de elementos: ruta, formato, qué controla, estado)
- [mapa/datos.md](mapa/datos.md) — paquetes, objetos, textos, misiones, guiones, arte, audio.
- [mapa/npc.md](mapa/npc.md) — archivos de NPC, IA, facciones y animación.
- [mapa/jugador.md](mapa/jugador.md) — grafos, animsys, reflex y controlador del jugador; equivalentes del soldado RDA.
- [mapa/jugador-rig.md](mapa/jugador-rig.md) — esqueletos, huesos, longitudes y familias de clips (jugador y RDA).
- [mapa/jugador-modelo.md](mapa/jugador-modelo.md) — modelo visible del jugador: rig, cuerpo y 1ª persona; hijos: [cabeza-pelo](mapa/jugador-modelo-cabeza-pelo.md), [equipo](mapa/jugador-modelo-equipo.md), [carga](mapa/jugador-modelo-carga.md).
- [mapa/jugador-esqueletos.md](mapa/jugador-esqueletos.md) — familias de huesos rnf / humano / 1ª / RDA; hijo: [bind](mapa/jugador-esqueletos-bind.md) (matrices comunes).
- [mapa/jugador-rigs-alternativos.md](mapa/jugador-rigs-alternativos.md) — rigs de niño y bebé (esqueletos, animsys, reflex, ragdoll) y receta de un rig de jugador.
- [mapa/rda-animaciones.md](mapa/rda-animaciones.md) — animaciones Dunia del RDA: formatos y portadores.
- [mapa/memoria.md](mapa/memoria.md) — campos de objetos en memoria y funciones de `afop.exe`.
## NPC (mecanismos)
- [npc/acciones.md](npc/acciones.md) — comportamiento e IA: árbol, módulos, perfiles, qué hace que ataque.
- [npc/animaciones.md](npc/animaciones.md) — cadena de animación, sistemas, clips, arma y títere; cómo parchear.
- [npc/facciones.md](npc/facciones.md) — bandos, tabla de relaciones, facción del jugador.
- [npc/datos.md](npc/datos.md) — el `.mnpc`: bloques de campos, lista de verificación, reglas de carga, puestos.
## Combate de NPC
- [combate/punteria.md](combate/punteria.md) — perfiles de puntería y fallo propio del árbol.
- [combate/dano-y-vida.md](combate/dano-y-vida.md) — daño y alcance del arma; vida, armadura, aturdimiento, inmortalidad y muerte.
- [combate/arquero-ash.md](combate/arquero-ash.md) — ficha del arquero Ash: `.mnpc`, arco, flecha, árbol.
## Mods (recetas vigentes)
- [mods/navi-hostiles.md](mods/navi-hostiles.md) (Na'vi arqueros) · [mods/jugador-humano.md](mods/jugador-humano.md) (velocidad y cápsula de humano) — qué cambia cada campo.
## Jugador
- [jugador/tipo-rda.md](jugador/tipo-rda.md) — jugador RDA como tipo 6 intercambiable en vivo: receta, parches, grafos probados y límites.
- [jugador/rda-cara.md](jugador/rda-cara.md) — grafo `samson_gunner` como jugador RDA con cara humana; manejador de componentes nulos; grafos probados.
- [jugador/rda-animaciones.md](jugador/rda-animaciones.md) — animaciones del RDA en el animsys del Na'vi; medición.
- [Luces del jugador RDA](jugador/rda-luces.md) — aura naranja y sus piezas
- [jugador/rda-retarget-dunia.md](jugador/rda-retarget-dunia.md) — retarget de animaciones Dunia al esqueleto humano de Snowdrop.
- [jugador/rda-dinamico.md](jugador/rda-dinamico.md) — bloque ACL dinámico: la DLL reescribe poses RDA en vivo.
- [jugador/rda-simulador.md](jugador/rda-simulador.md) — simulador jugable del motor, cápsula y límites.
- [jugador/rda-esqueleto-vivo.md](jugador/rda-esqueleto-vivo.md) — el esqueleto que dibuja FOP, cómo grabarlo y qué cambia.
- [jugador/rda-intentos-fallidos.md](jugador/rda-intentos-fallidos.md) — «No funciona» de la animación del RDA y reglas.
- [jugador/montaje.md](jugador/montaje.md) — `SetCharacterType`, carga y promoción del grafo, equipo y sitios del tipo 2.
- [jugador/vivo.md](jugador/vivo.md) — pruebas en vivo con Frida y capturas de la ventana del juego.
- [jugador/modelo.md](jugador/modelo.md) — rig, piezas, animsys, cámara, cápsula e hitbox del jugador.
- [jugador/zona-segura.md](jugador/zona-segura.md) · [armas y munición](jugador/armas-y-municion.md) · [vida](jugador/vida.md) — zona segura y su parche; armas y munición; vida y modo dios.
## Motor (`afop.exe`)
- [motor/exe.md](motor/exe.md) — análisis del volcado, Frida, tabla de funciones (RVA).
- [motor/actualizacion.md](motor/actualizacion.md) — actualización del juego: reubicar direcciones.
- [motor/parches-memoria.md](motor/parches-memoria.md) — DLL proxy `kit rt`: catálogo y flujo de un parche.
- [motor/consola-y-atajos.md](motor/consola-y-atajos.md) — comandos de consola, menú de trampas, atajos.
## Formatos
- [formatos/paquetes.md](formatos/paquetes.md) — SDF, clave, Galanthus, extractor, modloader y `[OVERRIDE]`.
- [formatos/juice.md](formatos/juice.md) — Juice de texto, binjuice, capas Lua y variables de pizarra.
- [formatos/bv2.md](formatos/bv2.md) — binario BV2: cabecera, cadenas, cola, qué se puede editar.
- [formatos/animdatas.md](formatos/animdatas.md) — estructura `animDatas` del animsys (duración, distancia, velocidad por clip) y su codificación de floats.
- [formatos/anim.md](formatos/anim.md) — clip `.anim` (ACL: constantes y rangos editables) y nodos del `.mmb`.
- [formatos/mab.md](formatos/mab.md) — `.mab` y `.skeleton` de Dunia (Avatar: The Game).
- [formatos/movemgr.md](formatos/movemgr.md) — `movemgr.bin` de Avatar: The Game: variables, condiciones y animaciones.
- [formatos/acl13.md](formatos/acl13.md) — ACL 1.3: decodificador y `encode_raw`; hijo: [reescritura](formatos/acl13-reescritura.md) (segmentos y locomoción).
- [formatos/otros.md](formatos/otros.md) — localización (`.locpackbin`) y resto de binarios.
## Herramientas
- [herramientas/kit.md](herramientas/kit.md) (comandos, índice, entorno) · [herramientas/mods.md](herramientas/mods.md) (`mod.json`, `kit probar`, errores de carga) · [herramientas/rda-animacion.md](herramientas/rda-animacion.md) (herramientas de animación del RDA).
## Otros juegos
- [juegos/avatar-the-game.md](juegos/avatar-the-game.md) — Avatar: The Game (2009): desempaquetado y formatos Dunia.
No tocar: `runtime/historial.md` (lo escribe el kit).
- `jugador/rda-soldado-vivo.md`: variables del soldado en el jugador (arranque, parada, postura)
