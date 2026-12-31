# Fase 12 — Cuerpo tumbado atravesado en pantalla y cara al espectador

Fecha: 2026-12-31 · Estado: **completada, validada en Blender, contrato y tests web**.

## 1. Diagnóstico

Las fases 10–11 inclinaban el cuerpo hacia delante (`root rx ≈ 1,35–1,45`) y
luego lo giraban (`rz −1,0`): el torso quedaba en profundidad detrás de la
cabeza, por eso desde la cámara frontal no se leía un cuerpo acostado y las
patas traseras parecían estiradas hacia atrás.

## 2. Cambios

- **Pose base `sleep_pose`:** `root=(1,50; 0; −1,45)` rad —giro combinado que
  deja el cuerpo **horizontal en el plano de la cámara** (cabeza a la
  izquierda, lomo y grupa a la derecha, panza hacia el espectador)—,
  `root_loc=(0,45; 0,26; 0,3574)` y `root_scale=(1,03; 0,86; 1,00)`.
- **Cabeza vertical:** `neck=(−0,505; 0,438; 0,249)` y
  `head=(−0,759; 0,689; 0,288)`, calculados con cuaterniones
  (`R_ancestros⁻¹ · R_objetivo`, reparto cuello 40 % / cabeza 60 %) para que la
  cara mire al espectador con ligera inclinación y giro en cada clave de
  `sleep_enter`, `sleep_loop` y `wake_stretch`. `HEAD_CHAIN_LIMITS_SLEEP` amplía
  `ry` a ±1,30 rad.
- **Extremidades:** delanteras planas bajo la barbilla (`arm_*_1=−0,45; ±0,25`,
  `arm_*_2=−1,75`, `hand_*=0,25`), traseras plegadas bajo la grupa
  (`leg_*_1=0,40`, `leg_*_2=−0,25`, pie a `−0,55 rad` al plegar) sin que asome
  ninguna pata; orejas abiertas (`ear_L 0,28/0,34`, `ear_R −0,25/−0,30`), cola
  recogida y antena con el orbe arriba a la izquierda.
- **Transiciones:** claves de `sleep_enter` (2,8 s) y `wake_stretch` (2,7 s)
  generadas con las orientaciones de cabeza resueltas por clave y alturas de
  `root_loc z` ajustadas tras la QA; brazos de `wake_stretch` abiertos en Z
  (claves 0,90 y 1,40) para eliminar colisiones brazo-brazo. `sleep_loop`
  (5,2 s) respira multiplicando la escala base.
- **Runtime:** GLB público optimizado (`4.862.940 bytes`), cache-busting
  `?v=12 → ?v=13` en `expressions.ts`/`assetContract.test.ts`;
  `SOURCE_MANIFEST.json` actualizado. «Zzz» y píldora no cambian.
- **Docs:** `docs/architecture/pet-gestures.md` §8.f actualizado y nueva
  **§8.i Fase 12**.

## 3. QA

- **`qa_blender_fase8.py`:** `pass=True`, 28 clips, 0 fallos, 0 colisiones.
  - `sleep_enter`: 85 frames, `body_min_z=+0,0004`, `toe_min_z=+0,0012`, paso máx. 7,62°/frame (`foot_L`).
  - `sleep_loop`: 157 frames, `body_min_z=+0,1185`, `toe_min_z=+0,0970`, paso máx. 4,28°/frame (`neck`), bucle 0,06°.
  - `wake_stretch`: 82 frames, `body_min_z=+0,0041`, `toe_min_z=+0,0016`, paso máx. 10,03°/frame (`arm_L_1`).
- **`verify_glb.py`:** `valid: true`, 51 animaciones, 37 joints, 0 errores, `max_duration_err_s=0.0`.
- **`test_verify_glb.py`:** 13 negativos + GLB real, OK.
- **`verify_sources.py`:** OK.
- **Web:** 217/217 tests, `typecheck` y `build` limpios.

## 4. Hashes nuevos

| Archivo | SHA-256 |
|---|---|
| `art/mascot-design/pip-baby-v4/pip_baby_v4_character.blend` | `2f1ea54f7061ead24457a26d91f02e076220606c4cae0bd8cd4beca86327dfa5` |
| `apps/web/public/pet/pip-baby-v4-rig.glb` | `8faf93c5ec2f76ef0ce86bb426a73943dd004f04208157298a60698a9567e10c` |
