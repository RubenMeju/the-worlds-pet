# Fuentes del activo Pip V8

`SOURCE_MANIFEST.json` es la fuente de verdad de los SHA-256. Solo contiene
archivos **versionados** (`verify_sources.py` lo comprueba).

## Archivos y papel

| Archivo | Papel |
|---|---|
| `apps/web/public/pet/pip-baby-v8-rig.glb` | **GLB principal de runtime** (V8 con orejas V5, `?v=2`, 5.742.152 B, 54.106 tris). |
| `apps/web/public/pet/pip-baby-v8-lod.glb` | **GLB LOD móvil** (V8, `?v=2`, 4.235.712 B, 26.415 tris). |
| `sources/pip_baby_v8_character.blend` | **Fuente única de verdad V8** (`pip_anim_version = 8.0`, `pip_ears = v5-rounded`): V7 con `EarOuter` unificado en `PlushBody` y orejas redondeadas originales de V5. |
| `sources/pip_baby_v5_base.blend` | Base de autoría histórica sin clips; no la usa el build. |
| `sources/textures/plush_fuzz_normal.jpg` | Normal map tileable 512×512 de peluche (generado por `make_plush_textures.py`). |
| `author_v8.py` | Pasada V8 de una sola vez sobre la fuente V7 (unificación de material). |
| `restore_v5_ears.py` | Revisión vigente: importa las orejas redondeadas de V5, restaura huesos `ear_*` y conserva UV/pesos/morphs y materiales V8. |
| `make_plush_textures.py` | Generador determinista de la textura de peluche. |
| `build_glb.py` | Exportación canónica `.blend` → GLB + 23 clips faciales + compactado; `--lod` genera el LOD móvil con decimación de cuerpo, **cara y orejas** con transferencia de shape keys. |
| `face_clips.py` | Generador autocontenido de clips faciales portables. |
| `verify_visual_v8.py` | Contrato visual/estructural automático (silueta con orejas redondeadas V5, peluche, materiales, LOD y morphs) apto para CI. |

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
     bloques (17 nombres únicos).
   - **LOD:** decimación de mallas con shape keys con transferencia de deltas
     por los 3 vértices originales más cercanos.
   - **CI:** `verify_visual_v8.py` añadido a `asset-qa`.
3. **Revisión V8 vigente (orejas V5 redondeadas):** `restore_v5_ears.py`
   recupera las mallas originales de V5 desde
   `art/mascot-design/legado/pip-baby-v5-final/sources/pip_baby_v5_character.blend`
   (2.187 vértices / 4.370 tris por oreja, 0,487 × 0,445 m), restaura los
   huesos `ear_L/R_1/2` a la posición y roll de V5 y mantiene los materiales
   V8 (`PlushBody` exterior, `EarInner` interior). El LOD móvil decima también
   las orejas (ratio 0,55): 1.203 vértices / 2.402 tris por oreja. Resultado:
   main **54.106 tris / 5.742.152 B** (límite ≤ 6,0 MB), LOD **26.415 tris /
   4.235.712 B** (48,8 %); mismos 50 joints, 30 morphs por malla, 54 clips y
   6 imágenes.
4. Historial anterior (V7, V6, V5.1, V5, V4, V1–V3) en
   `art/mascot-design/legado/` y tags `pip-v7-final`, `pip-v6-final`,
   `pip-v5.1-final`, `pip-v5-final`, `pip-v4-legado`.
