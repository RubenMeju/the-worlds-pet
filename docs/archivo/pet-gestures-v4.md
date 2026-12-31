# Contrato de gestos y animación de la mascota — HISTÓRICO V4

> **Documento archivado (31 dic 2026).** Describe el activo V4 y las fases
> previas a la integración final de V5. El contrato vigente está en
> [`docs/architecture/pet-gestures.md`](../architecture/pet-gestures.md).

Complemento de [`pet-architecture.md`](../architecture/pet-architecture.md) §6 y `PROJECT_SPEC.md` §11.
Etiquetas: **[DECIDIDO]** = vigente en código o spec · **[RECOMENDADO]** = propuesta de este contrato · **[PENDIENTE]** = decisión del propietario.

> **Nota v0.7 (30 dic 2026 — rig de producción + animación híbrida):** Pip V4
> (`pip-baby-v4-rig.glb`) pasa de 35 mallas rígidas + 18 morphs faciales a un
> **personaje de producción**: esqueleto de 37 huesos con pesos (33 + 4 twist helpers de Fase 4; incluye
> `leg_L/R_1/2` + `foot_L/R` + `toe_L/R` en piernas y `hand_L/R` en brazos),
> **30 morphs** (`joy`, `perk`, `droop`, `yawn`; `smile` también mueve
> el párpado inferior; mirada ±18°/±13°; y en Fase 3: 7 visemas
> `viseme_a/e/i/o/u/m/fv` + `jaw_open`) y **31 clips** corporales + 23 clips
> faciales portables `face_*`/`viseme_*` en el GLB (21 de
> actuación + 7 de locomoción bípeda).
> El runtime de Three.js sigue siendo vanilla y determinista (la IA nunca elige
> animación): reproduce el clip base con `AnimationMixer` y **superpone capas
> procedurales** (mirada con sacudidas, look-at, boca de habla v2, reacciones,
> muelles de física secundaria, parpadeo, vitalidad mood/energía). Ver §9.

## 1. Separación de capas

```
Evento/interacción ──► Estado + Reacción ──► Director + IdleScheduler ──► Clip + capas ──► Rig
(App.tsx, determinista) (semántica)         (poses base y one-shots)       (runtime)      (huesos + morphs + procedural)
```

- **Estado:** situación sostenida derivada de la interacción. `PetAction`:
  `idle`, `listening`, `thinking`, `speaking`, `happy`, `learn`, `curious`,
  `confused`, `error`, `eat`, `play`, `affection`, `sleep`. **[DECIDIDO]**
- **Reacción:** gesto transitorio que se superpone a la cara del estado
  (`surprise`, `delight`). **[DECIDIDO]**
- **Gesto:** dato declarativo `{ face: pesos de morph, body: { tilt, hop } }`.
  La parte facial se conserva; el cuerpo lo aportan los clips. **[DECIDIDO]**
- **Rig:** 37 huesos (`root/hips/spine/chest/neck/head`, orejas ×2, antena/orbe
  ×3, cola ×3, bufanda ×3, brazos ×3 por lado con hombro/codo/mano, piernas ×4
  por lado con muslo/caña/pie/puntera) + 30 morphs (22 base + 7 visemas + mandíbula).
- **Quién decide:** la IA nunca elige gestos ni animaciones; `App.tsx` deriva
  el estado de `outcome/status` y `PetDirector` lo convierte en clip/acción.
- **Personalidad y vitalidad:** bandas `low/medium/high` y `mood/energy` del
  backend modulan gesto facial, pesos del planificador de idle y tempo.

## 2. Vocabulario canónico de morphs

`RIG_MORPHS` en `apps/web/src/pet3d/expressions.ts` es la única lista válida.
Pip V4 declara `PIP_V4_RIG_MORPHS` (30):

| Familia | Morphs |
|---|---|
| Párpado superior | `blink`, `half`, `sleepy`, `sad`, `lid_raise` |
| Párpado inferior | `smile` (nuevo en párpado), `joy` (sonrisa Duchenne) |
| Boca | `smile`, `open_happy`, `o`, `frown`, `wavy`, `tiny`, `yawn` |
| Cejas | `brow_up`, `brow_inner_up`, `brow_down` |
| Mirada | `gaze_left`, `gaze_right`, `gaze_up`, `gaze_down` (±18° horiz / ±13° vert) |
| Cuerpo/postura | `perk`, `droop` (Body, Head, Ears, Tail) |
| Visemas (Fase 3) | `viseme_a`, `viseme_e`, `viseme_i`, `viseme_o`, `viseme_u`, `viseme_m`, `viseme_fv` |
| Mandíbula (Fase 3) | `jaw_open` (Head + Mouth/LowerLip/Tongue) |

`joy` combina párpado inferior + mejillas + entrecierre del ojo; `yawn` abre
la boca con la lengua recogida y participa en la normalización de apertura.

## 3. Biblioteca de gestos por estado (`GESTURES`)

| Estado | Cara base | Clip base (GLB) |
|---|---|---|
| `idle` | `smile .22`, `joy .08` (+ `vitalFace` por mood/energía) | `idle_breath` (loop) o `idle_bored` si energía <35/sleepy; one-shots del `IdleScheduler` |
| `listening` | `perk .65`, `brow_up .25`, `o .28`, `smile .2`, `joy .12` | `listening_base` |
| `thinking` | `half .55`, `wavy .7`, `brow_inner_up .25`, `droop .25`, `gaze_up .5`, `gaze_left .3` | `think_paw` (de pie, cabeza ladeada/arriba; sin levantar pata) |
| `speaking` | `smile .32`, `joy .1`, `perk .15` + **capa de habla v2** | `speaking_base` |
| `happy` | `open_happy .82`, `smile .48`, `joy .9`, `perk .55` | `happy_bounce` |
| `learn` | `open_happy .95`, `smile .45`, `joy .95`, `perk .8`, `brow_up .3` | `learn_eureka` |
| `curious` | `o .7`, `perk .6`, `smile .2`, `joy .1`, `brow_up .3`, `gaze_up .25` | `curious_tilt` |
| `confused` | `half .45`, `wavy .85`, `brow_inner_up .7`, `brow_down .15`, `o .28`, `droop .35`, `gaze_right .35`, `gaze_down .1` | `confused_hmm` |
| `eat` | `o .5`, `smile .48`, `joy .35`, `perk .2` | `eat_chew` (loop) |
| `play` | `open_happy .85`, `smile .5`, `joy .8`, `perk .4` | `play_jump` (loop) |
| `affection` | `joy .95`, `smile .65`, `open_happy .35`, `brow_up .2`, `perk .3` | `affection_nuzzle` (loop) |
| `sleep` | `blink .92`, `sleepy .1`, `tiny .45`, `droop .3`, `smile .08`, `gaze_down .35` (ojos cerrados y sonrisita cerrada) | `sleep_enter` (2,8 s, tumbarse) → `sleep_loop` (respiración tumbada) |
| `error` | `frown .8`, `sad .7`, `droop .75`, `brow_inner_up .25`, `tiny .3`, `gaze_down .25` | `error_deflate` (hold) |

