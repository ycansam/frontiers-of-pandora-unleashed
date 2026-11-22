# Jugador RDA: tipo 6 intercambiable en vivo con el Na'vi

Grafo actual y cara humana: `rda-cara.md` (`rda_jugador_gunner1`, `[rda] grafo=` del ini).

Estado: **funciona en vivo** (Frida + 3 parches de la DLL); el cambio `tipo 6` <-> `tipo 1` alterna soldado RDA y Na'vi sin
cerrar el juego. El jugador se crea siempre como tipo 1; el RDA es un cambio en caliente. Mecanismo: `montaje.md`.

## Receta
| Pieza | Valor |
|---|---|
| Perfil | `myNPCMaleSettings` (`ajustes+0xf08`, tipo 6): solo `myGraphObject` (+0x260) |
| Grafo | `rda_jugador_gunner1` (mod `rda_gunner`, ver `rda-cara.md`; antes `rda_amp_pilot_01_m`, casco hueco) (hoy se escribe con Frida; por datos: `set myGraphObject` en el bloque `myNPCMaleSettings` de `global_character_settings.juice`, sin hacer) |
| Parche `tipo6_limite` | `0x3819fdf` `05 -> 06` (`cmp eax,5` de la tabla de saltos de `SetCharacterType`) |
| Parche `tipo6_tabla` | `0x381a03c` `cc cc cc cc -> fd 9f 81 03`: entrada 6 = `0x3819ffd` (descriptor del adulto `cfg+0xaf8`, sin montar piezas) |
| Parche `tipo6_equipo` | `0x36a833d` `02 -> 06`: el equipo Na'vi deja de dibujarse; lo escribe la DLL en F7 tras llegar a Na'vi real (en el arranque como Polilla impide ver el RDA) |
| Cambio | DLL (`runtime/dll/afopkit.c`, sección `[rda]`): **F7** = RDA, **F8** = Na'vi. F7 hace `navi on`, tipo 1, espera 16 s, `poke 0x36a833d 06`, grafo del piloto y tipo 6; no pulsar otra tecla en ~25 s. Por Frida: `tools/frida_vivo.js` (`rda`, `navi!`) |

## Qué grafo vale como jugador (probado)
| Grafo | Resultado |
|---|---|
| `samson_gunner_character` | Sí, con cara humana (`rda-cara.md`) |
| `rda_amp_pilot_01_m` | Sí. Casco RDA con respirador, chaleco, brazos; CharacterPhantom + colisión. Sin malla de cabeza: interior del casco hueco |
| `meshpreview_characterobject_rda_male` | Sí (sin CharacterPhantom). Trae cuerpo, equipo y cabeza `head_01_m`; texturas por defecto grises. Con piel `hmn_head_01_m_{d,n,m}` la cara se ve pero la nuca y el cuello salen naranjas |
| `ca_rda_trp_01` | No se instancia: el motor conserva el grafo anterior |
| `human_character_01` (NPC con cabeza `cus_03_head`) | Cierra el juego: violación de acceso en `0x43143c9` (`[[obj+0x28]+0x258]` nulo, nodo de agente) |
| Grafo de la Polilla con cadenas RDA | Se vio un cuerpo sin cabeza ni textura; sustituido por el piloto |
- Un `MeshName` inexistente o cambiado (`Head_RDA`, `Sin_Cristal`) hace que el motor rechace el grafo entero.
- El motor reutiliza el recurso por ruta: un grafo servido con mod necesita una ruta que no se haya cargado en esa sesión.
- Decisión: casco RDA original (opción A); la cabeza humana con piel y boina se descartó.

## Limites conocidos
- **Animaciones:** el grafo usa `rda_animsystem` (de NPC, maestro `hmn_body_01_m.anim`): correr funciona, pero no es el sistema
  del Na'vi; no hay animación de apuntar. El animsys del jugador tiene 2.376 nombres frente a 995 del RDA (332 comunes).
- **Cámara:** la de tercera persona es la del adulto Na'vi; no está a la altura de un humano.
- Cambio de tipo solo desde Frida (falta una tecla en la DLL). Cabeza: resuelta con el grafo `gunner` (`rda-cara.md`).
- Intentos descartados: pieza `hmn_head_*` / `cus_03_head` como pieza del perfil (no se dibuja), `cueva` que omite
  `0x3817e60`/`0x3737ff0` (no quita el equipo: las 7 entradas `+0xd2=1` de la apariencia son texturas de personalización).
- La pieza de cabeza humana por `myAdditionalGraphObjects` no carga: `0x36f09d0` solo registra nombres de pieza. Orden obligatorio Polilla -> Na'vi real -> RDA; el montaje (`tabla6 mount`) contamina la sesión.
