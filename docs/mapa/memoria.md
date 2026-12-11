# Mapa: objetos en memoria de `afop.exe`

RVA = desplazamiento en el volcado `work/afop_mem.bin` (`base+…`). Valen para la versión volcada.
Funciones con nombre: `docs/motor/exe.md`. Parches: `docs/motor/parches-memoria.md`.

## Campos de objetos
| Objeto | Desplazamiento | Qué es | Cambiarlo | Estado |
|---|---|---|---|---|
| Datos del arma | `+0xd6` | `myShouldIgnoreSafeZone`; 0 = no apunta ni dispara en zona segura | Poner 1: parche `ignorar_zona_segura` | probado |
| Entidad | `+0x5d8..+0x5de` | Contadores de volúmenes por tipo; `IsInSafeZone` = `[+0x5d8] > 0` | A 0 no desbloquea el disparo | descartado |
| Entidad | `+0x5f0` / `+0x5f8` / `+0x5fc` | Lista de volúmenes que la contienen (puntero, nº, capacidad); 4 en aldea, 1 fuera | Vaciarla no desbloquea | descartado |
| Entidad | `+0x248` | Componente de inventario/munición | — | probado |
| Entidad | `+0x250` | Soporte del arma en mano | — | probado |
| Soporte | `+0x3e40` -> `+0x28` | Moneda (munición) del arma en mano | — | probado |
| Soporte | `+0x3e74` | Tipo de munición | — | probado |
| Agente | `+0x488` | Puntero a su facción; relación en `+0x30` (hostil si >= 3) | — | probado |
| Facción | `+0x25` / `+0x24` | Es facción del jugador / facción por defecto | — | probado |
| Entidad | `+0x514` | Tipo: 2 = jugador, 1 = NPC (86 agentes medidos) | — | probado |
| Entidad | `+0x4d8` | `0x9a5e60` sale si `!= 0` | Escribir 1 cerró el juego | sin fiabilidad |
| Objeto de animación | `+0x2808` / `+0x2828` | Variables `InSafeZone` / `ShouldIgnoreSafeZone` | Las escribe código nativo | visto |
| Registro de impacto | 0x1f0 bytes | Elemento que recorre `0x9ed509` | — | visto |
| `AnimationDatabaseEntry` (planificador) | `+0x10` | `myState` (texto, no enumeración); lector `0x1f54110`. Quién pide el estado al animsys: sin localizar | — | visto en el volcado |
| Apariencia del jugador | `+0x5e8` / `+0x5ec` | `PlayerCharacterType` (1 = Adult) / es hombre; constructor `0x36a8110` | Elige el perfil (`jugador/tipos-de-personaje.md`) | visto en el volcado |

| Personaje (`0x6193a80`, `0x5975c38`) | `+0x70` | Posición: x, altura, z (float) | Solo leído | visto en vivo |

## Globales y registros
| Qué | RVA | Nota |
|---|---|---|
| Descriptor `RClient_LocalPlayerInSafeZone` | global `0x9ae1780` | Getter `0x35ac950` (`mov rax,[…]; ret`), usado por puntero |
| Registro de `RClient_LocalPlayerInSafeZone` | `0x36174d6` | — |
| Registro de `Agent.IsInSafeZone` | `0x1d64b51` | — |
| Registro de `myShouldIgnoreSafeZone` | `0x2820c9d` | — |
| Registro de variables de animación | `0x3e2ce48` / `0x3e2ce5e` | `InSafeZone` / `ShouldIgnoreSafeZone` |
| Selector de perfil del jugador | `0xf594650` (trampolín `0x2a6e240`) | `ajustes + 8 + tipo*0x280`; mujer adulta `+0xc88` |
| `GlobalCharacterSettings` | `[[0x98adbb8]+0xd0]` | Lector de campos `0xf5e2410`; campos del perfil `0x2bb8800` |
| Clase del personaje jugador | vtable `0x6193a80`, constructor `0x36a3d70` | Slot 25 `0x3773340`: «grafo listo», monta el visual; tipo `+0x200`, sexo `+0x204`, apariencia `+0xa88` |
| `SetCharacterType` | `0x3819ef0` | `(personaje, &tipo)`; solo remonta con tipos 1, 3, 4 |
| Búsqueda de widget bajo el cursor | `0x194d7a0`, recursión `0x19f1430` | Lo que ejecuta el hilo principal en la pantalla de carga |
| Cadena `console.cmd` | `0x60c7530` | Ficha `0x60c7570`, vtable `0x60c74f8` |
| Cadena `Rogue.FreezePlayerInputToggle` | `0x61171b8` | — |
| Rachas de `cc` (>= 44 bytes) | 108; la primera cerca de `0x1055` | Cuevas para código con salto `e9 rel32` (±2 GB) |

## Estructura del exe
- Sin RTTI. Los nodos de guion se registran de forma perezosa: no hay punteros a sus cadenas en el volcado.
- Nodos de acción: `Execute` en el slot 80 u 82 de la vtable; nodos de condición: slot 12.
- Cada comando de consola es una clase: `GetName` = `lea rax,[cadena]; ret`, fábrica que reserva 0x40
  bytes, método de ejecución en el slot 1.
- Base de imagen del proceso volcado: `0x7ff76a000000`.