`EXPRESSION_FOR_ACTION` se deriva de `GESTURES` (una sola fuente de verdad).
`vitalFace(base, action, { moodKey, energy })` añade somnolencia/droop con
energía baja y sonrisa/perk o tristeza según `mood`, sin sustituir el gesto.

## 4. Reacciones transitorias (`REACTIONS`)

| Reacción | Cara | Duración | Disparo |
|---|---|---|---|
| `surprise` | `brow_up 1`, `lid_raise 0.7`, `o 0.9` | 450 ms | Entrar en `learn` |
| `delight` | `open_happy 0.7`, `joy 0.6`, `brow_up 0.35` | 520 ms | `eat`, `play`, `affection` |

## 5. Reglas de composición (`pet3d/rig.ts`)

1. **Suavizado:** interpolación exponencial `1 − e^(−7·dt)` hacia la pose objetivo.
2. **Parpadeo superpuesto:** pulso de 0,22 s cada 2,6–4,8 s; se atenúa por
   oclusión `blink·(1 − max(half, sleepy, joy))`.
3. **Boca:** si `o + open_happy + tiny + yawn > 1`, se normaliza proporcionalmente.
4. **Acotado:** todo peso en `[0, 1]`; capacidades filtradas por el GLB.
5. **Reducción de movimiento:** `prefers-reduced-motion` pausa los clips
   (timeScale 0, pose base), desactiva mirada/springs/parpadeo/boca y conserva
   la expresión del estado.
6. **Capa de habla v2:** `speechMouthShape(text, elapsedMs)` (pura) calcula
   nivel, apertura y redondeo por sílaba/vocal/puntuación; `speechMouthFrame`
   lo mezcla sobre la boca base sin tocar ojos/cejas/mirada. En modo voz se
   sustituirá el reloj estimado por el RMS del TTS (S6).

## 6. Fases y estado

| Fase | Contenido | Estado |
|---|---|---|
| 0–3b | Contrato, rig facial 18, estados, Pip V4 única criatura, boca S1 | ✅ |
| 4 (v0.7) | Rig inicial: esqueleto 23 huesos + pesos + 22 morphs + 21 clips (ampliado en 9–12 a 37 huesos, 30 morphs y 28 clips corporales) | ✅ |
| 5 (v0.7) | Runtime híbrido: clips, idle scheduler, gaze/saccades, springs, vitalidad, lip-sync v2 | ✅ |
| 6 | Voz S5/S6: RMS real del TTS en `speechMouthFrame` | 🔜 cuando exista sidecar |
| 7 (v0.7) | Locomoción en pantalla: paseo local + excursión tras inactividad, capa DOM separada del rig | ✅ |
| 8 (v0.7) | Locomoción erguida profesional: patas traseras, 7 clips de marcha/giro/levantarse, rumbo 360° y giro en el sitio | ✅ |
| 9 (Fase 3) | Facial rig: 7 visemas + `jaw_open`, reglas de colisión (`resolveFacialPose`), lip-sync por visemas, clips portables `face_*`/`viseme_*` | ✅ |
| 10 (Fase 4) | Rigging/skinning: pesos suavizados, 4 twist helpers (`arm_L/R_twist`, `leg_L/R_twist`), rig de control IK/FK no exportado | ✅ |
| 11 (Fase 6) | Optimización del GLB: decimación base, fusión de mallas compatibles en exportación, texturas recompresas; GLB 10,2 MB → 4,81 MB | ✅ |
| 12 (Fase 7) | QA y contrato: `verify_glb.py` completo (presupuestos, skin, morphs, 51 anims, duraciones CLIPS, bucles, weights), tests negativos, QA Blender, contrato GLB↔TS y CI | ✅ |
| 13 (Fase 8) | Auditoría 31 dic: contacto de suelo y manos corregido en 10 clips (QA estricta sin baselines), entrega comprimida/cacheada, fuentes `.blend` versionadas, runtime reduced-motion/director, smoke E2E y héroe móvil | ✅ |

## 7. Rig facial de Pip V4

- **Artefactos:** `pip_baby_v4_character.blend` (copia de trabajo) y
  `pip_baby_v4_rig.glb` (export final, también en `apps/web/public/pet/`).
- **Reproducible:** `build_pip_v4_character.py` sobre `pip_baby_v4_rig.blend`
  (morphs base de `add_pip_baby_v4_rig.py` + morphs nuevos + esqueleto + pesos
  + clips + export GLB); `verify_glb.py` exige los 30 morphs.
- **Renders de verificación:** `renders/v4_anim/` (poses, clips y expresiones).

## 8. Esqueleto, pesos y clips

- **Esqueleto (37 huesos):** `root → hips → spine → chest → neck → head`;
  pivote de cuello/cabeza bajado al nacimiento del cuello (z 0.56, oculto por
  la bufanda) y borde inferior de la malla Head con mezcla suave `neck/head`;
  `ear_L_1/2`, `ear_R_1/2`; `antenna_1/2/3` (orbe en `antenna_3`);
  `tail_1/2/3`; `scarf_1/2/3`; `arm_L_1/2` + `hand_L`, `arm_R_1/2` +
  `hand_R` (hombro/codo/mano); `leg_L_1/2`, `leg_R_1/2` + `foot_L/R` +
  `toe_L/R` (muslo/caña/pie/puntera, con cuartos traseros, planta y dedos de
  `PipV4_Body` repesados desde `hips`).
- **Autorado acotado:** `sanitize_pose` limita la cadena `spine→chest→neck→head`
  a pitch [-24°, +27,5°], roll ±24°, yaw ±37° acumulados, y atenúa yaw/roll en
  clips de idle/habla/escucha que gobierna el `HeadController` (sin doble
  giro). `verify_glb.py` comprueba continuidad y delta máximo de rotación
  (≤25°/frame) en la cadena; `?debugRig=1` expone clip y yaw/pitch/roll en
  `data-rig-*` del montaje para QA.
- **Pesos reproducibles:** piezas de cara/ojo/boca rígidas a `head`; torso por
  gradiente de altura (`hips/spine/chest`); cuartos traseros y pies laterales
  de Body con mezcla `hips/leg_*_1/leg_*_2` (muslo y caña/pie); cadenas por
  distancia a segmentos con anclaje de base (oreja→head, cola→hips,
  antena→head, bufanda→chest, patas→chest); normalizado, máx. 4 influencias,
  `WEIGHTS OK` validado.
