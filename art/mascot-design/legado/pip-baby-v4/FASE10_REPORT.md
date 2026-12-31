# Fase 10 — Dormir de lado, «Zzz» y píldora de descanso

Fecha: 2026-12-31 · Estado: **completada, validada en Blender, contrato y tests web**.

## 1. Punto de restauración

Carpeta `_backups/fase10-side-pre/` (ignorada por git) con copia previa de
`build_pip_v4_character.py`, `pip_baby_v4_character.blend`, `pip_baby_v4_rig.glb`,
`SOURCE_MANIFEST.json`, `apps/web/public/pet/pip-baby-v4-rig.glb`,
`expressions.ts`, `performance.ts`, `assetContract.test.ts`, `PetViewport.tsx`,
`App.tsx`, `styles.css`, `docs/architecture/pet-gestures.md`.

## 2. Resumen de cambios

### 10A — Pose de dormir girada de lado (`build_pip_v4_character.py`)
- La cámara de la app es frontal; con la pose de Fase 9 (guiñada −0,30 rad) se veía de frente. La nueva `sleep_pose` usa `root=(1,45; 0; −1,00)` rad (cuerpo atravesado en 3/4: cabeza a la izquierda, cuerpo extendido a la derecha, como `ejemplo.png`), `root_loc=(0,42; 0,26; 0,3657)` (centra la silueta en cámara frontal y mantiene el mínimo de malla a +2 mm del suelo) y cabeza girada hacia cámara y apoyada sobre las patitas (`head=(−0,72; 0,10; 0,50)`).
- `sleep_enter`: se interpolan guiñada de `root`, `root_loc x` y giro de cabeza desde `idle_pose` mientras baja el pecho y recoge la cadera (claves 0, 0,20, 0,45, 0,68, 1,00, 1,70, 2,35 y 2,80 s).
- `sleep_loop`: respiración sobre la pose girada (misma expansión vertical compensada con `root_loc z`).
- `wake_stretch`: deshace el giro al incorporarse y mantiene el estiramiento en V con brazos abiertos (sin colisiones).
- `sanitize_pose`, límites `SLEEP_HEAD_CLIPS`, `foot_*` derivado del plegado y `GESTURES.sleep.face` se conservan de Fase 9.

### 10B — «Zzz» y píldora de estado
- **Zzz:** `PetViewport` monta `.pet-sleep-fx` dentro de `.pet-frame` solo con `action === "sleep"`: tres letras (`z`, `z`, `Z`) en lavanda translúcido, tamaños crecientes, animación `pet-zzz-float` (subida, deriva y fundido) con retardos 2,15/2,75/3,35 s. Al pertenecer al frame del actor, siguen a la mascota en el portal de paseo.
- **Píldora:** `.pet-sleep-pill` en `.pet-scene` (abajo a la derecha en escritorio, centrada en móvil, `pointer-events:none`, `role="status"`), con insignia azul + `CrescentMoonIcon`, título en negrita, segunda línea con `SleepHeartIcon` rosa y animación `pet-sleep-pill-in` a los ~2,1 s.
- **Iconos nuevos:** `CrescentMoonIcon` y `SleepHeartIcon` en `components/icons.tsx` (SVG dibujado, sin emoji).
- **i18n:** claves `sleepRestingTitle` y `sleepRestingBody` en `es` y `en`; `PetViewport` recibe `sleepingTitle`/`sleepingBody` opcionales con fallback en español y `App` pasa `strings.*`.
- **Reduced motion:** píldora visible y Zzz estáticos (sin animación).

### 10C — Runtime, contrato y docs
- `expressions.ts`: `PIP_V4.url` pasa a `?v=11`; `assetContract.test.ts` actualizado.
- `docs/architecture/pet-gestures.md`: §8.f actualizado a la pose de lado y nueva **§8.g Fase 10**.
- `frontend.test.tsx`: tests de Zzz/píldora con `action="sleep"`, ausencia en `idle` y textos ES/EN.

## 3. QA

- **`qa_blender_fase8.py`:** `pass=True`, 28 clips, 0 fallos, 0 colisiones.
  - `sleep_enter`: 85 frames, 2,8 s, paso máx. 4,52°/frame, `body_min_z=+0,0042`, `toe_min_z=+0,0044`.
  - `sleep_loop`: 157 frames, 5,2 s, paso máx. 0,12°/frame, `body_min_z=+0,1007`, `toe_min_z=+0,1208`, bucle 0,0°.
  - `wake_stretch`: 82 frames, 2,7 s, paso máx. 10,03°/frame, `body_min_z=+0,0041`, `toe_min_z=+0,0051`.
- **`verify_glb.py`:** `valid: true`, 51 animaciones, 37 joints, 0 errores, `max_duration_err_s=0.0`, GLB público **4.857.984 bytes**.
- **`test_verify_glb.py`:** 13 negativos + GLB real, OK.
- **`verify_sources.py`:** OK contra `SOURCE_MANIFEST.json`.
- **Tests web:** 217/217; `typecheck` y `build` limpios.

## 4. Hashes nuevos

| Archivo | SHA-256 |
|---|---|
| `art/mascot-design/pip-baby-v4/pip_baby_v4_character.blend` | `694f3ba8d9cab02eafa83c2b3310dae18b7dc04abac785465c37422387b92f7d` |
| `apps/web/public/pet/pip-baby-v4-rig.glb` | `ece61746e7541a5adb6fbb2258f7b9dd13b9f72008472a1716e12137b886b429` |
