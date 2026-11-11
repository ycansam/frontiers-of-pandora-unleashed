# Motor: consola, menú de trampas y atajos

Estado: **los datos y el código de depuración siguen en la versión comercial, pero no hay forma conocida
de abrirlos.** Mod `dev_keys` (atajos): inútil, no responden.

## Comandos de consola (del menú de trampas)
| Sección | Comandos |
|---|---|
| Jugador | `rogue.godmode 0\|1`, `rogue.suicide`, `rogue.damageself <n>` (`-1000` = curar), `rogue.talent.addtalent <id>` |
| Guiones | `exec flying`, `exec riding`, `exec unlock_fast_travel`, `exec give_all_tools` |
| NPC | `rogue.npc.killall\|killallaggressors\|killallhostiles`, `blue.perception.ignoreplayer 0\|1` |
| Misiones | `Blue.Quest.TeleportToObjective`, `Blue.Quest.SkipCurrentObjective`, `blue.quest.reloadall` |
| Guardado | `blue.savegame.hotreset`, `blue.savegame.hotreload` (continuar sin salir al menú). No hay guardado rápido |
| Otros | `blue.dialogue.autoskipall 0\|1`, `blue.uioverrides.clear`, `rogue.setposition Position: x,y,z, Sector: a,b, Heading: h` |

## Archivos
- `blue/debugimgui/cheat_menu.juice` (binjuice) + `fruit/cheat_menu.fruit`: menú ImGui con botones que
  lanzan esos comandos. El juego no los pide al llegar al menú principal.
- `rogue/faceman/layouts/rogue game cheats.layout`, `snowdrop/faceman/dockables/rogue/cheat codes*.mwidget`,
  `layouts/debug/console panel.layout`.
- `snowdrop/faceman/keybinds.mkeybinds` (texto; el juego lo pide al arrancar): 168 atajos
  `{ command, context, key, modifiers }`; `key` = código de escaneo DirectInput.

## Atajos de desarrollo
| Contexto | Comando | Tecla |
|---|---|---|
| `Rogue Client` | `Blue.LocalPlayer.Teleport.SaveLocationForTeleport` | 74 (numérico `-`) |
| `Rogue Client` | `Blue.LocalPlayer.Teleport.TeleportToSavedLocation` | 78 (numérico `+`) |
| `Rogue Client` | `Client.DebugDrawer.Pause`, `motionrecorder.toggle` | — |
| (ninguno) | `ui.window content="Debug/Console Variables"` | 41 (`` ` ``) con modificador 1; también 84 |
| (ninguno) | `Tool.ConsoleSynergyServer.ToggleFocus`, `Debug.ErrorList.Open` | — |

`console.cmd cmd="<comando>"` lanza cualquier comando de consola desde un atajo.

## En el exe
- En memoria del juego comercial están `IMGUI`, `debugimgui`, `cheat_menu.juice` y `ExecuteCommand`.
- Como cadena del ejecutable solo hay dos comandos: `console.cmd` (`0x60c7530`) y
  `Rogue.FreezePlayerInputToggle` (`0x61171b8`). Los demás solo aparecen en memoria de datos.
- Clase de `console.cmd`: ficha `0x60c7570`; `GetName` en `0x32c78e0`; fábrica `0x32af150` (reserva 0x40
  bytes, vtable `0x60c74f8`); destructor `0x329e880`; ejecución en el slot 1 = `0x32cb8e0` -> `0x32b27a0`
  -> `0x106a64d0`, **región ofuscada/virtualizada**. Slots 2-6 triviales.
- Conclusión: el despachador existe, su ejecución está protegida; llamarlo a ciegas desde la DLL es
  arriesgado.

## Por resolver
Cómo se abre el menú o la consola en la versión comercial (tecla, bandera de arranque o ajuste) y cómo
invocar un comando sin pasar por la región virtualizada.