- **21 clips de actuación (GLB animations; además de los 7 de locomoción):** `idle_breath`, `idle_bored`,
  `idle_look`, `idle_shift`, `idle_yawn`, `idle_stretch`, `greet_wave`,
  `happy_bounce`, `learn_eureka`, `curious_tilt`, `confused_hmm`,
  `think_paw`, `speaking_base`, `listening_base`, `error_deflate`,
  `sleep_enter`, `sleep_loop`, `wake_stretch`, `eat_chew`, `play_jump`,
  `affection_nuzzle`.
- **7 clips de locomoción bípeda:** `stand_idle` (3,2 s loop), `sit_to_stand`
  (1,10 s), `stand_to_sit` (1,10 s), `walk_loop` (1,0 s loop), `trot_loop`
  (0,60 s loop), `turn_left` y `turn_right` (0,8 s loops). Autorados con IK
  analítico de pierna (`solve_leg`): la planta queda plana y a nivel del
  suelo durante todo el apoyo (sin penetración: mínimo del mesh Body
  0,005–0,008 sobre el suelo en Blender), la rodilla apunta adelante y el pie
  libre se eleva en el vuelo con flexión de puntera; brazos largos en
  oposición con hombro/codo/mano y ligero retardo, torso con contragiro y
  balanceo, transiciones con anticipación/overshoot/asentamiento y giros de
  pivote. Todos en 30 fps, Bezier auto-clamped, con el mismo key en
  inicio/fin en los bucles; root en el sitio (el desplazamiento lo hace el
  DOM y el rumbo el `gaitRoot`). `verify_glb.py` exige los 10 huesos nuevos
  y los 7 clips de locomoción.
- **Fase 2 de animación corporal (v0.7):** `sit_to_stand`/`stand_to_sit` pasan
  a 1,10 s con anticipación, IK de pies en el suelo sin penetración, overshoot
  y asentamiento (`CLIPS.durationMs` y `ROAM_STANDUP_MS` = 1100 ms);
  `think_paw` sostiene la patita bajo el mentón con dos toquecitos;
  `sleep_loop` respira en dos ciclos asimétricos; `eat_chew` da dos mordiscos
  sujetando la comida; `idle_yawn` lleva una sola patita junto al hocico y
  `idle_stretch`/`wake_stretch` abren los brazos en V; `turn_left/right`
  refuerzan desplazamiento de peso y contragiro sin yaw en root. Los 18 clips
  restantes no cambian.

## 8.b Fase 3 — Facial rig, visemas y portabilidad

- **Morphs nuevos:** `viseme_a`, `viseme_e`, `viseme_i`, `viseme_o`, `viseme_u`, `viseme_m`, `viseme_fv` sobre `Mouth/LowerLip/Tongue`, y `jaw_open` sobre `Head` (mentón/tercio inferior) + boca/labio/lengua. Los 22 morphs previos se conservan.
- **Composición:** `resolveFacialPose(base, { visemes, blink })` en `rig.ts`; los tests de `composeMorphWeights` siguen cubriendo la API histórica.
- **Lip-sync:** `speechVisemeAt` en `speech.ts`; el canvas suaviza la capa de visemas con tasa 26 y la cara base con tasa 7. En `reduced-motion` no hay visemas, parpadeo ni sacudidas.
- **Portabilidad:** tras exportar, `add_portable_facial_clips()` añade 16 clips `face_<estado/reacción>` + 7 `viseme_*` con canales `weights` (poses estáticas de 2 keys). El runtime actual los carga pero no los reproduce; los 28 clips corporales conservan su huella. Validado con `verify_glb.py` (51 animaciones, `valid: true`).
- **Pendientes corregidos:** `greet_wave` sin intersección patita-ojo (BVH de rasgos faciales 277 → 0, brazo-brazo 158 → 0); `sleep_pose`/`sleep_enter` sin hundimiento (body min z −0,0122 → +0,0008).

## 8.c Fase 4 — Rigging, skinning y controles IK/FK

- **Pesos (Fase 4):** `chain_weights` usa distancia suavizada + Laplaciano de 2 pasadas; `body_weights` reparte torso/cadera/muslo con twist helper; bucles de bufanda con gradiente por vértice chest/neck (antes uniforme); cabeza/cuello con borde suavizado. Validado: 0 vértices sin peso, normalización 100 %, máx. 4 influencias.
- **Twist helpers (± rotación del hueso fuente):** `arm_L_twist`/`arm_R_twist` (hijos de chest, 50 % de arm_1) y `leg_L_twist`/`leg_R_twist` (hijos de hips, 50 % de leg_1). Se hornean en los 28 clips (canales nuevos) y viajan en el GLB (37 joints). Los canales originales de los 28 clips y los 23 clips faciales portables conservan su huella.
- **Rig de control:** `PipV4_ControlRig` (colección `05_CONTROLS`, 9 huesos de control: `CTRL_root`, `IK_foot_L/R`, `POLE_knee_L/R`, `IK_hand_L/R`, `POLE_elbow_L/R`) con constraints IK/Copy Rotation en `PipV4_Rig` desactivados por defecto y conmutadores en propiedades personalizadas del control rig: `ik_leg_L`, `ik_leg_R`, `ik_arm_L`, `ik_arm_R`, `ctrl_root` (0 = FK/acciones, 1 = IK). Es solo de autoría: no se exporta al GLB; el GLB sigue con clips horneados.

## 8.d Fase 6 — Optimización del GLB

- **Geometría:** `decimate_base_meshes()` (en `build_pip_v4_character.py`, idempotente por flag `f6_decimated` en la malla) decima la malla base antes de regenerar morphs/pesos; 114.804 → **49.378 triángulos** y 58.986 → **25.490 vértices**.
- **Draw calls / mallas:** `f6_prepare_export_meshes()` une en copias temporales **solo para exportar** grupos con mismo material y morphs (`Brows`, `Eyes`, `UpperLids`, `UpperLidFolds`, `LowerLids`, `GlintMain`, `GlintSmall`, `Ears`, `CrownTufts`, `ScarfKnit`): 37 → **23 primitivas**, 35 → **22 mallas**. El `.blend` guardado conserva las 35 mallas originales (decimadas) y editables.
- **Texturas:** `optimize_fase6.py` (Python del host con Pillow) recompone los 5 JPEG sin cambiar nombres: `scarf_normal` 1024→512, calidades moderadas; 0,81 → **0,32 MB**.
- **Normales de morphs:** se evaluó quitarlas; no fue necesario (el objetivo de peso se cumple conservándolas) y se mantienen para no arriesgar el sombreado de ojos/párpados/boca.
- **Contrato:** 37 joints, 30 morphs y 51 animaciones con los mismos nombres; 3.108 canales de hueso de los 28 clips corporales con huella idéntica; 23 clips faciales portables intactos; `verify_glb.py` `valid: true`. Cache-busting `?v=9`. GLB final tras Fase 8: **4.826.100 bytes**.
- Texturas y geometría validadas con hojas antes/después (`renders/fase6/`).

