# Contrato de gestos y animación de la mascota (Pip V9)

Complemento de [`pet-architecture.md`](./pet-architecture.md) §6 y `PROJECT_SPEC.md` §11.

> **Estado vigente (1 ene 2027):** el activo de runtime es **Pip V9**
> (cuerpo continuo + rig de 53 huesos + orejas redondeadas originales de V5 +
> exportación optimizada):
> `apps/web/public/pet/pip-baby-v9-rig.glb?v=1` (+ LOD `pip-baby-v9-lod.glb?v=1`),
> 25 mallas, 53 joints, 30 morphs, 31 clips corporales + 16 `face_*` + 7
> `viseme_*` = 54 animaciones, 4.442.836 bytes (LOD 3.083.236 bytes, 23.649
> tris). La narrativa histórica de V4 (rig bípedo de 37 huesos,
> 28 clips, iteraciones anteriores) se conserva en
> [`docs/archivo/pet-gestures-v4.md`](../archivo/pet-gestures-v4.md); **no es
> el contrato vigente**.

## 1. Separación de capas

```
Evento/interacción ──► Estado + Reacción ──► Director + IdleScheduler ──► Clip + capas ──► Rig
(App.tsx, determinista) (semántica)         (poses base y one-shots)       (runtime)      (huesos + morphs + procedural)
```

- **Estado (`PetAction`):** `idle`, `listening`, `thinking`, `speaking`, `happy`,
  `learn`, `curious`, `confused`, `error`, `eat`, `play`, `affection`, `sleep`.
- **Reacción:** gesto transitorio superpuesto a la cara del estado (`surprise`,
  `delight`).
- **Gesto:** dato declarativo `{ face: pesos de morph, body: { tilt, hop } }`.
  La parte facial la aplica `rig.ts`; el cuerpo lo aportan los clips del GLB
  (el `hop`/`tilt` de `body` solo se usa en el fallback sin clips).
- **Rig:** 53 huesos (`root`, `hips`, `spine_01/02`, `chest`, `neck`, `head`,
  `jaw`, `tongue_01/02`, mejillas `cheek_L/R`; orejas 2×2, antena 3, bufanda 3,
  cola 5; por lado `shoulder`, `arm_1/2`, `hand`, `finger` (+ `in`/`out`),
  `leg_1/2`, `foot`, `toe` (+ `in`/`out`)) + 30 morphs. Sin twist inertes ni
  ControlRig exportado.
- **Quién decide:** la IA nunca elige gestos ni animaciones; `App.tsx` deriva el
  estado de `outcome/status` y `PetDirector` lo convierte en clip/acción.
- **Personalidad y vitalidad:** bandas `low/medium/high` y `mood/energy` del
  backend modulan gesto facial, pesos del planificador de idle y tempo.

## 2. Vocabulario canónico de morphs

`RIG_MORPHS` en `apps/web/src/pet3d/expressions.ts` es la única lista válida.
`PIP_V9_RIG_MORPHS` declara los 30 morphs del GLB (los nombres internos de
nodos/materiales `PipV4_*` del GLB se conservan por compatibilidad):

| Familia | Morphs |
|---|---|
| Párpado superior | `blink`, `half`, `sleepy`, `sad`, `lid_raise` |
| Párpado inferior | `smile`, `joy` |
| Boca | `smile`, `open_happy`, `o`, `frown`, `wavy`, `tiny`, `yawn` |
| Cejas | `brow_up`, `brow_inner_up`, `brow_down` |
| Mirada | `gaze_left`, `gaze_right`, `gaze_up`, `gaze_down` |
| Cuerpo/postura | `perk`, `droop` |
| Visemas | `viseme_a`, `viseme_e`, `viseme_i`, `viseme_o`, `viseme_u`, `viseme_m`, `viseme_fv` |
| Mandíbula | `jaw_open` (derivado de la apertura en `resolveFacialPose`) |

## 3. Biblioteca de gestos por estado (`GESTURES`)

