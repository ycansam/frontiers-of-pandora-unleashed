# Jugador: cuerpo, esqueleto y animación (jugador como soldado RDA)

Elementos y rutas: `docs/mapa/jugador.md`, `docs/mapa/jugador-rig.md`. Formato de clips: `docs/formatos/anim.md`.
Soldado RDA vigente: `tipo-rda.md`.

## Cómo se monta el jugador
1. **Rig** `p_body_01_m_rig` (los dos sexos): dos ranuras de animación.
   - `Main` (3ª persona): `prefab:Skeleton` -> `MMAFile` (el esqueleto es la lista de nodos de ese `.mmb`),
     `prefab:Reflex` (huesos secundarios) y `prefab:AnimSys` `Player_Third_Person_Animsystem`.
   - `FirstPerson`: esqueleto `p_body_01_fp_m.mmb` (pelvis, cuello y brazos), su reflex y
     `Player_First_Person_Animsystem`.
   - Cabeza: esqueleto facial propio (`p_head_01_m.mmb`, `Player_Head_animsystem_01`, RigLogic `.rlcdc`).
2. **Piezas** (grafos de equipo que se cuelgan del rig): cuerpo `p_body_01_{m,f}`, brazos de 1ª persona
   `p_body_01_fp_{m,f}`, cabeza `p_head_NN`, pelo y equipo. Cada `prefab:MeshSkinned` da `MeshName`,
   `ModelFile`, sombreador y texturas; la malla se une al esqueleto por nombre de hueso.
3. **Animsys de 3ª persona**: árbol de estados; sus 1.329 clips se piden como archivo **la primera vez que
   se reproducen** (no al cargar). El clip mueve los huesos por nombre y trae sus longitudes.
4. **Cámara de 1ª persona**: sigue el hueso de cámara del esqueleto de 3ª persona (`cameraBoneID` =
   `CameraMarker`, pista animada en 544 clips `tpp*`). El rig de brazos se coloca respecto a la cámara
   (su `CameraMarker` vale 2,72 m también agachado), no respecto al suelo. Por eso `myStandHeight` no
   mueve la cámara.

## Qué decide cada cosa
| Aspecto | Lo decide | Dato |
|---|---|---|
| Proporciones del cuerpo visible | Traslaciones de los clips (no el `.mmb`) | Constantes y rangos del bloque ACL |
| Altura de la vista en 1ª persona | Pista del hueso de cámara en los clips `tpp*` | Na'vi 2,72 m de pie |
| Cápsula de movimiento | `controllersettings.juice` | `myStandHeight`, `myCrouchHeight`, `myCharacterRadius` |
| Cajas de impacto y línea de visión de la IA | `playerhitboxstates.juice` (`AgentCollisionModel myPlayerCharacter`) | Por estado (`myDefault`, `myAiming`, `Crouch`, `myDowned`, `myLyingDown`, `FlyingMount`): `myEyeOffset`, `myLOSOffset`, `myAimTargetOffset` y cajas `myHead/UpperBody/LegsHitbox` (`mySize`, `myOffset`) |
| Cámara de 3ª persona a pie | `camerapresetsettings.juice`, 119 `UnmountedThirdPersonCameraPreset` | `myAnchorOffset` (0,65; 2,2; 0 de pie), `myCameraDistance` |
| Cámara simulada | `playergameplaysettings.juice` | `mySimulatedThirdpersonCameraBoneOffset` 0,3; 2,45; −0,2 (agachado 0,3; 1,3; −0,2) |
| Visibilidad del cuerpo en 1ª persona | Compuesto `third person visibility` dentro de cada grafo de pieza | Se conserva si la pieza se cambia por cadenas, no si se sustituye el archivo |

## Reglas comprobadas
- Solo el rig (esqueleto y reflex humanos: `hmn_body_01_m.mmb`, `Human_Reflex`) y el rig + animsys con
  `Do_Not_Delete` cargan la partida (log medido: tras el animsys siguen `gear/p_body_01_f`, el reflex y el
  mundo). El resto de variantes no están medidas. El ragdoll y `player_bionik_solver_rig.biksolver` del
  jugador citan 142 y 13 huesos Na'vi (`C_hair_*`...) que el esqueleto humano no tiene; el animsys se
  parchea al solver `human_bionik_solver_rig`, cuyos huesos son todos humanos.
- Los nombres de malla del `.mmb` del torso RDA son `Body_mesh`, `Vest_Mesh` y `Accesories`; un grafo que
  pida otro nombre (p. ej. `Upperbody`) no encuentra malla.
- Un clip Na'vi sobre el esqueleto humano estira el cuerpo a proporciones Na'vi. Con las traslaciones
  cambiadas por las del humano y las rotaciones intactas, el clip sirve para el humano (misma orientación
  de articulaciones).
- El humano no tiene `CameraMarker`: la pista se renombra en cada clip a `Do_Not_Delete` (nodo raíz libre
  del esqueleto humano) y la cadena `CameraMarker` del animsys, igual.
- Clips que también usa el animsys del Ash (4 de los del jugador) no se tocan: los comparten los Na'vi.

## No funciona
| Intento | Resultado |
|---|---|
| Cambiar solo la malla del cuerpo en `p_body_01_f` (malla humana sobre esqueleto Na'vi) | La carga se queda al 18 % |
| `myStandHeight` / `myCrouchHeight` para bajar la cámara | Cambia la cápsula, no la vista |
| Reemplazo del rig Na'vi por rig humano al crear (mod `jugador_rda`, retirado) | «Continuar» se queda en la pantalla de carga (el arranque y el menú sí funcionan); variante culpable sin determinar |
