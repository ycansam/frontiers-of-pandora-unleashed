# NPC: facciones, relaciones y vulnerabilidad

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
- En memoria: `[agente+0x488]` = facción; `+0x25` = es la del jugador; relación en `+0x30`, hostil si >= 3.
- Nodos y variables: `BT:AgentIsHostileNode`, `Blue:SetFaction`, `RClient_LocalPlayerAgentIsHostile`,
  `RClient_LocalPlayerPlayerIsHostileToAgent`.

## Na'vi como enemigos (por datos)
1. Celdas `Navi->Player` y `Player->Navi` en `Aggressive`: salen como enemigos en el mapa (probado).
2. Que el jugador pueda apuntarles: `myTargetableDataUID 09D2C6895E8C74D700004988A27B98A5` y un
   `myHitbox`; sin ellos sale la X de «no puedes dañar».
3. Que ataquen exige comportamiento: `docs/npc/acciones.md`.

## Daño recibido, aturdimiento e inmortalidad (campos del `.mnpc`)
- `myDefaultImmortalityStatus` (`VirtualAgentImmortalityStatus`): `Unprotected`, `Protected`,
  `Protected_NoDowned`, `Immune`. Defecto del esquema `Unprotected` (soldados RDA: mueren); `navi_base`
  `Immune`; Ash y jefes `Protected_NoDowned`: a 0 de vida no mueren, quedan de rodillas en bucle
  (`ash_downed_kneeled_cycle_01`, animsys del Ash) esperando el remate del jugador
  (`tppl_ash_player_st_finisher_*`, `myFinisherGameplayTargetType AshElite`) y siguen en el radar (probado).
  Nodos de guion `VirtualAgentSetImmortalityStatus`: solo en misiones.
- `myHitbox`: defecto del esquema `playerHitboxStates.juice` (tamaño Na'vi, partes `Player_*`);
  `npchitboxstates.juice` (humano, cabeza a 1,65 m); `dlc3/…/ash_elite_base_hitboxstates.juice` (tamaño
  Na'vi, sin partes). El juego carga todos los `agentcollision/*hitboxstates.juice` al arrancar.
- `myArmorType` (enum, defecto `NONE`): fila de `blue/gameplay/armor/armorsettings.juice`
  (multiplicadores por perforación y tipo de daño). Soldado `RDA_Flesh`; Ash `RDA_AshNavi_Grunts`.
- Aturdimiento: `myStaggerGaugeTypeName` (defecto `DefaultStaggerGauge`), `myHitReactionAnimTiming`
  (250), `myStaggerShouldTriggerHardInterrupt` (interrumpe la acción en curso), cooldowns de stagger y
  `HeavyFlinch`. Muerte: `myIsClientDrivenOnDeath` (defecto `FALSE`; soldado `TRUE`), `myFullRagdollOnDeath`
  (defecto `TRUE`, ragdoll dinámico; soldado y Ash `FALSE`: lo controla el animsys), `myRagdollInducingDamageTypes`.
- `myArchetype`: `NPCA_Navi` tiene `myLegacyArchetype Civilian`; `NPCA_Ash_Navi` y `NPCA_Soldier`,
  `Grunt` (`…/ai/archetypes/npcarchetypes.juice`). Efecto en el daño sin comprobar.
- `myIncomingDamageBalanceConfig`: multiplica el daño entre NPC según el arquetipo del atacante
  (`blue/gameplay/incomingdamagebalanceconfig/`); no afecta al jugador.
- Receta probada en el mod y su estado: `docs/npc/mod-navi-hostiles.md`.

## No funciona
- Solo relaciones de facción: los Na'vi no cambian de conducta (mod `transfusion_rda`, inútil).
- Dentro de la aldea, con solo datos de NPC, el jugador no puede golpear: hace falta el parche de zona
  segura (`docs/jugador/zona-segura.md`).
