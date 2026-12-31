# Fase 3 — Facial rig, visemas y portabilidad (Pip V4)

Fecha: 2026-12-30 · Estado: **Fase 3 completada, validada visualmente y en runtime**.

## 1. Punto de restauración

Carpeta `_backups/fase3-pre/` (ignorada por git para binarios). Copia íntegra del
estado al cerrar Fase 2 más los ficheros de runtime/docs que se iban a tocar:

- `pip_baby_v4_character.blend`, `pip_baby_v4_rig.blend`, `pip_baby_v4_rig.glb`
- `build_pip_v4_character.py`, `verify_glb.py`, `FASE2_REPORT.md`
- `pip-baby-v4-rig.public.glb`, `performance.ts`, `roaming.ts`, `expressions.ts`,
  `rig.ts`, `speech.ts`, `gaze.ts`, `PetCanvas3D.tsx`, `locomotion.test.ts`,
  `pet-gestures.md`
- `SHA256SUMS.txt`, `GIT_HEAD.txt`, `GIT_STATUS.txt`

Hashes SHA-256 del estado de partida:

| Archivo | SHA-256 |
|---|---|
| `pip_baby_v4_character.blend` | `1f8d7f205ee837850f02c0e581ec8381fceab209180fe4956537a105c3a84d7c` |
| `pip_baby_v4_rig.blend` | `9fec36899be7470ee61dbbdf8d03053134a4f5df816a8aaefafb106aff09a64e` |
| `pip_baby_v4_rig.glb` = público | `e33d295c96a4bb05a894a7e0ca0452f22b127ba4e3d5c22362ea249426c3671a` |
| `build_pip_v4_character.py` | `ac219e0e7db9f50daae4b2cc242b4ab5b31eca93bf4023af4425fc99e3d31692` |
| `expressions.ts` | `e8208d2b6ad844dcec6746a206130b2b4d7bf6cc8dd69e701c657b3845b45cb4` |
| `rig.ts` | `3c8775edac992366a0fb684637f7564581142c850f26ba3d988fe6e12294f687` |
| `speech.ts` | `346367178fe64097d83989ad4f25a692bb8cc8da617edff63ceae291affc77c2` |
| `PetCanvas3D.tsx` | `1dd3f59661b7e403f6712114ba1ea56fb6cc4d8fe38861e84a91d5fcceb2afb5` |
| `verify_glb.py` | `ae2e29b9a71819b8334650241e6016e6c1d6844cdd7e0ccb0fcf8967c43f24a5` |

## 2. Resumen de cambios

### 2.1 Pendientes de Fase 2 corregidos (autorizados al inicio)
- **`greet_wave`**: la patita saluda desde el lado de la cara (arcos `arm_L_1/2` a
  `(-1.55,-0.05,0.85)` etc.) en lugar de cruzar sobre el ojo. BVH de rasgos
  faciales **277 → 0**; brazo-brazo **158 → 0**; el clip se conserva visualmente.
- **`sleep_pose` / `sleep_enter` / `sleep_loop` / `wake_stretch`**: se elimina el
  hundimiento de 1,2 cm (`root_loc z` 0,001 base; sin offset negativo en la
  respiración). `body min z` **−0,0122 → +0,0008**; `toe min z` **−0,0019 → +0,0111**.

### 2.2 Morphs nuevos (22 → 30; los 22 originales intactos)
- Visemas en `Mouth`, `LowerLip`, `Tongue`: `viseme_a`, `viseme_e`, `viseme_i`,
  `viseme_o`, `viseme_u`, `viseme_m`, `viseme_fv`.
- `jaw_open` en `Head` (tercio inferior frontal/mentón) y en `Mouth/LowerLip/Tongue`.
- `build_fase3_morphs()` en `build_pip_v4_character.py` (idempotente, tras
  `build_extra_morphs()`).

