# Fase 13 — Pip V5: anatomía cuadrúpeda, rig de 52 huesos y clips reautorados

Fecha: 2026-12-31 · Estado: **completada y validada en Blender, contrato y web real**.

## 1. Diagnóstico que motivó V5

- `PipV4_Body` fusionaba con voxel remesh torso + grupa + muslos + pies traseros
  en una sola pieza (4 502 vértices, 13 grupos de pesos). Las patas delanteras
  eran dos piezas de 2 100 tris sin codo/hombro real.
- La pose de reposo era sentada y el esqueleto (37 huesos) bípedo-sentado: sin
  escápula, sin dedos, cola de 3, orejas de 2. Las posturas tumbadas exigían
  rotar la raíz ~85° y el cuerpo se colapsaba; al tumbarla se veía como un
  bulto sin torso ni patas creíbles.
- La referencia (`ejemplo.png`) es una criatura rechoncha de **cuatro patas
  cortas** que se sienta sobre los cuartos traseros y se tumba de lado con la
  cabeza sobre las patas.

## 2. Activo nuevo: `art/mascot-design/pip-baby-v5/`

- **Conservado de V4:** cabeza, ojos, párpados, cejas, boca/lengua, orejas,
  antena, orbe, bufanda, materiales, texturas y los 30 morphs + 16 clips
  faciales + 7 visemas (la librería de clips portables se genera con el mismo
  script de Fase 3).
- **Malla nueva (`build_pip_v5_core.py`):**
  - Torso horizontal orgánico en pera alargada (elipsoides + remesh voxel +
    smooth + decimate, 4 502 vértices / 9 000 tris).
  - Cuatro extremidades independientes con casquetes de hombro/cadera que
    solapan dentro del torso (2 400 tris delanteras, 2 600 traseras): hombro,
    brazo, codo, muñeca, mano y 3 dedos; muslo, rodilla, tobillo, pie y 3 dedos.
  - Cola V4 reubicada en la grupa (se limpiaron sus shape keys antiguas).
  - Resultado: 37 mallas, ~64k tris, GLB público 4 808 348 bytes.
- **Esqueleto V5 (52 huesos):** `root, hips, spine_01, spine_02, chest, neck,
  head`; orejas 2×2, antena 3, bufanda 3, cola 5; por lado `shoulder, arm_1,
  arm_2, hand, finger (+in/out)` y `leg_1, leg_2, foot, toe (+in/out)` + twist
  helpers. `PipV5_ControlRig` (13 controles) con IK de patas/polos e influencia
  0 por defecto, solo autoría; no se exporta. Pesos por cadena + dedos +
  suavizado laplaciano, normalizados y máx. 4 influencias.
- **Animación (`build_pip_v5.py`):** 28 clips reautorados con los mismos
  nombres/duraciones de `performance.ts`:
  - Sentada: `idle_breath`, `idle_bored`, `idle_look`, `idle_shift`,
    `idle_yawn`, `idle_stretch`, `greet_wave`, `curious_tilt`, `confused_hmm`,
    `think_paw`, `speaking_base`, `listening_base`, `error_deflate`, `eat_chew`,
    `affection_nuzzle`.
  - Cuadrúpedo: `stand_idle`, `sit_to_stand`, `stand_to_sit`, `walk_loop`,
    `trot_loop`, `turn_left`, `turn_right`, `happy_bounce`, `learn_eureka`,
    `play_jump`.
  - Dormir: `sleep_enter` (sentada → se recuesta de lado), `sleep_loop`
    (respiración tumbada con panza en el suelo y pata delantera extendida),
    `wake_stretch` (se incorpora y estira).
  - Autoría: poses en ejes mundo + orientación de cabeza por cuaterniones por
    clave, continuidad de signo de cuaterniones, asentamiento en suelo por
    clave y pasada final de corrección de `root_loc z` por frame.
- **Runtime:** `PIP_V4` (nombre histórico del contrato) ahora apunta a
  `/pet/pip-baby-v5-rig.glb?v=1` con `id: "pip-v5"`. `assetContract.test.ts`
  valida el GLB V5 (52 joints, 51 animaciones, 30 morphs, presupuesto).
  `GESTURES.sleep.face` añade `tiny .45` y `smile .08` para la sonrisita
  cerrada. Todos los huesos que usa el runtime (física secundaria, órbe, cabeza)
  existen en V5.
- **«Zzz» y píldora:** más grandes y luminosos, con sombra para leerse sobre
  cielo diurno; la píldora mantiene textos ES/EN y `role="status"`.

## 3. QA

- **`qa_v5.py`** (28 clips, frames completos): **0 fallos** — sin penetración
  de suelo (`min_all_z ≥ -0,004`), bucles cerrados, pasos ≤ 35°/frame,
  0 colisiones brazos-rostro y brazos-brazos.
- **`verify_glb_v5.py`:** `valid: true` — 4 808 348 bytes, 90 nodos, 37 mallas,
  30 morphs, 52 joints, 51 animaciones (16 `face_*` + 7 visemas), duraciones y
  bucles contra `performance.ts`, pesos normalizados, manifiesto OK.
- **Web:** 217/217 tests, `typecheck` y `build` limpios.
- **Captura real con Chromium/CDP** (`?action=sleep`, esperando a
  `data-rig-clip === "sleep_loop"`): Meli aparece tumbada de lado con la panza
  en el suelo, pata delantera extendida, orejas abiertas, ojos cerrados,
  sonrisita pequeña, antena con orbe arriba-izquierda, Zzz y píldora. `idle`
  también verificado en web con la nueva pose sentada.

## 4. Hashes (SOURCE_MANIFEST.json de V5)

| Archivo | SHA-256 |
|---|---|
| `art/mascot-design/pip-baby-v5/pip_baby_v5_character.blend` | `1ce36741dacd63cb2fa7c6803699e2fa48c2821f265f16a359347152a1dd3fb5` |
| `apps/web/public/pet/pip-baby-v5-rig.glb` | `6e7eb5615764dc6ddbb67c72f81b3423543cc87a84702ded29e57b9fc5e15222` |

V4 queda intacto en `art/mascot-design/pip-baby-v4/` y en
`apps/web/public/pet/pip-baby-v4-rig.glb` (legado).
