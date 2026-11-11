# NPC: facciones, relaciones y vulnerabilidad

## Tabla de relaciones
- `blue/game system data/juice/faction/factionrelationtable.juice` (binjuice, única copia) + `factions.juice`.
  El juego la lee al arrancar al menú.
- Estructura: `FactionRelationTable` > `myFactionRelations` > `FactionRelations <quién>` >
  `FactionRelation <hacia quién>` > `myRelation` (`Friendly` / `Neutral` / `Aggressive`).
- 13 filas: Generic, Prey, Defensive, Predator, Planimal, Navi, Resistance, RDA, Player, Frenzied, Hacked,
  MountGround, Pacifist.
- Original: Navi<->RDA `Aggressive` en ambos sentidos; Navi->Player `Friendly`.
- Faltan celdas (p. ej. `Player->Navi`): se crean con `insert_field` tras `myFaction`. El kit edita celdas
  con `scope`.
- **`insert_block` en esta tabla cierra el juego al arrancar** (celdas con uid generado; causa sin
  confirmar: uid sin registrar en `blue/uiddata/factions/alluids.factionsinfo`, firma de cabecera o
  validación). Mod `transfusion_rda_cells`: no instalar.
- `Pacifist` no es la zona segura: «evacuación de puestos, amiga de todos»; solo la usa
  `wildlife_zakru_pasuk_dead`.
- Efectos `*_factionflip` (hacking, hybrid, planimal, turret) voltean la facción de un NPC en juego.

## Facción del jugador
- `factions.juice`: `Faction PlayerFaction` (uid `6994C4B6534699A60000001372FEB686`) con
  `myIsPlayerFaction TRUE`. No hay otro dato que fije el bando: lo resuelve el motor.
- Mover la marca a RDA no cambia nada (mod `player_as_rda`, inútil).
- `myDefaultFaction = PlayerFaction` hace «amistoso» a un NPC: lo llevan `rda_*_no_aggro` (soldado,
  ampsuit, general, villano) y las monturas `mq330_wildlife_banshee_mount_trytobond_*`.
- Uso: `RDAFaction` 502 archivos (incluidos los Ash del DLC3), `NaviFaction` 84.
- En memoria: `[agente+0x488]` = facción; `+0x25` = es la del jugador; relación en `+0x30`, hostil si >= 3.
- Nodos y variables: `BT:AgentIsHostileNode`, `Blue:SetFaction`, `RClient_LocalPlayerAgentIsHostile`,
  `RClient_LocalPlayerPlayerIsHostileToAgent`.

## Na'vi como enemigos (por datos, probado)
1. Celdas `Navi->Player` y `Player->Navi` en `Aggressive`: salen como enemigos en el mapa.
2. Para poder dañarlos, en `navi_base.mnpc`:
   - `myHitbox` = `npchitboxstates.juice`
   - `myTargetableDataUID` = `09D2C6895E8C74D700004988A27B98A5`
   - `myDefaultImmortalityStatus Unprotected`
   Sin hitbox ni datos de objetivo sale la X de «no puedes dañar».
3. Que además ataquen exige comportamiento: `docs/npc/acciones.md`.

`myDefaultImmortalityStatus`: `Unprotected` (vulnerable), `Protected`, `Protected_NoDowned`, `Immune`
(el valor de `navi_base`).

## No funciona
- Solo relaciones de facción: los Na'vi no cambian de conducta (mod `transfusion_rda`, inútil).
- Dentro de la aldea, con solo datos de NPC, el jugador no puede golpear: hace falta el parche de zona
  segura (`docs/jugador/zona-segura.md`).