| Estado | Cara base | Clip base (GLB) |
|---|---|---|
| `idle` | `smile .22`, `joy .08` (+ `vitalFace`) | `idle_breath` o `idle_bored` (energía <35 / sleepy); one-shots y secuencias del `IdleScheduler` |
| `listening` | `perk .65`, `brow_up .25`, `o .28`, `smile .2`, `joy .12` | `listening_base` |
| `thinking` | `half .55`, `wavy .7`, `brow_inner_up .25`, `droop .25`, `gaze_up .5`, `gaze_left .3` | `think_paw` (loop) + `HeadController` en modo `thinking` |
| `speaking` | `smile .32`, `joy .1`, `perk .15` + capa de habla | `speaking_base` |
| `happy` | `open_happy .82`, `smile .48`, `joy .9`, `perk .55` | `happy_bounce` |
| `learn` | `open_happy .95`, `smile .45`, `joy .95`, `perk .8`, `brow_up .3` | `learn_eureka` + reacción `surprise` |
| `curious` | `o .7`, `perk .6`, `smile .2`, `joy .1`, `brow_up .3`, `gaze_up .25` | `curious_tilt` |
| `confused` | `half .45`, `wavy .85`, `brow_inner_up .7`, `brow_down .15`, `o .28`, `droop .35`, `gaze_right .35`, `gaze_down .1` | `confused_hmm` |
| `eat` | `o .5`, `smile .48`, `joy .35`, `perk .2` | `eat_chew` (loop) + reacción `delight` |
| `play` | `open_happy .85`, `smile .5`, `joy .8`, `perk .4` | `play_jump` (loop) + reacción `delight` |
| `affection` | `joy .95`, `smile .65`, `open_happy .35`, `brow_up .2`, `perk .3` | `affection_nuzzle` (loop) + reacción `delight` |
| `sleep` | `blink .92`, `sleepy .1`, `tiny .45`, `droop .72`, `smile .08`, `gaze_down .35` | `sleep_enter` → `sleep_loop` → `wake_stretch` al salir |
| `error` | `frown .8`, `sad .7`, `droop .75`, `brow_inner_up .25`, `tiny .3`, `gaze_down .25` | `error_deflate` (hold) |

`EXPRESSION_FOR_ACTION` se deriva de `GESTURES` (una sola fuente de verdad).
`GESTURE_ASYMMETRY` añade multiplicadores por lado L/R para `thinking`,
`curious`, `confused`, `error`, `listening` y `speaking`.
`vitalFace(base, action, { moodKey, energy })` añade somnolencia/droop con
energía baja y sonrisa/perk o tristeza según `mood`, sin sustituir el gesto.

## 4. Reacciones transitorias (`REACTIONS`)

| Reacción | Cara | Duración | Disparo |
|---|---|---|---|
| `surprise` | `brow_up 1`, `lid_raise 0.7`, `o 0.9` | 450 ms | Entrar en `learn` |
| `delight` | `open_happy 0.7`, `joy 0.6`, `brow_up 0.35` | 520 ms | `eat`, `play`, `affection` |

## 5. Reglas de composición (`pet3d/rig.ts`)

1. **Suavizado:** interpolación exponencial `1 − e^(−7·dt)` hacia la pose
   objetivo; los visemas se suavizan más rápido (`rate 26`).
2. **Parpadeo superpuesto:** pulso de 0,22 s cada 2,6–4,8 s; se atenúa por
   oclusión (`half`, `sleepy`, `joy`) y por el `blink` base (p. ej. `sleep`).
3. **Oclusión y presupuesto:** la suma de cierres de párpado se normaliza a ≤ 1;
   `brow_up`/`brow_down`, `smile`/`frown`, `perk`/`droop` y miradas opuestas se
   cancelan; aperturas de boca + visemas se normalizan a ≤ 1 y `jaw_open` se
   deriva de la apertura.
4. **Capacidades:** `restrictToCapabilities` filtra contra los morphs reales
   del GLB; todo peso queda en `[0, 1]`.
