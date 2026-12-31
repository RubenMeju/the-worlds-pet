# Fase 2 — Mejora de animación corporal de Meli (Pip V4)

Fecha: 2026-12-30 · Estado: **Fase 2 completada, validada visualmente y en runtime**.

## 1. Punto de restauración

Carpeta `art/mascot-design/pip-baby-v4/_backups/fase2-pre/` (fuera de git para binarios,
según `.gitignore`). Contiene copia íntegra del estado previo a la Fase 2:

- `pip_baby_v4_character.blend`
- `pip_baby_v4_rig.blend`
- `pip_baby_v4_rig.glb`
- `pip-baby-v4-rig.public.glb`
- `build_pip_v4_character.py`
- `verify_glb.py`, `performance.ts`, `expressions.ts`
- `SHA256SUMS.txt`, `GIT_HEAD.txt`, `GIT_STATUS.txt`

Hashes SHA-256 del estado original (idénticos a los del backup):

| Archivo original | SHA-256 |
|---|---|
| `art/.../pip_baby_v4_character.blend` | `61cfaccc64592005a0b7c68674ffc49a29cd3080bd35a3fd0d71074080beb72e` |
| `art/.../pip_baby_v4_rig.blend` | `9fec36899be7470ee61dbbdf8d03053134a4f5df816a8aaefafb106aff09a64e` |
| `art/.../pip_baby_v4_rig.glb` | `636e8de01bccb38580eac438480902b92dd1968dd20a7a030701682718d78406` |
| `apps/web/public/pet/pip-baby-v4-rig.glb` | `636e8de01bccb38580eac438480902b92dd1968dd20a7a030701682718d78406` |
| `art/.../build_pip_v4_character.py` | `8e249ec22b0fd5ebb861e49a4ce81a28900e3c146e1df812caad9ba2ecc65bc7` |
| `art/.../verify_glb.py` | `ae2e29b9a71819b8334650241e6016e6c1d6844cdd7e0ccb0fcf8967c43f24a5` |
| `apps/web/src/pet3d/performance.ts` | `89966986aaf9b9e75b9351726e8b98e940a8db3a2ea77c547894af37f2bb4375` |
| `apps/web/src/pet3d/expressions.ts` | `8401d3dfdc63b7dba5ae3b6a6c16c176036421c96ffcf69f79850027838ca281` |

Commit de partida: `279c9698d549d8eef2835ac2adf3a1b1134d058e` (árbol limpio).

### Restaurar

Copiar de vuelta los ficheros de `_backups/fase2-pre/` a sus rutas originales
(`pip_baby_v4_character.blend`, `pip_baby_v4_rig.glb`, `scripts`, y
`pip-baby-v4-rig.public.glb` → `apps/web/public/pet/pip-baby-v4-rig.glb`).
El backup incluye también las copias originales de `performance.ts`, `expressions.ts`
y los scripts.

## 2. Resumen de cambios

Solo se han reemplazado de forma explícita **10 clips** mediante la nueva función
`define_fase2_upgrades(clips)` en `build_pip_v4_character.py`; los otros **18 clips**
se conservan byte a byte idénticos (verificado por huella SHA-256 de cada animación,
malla, skin, materiales y morphs). No se tocó geometría, piel, morfos, materiales,
texturas ni la arquitectura de capas del runtime.

| Clip | Cambio |
|---|---|
| `sit_to_stand` | 0,63 s → **1,10 s**, 7 keys + pose final. Anticipación (inclinación y patitas), empuje con IK de tobillos deslizando por el suelo, overshoot al erguirse y asentamiento. Sin penetración de suelo. |
| `stand_to_sit` | 0,63 s → **1,10 s**, 7 keys + reposo. Anticipación, flexión acompañada de brazos, bajada con pies deslizando al frente, contacto con squash suave, rebote de orejas/cola y asentamiento. Sin penetración. |
| `think_paw` | Patita reposa **bajo el mentón** (antes tapaba la boca), con dos toquecitos asimétricos, cabeceo, respiración, orejas/cola/antena con retardos. Loop exacto. |
| `sleep_loop` | Dos respiraciones lentas y ligeramente distintas: pecho/espalda, cabeza que se vence al exhalar, orejas, patitas, cola y antena con retardos. Loop exacto en `sleep_pose`. |
| `eat_chew` | Sujeta un bocadito con ambas patitas a la altura del pecho y da **dos mordiscos** con cabeceo, squash, orejas y cola con retardo; elimina el hundimiento de 1,2 cm en el suelo. Loop exacto. |
| `idle_yawn` | Bostezo con **una sola patita junto al hocico** (sin cruzar brazos), cabeza atrás, pecho abierto, orejas y cola con retardo, rebote al bajar la pata. |
| `idle_stretch` | Estiramiento con **brazos abiertos en V**, asimetría izquierda/derecha, micro‑impulso extra, cabeza ladeándose y rebote al soltar. |
| `wake_stretch` | Despertar con estiramiento en V (sustituye el cruce delante de la cara), sostén con bostezo, bajada con rebote y ladeo curioso antes del reposo. |
| `turn_left` / `turn_right` | Más desplazamiento de peso, elevación de pie, contragiro de hombros/cadera, cabeza adelantándose, brazos abiertos y cola/orejas/bufanda con retardo. Sin yaw en root (lo sigue aplicando `gaitRoot`). |

