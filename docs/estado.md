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
| Jugador RDA con animaciones del Na'vi (capas, saltos, agachado) | En prueba, mejor resultado hasta ahora; faltan manos, brazos y algunas transiciones | `kit install rda_animsys` + `afopkit.ini [rda] clips_humanos` | `jugador/rda-animaciones.md` |
| Vida infinita | No conseguido | Falta localizar la resta de vida | `jugador/vida.md` |
| Consola / menú de trampas | No conseguido | Datos presentes; despachador protegido | `motor/consola-y-atajos.md` |
| Crear NPC desde la DLL | No conseguido | Función de creación sin localizar; no hace falta | `npc/datos.md` |
| Cambiar puestos de aldea por capas | Descartado | El juego no pide las capas como archivo suelto | `npc/datos.md` |

## Qué hay instalado
- **DLL `version.dll`** (`kit rt`): 4 parches activos de 9 (catálogo en `motor/parches-memoria.md`).
- **Cargador `dbgcore.dll`** (modloader) con `afop_redirect.ini` vacío.
- **Mods instalados:** `rifle_ammo`, `test_inventory`, `jugador_humano` (`navi_hostiles` desinstalado para las pruebas del RDA).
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

7. Jugador como soldado RDA: **funciona como tipo 6 intercambiable en vivo con el Na'vi** (`jugador/tipo-rda.md`). Falta: animaciones de
   jugador (el grafo usa `rda_animsystem` de NPC), animación de apuntar, cámara a altura humana, tecla de cambio en la DLL, `myGraphObject`
   del perfil 6 por datos (hoy por Frida) y el interior hueco del casco. El reemplazo por rig humano al crear cuelga la carga al 18 %.

## Animaciones RDA con clips Dunia
- Hecho: motor de pose en la DLL (`[rda] motor=1`) que reproduce las animaciones del soldado de Avatar: The Game; lógica en `rda_mod.dll`, recargable en vivo (`tools/rda.py`).
- Pendiente: entrada desde los controles reales (hoy guion o fichero), brazos y manos (IK y arma), agachado y salto. Fallos: `jugador/rda-intentos-fallidos.md`.

## Jugador RDA, en curso (2026-11-22)
- **Pendiente (pedido del usuario):** el cambio Na'vi <-> RDA debe ser directo y en vivo, sin pasar por la Polilla: hoy el juego nace Polilla (`tipo2_*`) y la secuencia pasa por Na'vi real antes de tipo 6 (`jugador/tipo-rda.md`).
- **Cara humana resuelta** (grafo `samson_gunner`, manejador de nulos en la DLL): `jugador/rda-cara.md`. Quedan animaciones, puntería y cámara.

## Jugador RDA (2026-11-20)
- Hecho en vivo (Frida + 3 parches de la DLL `tipo6_*`, sin probar tras reiniciar): `tipo 6` <-> `tipo 1`, soldado RDA con casco de respirador y
  el equipo Na'vi oculto; control de adulto con arma. Mecanismo: `jugador/montaje.md`; método de prueba: `jugador/vivo.md`.
- Siguiente: cámara, animaciones y puntería (`jugador/tipo-rda.md`, «Limites conocidos»); luego el perfil 6 por datos y la tecla en la DLL.

## Limitaciones conocidas
- No se añaden tipos de contenido que el juego no tenga.
- El usuario no tiene el DLC3: faltan sus mallas y texturas; datos, animsys y clips sí cargan.
- El modloader es de 2023; un parche del juego puede romperlo, y los RVA de este repo dejan de valer.
