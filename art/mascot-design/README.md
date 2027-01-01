# Diseño de la mascota (Pip / Meli)

El **único activo vigente** es **Pip V7**: V6 + normal map de peluche real,
mechones de mejilla con huesos `cheek_L/R` y secundaria, brillos unificados y
LOD móvil. 50 huesos, 29 mallas, 30 morphs y 54 animaciones. Todo lo anterior
está separado en `legado/`.

## Mapa rápido

| Ruta | Estado | Qué es |
|---|---|---|
| `pip-baby-v7/` | **FINAL — usar** | Fuentes canónicas V7, `author_v7.py`, textura de peluche, build main + LOD, QA y manifiesto. Ver [`pip-baby-v7/README.md`](pip-baby-v7/README.md). |
| `legado/` | **HISTÓRICO — no usar** | V6, V5.1/V5, V4, V1–V3, `animation-reference`, informes y scripts históricos. Ver [`legado/README.md`](legado/README.md). |
| `../../apps/web/public/pet/pip-baby-v7-rig.glb` | **FINAL — runtime** | GLB principal (`?v=1`, 5,32 MB). |
| `../../apps/web/public/pet/pip-baby-v7-lod.glb` | **FINAL — LOD móvil** | GLB simplificado (32.702 tris, `?v=1`), elegido por `shouldUseLod()` o `?lod=1`. |
| `../../apps/web/public/pet/pip-poster.*` y `avatars/pip-v7.png` | **FINAL — arte 2D** | Póster y avatar regenerados desde el V7. |
| `../../docs/architecture/pet-gestures.md` | **FINAL — contrato** | Contrato vigente de gestos, clips, runtime y ficha V7. |
| `../../docs/archivo/pet-gestures-v4.md` | **HISTÓRICO** | Contrato y bitácora V4 congelados. |

## Regla de oro

Solo `pip-baby-v7/` construye el activo. `legado/` es solo consulta: no se
importa desde el build, no se valida en CI y no se sirve en `apps/web/public/`.

## Cómo regenerar y verificar

```bash
python3 art/mascot-design/pip-baby-v7/make_plush_textures.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v7/build_glb.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v7/build_glb.py -- --lod
python3 art/mascot-design/pip-baby-v7/verify_glb_v7.py
python3 art/mascot-design/pip-baby-v7/verify_glb_v7.py apps/web/public/pet/pip-baby-v7-lod.glb
python3 art/mascot-design/pip-baby-v7/verify_sources.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v7/qa_v7.py
```

## Historial de versiones

- **V7** (`pip-v7-final`): peluche con normal map, mejillas + huesos
  `cheek_L/R`, brillos unificados, LOD móvil. Activo actual.
- **V6** (`pip-v6-final`): orejas erguidas, ojos grandes, cola/bufanda de una
  vuelta, peluche base, 48 huesos, 31 mallas, 4,89 MB. Archivado en
  `legado/pip-baby-v6-final/`.
- **V5.1** (`pip-v5.1-final`) y **V5 final** (`pip-v5-final`): animación,
  contacto y primera integración reproducible. En
  `legado/pip-baby-v5-final/`.
- **V4 y anteriores**: legado en `legado/pip-baby-v4/`,
  `legado/versiones-anteriores/` y `legado/animation-reference/`.