## 8.e Fase 7 — QA y contrato del activo

- **`verify_glb.py`** valida el contrato completo: cabecera/bounds, presupuestos (≤5,5 MB, ≤60k tris, ≤30k vértices, ≤25 mallas/prims, 5 imágenes ≤450 KB sin ICC), 19 materiales, 37 joints exactos (incluidos 4 twist), pesos normalizados y sin vértices sin peso, 30 morphs con comprobaciones por malla crítica, 51 animaciones exactas (28 corporales + 16 `face_*` + 7 `viseme_*`), duraciones contra `CLIPS`, cierre de bucles, cuaterniones normalizados, delta máximo por frame en todos los huesos (≤35°/frame; máximo real 33,03 en `trot_loop`), canales `weights` portables (count = keys × morphs, rango [0,1]), y ausencia de `PipV4_ControlRig`/IK/POLE.
- **`test_verify_glb.py`**: 13 casos negativos sobre copias mutadas del GLB (morph ausente, hueso renombrado, animación ausente, duración mala, bucle abierto, pesos sin normalizar, visema fuera de rango, bufferView fuera de límites, imagen ausente, nodo de control, ICC, canal de hueso ausente, morph duplicado) + el GLB real válido.
- **`qa_blender_fase7.py`**: QA en Blender de los 28 clips (delta máximo por frame, duración, bucle, suelo con baseline heredado documentado), colisiones brazos-rostro/brazos-brazos y párpado-ojo en 30 estados faciales; salida `renders/fase7/qa_blender_report.json`.
- **`assetContract.test.ts`**: contraste GLB público ↔ `PIP_V4_RIG_MORPHS`/`CLIPS`/nombres de clips faciales/`?v=13`.
- **`qa_runtime_cdp.mjs`**: smoke real en Chromium (carga, paseo con secundaria no nula, `prefers-reduced-motion` sin secundaria, 0 errores de consola).
- **CI:** job `asset-qa` ejecuta `verify_glb.py` y `test_verify_glb.py`.

## 8.f Fase 9 — Pose de dormir tumbada

- **`sleep_pose` (compartida por los tres clips):** Pip duerme **tumbada de lado con el cuerpo atravesado en el plano de la cámara** como el panel dormido de `ejemplo.png` (Fase 12): `root=(1,50; 0; −1,45)` rad (cuerpo horizontal: cabeza a la izquierda, lomo y grupa a la derecha), `root_loc=(0,45; 0,26; 0,3574)` (centra la silueta y deja el mínimo de la malla a +2 mm del suelo) y `root_scale=(1,03; 0,86; 1,00)`. Pecho/espalda (`hips 0,08`, `spine 0,10`, `chest 0,04`), cadena cuello/cabeza resuelta en cuaterniones por clave para mantener la cara **vertical hacia el espectador** (`neck −0,505, 0,438, 0,249`; `head −0,759, 0,689, 0,288`), patitas delanteras planas bajo la barbilla (`arm_*_1=(−0,45; ±0,25)`, `arm_*_2=−1,75`, `hand_*=+0,25`), traseras plegadas bajo la grupa (`leg_*_1=0,40`, `leg_*_2=−0,25`; pie `−0,55 rad` cuando `leg_1 > 0,01`), orejas abiertas (`ear_L 0,28/0,34`, `ear_R −0,25/−0,30`), cola recogida (`tail −0,25/−0,35/−0,35`) y antena con el orbe cálido arriba a la izquierda (`antenna −1,10/−1,20/−0,65`).
- **`sleep_enter` (2,8 s, `hold`):** cabeceo sentada → patitas al suelo → baja el pecho y recoge la cadera → asentamiento con rebote mínimo → `sleep_pose`. Claves en 0, 0,20, 0,45, 0,68, 1,00, 1,70, 2,35 y 2,80 s, con la altura de `root` medida por clave para no penetrar el suelo. `CLIPS.sleep_enter.durationMs` pasa de 2400 a 2800 ms.
- **`sleep_loop` (5,2 s, loop exacto):** respiración tumbada: la caja del cuerpo se expande en vertical con `root_scale` en el eje de profundidad de la raíz (≈1,1–2,2 %) compensado con `root_loc z = 0,325·escala` para que las patitas sigan apoyadas; cabeza, orejas, patitas, cola, antena y bufanda acompañan con retardos y dos ciclos asimétricos.
- **`wake_stretch` (2,7 s):** levanta la cabeza todavía tumbada → empuja con las patitas → se sienta → gran estiramiento en V con bostezo → asentamiento → `idle_pose`. Ya no hay parche de manos cruzadas en `f8_fix_arm_contact` (solo queda `idle_yawn`).
- **Límites y cara:** `SLEEP_HEAD_CLIPS` permite a `sleep_enter`/`sleep_loop`/`wake_stretch` un rango negativo mayor en la cadena espina-cabeza (−1,35 rad) sin tocar los demás clips; el pie se gira a `−0,55 rad` cuando la pata trasera está plegada (`leg_1 > 0,01`) para que la punta del hueso `toe` no atraviese el suelo. `GESTURES.sleep.face` (y `F3_FACIAL_PRESETS["sleep"]`) usan `blink 0.92` + `sleepy 0.1` para cerrar los ojos de verdad (arcos finos con párpado carnoso), con `droop 0.3`, `smile 0.05` y `gaze_down 0.35`. El runtime ya dejaba `gazeMode="fixed"` y `HeadController` en `fixed` durante `sleep`.
- **QA y contrato:** QA de Fase 8 superada (28 clips, 0 fallos, 0 colisiones brazos-rostro/brazos-brazos): `sleep_enter` body +0,4 mm / toe +1,2 mm, paso máx. 7,62°/frame (`foot_L`); `sleep_loop` body +118,5 mm / toe +97,0 mm, paso máx. 4,28°/frame (`neck`), bucle 0,06°; `wake_stretch` body +4,1 mm / toe +1,6 mm, paso máx. 10,03°/frame (`arm_L_1`). Sin cambios de nombres ni de número de animaciones (28 corporales + 16 `face_*` + 7 `viseme_*`); GLB optimizado **4.862.940 bytes**; cache-busting `?v=13`.
- **Depuración:** con `pnpm dev:web` (o añadiendo `?debugAction=1` al build de preview) aparece junto a la mascota el selector «Acción (dev)» con las 13 `PetAction` (`dev/debugAction.ts` + `pet3d/actions.ts`), opción «Auto (director)» incluida. La elección se escribe en `?action=<valor>` (p. ej. `/?action=sleep` entra directo en `sleep_enter → sleep_loop`; cambiar a `idle` encadena `wake_stretch`); «Auto» borra el parámetro. El director sigue funcionando por detrás y en producción el selector no se muestra.