### Runtime

- `performance.ts`: `sit_to_stand.durationMs` y `stand_to_sit.durationMs` 620 → **1100 ms**.
- `roaming.ts`: `ROAM_STANDUP_MS` 620 → **1100 ms** para que el actor no empiece a
  desplazarse mientras termina de levantarse.
- `expressions.ts`: cache-busting del GLB `?v=4` → **`?v=5`**.
- `locomotion.test.ts`: tiempos de espera de tests ajustados a la nueva duración
  (0,7 s → 1,2 s; 20 → 25 pasos de dt extremo).
- `docs/architecture/pet-gestures.md`: duraciones 1,10 s y nota de Fase 2.
- `verify_glb.py` **no se modificó** (la ampliación de QA queda para Fase 7).

## 3. Archivos modificados / nuevos

Modificados (tracked):

- `art/mascot-design/pip-baby-v4/build_pip_v4_character.py`
- `apps/web/public/pet/pip-baby-v4-rig.glb`
- `apps/web/src/pet3d/performance.ts`
- `apps/web/src/pet3d/roaming.ts`
- `apps/web/src/pet3d/expressions.ts`
- `apps/web/src/pet3d/locomotion.test.ts`
- `docs/architecture/pet-gestures.md`

Regenerados (ignorados por git):

- `art/mascot-design/pip-baby-v4/pip_baby_v4_character.blend`
- `art/mascot-design/pip-baby-v4/pip_baby_v4_rig.glb` (idéntico al GLB público)

Nuevos entregables:

- `art/mascot-design/pip-baby-v4/FASE2_REPORT.md` (este documento)
- `art/mascot-design/pip-baby-v4/renders/fase2/` (hojas de contacto, métricas y captura runtime)
- `art/mascot-design/pip-baby-v4/_backups/fase2-pre/` (punto de restauración)

Hashes SHA-256 nuevos:

| Archivo nuevo | SHA-256 |
|---|---|
| `pip_baby_v4_character.blend` | `1f8d7f205ee837850f02c0e581ec8381fceab209180fe4956537a105c3a84d7c` |
| `pip_baby_v4_rig.glb` = público | `e33d295c96a4bb05a894a7e0ca0452f22b127ba4e3d5c22362ea249426c3671a` |
| `build_pip_v4_character.py` | `ac219e0e7db9f50daae4b2cc242b4ab5b31eca93bf4023af4425fc99e3d31692` |
| `performance.ts` | `adaaaf2b8ff4ddda5f8a12c5572a7706f13a295f860310d8a84b0c75897fc8a5` |
| `roaming.ts` | `abcf4c5415f7235c36b126dc8ed15c03de88ec0e05f77f741299e42ff499abba` |
| `expressions.ts` | `e8208d2b6ad844dcec6746a206130b2b4d7bf6cc8dd69e701c657b3845b45cb4` |
| `locomotion.test.ts` | `4c0ea96baa33d549d04c14b741c26713008ac8d3ea7d27236142ecd2c757515e` |
| `docs/architecture/pet-gestures.md` | `a0d444d3bd369b592b1f28f2607049dcc0ea68e6f7c7c8e5d6e60483092b29c0` |

GLB: 9.593.288 → **9.650.236 bytes** (+56.948 B, +0,59 %, por keys extra).
`verify_glb.py`: `valid: true` (33 huesos, 28 animaciones, 22 morphs).

## 4. Métricas antes / después

