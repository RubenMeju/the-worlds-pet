# Fase 7 — QA y cierre de calidad (Pip V4 / Meli)

Fecha: 2026-12-31 · Estado: **Fase 7 completada**.

## 1. Punto de restauración

Carpeta `_backups/fase7-pre/` con copia y hashes del estado previo a tocar QA:

| Archivo previo | SHA-256 |
|---|---|
| `verify_glb.py` | `ae2e29b9a71819b8334650241e6016e6c1d6844cdd7e0ccb0fcf8967c43f24a5` |
| `.github/workflows/ci.yml` | `8922d52b9e15318148f13135fc1b9e0ad836738c68f1e4eaed6b3715b00f4db7` |
| `docs/architecture/pet-gestures.md` | `e31cce9f85c04df0d25f7ef33bfbc99204125c2a7b5d3536d3373d28f09d9307` |
| `apps/web/src/pet3d/expressions.ts` | `852005670ef0539eef825a6d8396595c7eec3833a07f2432da344b47792ed980` |
| `apps/web/src/pet3d/performance.ts` | `adaaaf2b8ff4ddda5f8a12c5572a7706f13a295f860310d8a84b0c75897fc8a5` |

**GLB y runtime funcional no se modificaron en Fase 7**: el GLB sigue
`fcee668dbec94c1ce2df8beb418961db0d9b4fa00cfc606875be4a4ad0882658` (4.810.268 B)
y `?v=8`.

## 2. Resumen de cambios

### 7A — `verify_glb.py` ampliado (contrato completo)
Comprueba y devuelve errores con código + JSON (`valid`, `errors`, `metrics`):
- **Estructura:** cabecera/chunks, 1 buffer sin URI, bounds de todos los
  bufferViews/accessors, counts válidos, índices de triángulos dentro de rango,
  `POSITION/NORMAL/UV/JOINTS/WEIGHTS` coherentes, sin `PipV4_ControlRig`, `IK_*`,
  `POLE_*`, `F6TMP_*` ni `Cube`; `PipV4_Orb` presente.
- **Presupuestos:** ≤5,5 MB, ≤60.000 tris (>10k), ≤30.000 vértices, ≤25 mallas,
  ≤25 primitivas, 5 imágenes ≤450 KB sin ICC, 19 materiales exactos.
- **Esqueleto/skin:** 1 skin, 37 joints con nombres exactos (incluidos los 4
  twist), IBM count = joints, **0 vértices sin peso**, normalización ±0,02,
  máx. 4 influencias, joints válidos, twist bones con peso.
- **Morphs:** unión exacta de los 30 nombres; comprobaciones por malla crítica
  (`Head` con `jaw_open/joy/perk/droop`; `Mouth/LowerLip/Tongue` con 7 visemas +
  `jaw_open`), counts de targets = vertex count, sin duplicados.
- **Animaciones:** conjunto exacto de 51 nombres (28 corporales + 16 `face_*` +
  7 `viseme_*`); cada clip corporal cubre los 37 joints; duraciones contra
  `CLIPS` (`performance.ts`, error máx. actual 0,000 s, tolerancia 0,035 s);
  cierre de bucles (rot ≤0,25°, trans ≤0,002, escala ≤0,002); cuaterniones
  normalizados (±0,02); valores finitos; escala en rango; **delta máximo por
  frame en todos los huesos ≤35°/frame** (el máximo real es 33,03°/frame en
  `trot_loop.foot_R`, clip de 0,6 s diseñado así; el resto ≤33,0 y los clips
  editados en Fase 2 ≤13,6); canales `weights` portables con
  `output.count == keys × numMorphs` y valores en [0,1].
- **CLI:** conserva argumento `[ruta]` y `--require`; exit 1 si hay errores.
- Resultado sobre el GLB actual: **`valid: true`, 0 errores, 0 warnings**;
  bytes 4.810.268, tris 49.378, verts 25.490, prims 23, meshes 22, nodes 60,
  joints 37, morphs 30, anims 51, materials 19, image_bytes 317.197.

