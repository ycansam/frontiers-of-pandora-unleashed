# Jugador: armas y munición

## Armas (datos)
- Modulares: base + partes (guts, barrel; arco: grip / string / limb). El modelo está en
  `myGearGraphFilename` de la base (`…/blueitem/item_*weapon_base_*.blueitemtype`, Juice texto).
- El nombre visible no está en el objeto: va por GUID a la localización (`docs/formatos/otros.md`).
- El juego carga todos los `.blueitemtype` al arrancar (cientos de miles de peticiones hasta el menú).
- Munición al recoger: `myDefaultPickupAmmo` en `item_projectile_ammo_assaultrifle_default` y
  `…_stagger` (mod `rifle_ammo`, instalado).
- `myShouldIgnoreSafeZone`: ver `docs/jugador/zona-segura.md`.

## Munición en el motor (probado)
- Es una «moneda» por tipo de munición del arma.
- Reserva = `min(capacidad, cantidad en cartera)`: `base+0x27beb30(componente, moneda, tipo)`; 29 llamadores.
- Cargador: `base+0x27a8ca0(componente, moneda, tipo)`; 42 llamadores, entre ellos la comprobación de disparar.
- Componente = `[[entidad]+0x248]`. Moneda del arma en mano = `[[soporte+0x3e40]+0x28]`, con
  soporte = `[ent+0x250]`; tipo de munición en `soporte+0x3e74`.

## Munición ilimitada (DLL, probada con el rifle)
| Parche | RVA | Qué hace |
|---|---|---|
| `balas_reserva_real` | `0x27bec0c` | Quita el `min`: reserva ilimitada |
| `balas_cargador_real` | `0x27a8ce2` | El cargador devuelve 30 |

Valen para el arma en mano y permiten disparar con 0 balas.

## No funciona
| Intento | Resultado |
|---|---|
| Envoltorios `base+0x27beae0` / `0x27a8d10` (parches `balas_reserva`, `balas_cargador`) | Los lee el HUD, no la comprobación de disparar; devolver constantes cierra el juego al cambiar de arma |
| Nodo del contador `base+0x3f59bf0` | No se ejecuta nunca |
| Setter `base+0x282bf70(componente, cantidad, moneda)` | Es el de `Script:Ammo:GiveAmmo`, pero para la moneda genérica |
| Parche `balas_contador` (`0x1d1601e`) | Desactivado |

## Nodos de guion relacionados
- `Script:Ammo:GiveAmmo` (da munición genérica), `Script:AgentAddItemToInventory` (añade objetos).
- Localizar el `Execute` de un nodo: `python -I tools\exe.py node "Nombre:Del:Nodo"`; después contar
  llamadas con Frida para saber cuál usa el juego (`docs/motor/exe.md`).

## Otros mods del jugador
- `health_x100`: `stat_core_base_tier1_health_gear.mstat` x100 (vida de equipo). Instalado.
- `test_inventory`: 59 parches de prueba de inventario. Instalado.
