# Estado del proyecto (2026-11-12)

Objetivo: jugar *Avatar: Frontiers of Pandora* como RDA (un jugador): disparar en zonas seguras,
munición ilimitada y Na'vi hostiles.

| Objetivo | Estado | Cómo | Doc |
|---|---|---|---|
| Disparar y apuntar en zonas seguras | Hecho, probado | DLL: `ignorar_zona_segura`, `zona_segura_falso` | `jugador/zona-segura.md` |
| Munición ilimitada (reserva y cargador) | Hecho, probado | DLL: `balas_reserva_real`, `balas_cargador_real` | `jugador/armas-y-municion.md` |
| Na'vi enemigos en el mapa | Hecho, probado | Mod `navi_hostiles` (facción) | `npc/facciones.md` |
| Na'vi que atacan con arco y animación | Hecho, probado: te disparan y te matan | Mod `navi_hostiles` (clon del Ash + animsys del Ash) | `npc/mod-navi-hostiles.md` |
| Na'vi con combate normal (reciben daño, reaccionan, mueren, fallan, se cubren) | En prueba: reciben daño y mueren con vida de soldado base; daño de flecha y cadencia sin comprobar | Ver «Qué falta» 1 | `npc/mod-navi-hostiles.md` |
| Vida infinita | No conseguido | Falta localizar la resta de vida | `jugador/vida.md` |
| Consola / menú de trampas | No conseguido | Datos presentes; despachador protegido | `motor/consola-y-atajos.md` |
| Crear NPC desde la DLL | No conseguido | Función de creación sin localizar; no hace falta | `npc/datos.md` |
| Cambiar puestos de aldea por capas | Descartado | El juego no pide las capas como archivo suelto | `npc/datos.md` |

## Qué hay instalado
- **DLL `version.dll`** (`kit rt`): 4 parches activos de 9 (catálogo en `motor/parches-memoria.md`).
- **Cargador `dbgcore.dll`** (modloader) con `afop_redirect.ini` vacío.
- **Mods instalados:** `navi_hostiles`, `rifle_ammo`, `test_inventory`.
- **Sin marcar y sin instalar:** `navi_gen_copia` (vacío), `health_x100` (desinstalado para ver el daño). El resto está marcado `inutil` (`kit mods`).

## Qué falta
1. Na'vi arqueros. Instalado: vida, armadura, aturdimiento e inmortalidad de soldado RDA base + progresión
   del arco del Ash con la vida del soldado (`npc/mod-navi-hostiles.md`). Comprobar: (a) que las flechas
   quiten 5-10 % de vida y haya pausa entre disparos (si no: `myCanHeavyAttack`/`myCanSpecialAttack FALSE`);
   (b) que el cadáver caiga con ragdoll y salga del radar; (c) 40-60 % de aciertos a 20-30 m; (d) que se
   desplacen y se cubran; (e) niños sin animación de arco; (f) todo Na'vi adulto usa el animsys del Ash.
2. Vida infinita: localizar la resta de vida del jugador (`base+0x9a5e60` es el disparo, no la resta).
3. Ventana: comprobar el panel `RuntimePanel` con la DLL instalada (regla: todo comando tiene ventana).
4. BV2: descifrar UID y referencias entre nodos de la cola para poder añadir estados o nodos.
5. Avatar: The Game: lector de `.xbg` y paquetes de idioma (`juegos/avatar-the-game.md`).

## Limitaciones conocidas
- No se añaden tipos de contenido que el juego no tenga.
- El usuario no tiene el DLC3: faltan sus mallas y texturas; datos, animsys y clips sí cargan.
- El modloader es de 2023; un parche del juego puede romperlo, y los RVA de este repo dejan de valer.