### 2.3 Reglas de colisión y resolvedor facial (`rig.ts`)
`resolveFacialPose(base, { visemes, blink })`:
- párpados: `half + sleepy + sad` normalizados a suma ≤ 1; `lid_raise` cede ante
  el cierre; `blink` se atenúa con el cierre/`joy`;
- cejas: `brow_up` y `brow_down` se cancelan; `brow_up + brow_inner_up` ≤ 1;
- boca: `smile`/`frown` se cancelan; aperturas (`o/open_happy/tiny/yawn`) +
  visemas con presupuesto normalizado ≤ 1; los visemas tienen prioridad y
  desvanecen aperturas base y `wavy`; `jaw_open` se deriva de la apertura;
- cuerpo: `perk`/`droop` se cancelan y normalizan;
- mirada: direcciones opuestas se cancelan y la magnitud total ≤ 1.

`composeMorphWeights` se conserva sin cambios por compatibilidad de tests; el
canvas usa `resolveFacialPose`.

### 2.4 Visemas reales (`speech.ts` + canvas)
- `speechVisemeAt(text, elapsedMs)` determinista sobre la línea de tiempo
  silábica existente: mapea vocales (`a/e/i/o/u`), bilabiales (`m/b/p` →
  `viseme_m`), labiodentales (`f/v` → `viseme_fv`), consonantes abiertas
  (forma `viseme_e` atenuada), acentos/ü/ñ normalizados, pausas/puntuación sin
  visema y fallback determinista para escrituras no latinas.
- `PetCanvas3D`: la capa de visemas se suaviza aparte (tasa 26) y se pasa al
  resolvedor; `reduced-motion` desactiva visemas, parpadeo y sacudidas.
- `eat` conserva su gesto de masticación; `speaking` sin texto usa fallback
  `viseme_a/o`.

### 2.5 Portabilidad al GLB
- `add_portable_facial_clips(path)` tras exportar: añade **23 clips** con canales
  `weights`: 16 `face_<idle|listening|thinking|speaking|happy|learn|curious|confused|eat|play|affection|sleep|error|surprise|delight|yawn>`
  y 7 `viseme_*`. Poses estáticas (2 keys, 0,1 s) ya resueltas con las reglas.
- Los **28 clips corporales** siguientes conservan su huella; el runtime los
  ignora (solo referencia sus clips conocidos).
- GLB: 9.650.236 → **10.092.116 bytes** (+441.880; morphs nuevos +341.904,
  clips portables y keys extra +99.976). Total animaciones 28 → **51**; `verify_glb.py`
  `valid: true`.

## 3. Archivos modificados / nuevos

Modificados:
- `art/mascot-design/pip-baby-v4/build_pip_v4_character.py`
- `art/mascot-design/pip-baby-v4/pip_baby_v4_character.blend` (regenerado)
- `art/mascot-design/pip-baby-v4/pip_baby_v4_rig.glb` (regenerado)
- `apps/web/public/pet/pip-baby-v4-rig.glb`
- `apps/web/src/pet3d/expressions.ts` (`VISEME_MORPHS`, 30 morphs, `?v=6`)
- `apps/web/src/pet3d/rig.ts` (`resolveFacialPose`)
- `apps/web/src/pet3d/speech.ts` (`speechVisemeAt`)
- `apps/web/src/pet3d/PetCanvas3D.tsx` (capa de visemas + resolvedor)
- `apps/web/src/pet3d/rig.test.ts`, `speech.test.ts` (tests nuevos)
- `docs/architecture/pet-gestures.md`

Nuevos:
- `art/mascot-design/pip-baby-v4/FASE3_REPORT.md`
- `art/mascot-design/pip-baby-v4/renders/fase3/`
- `art/mascot-design/pip-baby-v4/_backups/fase3-pre/`

Hashes SHA-256 nuevos:

