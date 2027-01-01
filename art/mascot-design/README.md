# Diseño de la mascota (Pip / Meli)

El **único activo vigente** es **Pip V8**: cierre de arte de V7 (material de
orejas/antena unificado en `PlushBody`), LOD móvil real con cara decimada y
morphs transferidos (23.195 tris) y contrato visual automatizado en CI.
50 huesos, 29 mallas, 30 morphs y 54 animaciones. Todo lo anterior está en
`legado/`.

## Mapa rápido

| Ruta | Estado | Qué es |
|---|---|---|
| `pip-baby-v8/` | **FINAL — usar** | Fuentes V8, `author_v8.py`, textura de peluche, build main + LOD con cara, `verify_visual_v8.py`, QA y manifiesto. Ver [`pip-baby-v8/README.md`](pip-baby-v8/README.md). |
| `legado/` | **HISTÓRICO — no usar** | V7, V6, V5.1/V5, V4, V1–V3, `animation-reference`, informes y scripts históricos. Ver [`legado/README.md`](legado/README.md). |
| `../../apps/web/public/pet/pip-baby-v8-rig.glb` | **FINAL — runtime** | GLB principal (`?v=1`, 5,32 MB). |
| `../../apps/web/public/pet/pip-baby-v8-lod.glb` | **FINAL — LOD móvil** | GLB LOD con cara y cuerpo simplificados (23.195 tris, `?v=1`); `shouldUseLod()` o `?lod=1`. |
| `../../apps/web/public/pet/pip-poster.*` y `avatars/pip-v8.png` | **FINAL — arte 2D** | Póster y avatar regenerados desde el V8. |
| `../../docs/architecture/pet-gestures.md` | **FINAL — contrato** | Contrato vigente de gestos, clips, runtime y ficha V8. |
| `../../docs/archivo/pet-gestures-v4.md` | **HISTÓRICO** | Contrato y bitácora V4 congelados. |

## Regla de oro

Solo `pip-baby-v8/` construye el activo. `legado/` es solo consulta: no se
importa desde el build, no se valida en CI y no se sirve en `apps/web/public/`.

## Cómo regenerar y verificar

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

## Historial de versiones

- **V8** (`pip-v8-final`): cierre de materiales, LOD de cara con morphs
  transferidos y contrato visual en CI. Activo actual.
- **V7** (`pip-v7-final`): peluche con normal map, mejillas + huesos
  `cheek_L/R`, brillos unificados, primer LOD móvil. En
  `legado/pip-baby-v7-final/`.
- **V6** (`pip-v6-final`): orejas erguidas, ojos grandes, cola/bufanda, peluche
  base, 48 huesos. En `legado/pip-baby-v6-final/`.
- **V5.1 / V5 final**: animación, contacto e integración reproducible. En
  `legado/pip-baby-v5-final/`.
- **V4 y anteriores**: legado en `legado/pip-baby-v4/`,
  `legado/versiones-anteriores/` y `legado/animation-reference/`.
