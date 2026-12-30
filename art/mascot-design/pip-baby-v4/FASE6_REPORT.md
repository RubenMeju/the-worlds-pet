# Fase 6 — Optimización del GLB (Pip V4)

Fecha: 2026-12-30 · Estado: **Fase 6 completada, validada visualmente y en runtime**.

## 1. Punto de restauración

Carpeta `_backups/fase6-pre/` con copia y hashes del estado al cerrar Fase 5:

| Archivo | SHA-256 |
|---|---|
| `pip_baby_v4_character.blend` | `d80fc6751e26b8a873e74ffe7fa0b1afae65816139737c67024e4adc60e04cbe` |
| `pip_baby_v4_rig.glb` = público | `7f6d86035a9f9aaec8523cba8040672b59fdfa41113300a4ca085f43251b33bd` |
| `build_pip_v4_character.py` | `3e533faef1edb31bf0f1da3c9c987b061daa6f0ba0eff20617099f1c2201d8ca` |
| `verify_glb.py` | `ae2e29b9a71819b8334650241e6016e6c1d6844cdd7e0ccb0fcf8967c43f24a5` |
| `expressions.ts` | `39500a254398ba0134b3c60af4ae9734a34ce6c496f110531a3a8bdaaec83515` |
| `pet-gestures.md` | `6ff54a4887f047794634dd72190d83f81a74a7d9e726e0a7a600a05122154c3c` |

Incluye `SHA256SUMS.txt`, `GIT_HEAD.txt`, `GIT_STATUS.txt`.

## 2. Resumen de cambios

### 6A — Decimación controlada de la malla base
- `F6_DECIMATE_RATIOS` + `decimate_base_meshes()` en `build_pip_v4_character.py`:
  decima cada malla base (sin shape keys) **antes** de regenerar morphs, rig,
  pesos y clips; flag `f6_decimated` en los datos de malla para ser idempotente.
- Presupuesto por pieza con ratios conservadores (Head 0,47; Body 0,50;
  FrontLeg 0,50; Ear 0,58 —subido desde 0,36 tras ver borde dentado en
  close-up—; Eye 0,14; Antenna 0,32; Tail 0,42; ScarfEnd 0,40; bucles 0,38;
  párpados/boca/nariz/orbe/glints proporcionales).
- Resultado: **114.804 → 49.378 triángulos** (−57 %), **58.986 → 25.490
  vértices** (−57 %). Validación visual: 16 expresiones + 7 visemas + close-ups
  de cara/bufanda/cuerpo sin diferencia perceptible; se detectó y corrigió el
  único artefacto (borde de orejas con ratio 0,36) subiendo su ratio a 0,58.

### 6B — Fusión de mallas solo en exportación
- `f6_prepare_export_meshes()` crea copias temporales (no se guardan en el
  `.blend`) y une grupos con **mismo material y mismos morphs**:
  `Brows`, `Eyes`, `GlintMain`, `GlintSmall`, `UpperLids`, `UpperLidFolds`,
  `LowerLids`, `Ears` (2 materiales), `CrownTufts` (4→1) y
  `ScarfEnd+LoopLow+LoopUp`.
- Resultado: **37 → 23 primitivas/draw calls** (−38 %), **35 → 22 mallas**;
  nodos 73 → 60. Se conserva `PipV4_Orb` con su nombre. El `.blend` sigue
  teniendo las 35 mallas originales (decimadas) y editables.

### 6C — Texturas
- Nuevo `optimize_fase6.py` (Python del host con Pillow; tras `export_glb()`):
  recompone los 5 JPEG embebidos manteniendo nombres, MIME y número:
  `scarf_normal` 1024→512 y calidades moderadas (78–88).
  `inner_ear` 16→11 KB, `eye_albedo` 20→15 KB, `scarf_normal` 423→61 KB,
  `scarf_albedo` 188→113 KB, `head_albedo` 140→109 KB (total **0,81 → 0,32 MB**).
- Se validó la comparativa visual de texturas (`texturas_antes-despues.png`).

### 6D — Normales de morphs
- Se evaluó quitarlas (~1,85 MB); **no fue necesario**: con decimación + fusión +
  texturas el GLB ya baja a 4,81 MB. Se mantienen para conservar el sombreado de
  ojos/párpados/boca sin riesgo.

### 6E — Runtime
- `expressions.ts`: cache-busting `?v=7 → ?v=8`.
- Sin cambios de loader/codec (sin Draco/KTX2) ni de lógica.
- `docs/architecture/pet-gestures.md` §8.d y tabla de fases actualizadas.

## 3. Archivos modificados / nuevos

Modificados:
- `art/mascot-design/pip-baby-v4/build_pip_v4_character.py`
- `art/mascot-design/pip-baby-v4/pip_baby_v4_character.blend` (decimado, 35 mallas)
- `art/mascot-design/pip-baby-v4/pip_baby_v4_rig.glb`
- `apps/web/public/pet/pip-baby-v4-rig.glb` (idéntico al de art)
- `apps/web/src/pet3d/expressions.ts` (`?v=8`)
- `docs/architecture/pet-gestures.md`

Nuevos:
- `art/mascot-design/pip-baby-v4/optimize_fase6.py`
- `art/mascot-design/pip-baby-v4/FASE6_REPORT.md`
- `art/mascot-design/pip-baby-v4/renders/fase6/`
- `art/mascot-design/pip-baby-v4/_backups/fase6-pre/`