| Archivo nuevo | SHA-256 |
|---|---|
| `pip_baby_v4_character.blend` | `ec11a4c54affcd78b0bc8e3efc92f2303e00ab597956da92e80a21174b961830` |
| `pip_baby_v4_rig.glb` = público | `777eb6557c618314604424de78097d9a917af69c4ef5d6cfee769cf309c94ee5` |
| `build_pip_v4_character.py` | `2ff332eeb4369f3b5558c7528ddf78b4a091410322eb9315adea40a4aa1856f5` |
| `expressions.ts` | `4f28594798f2e1c1e3263113ea0b2e6ad73b0990042d7c847301a4f610d008c1` |
| `rig.ts` | `655f8b93dbb7b6c4cf0c2ff216d5976cf775e53b7a12891ad1cbb999bf0c893a` |
| `speech.ts` | `567c1c2ea8abdff558fec3fa9ebc750a1cb2e98147cf9a1294d03d95eec47dad` |
| `PetCanvas3D.tsx` | `17b6ac5c5819ee6fe37bdad3df461b71823cae324b1f14822181cd63c7eb6c6f` |
| `rig.test.ts` | `ae053d0721147b180036ff62eb650458e60bbc05feefc39faaade9e17b9cd841` |
| `speech.test.ts` | `2213abf5de0b514e24c396ae5fb75c48ac5e770f022086a27d53106812cafd9a` |
| `pet-gestures.md` | `8835c78e29bf02e39402173d8abc540db0cb04c8cc0ccb4c08a3f0e9b3536257` |

## 4. Métricas y validación

### 4.1 Integridad del GLB
- Clips corporales cambiados respecto a Fase 2: exactamente **`greet_wave`**,
  **`sleep_enter`**, **`sleep_loop`**, **`wake_stretch`** (los dos pendientes
  autorizados). Los otros 24 clips corporales tienen huella idéntica.
- Clips nuevos: 23 (`face_*`, `viseme_*`). Materiales, skin, texturas e `images`
  idénticos. Mallas modificadas: solo `PipV4_Head_Mesh` (+`jaw_open`) y
  `PipV4_Mouth/LowerLip/Tongue_Mesh` (+8 morphs).
- `verify_glb.py`: `valid: true`, 30 morphs detectados, 51 animaciones.

### 4.2 Métricas de los pendientes
| Clip | body min z antes → después | toe min z antes → después | paso max °/frame |
|---|---|---|---|
| `sleep_enter` | −0,0122 → **+0,0008** | −0,0019 → **+0,0111** | 0,78 → 0,78 |
| `sleep_loop` | −0,0122 → **+0,0008** | −0,0019 → **+0,0111** | 0,16 → 0,16 |
| `wake_stretch` | −0,0122 → **+0,0008** | −0,0019 → **+0,0111** | 7,29 → 7,29 |
| `greet_wave` | −0,0122 → −0,0122* | −0,002 → −0,002* | 22,43 → **16,30** |

\* `greet_wave` conserva un pequeño squash con `root_loc z = −0,012` en su
anticipación (heredado, no se tocó para no alterar el gesto); no forma parte del
criterio de esta fase. Su colisión sí está corregida: rasgos faciales **277 → 0**;
brazo-brazo **158 → 0**; brazo-cabeza 643 → 614.

### 4.3 Colisiones faciales (BVH) en expresiones + visemas + estrés
Máximo de triángulos en contacto (los párpados abrazan el globo por diseño; el
baseline de reposo está entre paréntesis):

| Par | Reposo | Antes (16 estados) | Después (16 + 7 visemas + 3 estrés) |
|---|---|---|---|
| UpperLid_L–Eye_L | 620 | 622 | 622 |
| UpperLid_R–Eye_R | 620 | 624 | 624 |
| LowerLid_L–Eye_L | 337 | 346 | 348 |
| LowerLid_R–Eye_R | 335 | 344 | 344 |
| UpperLidFold_L–Eye_L | 502 | 504 | 504 |
| UpperLidFold_R–Eye_R | 502 | 502 | 502 |

