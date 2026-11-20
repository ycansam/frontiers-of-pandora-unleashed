# Jugador: cambio de tipo, carga del grafo y equipo (comprobado en vivo y en el desensamblado)

RVA del volcado `work/afop_mem.bin`; el código `>0xa62d000` está virtualizado y no se lee. Perfiles y selector: `tipos-de-personaje.md`.

## `SetCharacterType` `0x3819ef0(personaje, int* tipo)`
- Si el tipo es el mismo, sale. Si no: `+0xff1=1`, `+0x200=tipo`, `+0x980` = cadena `myGraphObject` del perfil (`0x3299560` solo
  asigna la cadena si cambia), `+0xd84=2`. Si `[+0x9e8] != 0` salta por la tabla `0x381a024` (`cmp eax,5`):
| Tipo | Destino | Hace |
|---|---|---|
| 1, 3, 4 | `0x3819ff5` | montaje `0x381b510` y `0x169b220(+0x9e8, cfg+0xaf8)` |
| 0, 5 | `0x3819ffd` | solo `0x169b220(cfg+0xaf8)` |
| 2 (Polilla) | `0x381a01b` | `0x169b220(cfg+0xb30)` |
| > 5 | sale | nada (con `tipo6_*` el 6 va a `0x3819ffd`) |
- `0x169b220(entradas, desc)`: guarda en el mapa `entradas+0x248` la clave `[desc+0x30]` con valor `[desc+0x18]` y marca `+0x120 |= 0x40`.
- El tipo que recibe el selector al **crear** el jugador (`0x372df40`) sale de `[r15+0x2a0]` (`0x372e07d`), no de `+0x29c`.

## Cargar y promover el grafo
- Cargador real: método virtual 24 del personaje (`0x37a6d60`, vtable `0x6193a80+0xc0`): copia la ruta de `+0x980`, busca el contenedor
  por nombre de entidad (`0x3594830`), si no existe lo crea (`0x3707bb0`) y lo deja en `+0x9d8`. Fallo al llamarlo a mano:
  `[P+0xe8]` es nulo (`0x38e3300`). Lo despacha el motor (código virtualizado): no se llama desde fuera.
- Método 25 = «listo» `0x3773340`: `+0x9d0 = +0x9d8`, `0x3818ab0`, `+0x9d8 = 0`, alta en la escena y, si `[+0x1f8] != 0`, `0x381b510`.
- Tras `SetCharacterType` el aspecto cambia en unos segundos (carga diferida). Un grafo que el motor no acepta deja el anterior.

## Montaje `0x381b510` (solo tipos 1, 3, 4)
Crea una apariencia nueva de 0x6b0 bytes (`0x36a8110`, tipo en `+0x5e8`, sexo en `+0x5ec`), añade las piezas del perfil
(`0x36f09d0`: entradas de 0xf0 bytes con `+0xd2=0`), llama a `0x3817e60` y `0x3737ff0` (virtualizadas) y lanza la carga (`0x36f2bf0`).
Las 7 entradas `+0xd2=1` de la tabla de la apariencia son texturas de personalización (cuero, tela), no equipo.

## Equipo del jugador y tipo 2
- El equipo Na'vi (torso, cintura) se instancia por el sistema de equipamiento, no por el perfil. La Polilla no lo muestra
  por `0x36a8337` (`this+0x99 = [+0x514]==2 && [+0x200]==2` en `0x36a8230`) y por `0x4298964` (no enlaza el montador `0x4207320` al crear).
- Con `+0x200 = 2` también cambian la cámara y los controles (sitios `cmp [..+0x200],2`: `0x3664b5a` cámara/HUD; `0x40e9f4d`, `0x40e9f6d`, `0x40ea658`
  códigos de habilidad; `0x37a6f58` cargador). Poner `2->6` en los 23 sitios restantes a la vez deja al soldado flotando: solo `0x36a8337` hace falta.
- Entre Na'vi, Polilla y RDA el objeto personaje casi no cambia (tipo, `+0x5e8`, `+0x8f8` y transformaciones): la diferencia está en el grafo, el descriptor y esos sitios.

## Medir con Frida
Los ganchos `Interceptor` no se ven si la llamada sale de un trabajo ya ejecutándose dentro de otro gancho. Muchos ganchos activos
(registrador del montaje, manejador de excepciones) bajan los fps: descargarlos tras medir. Método: `vivo.md`.