5. **Asimetría:** `applyFacialAsymmetry` multiplica por lado después de
   `resolveFacialPose`, usando el nombre de malla (`_L`/`_R`) como lado.
6. **Reducción de movimiento:** `prefers-reduced-motion` pausa los clips
   (`timeScale 0`), desactiva mirada/springs/parpadeo/boca y conserva la
   expresión del estado.
7. **Capa de habla v2:** `speechMouthShape(text, elapsedMs)` calcula nivel,
   apertura y redondeo; `speechMouthFrame` lo mezcla sobre la boca base sin
   tocar ojos/cejas/mirada. Con TTS real, el progreso y el RMS del audio
   modulan los visemas.
8. **Secuencias de descanso:** `lie_restPhase(idleAct)` decide la fase de sueño
   de `lie_rest` (que se ejecuta con `currentAction === "idle"`):
   `sleep_enter`/`sleep_loop` → `"sleeping"` (cara `sleep`, mirada fija, orbe
   atenuado); `wake_stretch` → `"waking"` (mismo overlay que el despertar tras
   `sleep`). `sit_rest` no tiene fase de sueño.

## 6. Runtime por capas (`PetCanvas3D.tsx` + módulos puros)

1. **Clip corporal** (`AnimationMixer` Overview): `clipPlanForAction` elige el
   clip base; `IdleScheduler` intercala one-shots (`idle_look`, `idle_shift`,
   `idle_yawn`, `idle_stretch`, `greet_wave`, `idle_sniff`, `idle_bow`) y
   secuencias (`sit_rest`: `stand_to_sit → sit_idle → sit_to_stand`; `lie_rest`:
   `sleep_enter → sleep_loop → wake_stretch`). Overlays faciales de un solo
   disparo en `IDLE_ONESHOT_FACE` (`idle_yawn`, `idle_stretch`, `greet_wave`,
   `idle_sniff`, `idle_bow`).
2. **Locomoción (`LocomotionDirector` + `StrideSync`):** `walk_loop`,
   `trot_loop`, `turn_left`, `turn_right`, `stand_idle` como override de clip;
   fase de zancada conservada al cambiar de marcha y `timeScale` sincronizado
   con la velocidad real. Factores medidos en V5.1 sobre la zancada del GLB:
   `WALK_STRIDE_FACTOR = 0.129` (0,164 m/paso · 2 pasos/s),
   `TROT_STRIDE_FACTOR = 0.198` (0,151 m/paso · 2 pasos/0,6 s), umbral de trote
   `0.30` del ancho de actor y topes de `timeScale` 2,5 (paso) / 3,0 (trote).
3. **Mirada y cabeza:** `GazeSystem` (saccades/contacto visual/puntero) +
   `HeadController` con reparto pecho/cuello/cabeza.
4. **Física secundaria:** muelles en `ear_*`, `tail_2..5`, `antenna_2/3`,
   `scarf_2/3` (y escalados en `ear_*_1`, `tail_1`, `scarf_1`) a partir de
   `ActorMotionTracker` + movimiento de la raíz del clip; en V7 los mismos
   muelles de oreja alimentan `cheek_L/R` al 55–90 % para los mechones de
   mejilla.
   **LOD móvil:** `shouldUseLod()` elige `creature.lodUrl` si
   `navigator.connection.saveData` o `deviceMemory <= 2 GB`; `?lod=1`/`?lod=0`
   lo fuerza o desactiva.
5. **Vitalidad:** `VitalityDriver` añade respiración/micro-peso/vaivén de
   bufanda (nulo en `sleep` y `reducedMotion`).
6. **Cara:** `resolveGesture` + `vitalFace` + reacciones + overlays + oclusión +
   `resolveFacialPose` + asimetría → `morphTargetInfluences`.
7. **Orbe y cámara:** brillo/chispas por estado, cámara con deriva y parallax.

