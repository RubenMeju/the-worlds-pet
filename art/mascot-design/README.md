# Diseño de la mascota (Pip / Meli)

El **único activo vigente** es **Pip V9**: cuerpo continuo `PipV9_Body`
(100 % quads), cuello real, rig de **53 huesos** con mandíbula y lengua,
orejas redondeadas V5, 30 morphs, 54 animaciones, LOD móvil de 23.649 tris y
exportación compactada con poda de canales en rest pose y deduplicación de
accessors/samplers. V8 y anteriores quedan como histórico.

## Mapa rápido

| Ruta | Estado | Qué es |
|---|---|---|
| `pip-baby-v9/` | **FINAL — usar** | Fuentes V9, `author_v9.py`, build main + LOD optimizado, `verify_visual_v9.py`, QA y manifiesto. Ver [`pip-baby-v9/README.md`](pip-baby-v9/README.md). |
| `pip-baby-v8/` | **HISTÓRICO** | V8 con orejas V5; no se usa en runtime ni CI. |
| `legado/` | **HISTÓRICO — no usar** | V7, V6, V5.1/V5, V4, V1–V3, `animation-reference`, informes y scripts históricos. Ver [`legado/README.md`](legado/README.md). |
| `../../apps/web/public/pet/pip-baby-v9-rig.glb` | **FINAL — runtime** | GLB principal (`?v=1`, 4,44 MB, 46.962 tris). |
| `../../apps/web/public/pet/pip-baby-v9-lod.glb` | **FINAL — LOD móvil** | GLB LOD con cuerpo, cara y orejas simplificados (23.649 tris, `?v=1`); `shouldUseLod()` o `?lod=1`. |
| `../../apps/web/public/pet/pip-poster.*` y `avatars/pip-v9.png` | **FINAL — arte 2D** | Póster y avatar regenerados desde V9. |
| `../../docs/architecture/pet-gestures.md` | **FINAL — contrato** | Contrato vigente de gestos, clips, runtime y ficha V9. |
| `../../docs/archivo/pet-gestures-v4.md` | **HISTÓRICO** | Contrato y bitácora V4 congelados. |

## Regla de oro

Solo `pip-baby-v9/` construye el activo. `legado/` y `pip-baby-v8/` son solo
consulta: no se importan desde el build, no se validan en CI y no se sirven en
`apps/web/public/`.

## Cómo regenerar y verificar

```bash
python3 art/mascot-design/pip-baby-v9/make_plush_textures.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v9/build_glb.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v9/build_glb.py -- --lod
python3 art/mascot-design/pip-baby-v9/verify_glb_v9.py
python3 art/mascot-design/pip-baby-v9/verify_glb_v9.py apps/web/public/pet/pip-baby-v9-lod.glb
python3 art/mascot-design/pip-baby-v9/verify_visual_v9.py
python3 art/mascot-design/pip-baby-v9/verify_sources.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v9/qa_v9.py
```

## Historial de versiones

- **V9** (`pip-v9-final`): cuerpo continuo con cuello, rig de 53 joints,
  orejas V5 conservadas, QA 31/31 y exportación optimizada. Activo actual.
- **V8** (`pip-v8-final` + revisión de orejas V5): cierre de materiales, LOD
  de cara/orejas y contrato visual. Histórico.
- **V7** (`pip-v7-final`): peluche con normal map, mejillas + huesos
  `cheek_L/R`, brillos unificados, primer LOD móvil. En
  `legado/pip-baby-v7-final/`.
- **V6** (`pip-v6-final`): orejas erguidas, ojos grandes, cola/bufanda, peluche
  base, 48 huesos. En `legado/pip-baby-v6-final/`.
- **V5.1 / V5 final**: animación, contacto e integración reproducible. En
  `legado/pip-baby-v5-final/`.
- **V4 y anteriores**: legado en `legado/pip-baby-v4/`,
  `legado/versiones-anteriores/` y `legado/animation-reference/`.
