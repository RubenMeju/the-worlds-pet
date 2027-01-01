# Fuentes del activo Pip V8

`SOURCE_MANIFEST.json` es la fuente de verdad de los SHA-256. Solo contiene
archivos **versionados** (`verify_sources.py` lo comprueba).

## Archivos y papel

| Archivo | Papel |
|---|---|
| `apps/web/public/pet/pip-baby-v8-rig.glb` | **GLB principal de runtime** (V8, `?v=1`, 5.316.512 B). |
| `apps/web/public/pet/pip-baby-v8-lod.glb` | **GLB LOD móvil** (V8, `?v=1`, 4.035.364 B, 23.195 tris). |
| `sources/pip_baby_v8_character.blend` | **Fuente única de verdad V8** (`pip_anim_version = 8.0`): V7 con `EarOuter` unificado en `PlushBody`. |
| `sources/pip_baby_v5_base.blend` | Base de autoría histórica sin clips; no la usa el build. |
| `sources/textures/plush_fuzz_normal.jpg` | Normal map tileable 512×512 de peluche (generado por `make_plush_textures.py`). |
| `author_v8.py` | Pasada V8 de una sola vez sobre la fuente V7 (unificación de material). |
| `make_plush_textures.py` | Generador determinista de la textura de peluche. |
| `build_glb.py` | Exportación canónica `.blend` → GLB + 23 clips faciales + compactado; `--lod` genera el LOD móvil con decimación de cuerpo **y cara con transferencia de shape keys**. |
| `face_clips.py` | Generador autocontenido de clips faciales portables. |
| `verify_visual_v8.py` | Contrato visual/estructural automático (silueta, peluche, materiales, LOD y morphs) apto para CI. |

## Regenerar

```bash
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v8/build_glb.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v8/build_glb.py -- --lod
python3 art/mascot-design/pip-baby-v8/verify_glb_v8.py
python3 art/mascot-design/pip-baby-v8/verify_glb_v8.py apps/web/public/pet/pip-baby-v8-lod.glb
python3 art/mascot-design/pip-baby-v8/verify_visual_v8.py
python3 art/mascot-design/pip-baby-v8/verify_sources.py
```

## Procedencia

1. V7 (`pip-v7-final`): peluche con normal map, mejillas + huesos `cheek_L/R`,
   brillos unificados, LOD 32.702 tris. Archivado en
   `art/mascot-design/legado/pip-baby-v7-final/`.
2. V8 (`pip-v8-final`): `author_v8.py` sobre la fuente V7 + nuevo
   `build_glb.py --lod`:
   - **Materiales:** `PipV4_Mat_EarOuter` → `PipV4_Mat_PlushBody`; 19 → 18
     bloques (17 nombres únicos). Sin cambios de geometría, rig, morphs ni clips.
   - **LOD:** decimación de mallas con shape keys (cabeza 0,36; ojos 0,55;
     párpados 0,60; párpados inferiores/cejas 0,70; boca/labio 0,65; lengua
     0,70) con transferencia de deltas por los 3 vértices originales más
     cercanos; orejas/brillos intactos. Total 46.950 → 23.195 tris (49,4 %),
     GLB LOD 4.035.364 B; mismos 50 joints, 30 morphs por malla y 54 clips.
   - **CI:** `verify_visual_v8.py` añadido a `asset-qa`; valida silueta,
     peluche, materiales y LOD en ambos GLB.
3. Historial anterior (V7, V6, V5.1, V5, V4, V1–V3) en
   `art/mascot-design/legado/` y tags `pip-v7-final`, `pip-v6-final`,
   `pip-v5.1-final`, `pip-v5-final`, `pip-v4-legado`.
