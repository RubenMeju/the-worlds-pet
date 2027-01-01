# Pip V8 — activo final vigente (cierre de arte + LOD de cara + contrato visual)

Único activo servido por la web:
`apps/web/public/pet/pip-baby-v8-rig.glb` (`?v=1`) + LOD móvil
`pip-baby-v8-lod.glb` (`?v=1`). Carpeta autocontenida.

## Ficha

| Dato | V8 main | V8 LOD móvil | V7 (referencia) |
|---|---|---|---|
| Archivo | `pip-baby-v8-rig.glb?v=1` | `pip-baby-v8-lod.glb?v=1` | V7 main / LOD |
| SHA-256 | `188239997672d73e53e33ebb50c43ef7e03c6758e3b7469f60481b8b7aefa440` | `0efbe017bd162513157719d5c062854095a6697c4a788e986087a187014e6585` | — |
| Tamaño | **5.316.512 B** | **4.035.364 B** | 5.317.012 / 4.826.876 B |
| Triángulos | 46.950 | **23.195** (−50,6 %) | 46.950 / 32.702 |
| Mallas / primitivas | 29 / 32 | 29 / 32 | 29 / 32 |
| Esqueleto | 50 joints | 50 | 50 |
| Morphs | 30 canónicos | 30 (mismos por malla) | 30 |
| Animaciones | 54 | 54 | 54 |
| Materiales | 18 bloques (17 nombres) | igual | 19 |
| Imágenes | 6 | 6 | 6 |

## Qué añade V8 sobre V7

1. **Cierre de materiales:** `PipV4_Mat_EarOuter` se unifica en
   `PipV4_Mat_PlushBody` (orejas externas y antena pasan al peluche del cuerpo,
   color casi idéntico y ya con normal map). Se elimina `EarOuter`; quedan 18
   bloques de material (17 nombres únicos: `PlushTail` aparece duplicado por el
   exportador). El atlas completo de materiales sigue en V9 (requiere re-bake
   de UVs).
2. **LOD móvil real con cara decimada y morphs transferidos:**
   `build_glb.py --lod` ahora también decima las mallas con shape keys:
   - Base decimada por Decimate (cabeza 0,36; ojos 0,55; párpados 0,60;
     párpados inferiores/cejas 0,70; boca/labio 0,65; lengua 0,70) y se
     reconstruyen los morphs transfiriendo el delta de cada shape key desde
     los 3 vértices originales más cercanos.
   - Orejas y brillos no se deciman (frontera de material interna / tamaño
     mínimo).
   - Resultado: **23.195 tris** (antes 32.702) con el mismo contrato de 50
     joints, 30 morphs por malla, 54 clips y 29 mallas; GLB 4,04 MB.
3. **Contrato visual automatizado en CI:** `verify_visual_v8.py` (Python puro)
   valida en los GLB publicados: presupuesto, proporciones de silueta
   (cabeza/torso ≥ 1,4; ojo/cabeza ≥ 0,25; orejas ≥ 0,30 m sobre la cabeza y
   más altas que anchas; mejillas simétricas; cola ≥ 0,45 × 0,40 m), normal
   map de peluche en Body/Tail/Head, ausencia de materiales retirados, brillos
   unificados, y que el LOD conserva los mismos morphs por malla con ≤55 % de
   triángulos y menos bytes.

## Runtime

- `PIP_V8` / `PIP_V8_RIG_MORPHS`, `id: "pip-v8"`.
- `url: /pet/pip-baby-v8-rig.glb?v=1`,
  `lodUrl: /pet/pip-baby-v8-lod.glb?v=1`,
  `avatar: /pet/avatars/pip-v8.png?v=1`.
- Póster regenerado con render V8 (`?v=5`); retirados de `public/pet` los GLB,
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
y ejecutar `author_v8.py -- --in /tmp/v7.blend --out sources/pip_baby_v8_character.blend`.

## QA

- `verify_glb_v8.py`: `valid: true` en principal y LOD (29 mallas, 50 joints,
  30 morphs, 54 animaciones, 16 `face_*`, pose de sueño con contacto
  cabeza-patás 3,2 mm).
- `verify_visual_v8.py`: `VISUAL_CONTRACT_OK`.
- `qa_v8.py`: 31/31 clips OK.
- Runtime: 235 tests, `tsc --noEmit`, build, `qa:budget`; `GLTFLoader` parsea
  main y LOD.
- Build determinista para main y LOD; clon limpio reproduce los SHA-256.
