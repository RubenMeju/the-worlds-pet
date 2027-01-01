# Fuentes del activo Pip V9

`SOURCE_MANIFEST.json` es la fuente de verdad de los SHA-256. Solo contiene
archivos **versionados** (`verify_sources.py` lo comprueba).

## Archivos y papel

| Archivo | Papel |
|---|---|
| `apps/web/public/pet/pip-baby-v9-rig.glb` | **GLB principal de runtime** (`?v=1`, 4.442.836 B, 46.962 tris). |
| `apps/web/public/pet/pip-baby-v9-lod.glb` | **GLB LOD móvil** (`?v=1`, 3.083.236 B, 23.649 tris). |
| `sources/pip_baby_v9_character.blend` | **Fuente única de verdad V9** (`pip_anim_version = 9.0`, `pip_body_v9 = continuous`, `pip_ears = v5-rounded`). |
| `sources/pip_baby_v5_base.blend` | Base histórica sin clips; no la usa el build. |
| `sources/textures/plush_fuzz_normal.jpg` | Normal map tileable 512×512 de peluche. |
| `author_v9.py` | Reautoría V8 → V9: cuerpo continuo `PipV9_Body` con cuello, UV/pesos, rig de 53 joints y texturas de bufanda a 512 px. |
| `build_glb.py` | Build canónico main + LOD: clips faciales, poda de canales en rest pose, eliminación de referencias muertas, deduplicación de accessors/samplers y compactado. |
| `face_clips.py` | Generador autocontenido de los 23 clips faciales portables. |
| `make_plush_textures.py` | Generador determinista del normal map de peluche. |
| `verify_visual_v9.py` | Contrato visual/estructural: 25 mallas, 53 joints, 30 morphs, 54 clips, silueta con orejas redondeadas V5, materiales y LOD. |
| `verify_sources.py` | Comprueba que las fuentes y GLB publicados coinciden con el manifiesto. |
| `qa_v9.py` | QA de los 31 clips en Blender: contacto por apoyo en la malla única, penetración, bucles, pasos y sueño. |

## Regenerar

```bash
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v9/author_v9.py -- \
  --in art/mascot-design/pip-baby-v8/sources/pip_baby_v8_character.blend \
  --decimate 1.0 --out art/mascot-design/pip-baby-v9/sources/pip_baby_v9_character.blend
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v9/build_glb.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v9/build_glb.py -- --lod
python3 art/mascot-design/pip-baby-v9/verify_glb_v9.py
python3 art/mascot-design/pip-baby-v9/verify_glb_v9.py apps/web/public/pet/pip-baby-v9-lod.glb
python3 art/mascot-design/pip-baby-v9/verify_visual_v9.py
python3 art/mascot-design/pip-baby-v9/verify_sources.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v9/qa_v9.py
```

## Procedencia

1. **V8 (`pip-v8-final` + revisión de orejas V5):** materiales unificados,
   orejas redondeadas V5, LOD de cara/orejas y contrato visual.
2. **V9 (`author_v9.py`):**
   - torso + 4 patas → `PipV9_Body` continuo (5.930 vértices, 5.928 quads,
     11.856 tris) con cuello real, UV box, pesos ≤4 y plantas asentadas;
   - rig 50 → **53 joints** (`jaw`, `tongue_01`, `tongue_02`), sin cambiar los
     nombres usados por el runtime;
   - orejas V5 exactas conservadas;
   - texturas de bufanda 1024 → 512 px;
   - QA adaptado a malla única: 31/31 clips OK.
3. **Build V9:** 106 canales en rest pose eliminados, accessors/bufferViews sin
   referencias retirados, accessors/samplers deduplicados. Main **46.962 tris /
   4.442.836 B**, LOD **23.649 tris / 3.083.236 B** (50,4 %), mismos 53 joints,
   30 morphs por malla, 54 clips y 6 imágenes.