## 8.g Fase 10 — Dormir de lado, «Zzz» y píldora de descanso

- **Giro de la pose:** la cámara real de la app es frontal; la pose anterior (guiñada −0,30 rad) se veía de frente. Ahora `sleep_pose` usa `root rz = −1,00 rad` y `head rz = +0,50 rad`, con `root_loc x = 0,42` para centrar la silueta. `sleep_enter` interpola guiñada, `root_loc x` y giro de cabeza desde `idle_pose` mientras se tumba (claves 0, 0,20, 0,45, 0,68, 1,00, 1,70, 2,35 y 2,80 s), y `wake_stretch` deshace el giro al incorporarse. QA y contrato revalidados (valores en 8.f); el GLB de runtime pasa a `?v=11`.
- **«Zzz»:** `PetViewport` monta `.pet-sleep-fx` dentro de `.pet-frame` solo con `action === "sleep"` (tres letras `z`, `z`, `Z` en lavanda translúcido, tamaños crecientes) y las anima con `pet-zzz-float` (subida + deriva + fundido, retardos 2,15/2,75/3,35 s para que salgan cuando ya está tumbada). Al vivir dentro del frame del actor, acompañan a la mascota también en la capa de paseo portal.
- **Píldora de descanso:** `.pet-sleep-pill` en `.pet-scene` (absoluta abajo a la derecha en escritorio, centrada en móvil, `pointer-events: none`, `role="status"`), con insignia circular azul y luna creciente (`CrescentMoonIcon`), título en negrita, segunda línea con corazón rosa dibujado (`SleepHeartIcon`) y textos i18n `sleepRestingTitle`/`sleepRestingBody` en ES/EN (props opcionales de `PetViewport` con fallback en español, `App` pasa `strings.*`). Entra con `pet-sleep-pill-in` a los ~2,1 s. En `prefers-reduced-motion` la píldora y los Zzz se muestran estáticos (sin animación).
- **Tests:** `frontend.test.tsx` comprueba Zzz + píldora con `action="sleep"`, su ausencia en `idle` y los textos ES/EN; `assetContract.test.ts` pasa a `?v=11`; 217/217 tests web, `typecheck` y `build` limpios. `verify_glb.py` `valid: true` (51 animaciones, 37 joints, 0 errores) y `verify_sources.py` OK.

## 8.h Fase 11 — Silueta compacta de dormir

- **Diagnóstico:** la pose girada de Fase 10 aún dejaba la grupa alta y una pata trasera asomando a la derecha, la cabeza caída hacia abajo y la oreja derecha como una vela; no se leía como el cuerpo recogido de `ejemplo.png`.
- **Ajustes:** baja el `root rx` a 1,35 y se añade aplastado vertical `root_scale y=0,85` (con leve ensanche X), cabeza más alta y nivelada (`neck −0,50`, `head −0,85`), orejas más caídas, patitas delanteras extendidas y planas bajo la barbilla (`arm_*_1=−0,45`, `arm_*_2=−1,75`, `hand 0,25`) y traseras plegadas bajo la grupa (`leg_1=0,25`, `leg_2=0,05`). Se propaga a las claves de `sleep_enter` (2,8 s), `sleep_loop` (respiración multiplicando la escala base de `sleep_pose`) y `wake_stretch` (2,7 s), con alturas `root_loc z` remedidas y regla de pie `−0,55 rad` al plegar la pata.
- **Resultado:** desde la cámara frontal la mascota se lee acostada de lado, con la grupa baja y redondeada, sin la pata trasera sobresaliendo, la barbilla sobre las patitas y el orbe cálido arriba a la izquierda.
- **QA:** `qa_blender_fase8.py` `pass=True` (28 clips, 0 fallos, 0 colisiones; valores en 8.f); `verify_glb.py` `valid: true` (51 animaciones, 37 joints, 0 errores), `test_verify_glb.py` y `verify_sources.py` OK; tests web 217/217; `?v=12`; GLB público 4.862.936 bytes.

## 8.i Fase 12 — Cuerpo tumbado atravesado y cara al espectador

- **Corrección de eje:** las fases 10–11 inclinaban el cuerpo hacia delante (`rx`) y luego lo giraban (`rz −1,0`), dejando el torso en profundidad tras la cabeza. Ahora la pose base es un giro combinado `root=(1,50; 0; −1,45)` que deja el cuerpo horizontal en pantalla (cabeza izquierda, lomo/grupa derecha), con la panza hacia la cámara.
- **Cabeza vertical:** se calcula la orientación de `neck`/`head` con cuaterniones (`A⁻¹·R_objetivo`, reparto 40/60) para que la cara quede frontal con ligera inclinación y giro, apoyada sobre las patitas, en cada clave de `sleep_enter` (2,8 s), `sleep_loop` (5,2 s, respiración multiplicando la escala base) y `wake_stretch` (2,7 s, con brazos abiertos en Z para no colisionar). `HEAD_CHAIN_LIMITS_SLEEP` amplía `ry` a ±1,30 rad.
- **Patitas:** delanteras planas bajo la barbilla (`arm_*_1=−0,45`, `arm_*_2=−1,75`, `hand 0,25`); traseras plegadas bajo la grupa (`leg_1=0,40`, `leg_2=−0,25`) con pie `−0,55 rad` al plegar, sin que asome ninguna pata desde la cámara.
- **QA:** `qa_blender_fase8.py` `pass=True` (28 clips, 0 fallos, 0 colisiones; métricas en 8.f); `verify_glb.py` `valid: true` (51 animaciones, 37 joints, 0 errores), `test_verify_glb.py` y `verify_sources.py` OK; tests web 217/217; `?v=13`; GLB público 4.862.940 bytes.

## 8.j Fase 13 — Pip V5: anatomía cuadrúpeda, rig de 52 huesos y clips reautorados

