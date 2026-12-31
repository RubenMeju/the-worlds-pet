# Fase 16 — Dormir de lado 3/4 y cabeza sobre las patas (Pip V5)

Fecha: 2026-12-31 · Estado: **completada y validada en Blender, GLB y web**.

## 1. Diagnóstico

- La pose de dormir de Fase 14/15 (`LIE_RAW` prona: panza abajo, patas
  abiertas en cruz, cabeza alta y sin girar) **no coincidía con `ejemplo.png`**
  (cuerpo atravesado en 3/4, cabeza a la izquierda sobre las patas).
- El `.blend` del repo contenía el horneado antiguo de Fase 13 (girado
  `root=(0.05,0,−1.42)` pero **flotando**: solo la pata delantera derecha
  tocaba el suelo; panza a 10 cm y traseras a 20 cm), mientras que el GLB y el
  QA de Fase 15 tenían la pose prona: la sesión abierta de Blender sobrescribió
  el `.blend` del build. El GLB publicado (lo que veía la app) sí era el de
  Fase 15, pero su pose no era la del ejemplo.
- Geometría: al tumbar de lado, el casquete de la cadera sobresale ~7 cm más
  que el flanco del torso, por lo que un roll de 90° deja el torso flotando.
  La solución es **yaw −1.42 rad** (cuerpo atravesado, conserva el contacto
  coplanar) + **cabeza girada con `Ry` puro** (`LIE_HEAD=(0,−0.74,0)`), que
  mantiene la cara a cámara e inclina la corona 42° a la izquierda para
  descansar la mejilla sobre las patas delanteras recogidas.

## 2. Cambios

### `build_pip_v5.py`
- **`LIE_RAW` nueva:** `root=(0.02, 0, −1.42)`, `root_loc=(0,0,0)`,
  delanteras recogidas bajo la barbilla (`arm_*_1=(−0.90; ∓0.45)`,
  `arm_*_2=−0.50`, `hand_*=0`), traseras abiertas y planas
  (`leg_*_1=(0.10; ±1.35)`, `leg_*_2=−0.55`, `foot_*=0.45`), orejas caídas
  (`ear_L 0.65/0.75`, `ear_R −0.75/−0.90`), bufanda recostada
  (`scarf 1.10/0.10/0.05`), cola `0.10`, antena `−0.40/−0.40/−0.25` (orbe
  arriba-izquierda en x≈−0.49, z≈1.02). **Contactos:** torso 3 mm, delanteras
  4 mm, traseras 7 mm, cabeza a 9–17 mm sobre las patas sin intersecar.
- **`LIE_HEAD=(0, −0.74, 0)`** con `frac=0.55` en `LIE`, `lie()` y las
  llamadas de sueño de `between`.
- **Clips:** `sleep_enter` gira y baja desde de pie con objetivos de cabeza
  interpolados `(0.03,−0.16,−0.05) → (0,−0.74,0)`; `sleep_loop` respira con la
  pose nueva (spine/chest, orejas 0.75/−0.90, antena, cola 0.10); `wake_stretch`
  deshace el giro y se incorpora. Duraciones sin cambios.

### `qa_v5.py`
- Reglas nuevas de dormir: `body_angle_deg` (cuerpo atravesado, |ángulo| ≥ 150°),
  `head_min_z` ≤ 0.27 y `head_paw_gap` ≤ 0.05 (BVH; medido 0.0092).

### `verify_glb_v5.py`
- Nueva comprobación **en el GLB exportado** (skinning real de `sleep_loop` en
  t=0, Python puro): contacto de torso y cuatro patas ≤ 0.02, cabeza ≤ 0.26,
  distancia cabeza-patás ≤ 0.05, sin penetración (≥ −0.02) y yaw del cuerpo
  entre −115° y −65°. Resultado: torso 3.0 mm, delanteras 3.6 mm, traseras
  6.5 mm, cabeza 0.2023, gap 9.2 mm, yaw −81.4°, `min_all` −0.4 mm.

### Web y docs
- `expressions.ts`: `?v=3 → ?v=4`; `assetContract.test.ts` actualizado.
- `docs/architecture/pet-gestures.md` §8.m; `SOURCE_MANIFEST.json` regenerado.

## 3. Validación

- `qa_v5.py`: **31/31 clips OK** — `sleep_loop` torso 0.0025 / delanteras
  0.0019 / traseras 0.0061, bucle 0.04°, paso 0.10°; `head_min_z` 0.2023; gap
  0.0092; `sleep_enter` paso máx. 2.44°, `wake_stretch` 4.0°.
- `verify_glb_v5.py`: `valid: true` — 5 333 560 bytes (≤ 5,5 MB), 54
  animaciones, 52 joints, `sleep_pose` OK.
- Web: 228/228 tests, `typecheck` y `build` limpios.
- Renders de revisión (Cycles, en `/tmp/opencode/`): `review_sleep_front.png`,
  `review_sleep_3q.png`, `review_sleep_top.png`.

## 4. Hashes (`SOURCE_MANIFEST.json`)

| Archivo | SHA-256 |
|---|---|
| `art/mascot-design/pip-baby-v5/pip_baby_v5_character.blend` | `530ebdbf16c89f5f169961cfc2564e3082702082e16cfb9dc7b720d3ec10dcfc` |
| `apps/web/public/pet/pip-baby-v5-rig.glb` | `bcbc3b55341847a3586d99f8d061e6d44e85f5358f3a92bf71d83436a1712730` |

## 5. Reproducir

```bash
flatpak run org.blender.Blender -b --python "$PWD/art/mascot-design/pip-baby-v5/build_pip_v5.py"
flatpak run org.blender.Blender -b --python "$PWD/art/mascot-design/pip-baby-v5/qa_v5.py"
cp art/mascot-design/pip-baby-v5/pip_baby_v5_rig.glb apps/web/public/pet/pip-baby-v5-rig.glb
python3 art/mascot-design/pip-baby-v5/verify_glb_v5.py
```

> Nota: si tenías el `.blend` abierto en Blender durante el build, recarga el
> archivo (`File > Revert`) antes de guardar para no volver a sobrescribirlo.
