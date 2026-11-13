# Jugador: vida y modo dios

Estado: **vida infinita no conseguida**. Falta localizar dónde se resta la vida (pendiente en `docs/estado.md`).

## Vida del jugador
`HealthBase` 40 (200 en NG+) + vida de equipo por pieza 15 / 40 / 60 / 200 / 280 (tier 1-5,
`stat_core_base_tier*_health_gear.mstat`). Vida de los NPC: `docs/combate/dano-y-vida.md`.

## Qué se sabe
- `base+0x9a5e60` es el **disparo del jugador**, no el impacto recibido: se llama una vez por disparo
  (unas 10/s con fusil) con el tirador en rdx (`[+0x514] == 2`, el jugador); nunca con un NPC. Sale si
  `[tirador+0x4d8] != 0`, si `[+0x514] != 2` o en zona segura sin arma que la ignore. Engancharlo no toca la vida.
- Escribir `+0x4d8 = 1` en la entidad del jugador desde Frida cerró el juego: sin resultado fiable.
- Parches `vida_cueva` y `vida_infinita`: en el catálogo como `inutil`, desactivados.

## Lo que sí funciona
- Mod `health_x100` (no instalado): multiplica por 100 la vida de equipo (`stat_core_base_tier1_health_gear.mstat`).
  La barra casi no baja.

## Pistas (no probadas)
- `blue/game system data/juice/battlecry/godmode.mbattlecry` («Protection Cry», invulnerable 10 s,
  cooldown 10 s): sin forma de activarlo.
- Comandos `rogue.godmode 0|1`, `rogue.damageself -1000` (curar): ver `docs/motor/consola-y-atajos.md`.
- `GodMode`, `InvulnerableMode`, `DamageSelf`, `Suicide`, `Revive` están en una tabla de nombres de
  comandos del exe, sin referencias directas.
- `myDefaultImmortalityStatus` (`Immune`, `Protected`…) es de NPC; no probado sobre el jugador.