Diferencia máxima +2 triángulos en párpado inferior en los estados de visema
(banda de contacto, sin penetración visible); sin cambios en párpado superior.
No aparecen atravesados de párpado/ojo en los renders de estrés.

### 4.4 Visemas y habla
- 7 formas de boca claramente distinguibles renderizadas (ver hoja).
- Frase de prueba "Los pulpos tienen tres corazones" recorre ≥ 4 visemas
  distintos (test unitario); `"mamá"` alterna `viseme_m` y `viseme_a`;
  acentos/`ü`/`ñ`, espacios, puntuación, fin de frase y escrituras no latinas
  cubiertos por tests.
- El canvas usa `visemeWeights` con suavizado propio (26) y `resolveFacialPose`;
  `reduced-motion` no alimenta visemas y desactiva el parpadeo.

## 5. Hojas de contacto y datos

En `art/mascot-design/pip-baby-v4/renders/fase3/`:

- `expresiones_antes-despues.png`: 16 expresiones (13 gestos + 2 reacciones +
  yawn) con la misma cámara antes/después; `sleep` pasa a ojos cerrados reales,
  `yawn/happy/learn/play` ganan mandíbula/mentón.
- `visemas_y_estres.png`: 7 visemas + combinaciones estrés (happy+blink,
  sleep+blink, thinking+visema_o, listening+visema_i, surprise+visema_a,
  error+visema_e).
- `greet_wave_antes-despues.png`: frontal y tres cuartos antes/después.
- `runtime_smoke.png`: captura real del runtime con el GLB nuevo.
- JSON: `metrics_after_fase3.json`, `collision_greet_*_*.json`,
  `face_bvh_before.json`, `face_bvh_after.json`, `glb_before_fase3.json`,
  `glb_after_fase3.json`.

Revisión visual (Blender MCP): los visemas se distinguen; las expresiones
mantienen la identidad de Meli; `sleep` cierra los ojos sin doble párpado;
`yawn` abre mandíbula; las combinaciones estrés no muestran atravesados;
`greet_wave` saluda sin tapar el ojo.

## 6. Pruebas

- `pnpm --dir apps/web typecheck` ✅
- `pnpm --dir apps/web test` ✅ **151/151** (8 archivos; 12 tests nuevos de
  `resolveFacialPose` y `speechVisemeAt`)
- `pnpm --dir apps/web build` ✅ (aviso preexistente de chunk > 500 kB)
- `python3 verify_glb.py art/.../pip_baby_v4_rig.glb` ✅ `valid: true` (51 anims)
- Smoke test real en Chromium headless sobre `vite preview`: Meli carga con
  `?v=6` y se renderiza (captura `runtime_smoke.png`).
- Escena de Blender recargada desde el `.blend` guardado.

## 7. Problemas pendientes (fuera de alcance / siguientes fases)

1. **Mandíbula solo por morph**: `jaw_open` baja mentón/labio/lengua de forma
   convincente, pero no hay hueso de mandíbula ni de ojos/párpados. Si se quiere
   control óseo real, corresponde a Fase 4 (skinning) con autorización.
2. **Visemas aproximados**: no hay TTS con timestamps ni fonemas reales; el
   mapeo es determinista desde texto (grafema→visema). La integración con RMS
   real del TTS sigue pendiente de sidecar de voz (Fase 4+).
3. **`greet_wave` conserva un squash con `root_loc z = −0,012`** en anticipación
   (body min z −0,0122); no se tocó para mantener el gesto; candidato a pulido.
4. **`verify_glb.py`** aún no exige los 7 visemas + `jaw_open` ni valida los
   canales `weights` portables; ampliación completa en Fase 7.
5. **Docs antiguas**: `docs/lore/MELI_AND_VALO.md` sigue mencionando 18 morphs;
   no se tocó por no ser del alcance.
