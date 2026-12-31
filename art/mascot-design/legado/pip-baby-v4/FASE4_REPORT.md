# Fase 4 — Rigging, skinning y controles IK/FK (Pip V4)

Fecha: 2026-12-30 · Estado: **Fase 4 completada, validada visualmente y en runtime**.

## 1. Punto de restauración

Carpeta `_backups/fase4-pre/` (estado al cerrar Fase 3 + ficheros de runtime/docs):

- `pip_baby_v4_character.blend`, `pip_baby_v4_rig.blend`, `pip_baby_v4_rig.glb`
- `build_pip_v4_character.py`, `verify_glb.py`, `FASE3_REPORT.md`
- `pip-baby-v4-rig.public.glb`, `expressions.ts`, `PetCanvas3D.tsx`, `pet-gestures.md`
- `SHA256SUMS.txt`, `GIT_HEAD.txt`, `GIT_STATUS.txt`

Hashes SHA-256 del estado de partida:

| Archivo | SHA-256 |
|---|---|
| `pip_baby_v4_character.blend` | `ec11a4c54affcd78b0bc8e3efc92f2303e00ab597956da92e80a21174b961830` |
| `pip_baby_v4_rig.blend` | `9fec36899be7470ee61dbbdf8d03053134a4f5df816a8aaefafb106aff09a64e` |
| `pip_baby_v4_rig.glb` = público | `777eb6557c618314604424de78097d9a917af69c4ef5d6cfee769cf309c94ee5` |
| `build_pip_v4_character.py` | `2ff332eeb4369f3b5558c7528ddf78b4a091410322eb9315adea40a4aa1856f5` |
| `expressions.ts` | `4f28594798f2e1c1e3263113ea0b2e6ad73b0990042d7c847301a4f610d008c1` |
| `PetCanvas3D.tsx` | `17b6ac5c5819ee6fe37bdad3df461b71823cae324b1f14822181cd63c7eb6c6f` |
| `verify_glb.py` | `ae2e29b9a71819b8334650241e6016e6c1d6844cdd7e0ccb0fcf8967c43f24a5` |
| `pet-gestures.md` | `8835c78e29bf02e39402173d8abc540db0cb04c8cc0ccb4c08a3f0e9b3536257` |

## 2. Resumen de cambios

### 4A — Pesos de skinning
- `chain_weights`: distancia suavizada (`power 2.25–2.35`) + **Laplaciano espacial de 2 pasadas** (factor 0,45) manteniendo anclajes base; máx. 4 influencias y normalización exacta.
- `body_weights`: transición torso/cadera/muslo por zonas más suave (`hips/spine/chest` + `leg_1/leg_2/foot/toe`), reparto del muslo proximal al helper de twist, Laplaciano de 2 pasadas.
- **Bufanda:** bucles con gradiente por vértice chest/neck según altura (`neck = 0,18..0,52`), en vez de pesos uniformes 0,72/0,28.
- **Cabeza/cuello:** borde inferior suavizado con Laplaciano; piezas faciales siguen rígidas a `head`.
- **Orejas, cola, antena, extremo/flecos de bufanda:** cadenas suavizadas (power ~2.3, Laplaceno 2 pasadas).

### 4B — Twist bones en el GLB (33 → 37 joints)
- Nuevos huesos deformantes: **`arm_L_twist`, `arm_R_twist`** (hijos de `chest`, misma orientación que `arm_1`) y **`leg_L_twist`, `leg_R_twist`** (hijos de `hips`, misma orientación que `leg_1`).
- `apply_pose()` deriva automáticamente la rotación de cada twist helper como **50 %** de la rotación de su hueso fuente (`TWIST_DEFS`); `create_clip()` los incluye en todos los 28 clips.
- Pesos: `arm_*_twist` recibe hasta 55 % del peso proximal de `arm_*_1` (suave por proyección); `leg_*_twist` hasta 50 % del muslo proximal en `Body`.
- Resultado GLB: nodos 69 → **73**, joints 33 → **37**, canales por clip corporal 99 → **111**; tamaño 10.092.116 → **10.211.604 bytes** (+119.488).