Clips corporales (31): `idle_breath`, `idle_bored`, `idle_look`, `idle_shift`,
`idle_yawn`, `idle_stretch`, `greet_wave`, `happy_bounce`, `learn_eureka`,
`curious_tilt`, `confused_hmm`, `think_paw`, `speaking_base`, `listening_base`,
`error_deflate`, `sleep_enter`, `sleep_loop`, `wake_stretch`, `eat_chew`,
`play_jump`, `affection_nuzzle`, `sit_idle`, `idle_sniff`, `idle_bow`,
`stand_idle`, `sit_to_stand`, `stand_to_sit`, `walk_loop`, `trot_loop`,
`turn_left`, `turn_right`.

Clips faciales portables (23): `face_idle`, `face_listening`, `face_thinking`,
`face_speaking`, `face_happy`, `face_learn`, `face_curious`, `face_confused`,
`face_eat`, `face_play`, `face_affection`, `face_sleep`, `face_error`,
`face_surprise`, `face_delight`, `face_yawn`, `viseme_a/e/i/o/u/m/fv`. El
runtime los ignora (compone la cara con morphs); otros motores glTF pueden
reproducirlos.

## 7. Activo final, build y QA

| Dato | Valor |
|---|---|
| GLB runtime | `apps/web/public/pet/pip-baby-v9-rig.glb` (`?v=1`) + `pip-baby-v9-lod.glb?v=1` |
| SHA-256 GLB | main `09463155967ee2207760864c11805061011987de18ce179dbb19fb76e1531653` · LOD `beea68029ba77af92ce6f2a4032c2d2ad8ac6c554769e0dd85b165fe61b20547` |
| Tamaño | main **4.442.836 B** · LOD **3.083.236 B** (presupuesto ≤ 4.500.000 main) |
| Mallas / primitivas | 25 / 28 |
| Vértices / triángulos | 25.928 / 46.962 main · **23.649 tris LOD** (50,4 %) |
| Esqueleto | **53 joints** (52 deformantes + `root`) |
| Morphs | 30 canónicos (153 shape keys no-Basis en el `.blend`) |
| Animaciones | 54 (31 corporales + 16 `face_*` + 7 `viseme_*`) |
| Materiales / texturas | 18 bloques (17 nombres) / 6 imágenes; 3 materiales a doble cara |
| Fuente única | `art/mascot-design/pip-baby-v9/sources/pip_baby_v9_character.blend` |

- **Build canónico:** `flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v9/build_glb.py`
  exporta el GLB principal desde `sources/pip_baby_v9_character.blend` (31
  acciones corporales), añade los 23 clips faciales, normaliza NLA, poda solo
  los canales que permanecen en rest pose en todos los clips (106 canales),
  elimina accessors/bufferViews sin referencias y deduplica accessors/samplers;
  `--lod` decima cuerpo, cara y orejas con transferencia de morphs → 23.649
  tris. Ambos builds son deterministas.
- **Procedencia:** `author_v9.py` parte de la fuente V8 y construye el cuerpo
  continuo `PipV9_Body` con cuello real (100 % quads), transfiere pesos,
  añade `jaw`, `tongue_01`, `tongue_02` (53 joints) y reduce las texturas de
  bufanda a 512 px. Las orejas redondeadas V5, los 30 morphs y los 31 clips
  corporales + 23 portables se conservan.
- **Verificación:** `verify_glb_v9.py` (`valid: true` en main y LOD),
  `verify_visual_v9.py` (`VISUAL_CONTRACT_OK`, en CI), `verify_sources.py`,
  `qa_v9.py` (31/31 clips OK, `qa/qa_v9_report.json`), tests web y `tsc`.
- **Arte 2D:** `pip-poster.png/.webp` (`?v=7`) y `avatars/pip-v9.png` (`?v=1`)
  regenerados desde el `.blend` canónico V9 con la cara `idle` y las orejas
  redondeadas V5.
- **Publicación:** cualquier cambio de GLB exige actualizar
  `SOURCE_MANIFEST.json` y subir `?v=` en `expressions.ts`.

## 8. Legado y separación

