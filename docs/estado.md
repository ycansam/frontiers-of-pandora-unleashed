# Estado del proyecto (2026-11-13)

Objetivo: jugar *Avatar: Frontiers of Pandora* como RDA (un jugador): disparar en zonas seguras,
munición ilimitada y Na'vi hostiles.

| Objetivo | Estado | Cómo | Doc |
|---|---|---|---|
| Disparar y apuntar en zonas seguras | Hecho, probado | DLL: `ignorar_zona_segura`, `zona_segura_falso` | `jugador/zona-segura.md` |
| Munición ilimitada (reserva y cargador) | Hecho, probado | DLL: `balas_reserva_real`, `balas_cargador_real` | `jugador/armas-y-municion.md` |
| Na'vi enemigos en el mapa | Hecho, probado | Mod `navi_hostiles` (facción) | `npc/facciones.md` |
| Na'vi que atacan con arco y animación | Hecho, probado: tensan, apuntan, sueltan, corren con el arco, flechas de tamaño normal; te disparan y te matan | Mod `navi_hostiles` (clon del Ash + animsys del Ash) | `mods/navi-hostiles.md` |
| Na'vi con combate normal (reciben daño, reaccionan, mueren, fallan, se cubren) | En prueba. Probado: reciben daño y mueren con vida de soldado base. Sin comprobar: daño de flecha y cadencia | Ver «Qué falta» 1 | `combate/dano-y-vida.md` |
| Vida infinita | No conseguido | Falta localizar la resta de vida | `jugador/vida.md` |
| Consola / menú de trampas | No conseguido | Datos presentes; despachador protegido | `motor/consola-y-atajos.md` |
| Crear NPC desde la DLL | No conseguido | Función de creación sin localizar; no hace falta | `npc/datos.md` |
| Cambiar puestos de aldea por capas | Descartado | El juego no pide las capas como archivo suelto | `npc/datos.md` |

## Qué hay instalado
- **DLL `version.dll`** (`kit rt`): 4 parches activos de 9 (catálogo en `motor/parches-memoria.md`).
- **Cargador `dbgcore.dll`** (modloader) con `afop_redirect.ini` vacío.
- **Mods instalados:** `navi_hostiles`, `rifle_ammo`, `test_inventory`.
- **Sin instalar:** `health_x100` (desinstalado para ver el daño). El resto está marcado `inutil` (`kit mods`).

## Qué falta
1. Na'vi arqueros (`mods/navi-hostiles.md`). Instalado: vida, armadura, aturdimiento e inmortalidad de soldado RDA base +
   progresión del arco del Ash. Comprobar: (a) que las flechas quiten 5-10 % de vida y haya pausa entre disparos (si no:
   `myCanHeavyAttack`/`myCanSpecialAttack FALSE`; la cadencia la ponen el árbol y las configs AshElite); (b) que el
   cadáver caiga con ragdoll y salga del radar; (c) 40-60 % de aciertos a 20-30 m (si aciertan de más: fallo propio del
   árbol, `combate/punteria.md`); (d) que se desplacen y se cubran; (e) niños sin animación de arco; (f) todo Na'vi adulto
   usa el animsys del Ash. Hipótesis si no reciben daño bien: arquetipo `NPCA_Soldier` en vez de `NPCA_Navi`
   (`combate/dano-y-vida.md`).
2. Vida infinita: localizar la resta de vida del jugador (`base+0x9a5e60` es el disparo, no la resta). Método: comparar la
   memoria de la entidad antes y después de un impacto y escribir un solo dato en vivo (`metodo.md`); cuevas de `cc` para
   código nuevo (`mapa/memoria.md`).
3. Consola: cómo abrir el menú o la consola en la versión comercial (tecla, bandera de arranque o ajuste) y cómo invocar
   un comando sin pasar por la región virtualizada (`motor/consola-y-atajos.md`).
4. Ventana: comprobar el panel `RuntimePanel` con la DLL instalada (regla: todo comando tiene ventana).
5. BV2: descifrar UID y referencias entre nodos de la cola para poder añadir estados o nodos.
6. Avatar: The Game: lector de `.xbg` y paquetes de idioma (`juegos/avatar-the-game.md`).

7. Jugador como soldado RDA (`mods/jugador_humano`: solo velocidad y cápsula; la altura de cámara de 1ª persona no cambia por datos).
   Cambiar solo la malla del cuerpo (`gear/p_body_01_f`) cuelga la carga al 18 %. Vía elegida: animsys propio de RDA para el
   jugador, copiando animaciones de los NPC RDA (`rda_animsystem`, esqueleto `hmn_body_01_m`; sin cola ni pelo) y cambiando
   rig, reflex, esqueleto y piezas a la vez. Alternativa: escalar el cuerpo con DLL (`jugador/vida.md`, `mapa/memoria.md`).

## Jugador RDA, en curso (2026-11-14)
- Descubierto: el rig del jugador (`p_body_01_m_rig`) carga la partida con el esqueleto y el reflex humanos (medido en `modloader_log`); los clips `.anim` se enlazan por nombre de hueso y guardan las longitudes de hueso como float sin comprimir (ACL), y la cámara de 1ª persona sigue el hueso `CameraMarker` del esqueleto de 3ª persona.
- Ahora: `tools/gen_jugador_rda.py` reescribe los ~1.200 clips `tpp*` del jugador con proporciones humanas (mismos estados y animsys), renombra la pista de cámara a un nodo del esqueleto humano y cambia las mallas del cuerpo por las del soldado.
- Medido: todas las variantes arrancan y el log avanza, pero `kit probar` no abre la partida; con el mod completo el usuario ve «Continuar» atascado. Instalado: solo clips + rig + animsys (`--sin cuerpo,cabeza,pelo,equipo,hitbox,camara3`). Sigue: bisecar con «Continuar» (`mods/jugador-rda.md`). Tablas: `mapa/jugador.md`, `mapa/jugador-rig.md`.

## Limitaciones conocidas
- No se añaden tipos de contenido que el juego no tenga.
- El usuario no tiene el DLC3: faltan sus mallas y texturas; datos, animsys y clips sí cargan.
- El modloader es de 2023; un parche del juego puede romperlo, y los RVA de este repo dejan de valer.