### 7B — `test_verify_glb.py` (13 casos negativos + GLB real)
Cada caso muta una copia temporal del GLB y exige fallo con código concreto:
`MORPHS_SET`, `JOINT_NAMES`, `ANIMS_SET`, `ANIM_DURATION`, `ANIM_LOOP_ROT`,
`WEIGHTS_INVALID`, `ANIM_WEIGHTS_RANGE`, `BUFFERVIEW_BOUNDS`, `IMAGES_SET`,
`FORBIDDEN_NODE`, `IMAGE_ICC`, `ANIM_JOINTS`, `MORPH_DUP`. Todos pasan; el GLB
real pasa como válido. Usa `apps/web/public/pet/pip-baby-v4-rig.glb` (tracked)
para poder ejecutarse en CI.

### 7C — QA de deformación en Blender (`qa_blender_fase7.py`)
Ejecutado en el Blender 5.3 vivo sobre `pip_baby_v4_character.blend`, 4,2 s:
- **28 clips:** `max_step_deg` ≤35 (máximo 33,03 `trot_loop`; `sit_to_stand`
  9,01; `stand_to_sit` 13,58; `wake_stretch` 7,29), duraciones vs `CLIPS` OK,
  bucles cerrados, 0 NaN. Suelo: clips limpios ≥0; baseline heredado permitido
  para `error_deflate`, `greet_wave`, `happy_bounce`, `idle_bored`, `idle_shift`,
  `learn_eureka`, `play_jump`, `trot_loop` (registrados en el script con
  tolerancia 2 mm, sin empeorar).
- **Colisiones brazos-rostro/brazos-brazos** (BVH cada 4 frames) en
  `think_paw`, `eat_chew`, `idle_yawn`, `idle_stretch`, `wake_stretch`,
  `greet_wave`: **rasgos faciales 0 en todos**; brazo-brazo: 0 en todos salvo
  `wake_stretch` 51 (solape heredado de `sleep_pose`, permitido ≤80) e
  `idle_yawn` 10 triángulos en el frame 4 (contacto transitorio manos-manos de
  1 frame, documentado como warning/allowance; no hay penetración facial ni
  visible en las hojas).
- **Párpado-ojo** en 30 estados (16 expresiones + 7 visemas + combinaciones):
  max UpperLid 239 vs reposo 235 (+4), Fold 175 vs 162 (+13), LowerLid 150 vs
  137 (+13), dentro de tolerancias (+20/+20/+25), sin atravesados.
- **Resultado:** `qa_blender_report.json` con `pass: true`, 28 clips, 6 clips de
  colisiones, 30 estados faciales, 0 failures; warnings solo los baselines
  heredados y el contacto transitorio de `idle_yawn`.

### 7D — Contrato TS y CI
- `apps/web/src/pet3d/assetContract.test.ts`: lee el GLB público y verifica
  presupuesto ≤5,5 MB, unión de morphs == `PIP_V4_RIG_MORPHS`, todas las claves
  de `CLIPS` + 7 visemas + 16 `face_*` (51), 37 joints + 4 twist, sin control
  rig, `PipV4_Orb`, y `PIP_V4.url === "/pet/pip-baby-v4-rig.glb?v=8"`.
- `.github/workflows/ci.yml`: nuevo job `asset-qa` que ejecuta
  `verify_glb.py apps/web/public/pet/pip-baby-v4-rig.glb` y
  `test_verify_glb.py` (Python 3.13, sin dependencias externas). Los jobs
  existentes no se tocaron.
- `qa_runtime_cdp.mjs`: smoke reproducible por CDP. Resultado real:
  - carga OK con `?debugRig=1`, 0 errores de consola;
  - paseo: `clip=sit_to_stand`, speed 134 px/s, wind 0.73, accel 5.28,
    yawRate 3.36, turnLag -0.100, heading 0.64;
  - `prefers-reduced-motion: reduce`: carga OK, speed/wind/accel/yawRate = 0
    (el bloque de secundaria no se alimenta; datasets ausentes = 0);
  - `pass: true`, guardado en `renders/fase7/runtime_smoke.json` + `.png`.

### 7E — Documentación
- `docs/architecture/pet-gestures.md` §8.e y tabla de fases actualizadas.

## 3. Archivos modificados / nuevos

