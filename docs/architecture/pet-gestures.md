# Contrato de gestos y animación de la mascota (Pip V5 final)

Complemento de [`pet-architecture.md`](./pet-architecture.md) §6 y `PROJECT_SPEC.md` §11.

> **Estado vigente (31 dic 2026):** el activo de runtime es **Pip V5 final**
> (`apps/web/public/pet/pip-baby-v5-rig.glb?v=8`): 37 mallas, 52 joints,
> 30 morphs, 31 clips corporales + 16 `face_*` + 7 `viseme_*` = 54 animaciones
> y 5.411.028 bytes. La narrativa histórica de V4 (rig bípedo de 37 huesos,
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
   con la velocidad real.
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
| GLB runtime | `apps/web/public/pet/pip-baby-v5-rig.glb` (`?v=8`) |
| SHA-256 GLB | `fbdc0a07c64c2badb32c83269d7593cd53d3520524782e24de5e93021ef8474b` |
| Tamaño | 5.411.028 bytes (presupuesto ≤ 5.500.000) |
| Mallas / vértices / triángulos | 37 / 27.589 / 54.938 |
| Esqueleto | 52 joints (47 deformantes + `root` + 4 twist inertes) |
| Morphs | 30 canónicos (153 shape keys no-Basis en el `.blend`) |
| Animaciones | 54 (31 corporales + 16 `face_*` + 7 `viseme_*`) |
| Materiales / texturas | 19 / 5 imágenes embebidas |
| Fuente única | `art/mascot-design/pip-baby-v5/sources/pip_baby_v5_character.blend` |

- **Build canónico:** `flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v5/build_glb.py`
  exporta el GLB desde `sources/pip_baby_v5_character.blend` (31 acciones
  corporales) y añade los 23 clips faciales desde `face_clips.py`. Es
  determinista (mismo SHA-256 en dos ejecuciones).
- **Procedencia:** el `.blend` canónico parte del máster con la geometría/pesos
  finales y recibe las 31 acciones del GLB golden `607eb5…` con
  `sync_from_glb.py`; frente al golden, los clips faciales tienen diferencia 0
  y los corporales p95 < 1 mm.
- **Verificación:** `verify_glb_v5.py` (`valid: true`), `verify_sources.py`
  (solo archivos versionados), `qa_v5.py` (31/31 clips OK,
  `qa/qa_v5_report.json`) y tests `pet3d` (146+).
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

## 9. Fuera del contrato final (backlog V6)

La integración V5 final congela el contrato anterior sin rediseño artístico ni
reautoría de clips. Quedan como mejoras separadas de V6: fidelidad de silueta a
`ejemplo.png` (orejas erguidas, proporciones, peluche, cola/bufanda), unificación
de malla, despegue de patas en marcha/trote, más amplitud en gestos de estado,
contacto fino de patas y poda de canales/huesos inertes. Ver
`art/mascot-design/legado/pip-baby-v5-historico/` para los informes que
originaron V5.
