# Fase 11 — Silueta compacta de dormir (acercar a ejemplo.png)

Fecha: 2026-12-31 · Estado: **completada, validada en Blender, contrato y tests web**.

## 1. Diagnóstico

Tras girar la pose en Fase 10 seguía sin parecerse al panel dormido de
`ejemplo.png`: la grupa quedaba alta (casi a la altura de la cabeza), una pata
trasera asomaba a la derecha, la cabeza caía hacia abajo, las patitas
delanteras eran un bulto y la oreja derecha quedaba como una vela vertical.

## 2. Cambios

- **`sleep_pose` nueva (build_pip_v4_character.py):**
  - `root=(1,35; 0; −1,00)` y `root_loc=(0,42; 0,26; 0,2777)`.
  - `root_scale=(1,04; 0,85; 1,00)`: aplastado vertical suave del peluche para bajar la grupa y compactar la silueta.
  - Cabeza más alta y nivelada: `neck −0,50`, `head=(−0,85; 0,12; 0,55)`.
  - Patitas delanteras planas bajo la barbilla: `arm_*_1=(−0,45; ±0,25)`, `arm_*_2=−1,75`, `hand_*=0,25`.
  - Patitas traseras plegadas bajo la grupa sin asomar: `leg_*_1=0,25`, `leg_*_2=0,05`; el pie se auto-rotaciona a `−0,55 rad` cuando `leg_1 > 0,01`.
  - Orejas más caídas (`ear_L 0,42/0,50`, `ear_R −0,50/−0,60`), cola recogida (`tail −0,25/−0,35/−0,35`) y antena con el orbe arriba a la izquierda (`−1,10/−1,20/−0,65`).
- **Límite de cabeza:** `HEAD_CHAIN_LIMITS_SLEEP` ampliado a `−1,35 rad` (la nueva cabeza suma `−1,21`).
- **Transiciones:** claves de `sleep_enter` (2,8 s) y `wake_stretch` (2,7 s) reescritas para interpolar escala, cabeza, brazos, manos, piernas, orejas, cola y antena hacia la nueva pose, con `root_loc z` medidos. `sleep_loop` (5,2 s) multiplica la escala base de `sleep_pose` en la respiración y compensa `root_loc z` con `0,30·scale_y`. `f8_fix_arm_contact` sigue afectando solo a `idle_yawn`.
- **Runtime:** GLB público optimizado (`4.862.936 bytes`) y cache-busting `?v=11 → ?v=12` en `expressions.ts`/`assetContract.test.ts`. Los «Zzz» y la píldora de Fase 10 no cambian.
- **Docs:** `docs/architecture/pet-gestures.md` §8.f actualizado y nueva **§8.h Fase 11**; `SOURCE_MANIFEST.json` con hashes nuevos.

## 3. QA

- **`qa_blender_fase8.py`:** `pass=True`, 28 clips, 0 fallos, 0 colisiones.
  - `sleep_enter`: 85 frames, `body_min_z=+0,0042`, `toe_min_z=+0,0039`, paso máx. 7,62°/frame (`foot_L`).
  - `sleep_loop`: 157 frames, `body_min_z=+0,0480`, `toe_min_z=+0,0157`, paso máx. 0,11°/frame, bucle 0,04°.
  - `wake_stretch`: 82 frames, `body_min_z=+0,0002`, `toe_min_z=+0,0026`, paso máx. 10,03°/frame (`arm_L_1`).
- **`verify_glb.py`:** `valid: true`, 51 animaciones, 37 joints, 0 errores, `max_duration_err_s=0.0`.
- **`test_verify_glb.py`:** 13 casos negativos + GLB real, OK.
- **`verify_sources.py`:** OK.
- **Web:** 217/217 tests, `typecheck` y `build` limpios.

## 4. Hashes nuevos

| Archivo | SHA-256 |
|---|---|
| `art/mascot-design/pip-baby-v4/pip_baby_v4_character.blend` | `c1045da980cfac561b1d6ff1eb8bd2b59c3bf1f879bd8bb705de6491f1844e38` |
| `apps/web/public/pet/pip-baby-v4-rig.glb` | `77c33e8e21f0cbe8d85f819a08878cb16df3f66eb0335e8c1219b8d513494196` |
