# Jugador: zona segura (Árbol Madre y refugios)

## Solución vigente (DLL, probada)
- Dentro de una zona segura el arma en mano necesita `myShouldIgnoreSafeZone` = 1 (byte `arma+0xd6`).
  Con 0 no se puede apuntar ni disparar. Varias funciones leen el byte directamente, no solo el getter.
- Parche **`ignorar_zona_segura`** (`base+0x2831320`, el getter): escribe `arma+0xd6 = 1` y devuelve 1;
  vale para cualquier arma equipada. Forzar solo el valor devuelto permitía apuntar pero no disparar.
- Parche **`zona_segura_falso`** (`base+0x1daabd0`, `IsInSafeZone` -> 0): instalado; no es lo que impide
  disparar ni lo que hace pasivos a los Na'vi.
- Instalación: `docs/motor/parches-memoria.md`.

## Cómo funciona
1. **Volúmenes del mapa.** Tipos `VolumeModifier_SafeZone` (63 capas), `…NarrativeEncounterSafeZone` (29),
   `…MeleeRestrictedArea` (3), `…NamedZone`, `…RoomModifierVO`, `…TacticalOperationCenter`. Viven en
   `blue/templates/<id>/entities/<uid>/layerdata.mlayer`, texto Lua-table: entidad `GenericBoxEntity`
   con `coreVolume = { isActive, lerpDistance, modifiers = { type = "…", [shouldHolsterWeapon] } }`,
   `position`, `scale` (p. ej. 64 x 20 x 64), `name = "vol_…"`. Los narrativos vienen `isActive = false`
   y los activa el juego.
2. **Estado de la entidad.** Al entrar (`base+0x1e0b750`, incrementa + evento 0x45) y salir
   (`base+0x1e0e670`) cambia el contador `ent+0x5d8`; `IsInSafeZone` = `ent[+0x5d8] > 0`. La lista
   `ent+0x5f0` la rellena `base+0x1e09040`. Los NPC tienen `Agent.IsInSafeZone`.
3. **Estado del jugador.** `Client/Player/Is In SafeZone` y `Client/Player/Should Ignore SafeZone`
   (`RClient_LocalPlayerInSafeZone`, `RClient_LocalPlayerShouldIgnoreSafeZone`). El segundo **sale del
   arma en la mano**.
4. **Arma.** Campo `myShouldIgnoreSafeZone` de `BlueItemTypeWeapon` (350 armas en texto). En origen solo
   lo tienen a TRUE `item_playerweapon_multitool_base` y `item_feeding_arm_base`. Campos vecinos:
   `myWeaponRestrictions`, `myToolHolsteringData`, `myBlockEquipOnMounts`.
5. **Animación.** `blue/animation/player_fp_safe_zone.manimsubsyslight` baja el arma con la condición
   `Is In Safe Zone Or MHS`; solo visual. Variables `InSafeZone` / `ShouldIgnoreSafeZone` nativas.
6. **Encuentros.** Los nodos `encounter setup - pre-spawning setup` y `navi sol spawn - pre-spawning
   setup (repeatable encounters)` (parámetro `Activate Safe Zone Index (start from 1)`) escriben con
   `BShared:BlackboardNode:ScriptSetValue` las variables `Encounter - General - Safe Zone State` y
   `Encounter - General - Activate Safe Zone Index` en el LandmarkEntity. Otras variables:
   `World - Safe At Hometree` (Bool), `World - Safe Haven Base Stage` (Int, defecto 1). El arma se guarda
   con `Script:HolsterWeapon` / `Tool Holster Action`.

Desplazamientos y registros en el exe: `docs/mapa/memoria.md`.

## No funciona (probado)
| Intento | Resultado |
|---|---|
| Mod `weapons_ignore_safezone` (`insert_field` en 348 armas) | El byte del arma sigue en 0 en ejecución |
| Mod `safezones_off` (op `deactivate_volume_type`, 63 capas) | Sin efecto: las capas no se cargan sueltas |
| Mod `zones_hostile` (op `remove_volume_modifier`, 32 capas; `work/gen_zones_hostile.py`) | Sin efecto |
| Mod `safezone_off` (defecto de las tres variables de pizarra) | Sin efecto: las fijan los guiones |
| Contador `ent+0x5d8` a 0; `IsInSafeZone` a 0; vaciar `ent+0x5f0/0x5f8` | No desbloquea el disparo |
| Saltos en `base+0x419c941` / `0x419c94e`; forzar `base+0x419c96b` | No desbloquea |
| Parches en `base+0x9a5e60` | No se llama dentro de la zona |

## Falsas pistas
- `EnteredSafeZone`: tipo de aviso de interfaz. `Frame Safe Zone`: encuadre de cámara en `.msequence`.
- `ZoneType` (`AvoidZone`, `ContainmentZone`) y `CombatZone*`: IA y fauna, no el jugador.
- Facción `Pacifist`: no es la zona segura.
- No existe una tabla «permitir armas / combate / hostilidad». No hay tablas públicas de Cheat Engine.
