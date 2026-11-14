# Documentación — índice

Un archivo = un tema del juego o del kit, con su estado vigente. Sin crónica.
Límite: ~60 líneas y ~6 KB por archivo (`python -I tools\check_docs.py` lo comprueba junto con los enlaces).

## General
- [estado.md](estado.md) — objetivos, qué está instalado y qué falta (todos los pendientes). Leer al empezar una sesión.
- [metodo.md](metodo.md) — problema -> técnica que lo resolvió; mod o DLL; cómo medir. Leer cuando algo no responde.

## Mapa del juego (tabla de elementos: ruta, formato, qué controla, estado)
- [mapa/datos.md](mapa/datos.md) — paquetes, objetos, textos, misiones, guiones, arte, audio.
- [mapa/npc.md](mapa/npc.md) — archivos de NPC, IA, facciones y animación.
- [mapa/jugador.md](mapa/jugador.md) — grafos, animsys, reflex y controlador del jugador; equivalentes del soldado RDA.
- [mapa/jugador-rig.md](mapa/jugador-rig.md) — esqueletos, huesos, longitudes y familias de clips (jugador y RDA).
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
- [mods/navi-hostiles.md](mods/navi-hostiles.md) — mod `navi_hostiles` (Na'vi arqueros): qué cambia cada campo.
- [mods/jugador-rda.md](mods/jugador-rda.md) — mods `jugador_rda` y `jugador_humano` (jugador como soldado RDA): qué cambia cada bloque.

## Jugador
- [jugador/modelo.md](jugador/modelo.md) — cómo se monta el cuerpo del jugador: rig, piezas, animsys, cámara, cápsula e hitbox.
- [jugador/zona-segura.md](jugador/zona-segura.md) — cómo funciona la zona segura y el parche que la anula.
- [jugador/armas-y-municion.md](jugador/armas-y-municion.md) — armas modulares, munición como moneda, parches.
- [jugador/vida.md](jugador/vida.md) — vida del jugador, modo dios: qué se sabe y qué no funciona.

## Motor (`afop.exe`)
- [motor/exe.md](motor/exe.md) — análisis del volcado, Frida, tabla de funciones (RVA).
- [motor/parches-memoria.md](motor/parches-memoria.md) — DLL proxy `kit rt`: catálogo y flujo de un parche.
- [motor/consola-y-atajos.md](motor/consola-y-atajos.md) — comandos de consola, menú de trampas, atajos.

## Formatos
- [formatos/paquetes.md](formatos/paquetes.md) — SDF, clave, Galanthus, extractor, modloader y `[OVERRIDE]`.
- [formatos/juice.md](formatos/juice.md) — Juice de texto, binjuice, capas Lua y variables de pizarra.
- [formatos/bv2.md](formatos/bv2.md) — binario BV2: cabecera, cadenas, cola, qué se puede editar.
- [formatos/anim.md](formatos/anim.md) — clip `.anim` (ACL: constantes y rangos editables) y nodos del `.mmb`.
- [formatos/otros.md](formatos/otros.md) — localización (`.locpackbin`) y resto de binarios.

## Herramientas
- [herramientas/kit.md](herramientas/kit.md) — comandos del kit por tarea, índice de lo extraído, entorno.
- [herramientas/mods.md](herramientas/mods.md) — `mod.json`: operaciones, `kit probar`, errores de carga.

## Otros juegos
- [juegos/avatar-the-game.md](juegos/avatar-the-game.md) — Avatar: The Game (2009): desempaquetado y formatos Dunia.

No tocar: `runtime/historial.md` (lo escribe el kit).