- **Activo vigente:** solo `art/mascot-design/pip-baby-v9/` (fuentes, build,
  QA, manifiesto) y `apps/web/public/pet/` (GLB V9 main + LOD, póster y avatar
  V9). V8 se conserva como histórico; V7 en
  `art/mascot-design/legado/pip-baby-v7-final/` y tag `pip-v7-final`; V6 y
  V5.1 en `legado/`.
- **Legado documental:** `art/mascot-design/legado/` (V4, V1–V3,
  `animation-reference`, histórico V5 y `CHARACTER_DESIGN_PLAN.md`). No se usa
  en runtime, build ni CI.
- **Binarios históricos:** no están en el HEAD; se recuperan del tag
  `pip-v4-legado` (último commit con V4/V1–V3 y el GLB V4). El detalle está en
  `art/mascot-design/legado/README.md`.
- **CI (`asset-qa`):** valida solo el GLB V5 final y su manifiesto de fuentes.

## 9. V5.1 — pasada de animación y contacto (incluida en V6)

`author_v51.py` (una sola vez sobre la fuente V5) añadió capas aditivas
deterministas sin cambiar huesos, morphs, nombres ni número de clips:

- **Contacto por pata a 2 mm:** `idle_breath`, `idle_bored`, `stand_idle`,
  `speaking_base`, `listening_base`, `eat_chew`, `affection_nuzzle`,
  `confused_hmm`, `curious_tilt`, `idle_look`, `idle_sniff`; en `greet_wave` y
  `think_paw` solo las tres patas de apoyo.
- **Vida:** respiración de pecho/columna en `idle_breath` (1,7°), `idle_bored`
  (0,9°) y `stand_idle` (1,5°); `listening_base` con cabeza/cuello 9,6°/6,3°,
  orejas erguidas y cola; `speaking_base` con acentos de cabeza/pecho (4,0°);
  `eat_chew` con cabeza baja (11,1°) y masticación; `affection_nuzzle` con
  cabeza 16,7°, cuello 8,2° y cola 10,4°.
- **`think_paw`:** la pata delantera derecha sube hasta 28,6 cm y queda visible
  junto a la bufanda (`arm_R_1` 84,1° de rango), con la cabeza ladeada hacia
  ella.
- **Marcha/trote:** zancada real en el sitio (0,164 m y 0,151 m por paso) con
  la pata en apoyo a ≤3 mm y la de vuelo a 8,5/6,5 cm (paso) y 10,0/7,5 cm
  (trote), más curl de dedos en vuelo. El runtime usa los factores medidos de
  `locomotion.ts` para no patinar.
- **QA:** `qa_v5.py` comprueba ahora contacto por pata (≤6 mm), despegue de
  marcha/trote, pata levantada en `think_paw`/`greet_wave` y rangos mínimos de
  gesto; `verify_glb_v5.py` valida además que los bucles cierren tras
  normalizar el fin de pista NLA.

## 10. V6 — arte, rig y optimización (vigente)

`author_v6.py` (una sola vez sobre la fuente V5.1) produjo el activo final:

- **Arte/anatomía:** orejas nuevas erguidas y puntiagudas (`PipV4_Ear_L/R`,
  792 tris cada una, parche interno limpio, UV, `perk`/`droop`, pesos
  `head/ear_1/ear_2`, huesos recolocados); cabeza +6 %; ojos +12 % solidarios
  con párpados y brillos; cejas +10 %, nariz +7 %, boca +5 %; copete 1,55×;
  cola +16/12/22 % y elevada 2 cm; bufanda de una vuelta (se eliminó el anillo
  superior); paleta más clara lila-rosada; roughness 0,90–0,92 y sheen 0,92;
  backface culling en 16 de 19 materiales.
- **Rig:** eliminados `arm_L/R_twist` y `leg_L/R_twist` (1.240 f-curves
  retiradas de las 31 acciones) y el `PipV5_ControlRig` del `.blend`.
  **48 joints** (47 deformantes + `root`).
