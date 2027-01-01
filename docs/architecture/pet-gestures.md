# Contrato de gestos y animación de la mascota (Pip V5.1)

Complemento de [`pet-architecture.md`](./pet-architecture.md) §6 y `PROJECT_SPEC.md` §11.

> **Estado vigente (1 ene 2027):** el activo de runtime es **Pip V5.1** (V5
> final + pasada de animación y contacto): `apps/web/public/pet/pip-baby-v5-rig.glb?v=9`,
> 37 mallas, 52 joints, 30 morphs, 31 clips corporales + 16 `face_*` + 7
> `viseme_*` = 54 animaciones y 5.425.236 bytes. La narrativa histórica de V4 (rig bípedo de 37 huesos,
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
- **Rig:** 52 huesos (`root`, `hips`, `spine_01/02`, `chest`, `neck`, `head`;
  orejas 2×2, antena 3, bufanda 3, cola 5; por lado `shoulder`, `arm_1/2`,
  `hand`, `finger` (+ `in`/`out`), `leg_1/2`, `foot`, `toe` (+ `in`/`out`) y
  4 twist helpers no deformantes) + 30 morphs.
- **Quién decide:** la IA nunca elige gestos ni animaciones; `App.tsx` deriva el
  estado de `outcome/status` y `PetDirector` lo convierte en clip/acción.
- **Personalidad y vitalidad:** bandas `low/medium/high` y `mood/energy` del
  backend modulan gesto facial, pesos del planificador de idle y tempo.

## 2. Vocabulario canónico de morphs

`RIG_MORPHS` en `apps/web/src/pet3d/expressions.ts` es la única lista válida.
`PIP_V5_RIG_MORPHS` declara los 30 morphs del GLB (los nombres internos de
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
| `sleep` | `blink .92`, `sleepy .1`, `tiny .45`, `droop .3`, `smile .08`, `gaze_down .35` | `sleep_enter` → `sleep_loop` → `wake_stretch` al salir |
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
   `ActorMotionTracker` + movimiento de la raíz del clip.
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
| GLB runtime | `apps/web/public/pet/pip-baby-v5-rig.glb` (`?v=9`) |
| SHA-256 GLB | `89136f660ff11abe8bf81f3cb486fba1bf6fa5bea4ed6df5b5a94fd10e577887` |
| Tamaño | 5.425.236 bytes (presupuesto ≤ 5.500.000) |
| Mallas / vértices / triángulos | 37 / 27.589 / 54.938 |
| Esqueleto | 52 joints (47 deformantes + `root` + 4 twist inertes) |
| Morphs | 30 canónicos (153 shape keys no-Basis en el `.blend`) |
| Animaciones | 54 (31 corporales + 16 `face_*` + 7 `viseme_*`) |
| Materiales / texturas | 19 / 5 imágenes embebidas |
| Fuente única | `art/mascot-design/pip-baby-v5/sources/pip_baby_v5_character.blend` |

- **Build canónico:** `flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v5/build_glb.py`
  exporta el GLB desde `sources/pip_baby_v5_character.blend` (31 acciones
  corporales V5.1), añade los 23 clips faciales desde `face_clips.py`,
  normaliza el fin de las pistas NLA y compacta `bufferViews` duplicados. Es
  determinista (mismo SHA-256 en dos ejecuciones).
- **Procedencia:** el `.blend` canónico parte del máster con la geometría/pesos
  finales; `sync_from_glb.py` le importó las 31 acciones del GLB golden
  `607eb5…` y `author_v51.py` aplicó la pasada V5.1 (contacto, vida y gestos).
  Frente al golden, los clips faciales tienen diferencia 0.
- **Verificación:** `verify_glb_v5.py` (`valid: true`), `verify_sources.py`
  (solo archivos versionados), `qa_v5.py` (31/31 clips OK con reglas V5.1,
  `qa/qa_v5_report.json`), tests `pet3d` (146) y web (235).
- **Arte 2D:** `pip-poster.png/.webp` y `avatars/pip-v5.png` regenerados desde
  el `.blend` canónico con la cara `idle`; el avatar V4 ya no se sirve.
- **Publicación:** cualquier cambio de GLB exige actualizar
  `SOURCE_MANIFEST.json` y subir `?v=` en `expressions.ts`.

## 8. Legado y separación

- **Activo vigente:** solo `art/mascot-design/pip-baby-v5/` (fuentes, build, QA,
  manifiesto) y `apps/web/public/pet/` (GLB V5, póster y avatar V5).
- **Legado documental:** `art/mascot-design/legado/` (V4, V1–V3,
  `animation-reference`, histórico V5 y `CHARACTER_DESIGN_PLAN.md`). No se usa
  en runtime, build ni CI.
- **Binarios históricos:** no están en el HEAD; se recuperan del tag
  `pip-v4-legado` (último commit con V4/V1–V3 y el GLB V4). El detalle está en
  `art/mascot-design/legado/README.md`.
- **CI (`asset-qa`):** valida solo el GLB V5 final y su manifiesto de fuentes.

## 9. V5.1 — pasada de animación y contacto (vigente)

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

## 10. Fuera del contrato final (backlog V6)

V5.1 congela el contrato sin rediseño artístico ni limpieza profunda de rig.
Quedan como mejoras separadas de V6: fidelidad de silueta a `ejemplo.png`
(orejas erguidas, proporciones, peluche, cola/bufanda), unificación de malla,
huesos inertes/twist y ControlRig, poda de canales/materiales y LOD. Ver
`art/mascot-design/legado/pip-baby-v5-historico/` para los informes que
originaron V5.
