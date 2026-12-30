# Round 02 (Game) — Rig, expresiones y blend shapes

Estado: **preparación para animación** (no producción final). Todo procedural y
verificado en las láminas `*_expressions.png`.

## Sistema facial (funcional en el .blend)

- **Ojos por capas** alineados a la normal de la superficie de la cabeza:
  globo oscuro + iris/pupila achatados + 2 brillos, agrupados bajo
  `{P}_L/R_EyePivot` (centro del globo) ⇒ mirada = rotar el pivote
  (pitch = rotación X, yaw = rotación Z en mundo).
- **Párpados** `{P}_L/R_Lid`: esfera con la geometría desplazada
  (−0,10·f + 0,20·up)·R y origen en el centro del globo ⇒ parpadeo/sueño =
  rotar el párpado alrededor del eje `right` del ojo (en la práctica,
  rotación X mundo ±grados; ver tabla de expresiones).
- **Cejas** `{P}_Brow_L/R`: cápsulas independientes (trasladar/rotar).
- **Boca-biblioteca**: 7 mallas por personaje en el mismo ancla
  (`{P}_MouthSmile/Grin/O/BigO/Sad/Flat/Yawn` + lengua/dientes/colmillo como
  piezas del mismo grupo de visibilidad). En el .blend y en los GLB solo la
  neutra (`MouthSmile`) es visible; las demás quedan ocultas listas para
  convertirse en morph targets.
- **Tilt de cabeza**: rotar el grupo de piezas de cabeza (objetos raíz sin
  padre) alrededor del pivote de cuello (A z=1,14 · B z=1,16 · C z=1,16).

### Tabla de expresiones aplicada (de las láminas)

| Expresión | Boca | Párpado | Mirada | Cejas | Cabeza |
|---|---|---|---|---|---|
| Neutral | Smile | 0° | — | base | — |
| Happy | Grin | +18° | pitch −6° | +0,025 z | (−3°, 0, +3°) |
| Curious | O | −6° | pitch −10°, yaw +18° | R +0,045/rz+0.35 | (−4°, 0, +10°) |
| Confused | Flat | +6° | yaw −16° | L rz+0.5 / R rz−0.45 | (+2°, 0, −6°) |
| Surprised | BigO | −16° | pitch −14° | +0,05 | (−8°, 0, 0) |
| Sleepy | Yawn | +42° | pitch +22° | −0,01 | (+12°, 0, +5°) |
| Sad | Sad | +10° | pitch +16° | interior ↑ (rot Y ∓28°) | (+10°, 0, −3°) |
| Excited | Grin | −8° | pitch −8° | +0,04 | (−3°, 0, −4°) |

## Armature (por personaje, en su colección)

18–20 huesos, **sin pesos todavía** (pintado pendiente):

`Root → Spine → Neck → Head` ·
`UpperArm.L/R → Forearm.L/R → Hand.L/R` (L = lado −X del modelo, R = +X) ·
`Thigh.L/R → Shin.L/R → Foot.L/R` ·
firma: A `Ear.L/R`, `Tail.01/02` · B `FinEar.L/R`, `Crest`, `Tail.01` ·
C `Antenna.L/R`. Objetos-pivote reutilizables: `{P}_EyePivot` (mirada),
`{P}_Lid` (parpadeo), pivotes de pétalos solo en la v1 plush.

## Shape keys ya creadas (en cada cabeza)

`Basis` + `HappyCheeks` (mejillas ↑/afuera), `BrowRaise` (frente ↑),
`SmileWide` (comisuras ↑/afuera), todas a valor 0. En producción: sustituir la
biblioteca de bocas por morphs (`MouthSmile/Grin/O/Sad…` como targets con el
grupo de visibilidad pesado a la malla de la cabeza), blink como shape key o
rotación de párpado, y pesos del armature (cabeza/cuello 1,0 en su zona;
huesos de firma con influencia decreciente).

## Clips previstos (sistema PetViewport → clips GLB)

`idle` (respiración: escala pecho + bob de cabeza, parpadeo natural,
mirada sigue al usuario) · `happy` (saludo: Forearm.R oscila, orejas/aletas
con lag) · `curious` (tilt + mirada) · `surprised` (salto squash: Root escala
z 0,85→1,08 con estiramiento) · `sleepy` (nod + respiración lenta) ·
`excited` (saltitos repetidos + cola/antenas con física secundaria) ·
`affection` (inclinarse hacia cámara + ojos cerrados felices).
