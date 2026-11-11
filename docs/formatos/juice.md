# Formatos: Juice, binjuice y texto Lua

## Juice de texto
- Declarativo: `include "ruta"` en cabecera y bloques `Tipo nombre < uid=… > { campos }`.
  Ejemplo de tipo: `BlueItemTypeWeapon`. Referencia a otro objeto: `campo < uid=X > = Nombre uid`.
- Extensiones: `.juice` (algunas), `.blueitemtype`, `.mstat`, `.mcraftingrecipe`, `.msciencedatatype`,
  `.mgameplayeffectgroup`, `.fruit`, `.mdynamicpropspawninfo`, `.mblackboardset`, `.mbehaviormodules`,
  `.bpanimations`.
- Editor: `tools/creationkit/juice.py` (ops `set`, `scale`, `replace` con `find` / `with`).

## binjuice
- Cabecera `binjuice\0<número>\0`. Extensiones: `.mnpc`, `.mtalent`, `.mtalentrules`, `.mreward`,
  `.mattrib`, `.mgearset` y la mayoría de `.juice`.
- Es texto Juice en piezas separadas por NUL: una línea = piezas con 1 NUL; fin de línea o sangría =
  varios NUL; `uid=X` va como `uid`, `X`.
- Reescribir las piezas devuelve los mismos bytes (7.014 archivos probados).
- Editor: `tools/creationkit/binjuice.py`. Ops: `set` y `scale` (sobre la pieza siguiente a la clave),
  `replace_token`, `insert_field`, `insert_include`, `insert_block`. `replace` no vale en binjuice.
  El kit lo muestra como texto Juice (`kit show`).
- **Número de cabecera:** no es tamaño ni recuento. Es igual en archivos de la misma estructura (886
  valores en 7.867 archivos) y cambia si cambian los campos presentes: parece una firma de la
  estructura. Los cambios que no alteran la estructura funcionan sin tocarlo.
- Buscar a mano: `data.replace(b'\0', b' ').split()`.

## Texto Lua-table
- Capas `blue/templates/<id>/entities/<uid>/layerdata.mlayer`: empiezan por `{ content = {`. Contienen
  volúmenes (`coreVolume`, `modifiers`) y puestos `LandmarkNPCSlot`. Ops del kit:
  `deactivate_volume_type`, `remove_volume_modifier`. El juego no las carga como archivo suelto.
- Variables de pizarra `blue/blackboard/variables/<uid>.mblackboardvariable`: `defaultValue`, `name`,
  `ownerType` (World, LandmarkEntity…), `valueType` (Bool, Int…). Los valores reales los ponen los
  guiones en juego, no el defecto.
- Atajos `snowdrop/faceman/keybinds.mkeybinds`.

## Otro texto plano
`.mvar`, `.mtemplate`, `.manimsubsyslight`, `.mshader`, `.locpack` (CSV).

## Clasificación completa
`python -I tools\kit.py formats` clasifica las 336 extensiones (texto / binjuice / binario); informe en
`work/formatos.txt`. BV2: `docs/formatos/bv2.md`. Localización y resto: `docs/formatos/otros.md`.