Medidas en Blender sobre `pip_baby_v4_character.blend` con cuaterniones normalizados,
todos los frames, todos los huesos. `body min z` = mínimo del vértice más bajo de
`PipV4_Body` (suelo en z = 0). `activ` = huesos con rango de rotación local > 1°.

| Clip | Dur s | Paso max °/frame | Hueso | body min z | toe min z | Loop Δ° | Huesos activos |
|---|---|---|---|---|---|---|---|
| `sit_to_stand` | 0,633 → **1,100** | 33,85 → **9,01** | leg_L_2 | −0,0377 → **+0,0025** | −0,0177 → **+0,0214** | 111,29 (no loop) | 23 → 25 |
| `stand_to_sit` | 0,633 → **1,100** | 35,03 → **13,58** | leg_L_2 | −0,0423 → **+0,0010** | −0,0238 → **+0,0094** | 111,29 (no loop) | 23 → 25 |
| `think_paw` | 2,8 | 0,58 → 2,34 | tail_3 | 0,0043 → 0,0043 | 0,0250 → 0,0249 | 0,0 → 0,0 | 12 → 11 |
| `sleep_loop` | 5,2 | 0,06 → 0,16 | head | −0,0122 → −0,0122* | −0,0019 → −0,0019* | 0,0 → 0,0 | **0 → 6** |
| `eat_chew` | 1,6 | 3,85 → 2,15 | head | −0,0119 → **+0,0042** | 0,0081 → **+0,0247** | 0,0 → 0,04 | 16 → 19 |
| `idle_yawn` | 2,4 | 2,41 → 4,38 | arm_L_1 | 0,0021 → **+0,0043** | 0,0179 → **+0,0248** | 0,04 → 0,04 | 20 → 20 |
| `idle_stretch` | 2,8 | 3,74 → 6,86 | arm_L_1 | 0,0009 → **+0,0043** | 0,0139 → **+0,0249** | 0,04 → 0,04 | 20 → 20 |
| `wake_stretch` | 2,7 | 5,57 → 7,29 | arm_L_1 | −0,0122 → −0,0122* | −0,0019 → −0,0019* | 12,652 (no loop) | 21 → 21 |
| `turn_left` | 0,8 | 8,57 → 12,84 | foot_L | 0,0041 → 0,0062 | 0,0249 → 0,0252 | 0,00 → 0,04 | 16 → 24 |
| `turn_right` | 0,8 | 8,57 → 12,84 | foot_R | 0,0041 → 0,0062 | 0,0232 → 0,0252 | 0,00 → 0,04 | 16 → 24 |

\* `sleep_loop` y el inicio de `wake_stretch` parten de `sleep_pose` compartida con
`sleep_enter` (clip fuera de alcance): el hundimiento de 1,2 cm es el baseline y no
empeora. Ver "Problemas pendientes".

Rangos de rotación local destacados después:

- `sleep_loop`: chest 2,86°, spine 2,27°, head 1,38°, tail_3 1,03°, ears 1,01°, antenna_2 0,82°.
- `think_paw`: tail_3 16,62°, arm_L_2 **7,45°** (toquecitos), head 3,08°, arm_L_1 2,70°; la
  patita está elevada ~52,7° respecto al reposo (arm_L_1).
- `eat_chew`: tail_3 13,45°, head **7,76°**, arm_L_1/R_1 7,04°, arm_L_2/R_2 5,73°.
- `idle_stretch`: arm_L_1 87,39°, arm_R_1 86,16°, arm_L_2 30,12°.
- `wake_stretch`: arm_L_1 94,39°, arm_R_1 91,56°, head 23,34°.

Los 18 clips no incluidos tienen **métricas idénticas** antes/después
(`all(before[k] == after[k]) == True`).

### Intersecciones geométricas (BVH entre mallas evaluadas, cada 3 frames)

| Clip | Rasgos faciales (ojos/párpados/cejas/boca/nariz/lengua) | Brazo-brazo | Brazo-cabeza |
|---|---|---|---|
| `think_paw` | 0 → 0 | 0 → 0 | 531 → 538 |
| `eat_chew` | 0 → 0 | **242 → 0** | 572 → 592 |
| `idle_yawn` | 0 → 0 | **91 → 0** | 546 → 544 |
| `idle_stretch` | 0 → 0 | **162 → 0** | 556 → 557 |
| `wake_stretch` | 0 → 0 | **168 → 68** (solo frames 0–9 de `sleep_pose`, baseline 68) | 558 → 565 |

