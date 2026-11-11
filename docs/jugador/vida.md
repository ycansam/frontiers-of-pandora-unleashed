# Jugador: vida y modo dios

Estado: **vida infinita no conseguida**. Falta localizar dónde se resta la vida.

## Qué se sabe
- `base+0x9a5e60` procesa un registro de impacto (único llamador `0x9ed509`, que recorre registros de
  0x1f0 bytes). Sale sin efecto si `[objetivo+0x4d8] != 0`, si `[objetivo+0x514] != 2` o en zona segura.
- **Solo gestiona la reacción al impacto, no la resta de vida.** Un gancho que salía cuando la facción
  del objetivo (`[agente+0x488]` -> byte `+0x25`) era la del jugador se ejecutó bien (84 impactos,
  facción `Player`) y la vida siguió bajando.
- Escribir `+0x4d8 = 1` en la entidad del jugador desde Frida cerró el juego: sin resultado fiable.
- Parches `vida_cueva` y `vida_infinita`: en el catálogo como `inutil`, desactivados.

## Lo que sí funciona
- Mod `health_x100`: multiplica por 100 la vida de equipo
  (`stat_core_base_tier1_health_gear.mstat`). La barra casi no baja.

## Pistas sin usar
- `blue/game system data/juice/battlecry/godmode.mbattlecry` («Protection Cry», invulnerable 10 s,
  cooldown 10 s): sin forma de activarlo.
- Comandos `rogue.godmode 0|1`, `rogue.damageself -1000` (curar): ver `docs/motor/consola-y-atajos.md`.
- `GodMode`, `InvulnerableMode`, `DamageSelf`, `Suicide`, `Revive` están en una tabla de nombres de
  comandos del exe, sin referencias directas.
- `myDefaultImmortalityStatus` (`Immune`, `Protected`…) es de NPC; no probado sobre el jugador.

## Siguiente paso
Buscar el escritor de la vida comparando la memoria de la entidad antes y después de un impacto, y
escribir un solo dato en vivo (`docs/metodo.md`). Para código nuevo hay cuevas de `cc`
(`docs/mapa/memoria.md`).
