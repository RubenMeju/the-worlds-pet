# Fuentes del activo Pip V7

`SOURCE_MANIFEST.json` es la fuente de verdad de los SHA-256. Solo contiene
archivos **versionados** (`verify_sources.py` lo comprueba).

## Archivos y papel

| Archivo | Papel |
|---|---|
| `apps/web/public/pet/pip-baby-v7-rig.glb` | **GLB principal de runtime** (V7, `?v=1`, 5.317.012 B). |
| `apps/web/public/pet/pip-baby-v7-lod.glb` | **GLB LOD móvil** (V7, `?v=1`, 4.826.876 B, 32.702 tris). |
| `sources/pip_baby_v7_character.blend` | **Fuente única de verdad V7** (`pip_anim_version = 7.0`): V6 + normal map de peluche empaquetado, mejillas con huesos `cheek_L/R` y brillos unificados. |
| `sources/pip_baby_v5_base.blend` | Base de autoría histórica sin clips; no la usa el build. |
| `sources/textures/plush_fuzz_normal.jpg` | Normal map tileable 512×512 de peluche (generado por `make_plush_textures.py`). |
| `author_v7.py` | Pasada V7 de una sola vez sobre la fuente V6. |
| `make_plush_textures.py` | Generador determinista de la textura de peluche. |
| `build_glb.py` | Exportación canónica `.blend` → GLB + 23 clips faciales + compactado; `--lod` genera el GLB móvil. |
| `face_clips.py` | Generador autocontenido de clips faciales portables. |

## Regenerar

```bash
python3 art/mascot-design/pip-baby-v7/make_plush_textures.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v7/build_glb.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v7/build_glb.py -- --lod
python3 art/mascot-design/pip-baby-v7/verify_glb_v7.py
python3 art/mascot-design/pip-baby-v7/verify_glb_v7.py apps/web/public/pet/pip-baby-v7-lod.glb
python3 art/mascot-design/pip-baby-v7/verify_sources.py
```

- `build_glb.py` escribe `pip-baby-v7-rig.glb`; `build_glb.py --lod` escribe
  `pip-baby-v7-lod.glb` decimando solo mallas sin shape keys (torso 0,40; patas
  0,45; cola 0,50; bufanda 0,55; copete/antena 0,60; orbe 0,50).
- Ambos builds son deterministas y no guardan cambios en el `.blend`.

## Procedencia

1. V6 (`pip-v6-final`): arte final, 48 huesos, 31 mallas, 30 morphs, 54 clips.
   Archivado en `art/mascot-design/legado/pip-baby-v6-final/`.
2. V7 (`pip-v7-final`): `author_v7.py` sobre la fuente V6:
   - **Peluche:** normal map tileable aplicado a Body/Tail/EarOuter/Head con
     fuerzas 0,34/0,38/0,22/0,16 y UV box en 8 mallas; cejas/párpados lisos.
   - **Mejillas:** `PipV4_CheekTufts` (252 v / 480 tris) y huesos `cheek_L/R`
     (48 → 50 joints); secundaria en runtime.
   - **Brillos:** 4 mallas/40 targets → `PipV4_Glints` (192 v / 368 tris,
     1 material, 10 morphs); se elimina `PipV4_Mat_GlintSmall`.
   - **LOD:** 46.950 → 32.702 tris (−30 %), mismo contrato de 50 joints,
     30 morphs y 54 animaciones.
   - **Textura:** +205.612 B de normal map; el GLB principal queda en
     5.317.012 B (≤ 5,5 MB) y el LOD en 4.826.876 B.
3. Historial anterior (V6, V5.1, V5, V4, V1–V3) en
   `art/mascot-design/legado/` y tags `pip-v6-final`, `pip-v5.1-final`,
   `pip-v5-final`, `pip-v4-legado`.