### 4C — Correctivos
- Tras 4A + 4B, las poses de estrés no muestran pellizcos/roturas que justifiquen shape keys correctivos; **no se añadieron correctivos innecesarios** (se mantiene el criterio de añadirlos solo si hay defecto visual real).

### 4D — Rig de control IK/FK (solo `.blend`, no exportado)
- Nueva colección `05_CONTROLS` con armature **`PipV4_ControlRig`** (9 control bones): `CTRL_root`, `IK_foot_L/R`, `POLE_knee_L/R`, `IK_hand_L/R`, `POLE_elbow_L/R`.
- Constraints en `PipV4_Rig` con influencia 0 por defecto y **drivers** desde propiedades personalizadas de `PipV4_ControlRig`:
  `ik_leg_L`, `ik_leg_R`, `ik_arm_L`, `ik_arm_R`, `ctrl_root` (0 = FK/acciones actuales; 1 = IK).
  IK en `leg_L_2/R_2` y `arm_L_2/R_2` (chain_count 2) + Copy Rotation en `foot_L/R` y `hand_L/R`; Copy Transforms en `root` para `CTRL_root`.
- Ángulos de polo ajustados (`leg` −30°, `arm` 60°): IK en reposo reproduce la pose FK con error **0.0**; al mover `IK_foot_L`/`IK_hand_L`, `foot_L`/`hand_L` coinciden exactamente con cabeza y cola del control (validado en Blender MCP); al volver a FK error 0.0.
- `export_glb` selecciona solo `story_meshes()` + `PipV4_Rig`: **el GLB no contiene `PipV4_ControlRig` ni huesos IK/POLE** (verificado: 73 nodos = 37 joints + 35 mallas + rig).

### 4E — Runtime
- Sin cambios de código funcional: los twist helpers se animan mediante los clips horneados; el `AnimationMixer` los reproduce automáticamente.
- `expressions.ts`: cache-busting `?v=6 → ?v=7`.
- `docs/architecture/pet-gestures.md`: 37 huesos, Fase 4 documentada.

## 3. Archivos modificados / nuevos

Modificados:
- `art/mascot-design/pip-baby-v4/build_pip_v4_character.py`
- `art/mascot-design/pip-baby-v4/pip_baby_v4_character.blend` (regenerado)
- `art/mascot-design/pip-baby-v4/pip_baby_v4_rig.glb` (regenerado)
- `apps/web/public/pet/pip-baby-v4-rig.glb` (idéntico al de art)
- `apps/web/src/pet3d/expressions.ts` (`?v=7`)
- `docs/architecture/pet-gestures.md`

Nuevos:
- `art/mascot-design/pip-baby-v4/FASE4_REPORT.md`
- `art/mascot-design/pip-baby-v4/renders/fase4/` (hojas antes/después, estrés, close-ups, smoke)
- `art/mascot-design/pip-baby-v4/_backups/fase4-pre/`

Hashes SHA-256 nuevos:

| Archivo nuevo | SHA-256 |
|---|---|
| `pip_baby_v4_character.blend` | `d80fc6751e26b8a873e74ffe7fa0b1afae65816139737c67024e4adc60e04cbe` |
| `pip_baby_v4_rig.glb` = público | `7f6d86035a9f9aaec8523cba8040672b59fdfa41113300a4ca085f43251b33bd` |
| `build_pip_v4_character.py` | `3e533faef1edb31bf0f1da3c9c987b061daa6f0ba0eff20617099f1c2201d8ca` |
| `expressions.ts` | `39500a254398ba0134b3c60af4ae9734a34ce6c496f110531a3a8bdaaec83515` |
| `pet-gestures.md` | `3162e6a74e2327b301e79b2cbf6de97cdcd81994c1b651fcee7ffc2d4bac8b14` |

## 4. Validación e integridad

### 4.1 Integridad del GLB
- **Canales originales de los 28 clips corporales: 0 cambiados, 0 perdidos** (comparación por nombre de hueso + path + datos); solo se añaden los canales de los 4 twist bones (111 canales/clip).
- **23 clips faciales portables** (`face_*`, `viseme_*`): 326 canales con huella **idéntica**.
- **Geometría + morphs** idénticos en todas las mallas; materiales e imágenes idénticos. Cambian pesos/JOINTS/WEIGHTS y el skin (nuevos joints + IBM).
- `verify_glb.py`: **`valid: true`**, 30 morphs, 51 animaciones, 37 joints, 73 nodos.

