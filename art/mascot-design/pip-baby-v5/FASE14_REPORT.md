# Fase 14 — Patas por anillos, apoyo real y poses naturales (Pip V5)

Fecha: 2026-12-31 · Estado: **completada y validada en Blender, contrato y web**. Nota: reporte histórico de su fase; el estado vigente de assets es `FASE16_REPORT.md` y `SOURCE_MANIFEST.json`.

## 1. Diagnóstico de la Fase 13

- Las cuatro patas de V5 se generaban con uniones de elipsoides remalladas por
  voxel: sin bucles reales en hombro/codo/muñeca ni cadera/rodilla/tobillo.
- `g()` asentaba cada clave contra el vértice más bajo de **cualquier** malla:
  en los clips sentados la cola/bufanda tocaban el suelo y el cuerpo quedaba
  ~8 cm por encima y las patas ~13 cm flotando. En `sleep_loop` las patas
  traseras quedaban a 0,36 del suelo.
- La pasada por frame solo empujaba hacia arriba (`max(0, 0.003 - lo)`),
  nunca corregía la flotación entre claves.
- 16 clips compartían una sentada "de perro" con las patas delanteras
  colgando; `think_paw` levantaba una pata y `sleep_enter/loop` no tenían la
  panza en el suelo.

## 2. Cambios

### Malla y pesos (`build_pip_v5_core.py`)
- `add_tube_to_bm` + `make_limb`: cada pata es un tubo con anillos (10 en
  delanteras, 9 en traseras) más palma/planta y tres dedos, sin voxel remesh.
- `limb_maps`: pesos uniformes por anillo (calculados desde el centro del
  anillo) y por dedo/posición real en mano y pie; mezcla controlada con
  `shoulder`/`leg_1` en la parte alta. Sin fuga entre lados, máx. 4
  influencias, normalizados.
- Se conservan los 52 huesos, 37 mallas, 30 morphs y el rig de control.

### Poses y clips (`build_pip_v5.py`)
- **Regiones de apoyo**: `front_L/R`, `hind_L/R`, `haunch_L/R`, `torso`,
  `paws`, `sit`, `lie`. `g()` asienta contra la región del clip, no contra el
  mínimo global. La pasada por frame corrige en ambas direcciones y aplica
  `airborne` (solo evitar penetración) en `happy_bounce`, `learn_eureka` y
  `play_jump`.
- **Base de pie cuadrúpeda** (la de `learn`/`stand_idle`) para `idle_breath`,
  `idle_bored`, `idle_look`, `idle_shift`, `idle_yawn`, `idle_stretch`,
  `greet_wave`, `curious_tilt`, `confused_hmm`, `think_paw`,
  `speaking_base`, `listening_base`, `error_deflate`, `eat_chew`,
  `affection_nuzzle`, `stand_idle`.
- **`think_paw`**: de pie, cabeza ladeada y alzada, sin levantar la pata.
- **`SIT_RAW`**: sentada natural con lomo ligeramente erguido, grupa en el
  suelo y **las dos patas delanteras plantadas**.
- **`LIE_RAW`**: reposo con la panza en el suelo, patas extendidas a los
  lados/delante, bufanda recostada y cabeza baja; `sleep_enter`,
  `sleep_loop` y `wake_stretch` parten de esta pose.
- `sit_to_stand` / `stand_to_sit` con claves invertidas correctamente.
- Marcha/trote/giros con oscilación lateral asimétrica (`+0.10/-0.10`) y
  asentado sobre patas.

### QA (`qa_v5.py`, nuevo en el repo)
- Comprueba por frame: hueco máximo de la región de apoyo, penetración de
  cualquier malla, cierre de bucles, paso máximo, y reglas específicas:
  `sleep_loop` con las cuatro patas y la panza apoyadas; sentada con las
  patas delanteras apoyadas.
- Resultado: **28/28 clips OK**. Hueco máximo 0,0035 en clips de contacto
  (objetivo 0,003), `min_all_z ≥ -0,0075` (solo `sit_to_stand`/
  `stand_to_sit`), bucles ≤ 0,04°, paso máximo 10,3° (`greet_wave`).
- `qa_v5_report.json` regenerado.

### Terreno y runtime
- `PetCanvas3D.tsx`: `makeTerrainIslet()` sustituye el disco `ShadowMaterial`
  por una isla procedural de ~1,5k triángulos y un solo material con color
  RGBA por vértice: centro plano bajo las patas (`y=0`), relieve suave solo
  hacia el borde y alfa que se funde con el cielo. Recibe la sombra real de
  la luz clave (cámara de sombra ampliada a ±2,6). Sin texturas, sin física
  ni trabajo por frame. `prefers-reduced-motion` no le afecta (es estática).
- `styles.css`: plataforma CSS atenuada (0,42→0,28 / 0,12→0,08) para no
  duplicar el brillo del terreno.
- `expressions.ts`: `PIP_V4.url` sube a `?v=2`; test de contrato actualizado.

## 3. Validación

- `verify_glb_v5.py`: `valid: true` — 5 203 480 bytes, 90 nodos, 37 mallas,
  30 morphs, 52 joints, 51 animaciones (16 `face_*` + 7 visemas).
- Web: 218/218 tests, `typecheck` limpio, `build` y `qa:budget` OK
  (PetCanvas3D gzip 171,5 KB < 220 KB).
- Captura real en Chromium con `?debugAction=1&action=idle` y `sleep`:
  Meli de pie sobre la isla de polvo estelar; en `sleep` panza en el suelo,
  patas extendidas y todas apoyadas.
- Renders de contacto (Workbench) de 18 estados/claves: `idle`, `listening`,
  `think`, `curious`, `bored`, `yawn`, `stretch`, `greet`, `error`, `eat`,
  `affection`, `speak`, `sleep`, `sleep_enter`, `wake`, `sit`, `walk`, `turn`.

## 4. Hashes (SOURCE_MANIFEST.json)

| Archivo | SHA-256 |
|---|---|
| `art/mascot-design/pip-baby-v5/pip_baby_v5_character.blend` | `0f1f0c71a3949c3879221819db416de2ecacf25b5ea191eb5c4bdfb0402a956b` |
| `apps/web/public/pet/pip-baby-v5-rig.glb` | `58ad0100cbfdc555c9524a334d115f996d2fe8ff0b7828d0d89c87aad6400891` |

## 5. Reproducir

```bash
flatpak run org.blender.Blender -b --python "$PWD/art/mascot-design/pip-baby-v5/build_pip_v5_core.py"
flatpak run org.blender.Blender -b --python "$PWD/art/mascot-design/pip-baby-v5/build_pip_v5.py"
flatpak run org.blender.Blender -b --python "$PWD/art/mascot-design/pip-baby-v5/qa_v5.py"
cp art/mascot-design/pip-baby-v5/pip_baby_v5_rig.glb apps/web/public/pet/pip-baby-v5-rig.glb
python3 art/mascot-design/pip-baby-v5/verify_glb_v5.py
```