- **Motivo:** el cuerpo V4 fusionaba torso+muslos+pies traseros en una pieza sentada (13 grupos de pesos, esqueleto bípedo de 37 huesos). Al tumbarla, la silueta se colapsaba. Se reconstruye el activo como **Pip V5** en `art/mascot-design/pip-baby-v5/`, conservando de V4 la cabeza, cara (30 morphs, 16 clips `face_*` + 7 visemas), orejas, antena, bufanda, materiales y texturas.
- **Malla V5 (`build_pip_v5_core.py`):** torso horizontal orgánico (9 000 tris) + dos patas delanteras y dos traseras independientes con casquetes que solapan dentro del torso (2 400/2 600 tris cada una) + cola reubicada en la grupa; topología con pesos por cadena y dedos. Reposo **cuadrúpedo de pie**; sentarse/tumbarse dejan de ser contorsiones. Presupuesto final: 4 808 348 bytes de GLB, ~64k tris, 90 nodos, 37 mallas.
- **Esqueleto V5:** 52 huesos — `root, hips, spine_01, spine_02, chest, neck, head`; orejas (2×2), antena (3), bufanda (3), cola (5), y por lado `shoulder → arm_1 → arm_2 → hand → finger (+in/out)` y `leg_1 → leg_2 → foot → toe (+in/out)` con twist helpers. Rig de control `PipV5_ControlRig` (13 huesos con IK de patas y polos, influencia 0 por defecto) solo para autoría; no se exporta. Pesos normalizados y máx. 4 influencias.
- **Animación (`build_pip_v5.py`):** 28 clips rehechos sobre el rig V5 con los mismos nombres y duraciones de `performance.ts`: sentada (`idle_breath`, `idle_bored`, `idle_look`, `idle_shift`, `idle_yawn`, `idle_stretch`, `greet_wave`…), marcha y trote cuadrúpedos en diagonal, giros, `sit_to_stand`/`stand_to_sit`, juego/salto, comidas, mimos, error, y **dormir**: `sleep_enter` (sentada → se recuesta de lado), `sleep_loop` (respiración tumbada con panza en el suelo y pata delantera extendida) y `wake_stretch` (se incorpora y estira). Cada clave se asienta en el suelo por malla evaluada, con continuidad de cuaterniones y una pasada final de corrección de `root_loc z` por frame.
- **Runtime:** `PIP_V4` (nombre histórico del contrato) apunta a `/pet/pip-baby-v5-rig.glb?v=1`; `id: "pip-v5"`. `assetContract.test.ts` valida el GLB V5 (52 joints, 51 animaciones, 30 morphs, presupuesto). `GESTURES.sleep.face` añade `tiny .45` para la boca cerrada. Se mantiene la física secundaria y el `HeadController` (todos los huesos que usan existen en V5).
- **QA V5:** `qa_v5.py` (28 clips): 0 fallos — sin penetración de suelo (`min_all_z ≥ -0.004`), bucles cerrados, pasos ≤ 35°/frame, 0 colisiones brazos-rostro/brazos-brazos; `verify_glb_v5.py` `valid: true` (51 animaciones, 52 joints, 30 morphs, pesos normalizados, manifiesto OK); tests web 217/217, `typecheck` y `build` limpios. Captura real de la web con `?action=sleep`: Meli tumbada de lado con la pata extendida, ojos cerrados, sonrisita, Zzz y píldora de descanso.
- **Archivos V5:** `build_pip_v5_core.py`, `build_pip_v5.py`, `verify_glb_v5.py`, `pip_baby_v5_base.blend`, `pip_baby_v5_character.blend`, `pip_baby_v5_rig.glb`, `SOURCE_MANIFEST.json`, `FASE13_REPORT.md`.

## 9. Runtime por capas (`PetCanvas3D.tsx` + módulos puros)

- **`performance.ts`:** catálogo `CLIPS` (duraciones/loop/hold), mapeo
  determinista acción→clip, `idleBaseClip` y `IdleScheduler` (RNG inyectable;
  elige `idle_look`, `idle_shift`, `idle_yawn`, `idle_stretch`, `greet_wave`
  con pesos por energía/mood/personalidad, cooldown y sin repetir).
- **`poseBase.ts`:** `BasePoseLayer` restaura la pose base limpia antes de
  `mixer.update()` y la captura después; las capas aditivas se aplican sobre
  esa base y nunca se acumulan frame a frame (Three `PropertyMixer` omite
  reescribir canales constantes, causa del giro descontrolado de cabeza/cuello).
  Los one-shot usan `clampWhenFinished=true` y se mantienen activos hasta el
  crossfade; el fin de los fades se mide en tiempo del mixer.
- **`head.ts`:** `HeadController` + `headBoneDeltas`: la mirada pasa por ojos y
  sigue con muelle críticamente amortiguado (≈0,15 s) y límites aditivos
  yaw ±20°, pitch [-8°, +10°], roll ±6°, velocidad máxima 85°/60°/50°/s,
  repartida chest 15/10/10%, neck 35/35/25%, head 50/55/65% (yaw/pitch/roll).
  En `fixed` vuelve al centro; nunca gira sobre sí misma.
- **`gaze.ts`:** `GazeSystem` con sacudidas y fijaciones (idle) y contacto
  visual con puntero/usuario (listening/speaking); alimenta morphs `gaze_*` y
  al `HeadController`.
- **`springs.ts` + `secondary.ts` (Fase 5):** muelles amortiguados en orejas,
  cola, antena/orbe y bufanda. Se alimentan de (a) la aceleración de la raíz
  del clip (saltos/bobs/squash) y (b) la cinemática real del actor que entrega
  `PetRoamLayer` en `LocomotionSignal` (`vx`, `vy`, `heading`, `speed`,
  `active`): `ActorMotionTracker` (puro, determinista) convierte aceleración
  longitudinal/lateral y yaw-rate en impulsos de inercia + targets de
  viento/crucero y un muelle de retardo de giro compartido; `SpringTriple`
  acepta target por eje. En `reduced-motion` no se alimenta el tracker.
  `?debugRig=1` expone `data-rig-wind-speed`, `data-rig-accel`,
  `data-rig-accel-side`, `data-rig-yaw-rate`, `data-rig-turn-lag`.
- **`speech.ts` + `rig.ts`:** visemas reales (Fase 3): `speechVisemeAt(text, elapsed)` mapea grafemas/vocales a `viseme_a/e/i/o/u/m/fv` sobre la línea de tiempo silábica (con fallback determinista para escrituras no latinas); `resolveFacialPose` aplica reglas de colisión (párpados normalizados, cejas opuestas canceladas, `smile`/`frown` y `perk`/`droop` cancelados, apertura + visemas con presupuesto ≤ 1, `jaw_open` derivado, mirada acotada, blink ocluido). `resolveFacialPose` sustituye a `composeMorphWeights` en el canvas; la función antigua se conserva por compatibilidad de tests.
- **Vitalidad:** `moodKey`/`energy` del backend llegan al canvas y modulan cara,
  clip base de idle, luz/fuego del orbe y planificador.
- **Transiciones:** `sleep_enter` (tumbarse) `→ sleep_loop` al dormir y
  `wake_stretch` (incorporarse + estiramiento) al despertar; reacciones
  one-shot con fade; `error_deflate` se queda encogida hasta que el director
  la limpia.