- **Optimización:** `PipV4_CrownTufts` (4→1 malla) y `PipV4_Scarf` (3→1):
  31 mallas / 34 primitivas (antes 37/39); 46.470 triángulos (antes 54.938);
  GLB 4.887.960 B (antes 5.425.236); 4.766 canales (antes 5.138); 3 materiales
  a doble cara (antes 19).
- **Sueño:** `sleep.droop` 0,3 → 0,72 (runtime y `face_clips.py`), con orejas
  nuevas más expresivas al dormir; la pose de dormir mantiene contacto
  cabeza-patás 3,7 mm y sin penetración.
- **QA:** `verify_glb_v6.py` (`valid: true`) y `qa_v6.py` (31/31 clips OK); la
  cola se elevó 2 cm para no penetrar el suelo en las sentadas.

## 11. V7 — peluche, mejillas, brillos y LOD (vigente)

`author_v7.py` (una sola vez sobre la fuente V6) + `make_plush_textures.py` +
`build_glb.py --lod`:

- **Peluche real:** normal map tileable 512×512 (`plush_fuzz_normal.jpg`,
  205.612 B, determinista) aplicado a Body (0,34), Tail (0,38), EarOuter (0,22)
  y Head (0,16), con UV box (7 tiles/m) en 8 mallas que no tenían UV; cejas y
  párpados quedan lisos.
- **Mejillas:** `PipV4_CheekTufts` (6 lóbulos, 252 v / 480 tris, material
  `PlushTail`) con huesos `cheek_L/R` hijos de `head` (48 → 50 joints) y
  secundaria runtime derivada de los muelles de oreja.
- **Brillos:** 4 mallas / 40 targets de morph → `PipV4_Glints` (192 v / 368
  tris, un material emisivo, 10 morphs); se elimina `PipV4_Mat_GlintSmall`.
- **LOD móvil:** `pip-baby-v7-lod.glb` con 32.702 tris (−30 %), mismo rig,
  morphs, clips, texturas y 29 mallas/primitivas; `shouldUseLod()` lo elige
  con `saveData`/`deviceMemory <= 2 GB`, o forzando `?lod=1`/`?lod=0`.
- **Presupuesto:** GLB principal 5.317.012 B (≤ 5,5 MB), LOD 4.826.876 B;
  29 mallas / 32 primitivas; 6 imágenes; 4.904 canales.
- **QA:** `verify_glb_v7.py` (`valid: true` main y LOD) y `qa_v7.py`
  (31/31 clips OK).

## 12. V8 — cierre de arte, orejas V5 redondeadas, LOD y contrato visual (histórico)

`author_v8.py` + `restore_v5_ears.py` + `build_glb.py --lod` + `verify_visual_v8.py`:

- **Materiales:** `PipV4_Mat_EarOuter` se unifica en `PipV4_Mat_PlushBody`
  (orejas externas y antena); 19 → 18 bloques (17 nombres únicos;
  `PlushTail` aparece duplicado por el exportador).
- **Orejas V5 restauradas (revisión vigente):** sustituyen a las orejas
  puntiagudas de V6 por las mallas originales de V5, anchas, laterales y de
  punta redondeada (2.187 vértices / 4.370 tris cada una; 0,487 × 0,445 m),
  con UV, pesos `head/ear_*` y morphs `perk`/`droop` intactos. Los huesos
  `ear_L/R_1/2` recuperan la posición y roll de V5 para conservar el
  movimiento de las 31 animaciones y la física secundaria. Material exterior
  `PipV4_Mat_PlushBody`, interior `PipV4_Mat_EarInner`.
- **Presupuesto:** GLB principal **54.106 tris / 5.742.152 B** (límite
  actualizado a ≤ 6,0 MB por la malla V5 original).
