# NPC: facciones y relaciones

## Tabla de relaciones
- `blue/…/faction/factionrelationtable.juice` (binjuice, única copia) + `factions.juice`; se lee al arrancar.
- Estructura: `FactionRelationTable` > `myFactionRelations` > `FactionRelations <quién>` >
  `FactionRelation <hacia quién>` > `myRelation` (`Friendly` / `Neutral` / `Aggressive`).
- 13 filas: Generic, Prey, Defensive, Predator, Planimal, Navi, Resistance, RDA, Player, Frenzied, Hacked, MountGround, Pacifist.
- Original: Navi<->RDA `Aggressive` en ambos sentidos; Navi->Player `Friendly`.
- Faltan celdas (p. ej. `Player->Navi`): se crean con `insert_field` tras `myFaction`. El kit edita celdas
  con `scope`.
- **`insert_block` en esta tabla cierra el juego al arrancar** (celdas con uid generado; causa sin
  confirmar: uid sin registrar en `blue/uiddata/factions/alluids.factionsinfo`, firma de cabecera o
  validación). Mod `transfusion_rda_cells`: no instalar.
- `Pacifist` no es la zona segura («evacuación de puestos, amiga de todos»; solo `wildlife_zakru_pasuk_dead`).
- Efectos `*_factionflip` (hacking, hybrid, planimal, turret) voltean la facción de un NPC en juego.

## Facción del jugador
- `factions.juice`: `Faction PlayerFaction` (uid `6994C4B6534699A60000001372FEB686`) con
  `myIsPlayerFaction TRUE`. No hay otro dato que fije el bando: lo resuelve el motor.
- Mover la marca a RDA no cambia nada (mod `player_as_rda`, inútil).
- `myDefaultFaction = PlayerFaction` hace «amistoso» a un NPC: lo llevan `rda_*_no_aggro` (soldado,
  ampsuit, general, villano) y las monturas `mq330_wildlife_banshee_mount_trytobond_*`.
- Uso: `RDAFaction` 502 archivos (incluidos los Ash del DLC3), `NaviFaction` 84.
- Nodos y variables: `BT:AgentIsHostileNode`, `Blue:SetFaction`, `RClient_LocalPlayerAgentIsHostile`,
  `RClient_LocalPlayerPlayerIsHostileToAgent`. Memoria y funciones (`[agente+0x488]`, `IsHostile`):
  `docs/mapa/memoria.md`, `docs/motor/exe.md`.

## Na'vi como enemigos (por datos)
1. Celdas `Navi->Player` y `Player->Navi` en `Aggressive`: salen como enemigos en el mapa (probado).
2. Que el jugador pueda apuntarles y reciban daño: `docs/combate/dano-y-vida.md`.
3. Que ataquen exige comportamiento: `docs/npc/acciones.md`. Receta: `docs/mods/navi-hostiles.md`.

## Soldados aliados (en vivo)
`tools/rda_bando.js` (Frida, con soldados cerca): apunta la facción del jugador (`+0x488` de sus objetos
`0x6193a80` y `0x5975c38`) a la RDA. Es la versión en vivo de pasar `myIsPlayerFaction` a `RDAFaction`.
Dura mientras el script esté cargado y se restaura al descargarlo. Objeto de facción: nombre en `+0x10`.
Anular la hostilidad en `0x1dabab0` no basta: los soldados siguen atacando.

## No funciona
- Solo relaciones de facción: los Na'vi no cambian de conducta (mod `transfusion_rda`, inútil).
- Dentro de la aldea, con solo datos de NPC, el jugador no puede golpear: hace falta el parche de zona
  segura (`docs/jugador/zona-segura.md`).