### 4.2 Pesos
- 0 vértices sin peso, 100 % normalizados, máx. 4 influencias (`validate_weights` y escaneo del GLB).
- Influencias medias: `Body` 2,93 → **3,14**; `FrontLeg_L/R` 3,03 → **3,31**; `Ear` 2,13 → **2,17**; `Head` 1,29 → **1,31**.
- Vértices con influencia de twist helpers: **3.292**.
- `Body`: hips .25, spine .13, chest .11, leg_2 .08; `FrontLeg_L`: arm_2 .34, hand .31, arm_1 .21, arm_L_twist .08, chest .07.
- Bucles de bufanda: media chest .65–.66 / neck .34–.35 con variación por vértice (gradiente real).
- Sin sangrado izquierda/derecha por construcción y revisión (cada lado solo recibe su cadena + huesos centrales).

### 4.3 Poses de estrés (antes/después)
Poses probadas: reposo, brazo arriba 90°, lateral, atrás, cruce, ambos brazos 135°, giro/inclinación de cabeza, torsión de columna, cola, orejas, bufanda; piernas: de pie, zancada amplia, pie levantado, agachado. Close-ups de hombros/cadera y hojas completas revisadas en Blender MCP:
- Sin huecos, desgarros ni colapsos nuevos; hombros/cadera mantienen volumen y transiciones más suaves; bufanda acompaña mejor el cuello; cadenas de orejas/cola/antena sin pellizcos.
- Twist helpers reparten la rotación en hombro/cadera sin alterar la silueta.
- Hojas antes/después de clips sensibles (`sit_to_stand`, `stand_to_sit`, `walk_loop`, `trot_loop`, `greet_wave`, `play_jump`, `idle_stretch`, `wake_stretch`) equivalentes visualmente, con deformaciones más limpias.

## 5. Hojas de contacto y datos

En `art/mascot-design/pip-baby-v4/renders/fase4/`:
- `hombros_frontal_antes-despues.png`, `hombros_3q_antes-despues.png`
- `caderas_lateral_antes-despues.png`, `caderas_trasera_antes-despues.png`, `caderas_3q_antes-despues.png`
- `estres_frontal_antes-despues.png`, `estres_lateral_antes-despues.png`, `estres_3q_antes-despues.png`
- `<clip>_<side|3q>_antes-despues.png` para los 8 clips sensibles
- `runtime_smoke.png`, `verify_fase4.json`

## 6. Pruebas

- `pnpm --dir apps/web typecheck` ✅
- `pnpm --dir apps/web test` ✅ **151/151** (8 archivos)
- `pnpm --dir apps/web build` ✅ (aviso preexistente de chunk > 500 kB)
- `verify_glb.py` ✅ `valid: true` (37 joints, 51 animaciones)
- Smoke test real en Chromium headless con `?v=7`: Meli carga y se renderiza en 3D
  (bajo SwiftShader tardó ~16 s de presupuesto virtual; captura `runtime_smoke.png`).
- Control rig validado en Blender MCP: IK reposo error 0.0; target → foot/hand
  exactos; FK restaurado error 0.0; 9 constraints con drivers activos.
- Escena viva recargada desde el `.blend` guardado.

## 7. Problemas pendientes / siguientes fases

1. **Correctivos**: no hicieron falta; si en Fase 6/7 aparecen poses extremas nuevas, se pueden añadir puntualmente.
2. **Rig de control no exportado**: IK/FK vive solo en `.blend`; glTF no soporta constraints (los clips siguen horneados). Documentado.
3. **`verify_glb.py`**: aún no exige los 4 twist bones ni valida canales/weights de forma completa; se amplía en Fase 7.
4. **Docs antiguas**: `docs/lore/MELI_AND_VALO.md` sigue mencionando 18 morphs; fuera de alcance.
5. **Cambios ajenos del usuario** en `App.tsx`, `AuthPages.tsx`, `styles.css`, `ChatTranscript.tsx`, `frontend.test.tsx`, `locales.ts` permanecen intactos y compatibles con tests/build.