## 10. Estados y mapeo determinista

`ACTION_FOR_OUTCOME` / `actionForOutcome` sin cambios de contrato:
`accepted → learn` (dispara `surprise`), `duplicate/known/greeting/… → happy`,
`pending_review → curious`, `rejected → idle`, `disputed/ambiguous/unknown →
confused`, `unavailable → error`; fallo de red → `error`; cuidado
`feed/pet/play → eat/affection/play`; inactividad → `sleep`; foco/mic →
`listening`; envío/transcripción → `thinking`; respuesta → `speaking`.

## 11. Locomoción en pantalla (capa separada del rig)

Meli puede pasear por la pantalla sin tocar el esqueleto, los morphs ni los
clips del GLB. La **posición en pantalla** la gobierna una capa DOM propia y
la **animación interna** sigue siendo la de `PetCanvas3D`.

- **Montaje:** `PetViewport` deja un hueco `.pet-home-anchor` con el mismo
  tamaño responsive que `.pet-frame` y monta un portal a `<body>` con
  `PetRoamLayer` (`fixed`, `pointer-events: none`, `z-index: 30`). Dentro del
  actor viaja el mismo `.pet-frame` (póster + canvas + carga), de modo que el
  canvas se monta una sola vez y no se redimensiona ni recarga al moverse.
  En render estático sin `document` (tests SSR) se conserva el markup inline.
- **Controlador puro (`pet3d/roaming.ts`):** fases `home → standup → move →
  dwell → return → settle → home`, posiciones absolutas, límites de viewport
  con margen de 12 px, obstáculos duros (controles interactivos, composer,
  cuidados, panel de información; padding 16 px) y zonas blandas de lectura
  (transcript y conversaciones): puede cruzar el chat y usarlo como destino
  de paso, pero al llegar sobre una zona blanda da media vuelta sin
  detenerse. En destino libre hace una pausa breve, gira a cámara y vuelve.
  **Rumbo (`heading`) y velocidad**: la posición avanza siempre a lo largo
  del rumbo actual; si el destino queda detrás se para y gira en el sitio
  (`turning`/`turnDir`) antes de acelerar; nunca hay marcha atrás ni
  desplazamiento lateral con animación de caminar. Al llegar a casa se
  orienta de frente (`settle`) antes de sentarse.
- **Paseo local y excursión:** con el usuario activo (o < 12 s de
  inactividad) solo se mueve dentro de `.pet-scene`. Tras 12 s sin puntero,
  teclado, rueda, input ni foco, puede salir a toda la ventana. Cualquier
  actividad durante una excursión ordena el retorno inmediato. Con foco en
  campo editable/`contenteditable` o `details[open]` se queda en casa; con
  `action !== "idle"` también vuelve y espera. `prefers-reduced-motion` la
  deja quieta en casa.
- **Animación de locomoción (`pet3d/locomotion.ts` + `PetCanvas3D`):**
  `LocomotionDirector` recibe `active/standingUp/heading/speed/turning/
  turnDir` y elige clip del GLB (`sit_to_stand`, `stand_idle`, `walk_loop`,
  `trot_loop`, `turn_left/right`, `stand_to_sit`) con crossfades;
  `timeScale` de paso/trote se sincroniza con la zancada real del clip
  (factores 0,255 w/s y 0,52 w/s) y al cambiar paso↔trote se conserva la
  fase normalizada (`phaseMatchedTime`) para que las piernas no salten.
  `PetCanvas3D` aplica el rumbo 360° en `gaitRoot` y reproduce el clip con
  `AnimationMixer`; los muelles de cola/orejas/bufanda/antena se alimentan
  ahora del movimiento real de la raíz de los clips. Cara, mirada, boca y
  reacciones siguen por capas independientes. Con `prefers-reduced-motion` no
  hay desplazamiento ni clip de locomoción.
- **Rendimiento y accesibilidad:** `transform` por ref sin re-renders de
  React; rAF solo mientras camina/gira/arranca (latido de 4 Hz para
  descansos); pausa con pestaña oculta y se recoloca/retorna al cambiar
  viewport, orientación o breakpoint; la capa es `aria-hidden` y no
  intercepta clics, foco ni scroll.
- **Pruebas:** `pet3d/roaming.test.ts` (22 tests) cubre permanencia en casa,
  umbral de 12 s, paseo local, cruce sobre el chat, zonas blandas, retorno
  por actividad/escritura/acción, `reduced-motion`, pestaña oculta,
  energía/mood, resize, `dt` extremo, determinismo, giro en el sitio sin
  marcha atrás y orientación al llegar a casa. `pet3d/locomotion.test.ts` (8
  tests) cubre sentarse/levantarse, elección de paso/trote/giro/pausa,
  escalas de tiempo, sincronía de fase paso↔trote, `reduced-motion` y `dt`
  extremo.

## 8.k Fase 14 — patas por anillos, apoyo real y poses naturales

- **Malla (`build_pip_v5_core.py`):** las cuatro patas se reconstruyen como
  tubos con anillos en hombro/codo/muñeca y cadera/rodilla/tobillo (sin
  remallado por voxel) más mano/pie y tres dedos. Los pesos se asignan por
  anillo (uniformes en la circunferencia) y por posición en dedos, con mezcla
  de hombro/cadera al torso; se mantienen 52 huesos, 37 mallas, 30 morphs y
  el presupuesto (GLB 5 203 480 bytes ≤ 5,5 MB).
- **Apoyo real (`build_pip_v5.py`):** el asentado ya no usa el mínimo de
  todas las mallas sino **regiones de apoyo** (suelas/dedos, grupa y torso);
  la cola, bufanda o cabeza no pueden sostener al personaje. La pasada por
  frame corrige en ambas direcciones (sube y baja) sobre el apoyo del clip y
  se conserva un flag `airborne` para los tres clips de salto
  (`happy_bounce`, `learn_eureka`, `play_jump`), que solo evitan penetrar.
- **Poses:** `idle`, `listening`, `speaking`, `curious`, `confused`,
  `thinking`, `error`, `eat`, `affection`, `greet_wave` y los one-shots de
  reposo pasan a la base cuadrúpeda de pie (la de `learn`), con vida en
  columna, cuello, cabeza, orejas, cola y antena. `thinking` ya no levanta la
  pata. La sentada se reautoriza con las patas delanteras **apoyadas** y la
  grupa en el suelo. `sleep_enter/loop/wake_stretch` pasan a un reposo con la
  panza en el suelo y las cuatro patas extendidas y apoyadas (sin patas
  traseras levantadas ni bufanda atravesando el suelo).
