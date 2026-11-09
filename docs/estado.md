# Estado del proyecto (2026-11-09)

Objetivo: jugar *Avatar: Frontiers of Pandora* como RDA (solo un jugador): disparar en zonas seguras, munición ilimitada y Na'vi hostiles.

| Objetivo | Estado | Cómo |
|---|---|---|
| Disparar y apuntar en zonas seguras | **Hecho, probado** | DLL: `ignorar_zona_segura` (`arma+0xd6=1`) y `zona_segura_falso` |
| Munición ilimitada (reserva y cargador) | **Hecho, probado** | DLL: `balas_reserva_real`, `balas_cargador_real` |
| Na'vi hostiles que te atacan | **Hecho (probado), con defectos** | Mod `navi_hostiles` v14 (clon del Na'vi Ash soldado); ver `hallazgos/navi-hostiles.md`. Pendiente: arma visible y animación de disparo |
| Na'vi como enemigos en el mapa y dañables | **Hecho, probado** | Mod `navi_hostiles` (relaciones de facción, hitbox, `Unprotected`) |
| Vida infinita | **No conseguido** | Ver `hallazgos/jugador.md` |
| Crear/respawnear NPC desde la DLL | **No conseguido** | Función de creación de agente sin localizar; no hace falta con el clon por datos |
| Capas del mapa (puntos de aparición) por datos | **Descartado** | El juego no pide las capas como archivos sueltos |

## Qué hay instalado
- **DLL `version.dll`** (proxy, `kit rt`): 6 parches activos (zona segura x2, balas x2, y los registrados como inutil quedan desactivados). Catálogo `runtime/patches.json`, historial `runtime/historial.md`.
- **Cargador `dbgcore.dll`** (modloader) con tabla de redirecciones `afop_redirect.ini` (vacía).
- **Mods activos:** `navi_hostiles`, `health_x100`, `rifle_ammo`, `test_inventory`. Los demás están marcados `inutil` (ver `kit mods`).

## Herramientas del kit (consola; ventana con panel de parches de DLL)
`kit fn list|script` (funciones del motor y registrador de Frida) · `kit npc <a> <b> --clonar <mod>` (clona comportamiento) · `kit probar <mod> [--sin clave]` (instala, lanza, dice si el juego vive) · `kit npc <a> [b]` (campos efectivos y diferencias) · `kit indice buscar|build|contar|stats` (búsqueda en todo lo extraído, `work/indice.db`) · `kit rt …` (parches de memoria) · `tools/exe.py` (análisis del exe: `str/to/fn/dis/vt/ptr/node/hex/sig`) · `kit get/find/show/diff/apply` (mods de datos).

## Qué falta
1. Que el arma de los Na'vi hostiles se vea y tenga animación de disparo (v14 usa el fusil del jefe; si no basta, copiar también el visual o la lista de equipo del Ash).
2. Vida infinita: localizar la resta de vida del jugador (otro camino que `base+0x9a5e60`).
3. Variantes: que los cazadores, curanderas y demás tipos de Na'vi (otros 64 puestos) también hereden el clon; hoy lo hacen los que heredan de `navi_base` y los hijos con comportamiento pasivo parcheados.
4. Comprobar el panel de la ventana (`RuntimePanel`) con la DLL instalada y añadir un panel para `kit npc`/`kit indice` (regla: todo comando tiene ventana).

## Lecciones que ahorran tiempo
- Un NPC que no se comporta como otro: `kit npc` los compara y se copia **todo** el conjunto (comportamiento, animación, módulos, personalidad, amenaza, foco, arma con `include`).
- Un mod que no cambia nada: medir en el motor con la partida cargada (Frida, conteos) antes de seguir; en el menú todo da cero.
- Un cierre del juego al cargar: `kit probar <mod> --sin clave`; suele ser un `include` duplicado/ausente o un `replace_token` que renombra una definición.
- No barrer la memoria viva ni extraer en masa a ciegas: índice (`kit indice`), volcado (`tools/exe.py`) y extracción puntual.
