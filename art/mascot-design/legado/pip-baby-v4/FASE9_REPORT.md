# Fase 9 — Pose de dormir tumbada (Pip V4)

Fecha: 2026-12-31 · Estado: **completada, validada en Blender y en runtime (tests)**.

## 1. Punto de restauración

Carpeta `_backups/fase9-sleep-pre/` (ignorada por git) con copia previa de:

- `build_pip_v4_character.py`
- `pip_baby_v4_character.blend`, `pip_baby_v4_rig.glb`
- `apps/web/public/pet/pip-baby-v4-rig.glb`
- `SOURCE_MANIFEST.json`, `SOURCE_MANIFEST.md`
- `expressions.ts`, `performance.ts`, `PetCanvas3D.tsx`, `assetContract.test.ts`
- `docs/architecture/pet-gestures.md`

## 2. Resumen de cambios

### 9A — Nueva `sleep_pose` tumbada (`build_pip_v4_character.py`)
- Pip duerme **boca abajo como el panel de `ejemplo.png`**: `root=(1,45; 0; −0,30)` rad (~83° de inclinación y giro de 3/4), `root_loc=(0; 0,26; 0,3203)` (pivote sobre cadera y mínimo de malla a +2 mm del suelo), vientre bajo, patitas delanteras recogidas bajo la barbilla (`arm_*_1 = −0,25/±0,15`, `arm_*_2 = −2,20`), patitas traseras plegadas (`leg_*_1 = 0,80`, `leg_*_2 = −0,80`), orejas caídas hacia fuera (`ear_L +0,25/+0,35`, `ear_R −0,25/−0,35`), cola recogida, cabeza 3/4 apoyada sobre las patas (`neck −0,42`, `head −0,72, 0,10, 0,28`) y antena vencida con el orbe cálido junto al suelo (`antenna_1/2/3 = −1,25/−1,30/−0,70`).
- `sanitize_pose()` añade dos reglas solo para `SLEEP_HEAD_CLIPS = {sleep_enter, sleep_loop, wake_stretch}`: límite negativo de la cadena espina-cabeza ampliado a −1,05 rad (la cabeza se levanta respecto al torso tumbado) y rotación del pie derivada del plegado de la pierna (`foot_* = −0,60 · leg_1/0,80`) para que la punta del hueso `toe` no atraviese el suelo en las poses intermedias.

### 9B — Animaciones reescritas
- **`sleep_enter` (2,8 s, `hold`):** cabeceo sentada (0,20 s) → inclinación con patitas al suelo (0,45–1,00 s) → baja el pecho y recoge la cadera (1,70 s) → asentamiento (2,35 s) → `sleep_pose` (2,80 s). Claves con `root_loc z` medidos para no penetrar el suelo. `CLIPS.sleep_enter.durationMs` 2400 → 2800 ms.
- **`sleep_loop` (5,2 s, loop exacto):** respiración tumbada; la caja del cuerpo se expande en vertical con `root_scale` en el eje de profundidad de la raíz (hasta 2,2 %) compensado con `root_loc z = +0,325·escala` para que las patitas sigan apoyadas; cabeza, orejas, patitas, cola, antena y bufanda acompañan con retardos y dos ciclos asimétricos.
- **`wake_stretch` (2,7 s):** levanta la cabeza tumbada → se impulsa con las patitas (con brazos abiertos en Z para no cruzarse) → se sienta → gran estiramiento en V con bostezo → asentamiento con rebote → `idle_pose`.
- **Cara:** `GESTURES.sleep.face` y `F3_FACIAL_PRESETS["sleep"]` pasan a `blink 0.92`, `sleepy 0.1`, `droop 0.3`, `smile 0.05`, `gaze_down 0.35`: ojos cerrados reales (arcos finos con párpado carnoso) en vez de párpado a media asta. `f8_fix_arm_contact` ya solo corrige `idle_yawn` (el nuevo `wake_stretch` no parte de manos cruzadas).

### 9C — Runtime y contrato
- `apps/web/src/pet3d/expressions.ts`: preset `sleep` nuevo y cache-busting `?v=10` en `PIP_V4.url`.
- `apps/web/src/pet3d/performance.ts`: `sleep_enter.durationMs = 2800`.
- `apps/web/src/pet3d/assetContract.test.ts`: expectativa `?v=10`.
- Sin cambios de lógica en `PetCanvas3D.tsx`: durante `sleep` ya usa `gazeMode="fixed"` y `HeadController` en `fixed`, así que la cabeza apoyada no sigue al puntero.

### 9D — Documentación
- `docs/architecture/pet-gestures.md`: fila `sleep`, sección nueva **8.f Fase 9 — Pose de dormir tumbada** y transiciones actualizadas.

## 3. QA

- **`qa_blender_fase8.py`:** `pass=True`, 28 clips, 0 fallos, 0 colisiones brazos-rostro / brazos-brazos (incluido `wake_stretch`):
  - `sleep_enter`: frames 85, 2,8 s, paso máx. 4,52°/frame, `body_min_z=+0,0042`, `toe_min_z=+0,0039`.
  - `sleep_loop`: frames 157, 5,2 s, paso máx. 0,12°/frame, `body_min_z=+0,0553`, `toe_min_z=+0,0754`, cierre de bucle 0,0°.
  - `wake_stretch`: frames 82, 2,7 s, paso máx. 10,03°/frame, `body_min_z=+0,0041`, `toe_min_z=+0,0023`.
- **`verify_glb.py`:** `valid: true`, 51 animaciones, 37 joints, 0 errores, `max_duration_err_s=0.0`, `loop_errors=0`, GLB público **4.859.652 bytes**.
- **`test_verify_glb.py`:** 13 casos negativos + GLB real, OK.
- **`verify_sources.py`:** OK contra `SOURCE_MANIFEST.json` actualizado.
- **Tests web (`vitest`):** 210/210; `typecheck` limpio.

## 4. Hashes nuevos

| Archivo | SHA-256 |
|---|---|
| `art/mascot-design/pip-baby-v4/pip_baby_v4_character.blend` | `8b871e32928b2197d319a311c4460c5517239ac9837d7d4ee8ace1fc021409a3` |
| `apps/web/public/pet/pip-baby-v4-rig.glb` | `18f83bc57e4ce404a571bf21465fc5064d47fa5ea723de8fa66b4de91966ceec` |