- **QA (`qa_v5.py`):** recreado en el repo; mide por frame el hueco de la
  región de apoyo, penetración de cualquier malla, cierre de bucles, paso
  máximo entre frames y comprobaciones de `sleep_loop` y sentada. Resultado:
  28/28 clips OK, hueco máximo 0,0035 (todos los clips de contacto),
  `min_all_z ≥ -0,0075`, bucles ≤ 0,04°, paso máximo 10,3°.
- **Terreno (`PetCanvas3D.tsx`):** se sustituye el disco plano de sombra por
  una isla de polvo estelar procedural (`makeTerrainIslet`): una malla de
  ~1,5k triángulos, un material con colores por vértice y alfa radial que se
  funde con el cielo, centro plano bajo las patas y relieve suave hacia el
  borde. Recibe la sombra real de la luz clave; sin texturas, sin física y
  sin trabajo por frame. La plataforma CSS se atenúa para no duplicar brillo.
- **Runtime:** `PIP_V4.url` sube a `?v=2`; contrato de huesos/animaciones/
  morphs intacto (tests web 218/218, `verify_glb_v5.py` válido, typecheck y
  build limpios).

## 8.l Fase 15 — locomoción coherente, margen GLB, vitalidad e idle rico

- **Locomoción (`locomotion.ts`):** fases `resting / standing / walk / trot /
  turn_left / turn_right`. En casa se reproduce el clip base sin override; al
  llegar hay 0.5 s de `stand_idle` y se vuelve a `resting`; al salir se va
  directo a la marcha. Se eliminan los pops de `sit_to_stand`/`stand_to_sit`
  (esos clips quedan solo para la secuencia de descanso `sit_rest`).
- **Margen GLB (`build_pip_v5.py`):** la corrección de raíz por frame se
  cuantiza a 1 mm y se guarda con claves dispersas (tolerancia 1.2 mm, cierre
  de bucles exacto), pasando de ~30 fps de claves a unas pocas por clip.
- **Clips nuevos (31 corporales, 54 animaciones):** `sit_idle` (4.2 s loop),
  `idle_sniff` (2.2 s), `idle_bow` (2.0 s, reverencia con patas delanteras
  estiradas y plantadas). `IdleScheduler` devuelve `IdlePick` (clip o
  secuencia): `sit_rest` (`stand_to_sit → sit_idle 8 s → sit_to_stand`) y
  `lie_rest` (`sleep_enter → sleep_loop 11 s → wake_stretch`, solo con
  energía < 45 o mood sleepy), con pesos por personalidad. `PetCanvas3D`
  ejecuta secuencias multi-etapa (`idleAct`) por reloj de mixer,
  interrumpibles por cualquier acción.
- **Vitalidad (`vitality.ts`):** respiración (≤ 0.006 rad), micro-peso y
  vaivén de bufanda sobre cualquier clip, modulados por energía/mood y nulos
  en `sleep` y `reducedMotion`. Los muelles existentes se aplican también
  escalados a `ear_*_1`, `tail_1` y `scarf_1`.
- **Locomoción pulida:** `leanTarget()` inclina el cuerpo al girar en marcha
  (±0.08 rad) y `StrideSync` suaviza el `timeScale` (~120 ms) con desfase
  acotado y reseteo al cambiar de marcha.
- **QA/contrato:** `qa_v5.py` 31/31 clips OK; `verify_glb_v5.py` añade
  comprobaciones de raíz sin Blender (rango vertical/horizontal por clip y
  anti-jitter); `assetContract.test.ts` 54 animaciones y `?v=3`;
  `verify_glb_v5.py` cuenta animaciones dinámicamente (`len(clips) + 23`).
  GLB final **5 330 352 bytes**; web 228/228 tests, `typecheck`, `build` y
  `qa:budget` limpios.

## 8.m Fase 16 — Dormir de lado 3/4 y cabeza sobre las patas (V5)

- **Diagnóstico:** la pose prona de Fase 14/15 (panza abajo, patas abiertas,
  cabeza alta) no coincidía con `ejemplo.png` (cuerpo atravesado, cabeza
  sobre las patas). El `.blend` del repo además había quedado con el horneado
  antiguo de Fase 13 (girado pero flotando en una sola pata) frente al GLB
  prona: la sesión abierta de Blender sobrescribió el `.blend` del build.
- **`LIE_RAW` nueva (`build_pip_v5.py`):** `root=(0.02, 0, −1.42)` (cuerpo
  atravesado en 3/4, cabeza a la izquierda y cuerpo extendido a la derecha),
  patas delanteras recogidas bajo la barbilla (`arm_*_1=(−0.90; ∓0.45)`,
  `arm_*_2=−0.50`, `hand_*=0`), traseras abiertas y planas
  (`leg_*_1=(0.10; ±1.35)`, `leg_*_2=−0.55`, `foot_*=0.45`), orejas caídas
  (`ear_L 0.65/0.75`, `ear_R −0.75/−0.90`), bufanda recostada
  (`scarf 1.10/0.10/0.05`), cola `0.10`, antena `−0.40/−0.40/−0.25` (orbe
  arriba-izquierda). Cabeza con objetivo `LIE_HEAD=(0, −0.74, 0)` (Ry puro
  resuelto en cuaterniones, `frac=0.55`): la cara sigue a cámara y la corona
  se inclina 42° a la izquierda para descansar la mejilla sobre las patas.
- **Transiciones:** `sleep_enter` gira y baja desde de pie con objetivos de
  cabeza interpolados `(0→−0.74)` y `frac=0.55` en `between`; `sleep_loop`
  respira con la nueva pose (spine/chest, orejas, antena, cola) y
  `wake_stretch` deshace el giro. Duraciones sin cambios (2.8 / 5.2 / 2.7 s).
- **Contacto real (`qa_v5.py`):** `sleep_loop` — torso 2.5 mm, delanteras
  1.9 mm, traseras 6.1 mm, bucle 0.04°, paso 0.10°; nuevas reglas: cuerpo
  atravesado (`body_angle_deg` ≈ ±171°), cabeza baja (`head_min_z` ≤ 0.27) y
  distancia cabeza-patás ≤ 0.05 (9.2 mm). 31/31 clips OK.
- **Verificación en el GLB (`verify_glb_v5.py`):** nueva comprobación con
  skinning real de `sleep_loop` en t=0 (lo que renderiza la app): torso
  3.0 mm, delanteras 3.6 mm, traseras 6.5 mm, cabeza 0.202 a 9.2 mm de las
  patas, yaw −81.4°, `min_all` −0.4 mm. `verify_sources.py` OK con el
  manifiesto regenerado.
- **Runtime/contrato:** GLB final **5 333 560 bytes**; cache-busting
  `?v=3 → ?v=4` en `expressions.ts` y `assetContract.test.ts`.
