# Luces del jugador RDA (aura naranja)

El jugador RDA usa el grafo del soldado `samson_gunner` (copia `rda_jugador_gunner1`), que trae las luces de un NPC. Los cambios van en
`mods/rda_gunner/mod.json` y solo afectan al jugador.
`rda_jugador_gunner6` lleva las mismas luces apagadas con el sistema de animaciones del soldado (sin el compuesto `_codex`
del esqueleto).

| Elemento en el grafo | Qué hace | En el mod |
|---|---|---|
| `prefab:Light2` llamado `Filler`, forma `Sphere` | **El aura naranja**: luz de relleno que envuelve al soldado. No es la linterna | Apagada: `prefab:Light2` → `prefab:Locator` |
| `blue/baked/art/[assets]/tech/t_lightcone.mmb` (`prefab:MeshNormal`) | Cono de luz visible en el aire | Apagado: `prefab:MeshNormal` → `prefab:Locator` |
| `blue/particles/lens flares/fx_lensflare_single.mparticles` | Destello de lente | Sustituido por `fx_gameplay_noise_seed` |
| `blue/nodes/compounds/npc light ss flare.mcompoundnode` | Luz puntual + disco emisivo que mira a la cámara | Copia `..._codex` con sus `Light2` y `MeshNormal` → `Locator` |
| `blue/particles/fx_gameplay_HearViz_Soldier.mparticles` | Partículas (no es una luz) | Sustituido por `fx_gameplay_noise_seed` |

- El aura naranja es `Filler`: encenderla sola la devuelve y apagarla la quita (comprobado en juego).
- La linterna no es ninguna de estas piezas del grafo: no apagarla ni tocarla.
- La copia `_codex` del compuesto solo se carga si está instalada antes de arrancar el juego.

## Cambiar el grafo en vivo (sin reiniciar)
Copiarlo en el mod con un nombre no cargado aún (`rda_jugador_gunnerN`), instalar el mod, poner `[rda] grafo=<esa ruta>` y `remontar=1`
y ejecutar `python -I tools\rda.py aplicar`. La DLL vuelve a montar el RDA y el juego lee el grafo nuevo. Vale para grafos, no para la
copia de compuestos `_codex`.