Cero penetraciones en rasgos faciales en todos los clips nuevos; cero brazo-brazo
salvo el solapamiento heredado de la pose de dormir al inicio de `wake_stretch`.
El conteo brazo-cabeza se mantiene en el nivel del reposo (hombros dentro del
volumen de cuello/cabeza oculto tras la bufanda).

## 5. Validación visual

Hojas de contacto en `art/mascot-design/pip-baby-v4/renders/fase2/`:

- `*_resumen_3vistas.png` (sit_to_stand, stand_to_sit, think_paw, sleep_loop, eat_chew):
  filas ANTES/DESPUÉS en frontal, lateral y tres cuartos.
- `<clip>_<front|side|3q>_antes-despues.png` para los **10 clips** cambiados.
- `runtime_smoke.png`: captura real del runtime con el GLB nuevo.
- `metrics_before.json`, `metrics_after.json`, `collisions_before.json`,
  `collisions_after.json`, `glb_before.json`, `glb_after.json`.

Los renders de clips incluyen la superposición facial que aplica el runtime
(gesto base + envolventes de `IDLE_ONESHOT_FACE` y `wakeActive`) para evaluar el
resultado real, no una cara neutra.

Revisión visual resumida (Blender MCP, renders propios):

- `sit_to_stand`/`stand_to_sit`: ya no hay patas estiradas "de goma" ni saltos de
  0,6 s; el peso se transfiere progresivamente, sin atravesar la plataforma.
- `think_paw`: la boca queda visible, la patita descansa bajo el mentón y hace dos
  toques; aspecto tierno y concentrado.
- `sleep_loop`: se aprecia la respiración de pecho/cabeza; sigue siendo un sueño
  tranquilo, sin movimiento robótico.
- `eat_chew`: se lee claramente que sostiene comida y mastica; dos mordiscos
  ladeados con orejas/cola acompañando.
- `idle_yawn`: bostezo tímido con una patita junto al hocico; sin cruces.
- `idle_stretch`/`wake_stretch`: estiramiento en V legible desde las tres vistas;
  desaparece el efecto "taparse la cara".
- `turn_left/right`: giro con contrapeso, cabeza y hombros adelantándose; legible
  en tres cuartos sin depender solo del DOM.

## 6. Pruebas ejecutadas

- `pnpm --dir apps/web typecheck` ✅
- `pnpm --dir apps/web test` ✅ **139/139** (8 archivos)
- `pnpm --dir apps/web build` ✅ (aviso preexistente de chunk > 500 kB)
- `python3 art/mascot-design/pip-baby-v4/verify_glb.py art/.../pip_baby_v4_rig.glb` ✅ `valid: true`
- Huella GLB: exactamente los 10 clips objetivo cambiados; 18 restantes idénticos;
  `meshes`, `materials`, `skin`, `morph_names` idénticos.
- Smoke test real en Chromium headless sobre `vite preview` (`http://127.0.0.1:4173/`):
  Meli carga con el GLB nuevo (`?v=5`), se renderiza y anima; captura en
  `renders/fase2/runtime_smoke.png` ✅
- Escena viva de Blender recargada desde el `.blend` guardado antes de terminar.

## 7. Problemas pendientes (fuera de alcance, requieren autorización)

1. **`greet_wave` (clip no incluido en el alcance):** el chequeo BVH detectó en
   frames centrales (p. ej. f29) intersección real de `FrontLeg_L` con `Eye_L`,
   `UpperLid_L` y `LowerLid_L`. No se ha modificado para respetar el alcance.
   Conviene corregirlo en una ampliación de Fase 2 o en Fase 4/7.
2. **`sleep_pose` compartida** (usada por `sleep_enter`, fuera de alcance): su
   `root_loc z = −0,012` hunde 1,2 cm `PipV4_Body` y 2 mm los dedos bajo el suelo.
   `sleep_loop` y el inicio de `wake_stretch` lo heredan. Corregirlo implica tocar
   también `sleep_enter`.
3. **`verify_glb.py`** sigue siendo permisivo (solo cadena espinal, sin comprobar
   duraciones/CLIPS ni penetración): planificado para Fase 7.
4. **Fisuras de documentación antiguas** (18 morphs en `docs/lore`, `rig.ts` habla
   de ±13°/±10° de mirada): no se tocaron por no ser del alcance de Fase 2.
