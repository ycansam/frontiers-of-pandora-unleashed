# Motor: análisis de `afop.exe`

## Reglas
- **No tocar `afop.exe` en disco.** Todo cambio va en memoria con la DLL (`docs/motor/parches-memoria.md`).
- Analizar el **volcado**, no la memoria viva: los barridos con Frida son lentos y bloquean el juego.
- Frida: hooks `Interceptor` de solo conteo y lecturas/escrituras de datos sí. **Stalker no** (cierra el
  juego). Parchear muchos sitios a la vez lo cuelga. Sin funciones «calientes» en los conteos.
- Medir siempre con la partida cargada.

## El ejecutable
- Steam, Denuvo/VMProtect. Empaquetado: secciones `.xtext/.xcode/.sbss` (~170 MB) que se descomprimen al
  ejecutar; 355 MB en disco. Ghidra no termina (330 s).
- Volcado del módulo ya desempaquetado: `tools/dump_module.py` -> `work/afop_mem.bin`. RVA = desplazamiento.
- Partes del código están virtualizadas (p. ej. `0x106a64d0`, destino del despachador de comandos).

## `python -I tools\exe.py <orden>` (segundos, sobre el volcado)
| Orden | Qué da |
|---|---|
| `build` | Índice de referencias (`work/afop_xref.npz`), una vez, ~6 s |
| `str "texto"` | Dónde está la cadena y quién la carga |
| `to <rva>` | Quién referencia la dirección (`lea`/`mov` rip, `call`, `jmp`) |
| `ptr <rva>` | Punteros de datos hacia esa RVA (tablas, vtables) |
| `fn <rva>` | Inicio de la función que la contiene y sus llamadores |
| `dis <rva> [bytes]` | Desensamblado (objdump) |
| `vt <rva> [n]` | Tabla virtual |
| `node "Nombre:Del:Nodo"` | Función `Execute` de un nodo de guion |
| `hex` / `sig <rva> [n]` | Bytes para `expect` de `kit rt`; `sig` comprueba que es seguro parchear |

## Medir en vivo: `kit fn`
- `kit fn list|add|script` sobre `runtime/funciones.json` (17 funciones; `caliente` = decenas de miles/s).
- `kit fn script [nombres]` escribe `work/medir.js` (conteos; resultado cada 5 s en
  `work/medir_resultado.txt`). Cargarlo con REA (`start_frida_session` + `load_frida_script` con `path`)
  sobre el pid de `afop.exe`. Comparar con y sin el mod jugando con normalidad.
- Probar un parche en vivo: `kit rt script <nombre>` (`Memory.patchCode`).

## Funciones identificadas (RVA)
| Función | RVA | Nota |
|---|---|---|
| `IsHostile` (relación) | `0x1daba90` | `[agente+0x488]+0x30`; hostil si >= 3. Caliente |
| `IsHostile(a,b)` percepción | `0xd13100` | Llama a la anterior. Caliente |
| `AgentIsHostileNode` | `0xccf780` | Nodo BT; no lo ejecutan los Na'vi |
| `AgentGetClosestValidHostile` | `0xcceeb0` | Manda petición a `0x2a4c070` |
| `HasAgentTarget` | `0xcd4f90` | 0 = el NPC no ha elegido objetivo |
| `DetectionHitRegistered` | `0xcce4a0` | 0 = no percibe al jugador |
| `SetAlertLevel` | `0xc1bd20` | Slot 82 de su vtable |
| `ClearHostileTarget` | `0xc86700` | Slot 80 |
| `VAHasPlayCAPOrder` | `0x11d7ce0` | Árbol `navi_settlements` |
| `VAHasAnyMoveBaseOrders` | `0x11f4720` | Árbol `navi_settlements` |
| `VAHandleAllMoveBaseOrders` | `0x1278030` | Pone `Passive` y borra el objetivo hostil |
| `SpawnNPCNode` | `0x11e8800` | No lo usan los Na'vi de aldea |
| `AgentSpawnedFromVirtualListener` | `0x22adf30` | Escucha, ~1.400/s. Caliente |
| Disparo del jugador | `0x9a5e60` | Una llamada por disparo (rdx = tirador, `[+0x514]==2`); llamador `0x9ed509` |
| `IsInSafeZone` | `0x1daabd0` | `[ent+0x5d8] > 0` |
| Entrada / salida de zona | `0x1e0b750` / `0x1e0e670` | Rellena la lista: `0x1e09040` |
| Getter `myShouldIgnoreSafeZone` | `0x2831320` | Lee `arma+0xd6` |
| Munición: reserva / cargador | `0x27beb30` / `0x27a8ca0` | `docs/jugador/armas-y-municion.md` |

Campos de objetos, globales y huecos de código: `docs/mapa/memoria.md`.