Modificados:
- `art/mascot-design/pip-baby-v4/verify_glb.py`
- `.github/workflows/ci.yml` (solo job `asset-qa` añadido)
- `docs/architecture/pet-gestures.md`

Nuevos:
- `art/mascot-design/pip-baby-v4/test_verify_glb.py`
- `art/mascot-design/pip-baby-v4/qa_blender_fase7.py`
- `art/mascot-design/pip-baby-v4/qa_runtime_cdp.mjs`
- `art/mascot-design/pip-baby-v4/FASE7_REPORT.md`
- `art/mascot-design/pip-baby-v4/renders/fase7/` (`qa_blender_report.json`,
  `verify_glb.json`, `runtime_smoke.json`, `runtime_smoke.png` + copias de hojas
  finales de expresiones/visemas/aspecto/texturas)
- `apps/web/src/pet3d/assetContract.test.ts`
- `art/mascot-design/pip-baby-v4/_backups/fase7-pre/`

Hashes SHA-256 nuevos:

| Archivo | SHA-256 |
|---|---|
| `verify_glb.py` | `8704fb981f14d30de496aa5082f238297b9a6a648ddf9feaaf4e3976bcadd816` |
| `test_verify_glb.py` | `ec65d4f9620b5d166c67c599d478b18119ce696dc04716556f97ce9de5f8c2b8` |
| `qa_blender_fase7.py` | `b047b2c4f53379634dd1c6d43df4149502eb0f4cf6b81d4099fcea26559bd564` |
| `qa_runtime_cdp.mjs` | `8d4138c576d239b597b8700943201dc248095c83782e4149bdae069a4850a99b` |
| `assetContract.test.ts` | `597dd2cd8ccbdce84300f9e711da07935ca04ee830cc60b0464aeb15101c62c8` |
| `ci.yml` | `598d47ecf849d63423b7594d54c60aad9e3d658ee625ddb09afdbac99c0f1d60` |
| `pet-gestures.md` | `906dba7e976b8d663b5b3f9b89566c7b1a16ef265ec3952ca46a5474b1b800ec` |

## 4. Pruebas

- `python3 verify_glb.py apps/web/public/pet/pip-baby-v4-rig.glb` ✅
  `valid: true`, 0 errores.
- `python3 test_verify_glb.py` ✅ 13 casos negativos + GLB real.
- `qa_blender_fase7.py` en Blender MCP ✅ `pass: true` (0 failures).
- `qa_runtime_cdp.mjs` ✅ `pass: true`, 0 errores de consola.
- `pnpm --dir apps/web typecheck` ✅
- `pnpm --dir apps/web test` ✅ **193/193** (12 archivos; incluye
  `assetContract.test.ts` y los tests añadidos por el usuario en su árbol).
- `pnpm --dir apps/web build` ✅ (solo aviso preexistente de chunk > 500 kB).
- YAML de CI validado; job `asset-qa` añadido sin alterar los demás.

## 5. Pendientes conocidos (documentados, no bloquean QA)

1. **Penetración de suelo heredada** en `error_deflate`, `greet_wave`,
   `happy_bounce`, `idle_bored`, `idle_shift`, `learn_eureka`, `play_jump` y
   `trot_loop` (cuerpo/dedos; baseline fijado con tolerancia 2 mm). No se
   corrigieron en Fase 7 por no modificar el activo; candidatos a pulido de
   animación si se autoriza.
2. **`idle_yawn` frame 4:** contacto transitorio manos-manos de 10 triángulos
   (1 frame), sin colisión facial ni artefacto visual apreciable; permitido como
   warning.
3. **`wake_stretch`** arranca con el solape de manos de `sleep_pose` (51 tris),
   heredado del baseline.
4. **`optimize_fase6.py`** requiere Pillow del host tras `build()` en Blender.
5. **Física secundaria** validada por simulación pura, Blender y CDP con
   SwiftShader; una revisión con GPU real y grabación continua sigue siendo
   recomendable como pulido final.
6. Documentación antigua (`docs/lore/MELI_AND_VALO.md`, 18 morphs) y cambios
   ajenos del usuario permanecen intactos.