- **LOD con morphs transferidos:** las mallas con shape keys se deciman y
  reconstruyen sus morphs interpolando el delta de cada shape key desde los 3
  vértices originales más cercanos (orejas 0,55; cabeza 0,36; ojos 0,55;
  párpados 0,60; párpados inferiores/cejas 0,70; boca/labio 0,65; lengua
  0,70). Brillos intactos. Orejas LOD: 1.203 vértices / 2.402 tris cada una.
  LOD: **26.415 tris (48,8 %)**, 4,24 MB, mismos 29 mallas, 50 joints, 30
  morphs por malla, 54 clips y 6 imágenes.
- **Contrato visual en CI:** `verify_visual_v8.py` valida presupuesto ≤ 6,0 MB,
  proporciones de silueta (cabeza/torso ≥ 1,4; ojo/cabeza ≥ 0,25; orejas V5
  redondeadas: ancho ≥ 1,05 × alto, ancho ≥ 0,42 m, alto ≤ 0,50 m y extensión
  lateral ≥ 0,60 m; mejillas simétricas; cola mínima), normal map en
  Body/Tail/Head, materiales retirados ausentes, brillos unificados y
  equivalencia de morphs main↔LOD con ≤55 % de triángulos (48,8 %) y menos
  bytes.
- **QA:** `verify_glb_v8.py` (`valid: true` main y LOD), `verify_visual_v8.py`
  (`VISUAL_CONTRACT_OK`), `qa_v8.py` (31/31 clips OK).

## 13. V9 — cuerpo continuo, rig profesional y exportación optimizada (vigente)

`author_v9.py` + `build_glb.py` + `verify_glb_v9.py` + `verify_visual_v9.py`:

- **Cuerpo continuo `PipV9_Body`:** torso + cuatro patas pasan a una sola
  malla con cuello real bajo la bufanda: 5.930 vértices, 5.928 caras, **100 %
  quads**, 11.856 tris. Voxel remesh + suavizado elimina solapes entre piezas;
  plantas asentadas al suelo; UV box para el normal map de peluche; pesos
  transferidos desde las mallas originales (100 % cobertura, ≤4 influencias,
  suma 1,0).
- **Rig 53 joints:** se conservan los nombres del runtime y se añaden `jaw`,
  `tongue_01` y `tongue_02`, con pesos de boca/labio/lengua listos para
  autoría. Los 30 morphs canónicos y los 31 clips corporales se mantienen.
- **Orejas V5 exactas:** se conserva la malla redondeada original elegida en
  V8 (2.187 vértices / 4.370 tris por oreja) con `perk`/`droop` y materiales
  `PlushBody` + `EarInner`.
- **Animaciones:** los 31 clips originales se conservan para no romper la
  compensación de hombros/patas. `qa_v9.py` adapta la medición de apoyos a la
  malla única por grupos de huesos: **31/31 clips OK**.
- **Texturas:** `scarf_normal.jpg` y `scarf_albedo.jpg` se reducen a 512 px en
  la fuente V9.
- **Exportación optimizada:** poda de 106 canales que permanecen en rest pose
  en todos los clips, eliminación de accessors/bufferViews sin referencias y
  deduplicación de accessors/samplers. JSON ~462 KB (antes ~1,0 MB).
- **Presupuesto:** main **46.962 tris / 4.442.836 B** (≤4,5 MB); LOD
  **23.649 tris / 3.083.236 B** (50,4 %), mismos 53 joints, 30 morphs por
  malla, 54 clips y 6 imágenes.
- **QA:** `verify_glb_v9.py` (`valid: true` main y LOD), `verify_visual_v9.py`
  (`VISUAL_CONTRACT_OK`), `qa_v9.py` (31/31 clips OK), tests web y `tsc`.

## 14. Backlog opcional (V10)

Sin bloqueantes. Ideas: atlas de materiales real (requiere re-bake de UVs para
bajar de 17 nombres), LOD2 ultraligero con morphs reducidos, bakeo de AO/pelusa
por pieza en texturas propias, hueso de mandíbula real (hoy `jaw_open` es
morph), animaciones específicas de oreja/mejilla por clip y pruebas de imagen
en CI con GPU. Ver `art/mascot-design/legado/pip-baby-v5-historico/` para los
informes que originaron V5.
