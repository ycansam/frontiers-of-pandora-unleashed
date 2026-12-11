# Máquina de movimientos de Avatar: The Game (`movemgrnamed.bin`)

Ruta extraída: `work/avatar_pak/data/graphics/move/movemgrnamed.bin` (con nombres) y `movemgr.bin` (sin ellos).
Lector: `conversor/lectura/movimientos.py`.

## Contenido leído
- Magia `MVM`. Los objetos llevan una etiqueta de 4 letras escrita al revés, tras `FF FF FF FF`; la marca
  `B1 68 DE 3A` encabeza referencias y contenedores.
- Tabla de 141 variables (`Speed`, `HeadingAngle`, `TurningAngle`, `Stance`, `EquippedWeapon`…), con sus
  valores si son de lista. Cada registro: u32 tipo, 1 byte, nombre; tipo 5 añade u32, u32 n y n cadenas.
- Estados `MvST` (1374), grupos `MvGr` y rutas de animación `AnPa`.
- Condiciones (1120): `McIF` intervalo, `McIA` intervalo de ángulo en radianes, `McII` entero,
  `McEB` booleano, `McEI` valor de lista. Referencian la variable por índice y nombre.
- Objetos `AtIK`: definiciones de IK (p. ej. `IKPath_L Hand`), sin leer.

## Sin descifrar
- Anidamiento: qué condiciones y animaciones cuelgan de cada grupo y estado. `FE FF FF FF` cierra listas,
  pero la forma de cada tipo de nodo varía y un lector por tipo fijo no cuadra.
- El lector asigna cada animación al último estado anterior en el archivo: no sirve para ejecutar la máquina.
