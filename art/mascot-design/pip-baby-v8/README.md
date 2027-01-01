# Pip V8 — activo histórico (cierre de arte + orejas V5 redondeadas + LOD)

> **Histórico:** el activo vigente de runtime es **Pip V9** (`pip-baby-v9/`).
> Esta carpeta se conserva como fuente de `author_v9.py` y referencia de arte;
> el runtime ya no carga sus GLB.

Los GLB publicados de esta revisión fueron:
`apps/web/public/pet/pip-baby-v8-rig.glb` (`?v=2`) + LOD móvil
`pip-baby-v8-lod.glb` (`?v=2`). Carpeta autocontenida.

## Ficha

| Dato | V8 main | V8 LOD móvil | V7 (referencia) |
|---|---|---|---|
| Archivo | `pip-baby-v8-rig.glb?v=2` | `pip-baby-v8-lod.glb?v=2` | V7 main / LOD |
| SHA-256 | `4facb74c5a5c8dadabe840c4604457437631647230f6622614145b96a2ce181c` | `0d7976b3a8cefcd280b9bc7597c4a4eb34334d167bd4739a375752c6ec75433f` | — |
| Tamaño | **5.742.152 B** | **4.235.712 B** | 5.317.012 / 4.826.876 B |
| Triángulos | 54.106 | **26.415** (−51,2 %) | 46.950 / 32.702 |
| Mallas / primitivas | 29 / 32 | 29 / 32 | 29 / 32 |
| Esqueleto | 50 joints | 50 | 50 |
| Morphs | 30 canónicos | 30 (mismos por malla) | 30 |
| Animaciones | 54 | 54 | 54 |
| Materiales | 18 bloques (17 nombres) | igual | 19 |
| Imágenes | 6 | 6 | 6 |

## Revisión de orejas V5 (vigente)

`restore_v5_ears.py` devuelve las orejas originales redondeadas de V5 a la
fuente canónica V8, que V6 había sustituido por las puntiagudas:

- **Geometría V5 original** (`PipV4_Ear_L/R`): 2.187 vértices / 4.370 tris
  cada una, anchas y laterales (0,487 × 0,445 m), con UV, pesos
  `head/ear_1/ear_2` y shape keys `perk`/`droop` intactos.
- **Huesos `ear_L/R_1/2`** restaurados a la posición y roll de V5 para que
  las 31 animaciones y la física secundaria vuelvan a moverse como antes.
- **Materiales V8:** exterior `PipV4_Mat_PlushBody` (unificación mantenida),
  interior `PipV4_Mat_EarInner`.
- **Presupuesto:** el GLB principal sube a 54.106 tris / 5.742.152 B; el
  contrato pasa de 5,5 MB a **≤ 6,0 MB**. El LOD móvil decima también las
  orejas (ratio 0,55 → 1.203 vértices / 2.402 tris cada una) y queda en
  26.415 tris (48,8 % del principal).

## Qué añade V8 sobre V7

1. **Cierre de materiales:** `PipV4_Mat_EarOuter` se unifica en
   `PipV4_Mat_PlushBody` (orejas externas y antena pasan al peluche del cuerpo,
   color casi idéntico y ya con normal map). Se elimina `EarOuter`; quedan 18
   bloques de material (17 nombres únicos: `PlushTail` aparece duplicado por el
   exportador). El atlas completo de materiales sigue en V9 (requiere re-bake
   de UVs).
2. **LOD móvil real con cara decimada y morphs transferidos:**
   `build_glb.py --lod` ahora también decima las mallas con shape keys:
   - Base decimada por Decimate (orejas 0,55; cabeza 0,36; ojos 0,55;
     párpados 0,60; párpados inferiores/cejas 0,70; boca/labio 0,65; lengua
     0,70) y se reconstruyen los morphs transfiriendo el delta de cada shape
     key desde los 3 vértices originales más cercanos. Los brillos no se tocan.
   - Resultado: **26.415 tris** (48,8 % del principal) con el mismo contrato
     de 50 joints, 30 morphs por malla, 54 clips y 29 mallas; GLB 4,24 MB.
3. **Contrato visual automatizado en CI:** `verify_visual_v8.py` (Python puro)
   valida en los GLB publicados: presupuesto (≤ 6,0 MB), proporciones de
   silueta (cabeza/torso ≥ 1,4; ojo/cabeza ≥ 0,25; orejas V5 redondeadas:
   ancho ≥ 1,05 × alto, ancho ≥ 0,42 m, alto ≤ 0,50 m y extensión lateral
   ≥ 0,60 m; mejillas simétricas; cola ≥ 0,45 × 0,40 m), normal map de
   peluche en Body/Tail/Head, ausencia de materiales retirados, brillos
   unificados, y que el LOD conserva los mismos morphs por malla con ≤55 %
   de triángulos y menos bytes.

## Runtime

- `PIP_V8` / `PIP_V8_RIG_MORPHS`, `id: "pip-v8"`.
- `url: /pet/pip-baby-v8-rig.glb?v=2`,
  `lodUrl: /pet/pip-baby-v8-lod.glb?v=2`,
  `avatar: /pet/avatars/pip-v8.png?v=2`.
- Póster regenerado con render V8 (`?v=6`); retirados de `public/pet` los GLB,
  LOD y avatar V7.
- `shouldUseLod()` ya existente elige el LOD con `saveData`/`deviceMemory <= 2 GB`
  o forzando `?lod=1`/`?lod=0`.

## Regenerar y verificar

```bash
python3 art/mascot-design/pip-baby-v8/make_plush_textures.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v8/build_glb.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v8/build_glb.py -- --lod
python3 art/mascot-design/pip-baby-v8/verify_glb_v8.py
python3 art/mascot-design/pip-baby-v8/verify_glb_v8.py apps/web/public/pet/pip-baby-v8-lod.glb
python3 art/mascot-design/pip-baby-v8/verify_visual_v8.py
python3 art/mascot-design/pip-baby-v8/verify_sources.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v8/qa_v8.py
```

`author_v8.py` se niega a reaplicarse si el `.blend` ya es `8.0`. Para rehacer
V8 desde cero: partir de la fuente V7 (`git show pip-v7-final:art/mascot-design/pip-baby-v7/sources/pip_baby_v7_character.blend`)
y ejecutar `author_v8.py -- --in /tmp/v7.blend --out sources/pip_baby_v8_character.blend`;
después `restore_v5_ears.py` restaura las orejas redondeadas de V5.

## QA

- `verify_glb_v8.py`: `valid: true` en principal y LOD (29 mallas, 50 joints,
  30 morphs, 54 animaciones, 16 `face_*`, pose de sueño con contacto
  cabeza-patás 3,2 mm).
- `verify_visual_v8.py`: `VISUAL_CONTRACT_OK`.
- `qa_v8.py`: 31/31 clips OK.
- Runtime: 235 tests, `tsc --noEmit`, build, `qa:budget`; `GLTFLoader` parsea
  main y LOD.
- Build determinista para main y LOD; clon limpio reproduce los SHA-256.