Hashes SHA-256 nuevos:

| Archivo nuevo | SHA-256 |
|---|---|
| `pip_baby_v4_character.blend` | `04c0170f47dac5a44a9f89c41e0bca5190f1a841f92a9599eb35ba06431aeefb` |
| `pip_baby_v4_rig.glb` = público | `fcee668dbec94c1ce2df8beb418961db0d9b4fa00cfc606875be4a4ad0882658` |
| `build_pip_v4_character.py` | `7950bd6f5c9863750bb9136915811f8dbdc97de72473d28a20b66ad4628ecd1e` |
| `optimize_fase6.py` | `04e3b2ddc56534f6de49cbd3d391110541f4924af712ab3410b367a369e72eb3` |
| `expressions.ts` | `852005670ef0539eef825a6d8396595c7eec3833a07f2432da344b47792ed980` |
| `pet-gestures.md` | `e31cce9f85c04df0d25f7ef33bfbc99204125c2a7b5d3536d3373d28f09d9307` |

## 4. Métricas antes / después

| Métrica | Antes | Después | Cambio |
|---|---:|---:|---:|
| Tamaño GLB | 10.211.604 B (10,21 MB) | **4.810.268 B (4,81 MB)** | **−52,9 %** |
| Triángulos | 114.804 | **49.378** | −57,0 % |
| Vértices | 58.986 | **25.490** | −56,8 % |
| Primitivas/draw calls | 37 | **23** | −37,8 % |
| Mallas | 35 | **22** | −12 nodos de malla |
| Nodos glTF | 73 | **60** | −13 |
| Texturas (5 JPEG) | 0,81 MB | **0,32 MB** | −60 % |
| Joints | 37 | 37 | = |
| Morphs únicos | 30 | 30 | = |
| Animaciones | 51 | 51 | = |
| Materiales | 19 | 19 (mismos nombres) | = |

### Integridad del contrato
- **3.108 canales de hueso** de las 51 animaciones: **0 cambiados / 0 perdidos**
  (comparación por nombre de animación+hueso+path+datos).
- Nombres de animaciones idénticos (28 corporales + 23 `face_*`/`viseme_*`);
  joint names idénticos (37); nombres de morphs únicos idénticos (30);
  conjunto de 19 materiales idéntico; 5 imágenes con los mismos nombres;
  `PipV4_Orb` presente.
- `verify_glb.py`: `valid: true`.

## 5. Idempotencia

Se ejecutó `build()` dos veces desde el `.blend` ya decimado (flags
`f6_decimated` presentes): en la prueba final (ratio de orejas 0,58) ambos
builds exportaron exactamente 5.301.708 bytes y, tras `optimize_fase6.py`, el
GLB resultante fue byte a byte idéntico (`fcee668d…`). No hay decimación
acumulativa.

## 6. Validación visual

En `art/mascot-design/pip-baby-v4/renders/fase6/`:
- `expresiones_antes-despues.png` — 16 expresiones antes/después (misma cámara).
- `visemas_antes-despues.png` — 7 visemas antes/después.
- `aspecto_final_optimizado.png` — frontal, lateral, tres cuartos y close-ups de
  cara y bufanda con la geometría final.
- `texturas_antes-despues.png` — comparación de las 5 texturas antes/después.
- `runtime_smoke.png` — captura real del runtime con `?v=8`.
- `verify_fase6.json`.

Revisión visual: expresiones y visemas equivalentes; borde de orejas corregido;
bufanda/cabeza sin costuras ni pérdida perceptible tras recompresión; cuerpo,
ojos y boca mantienen la estética original.

## 7. Pruebas

- `pnpm --dir apps/web typecheck` ✅
- `pnpm --dir apps/web test` ✅ **189/189** (11 archivos; incluye tests nuevos
  del usuario en el árbol de trabajo, intactos)
- `pnpm --dir apps/web build` ✅ (solo aviso preexistente de chunk > 500 kB)
- `verify_glb.py` ✅ `valid: true`
- Smoke test real en Chromium headless con `?v=8`: Meli carga y se renderiza
  correctamente (`renders/fase6/runtime_smoke.png`).
- Blender recargado desde el `.blend` final.

## 8. Pendientes / siguientes fases

1. **`optimize_fase6.py` se ejecuta con el Python del host (Pillow)** tras el
   `build()` en Blender (el Python embebido de Blender no trae Pillow). El
   pipeline queda: `build()` en Blender → `python3 optimize_fase6.py GLB`. En
   este entorno se ejecutó y validó; documentarlo en el README del pipeline si
   se automatiza.
2. **Fase 7 — QA** pendiente: ampliar `verify_glb.py` (twist bones, morphs nuevos,
   canales `weights`, duraciones vs CLIPS, penetraciones), pruebas visuales
   automatizadas y contrato de regresión.
3. No se usó Draco/meshopt/KTX2 para no añadir decodificadores ni tocar el loader;
   si en el futuro se quiere bajar más, valorar KTX2/meshopt con su coste de
   runtime.
4. Cambios ajenos del usuario (`App.tsx`, `AuthPages.tsx`, `styles.css`,
   `ChatTranscript.tsx`, `frontend.test.tsx`, `locales.ts` y tests nuevos)
   permanecen intactos y compatibles con tests/build.
