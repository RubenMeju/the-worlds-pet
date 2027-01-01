# Pip V7 — activo final vigente (peluche, mejillas, brillos y LOD)

Único activo servido por la web:
`apps/web/public/pet/pip-baby-v7-rig.glb` (`?v=1`) + LOD móvil
`pip-baby-v7-lod.glb` (`?v=1`). Esta carpeta es autocontenida.

## Ficha

| Dato | V7 main | V7 LOD móvil | V6 (referencia) |
|---|---|---|---|
| Archivo | `pip-baby-v7-rig.glb?v=1` | `pip-baby-v7-lod.glb?v=1` | `pip-baby-v6-rig.glb?v=1` |
| SHA-256 | `ac9230680cb2747ae7381502a62ab69c592581eade4995415c80e78214223ffc` | `00fa697a5ab9cea8966618d17ee25152833b69938a81f32029f15416301c0285` | `a3c7df0f…` |
| Tamaño | **5.317.012 B** | **4.826.876 B** | 4.887.960 B |
| Triángulos | **46.950** | **32.702** | 46.470 |
| Mallas / primitivas | 29 / 32 | 29 / 32 | 31 / 34 |
| Esqueleto | **50 joints** (49 deformantes + `root`) | igual | 48 |
| Morphs | 30 canónicos | 30 | 30 |
| Animaciones | 54 (31 + 16 `face_*` + 7 visemas) | igual | 54 |
| Imágenes embebidas | **6** (+ normal de peluche) | 6 | 5 |
| Canales de animación | 4.904 | 4.904 | 4.766 |

## Qué añade V7 sobre V6

`author_v7.py` transforma la fuente V6 (`pip_anim_version: 6.0 → 7.0`) sin
cambiar clips ni morphs canónicos:

1. **Peluche con normal map real:** `make_plush_textures.py` genera
   `sources/textures/plush_fuzz_normal.jpg` (512×512, tileable, 205 KB:
   fibras verticales + motas + ondulación periódica). Se aplica a
   `PlushBody` (0,34), `PlushTail` (0,38), `EarOuter` (0,22) y `Head` (0,16)
   con UV box (7 tiles/m) en las mallas que no tenían UV; cejas/párpados se
   dejan lisos para no endurecer la expresión.
2. **Mechones de mejilla + huesos:** `PipV4_CheekTufts` (6 lóbulos suaves,
   252 vértices / 480 tris, material `PlushTail`) con dos huesos nuevos
   `cheek_L` y `cheek_R` (hijos de `head`, 49 deformantes en total). El
   runtime les aplica una secundaria suave derivada de los muelles de oreja
   (`applyBoneAdd("cheek_L/R", ...)`).
3. **Brillos unificados:** los 4 objetos `GlintMain/Small L/R` se fusionan en
   `PipV4_Glints` (192 v / 368 tris, 1 material emisivo, 10 morphs en vez de
   40 targets repartidos en 4 mallas). Se elimina `PipV4_Mat_GlintSmall`.
4. **LOD móvil:** `build_glb.py --lod` decima solo mallas sin shape keys
   (torso 0,40; patas 0,45; cola 0,50; bufanda 0,55; copete/antena 0,60; orbe
   0,50) → **32.702 tris** (−30 %), mismo rig, morphs, clips y texturas.
   El runtime elige el LOD con `shouldUseLod()`: `?lod=1` fuerza, `?lod=0`
   desactiva; automático con `navigator.connection.saveData` o
   `deviceMemory <= 2 GB`.

## Runtime

- `PIP_V7` / `PIP_V7_RIG_MORPHS`, `id: "pip-v7"`.
- `url: /pet/pip-baby-v7-rig.glb?v=1`,
  `lodUrl: /pet/pip-baby-v7-lod.glb?v=1`,
  `avatar: /pet/avatars/pip-v7.png?v=1`.
- Póster regenerado con render V7 (`?v=4`); retirados de `public/pet` el GLB
  y avatar V6.
- Secundaria de mejillas en `PetCanvas3D.tsx`.

## Estructura

```text
pip-baby-v7/
├── README.md
├── author_v7.py              # pasada V7 sobre la fuente V6
├── make_plush_textures.py    # genera el normal map tileable de peluche
├── build_glb.py              # build normal y --lod (LOD móvil)
├── face_clips.py             # 23 clips faciales portables
├── qa_v7.py                  # QA de contacto/gestos/pose de dormir
├── glb_pose_report.py
├── verify_glb_v7.py          # contrato V7 (50 joints, 29 mallas, 54 clips…)
├── verify_sources.py
├── SOURCE_MANIFEST.json/.md
├── sources/
│   ├── pip_baby_v7_character.blend   # FUENTE ÚNICA V7
│   ├── pip_baby_v5_base.blend        # base histórica sin clips
│   └── textures/plush_fuzz_normal.jpg
└── qa/qa_v7_report.json
```

## Regenerar y verificar

```bash
python3 art/mascot-design/pip-baby-v7/make_plush_textures.py   # solo si se rehace la textura
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v7/build_glb.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v7/build_glb.py -- --lod
python3 art/mascot-design/pip-baby-v7/verify_glb_v7.py
python3 art/mascot-design/pip-baby-v7/verify_glb_v7.py apps/web/public/pet/pip-baby-v7-lod.glb
python3 art/mascot-design/pip-baby-v7/verify_sources.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v7/qa_v7.py
```

`author_v7.py` se niega a reaplicarse si el `.blend` ya es `7.0`. Para rehacer
V7 desde cero: partir de `git show pip-v6-final:art/mascot-design/pip-baby-v6/sources/pip_baby_v6_character.blend`
y ejecutar `author_v7.py -- --in /tmp/v6.blend --out sources/pip_baby_v7_character.blend`.

## QA

- `verify_glb_v7.py`: `valid: true` para main y LOD (80 nodos, 29 mallas,
  30 morphs, 50 joints, 54 animaciones, 16 `face_*`, pose de sueño con
  contacto cabeza-patás 3,2 mm).
- `qa_v7.py`: 31/31 clips OK.
- Runtime: 235 tests, `tsc --noEmit`, build, `qa:budget`; `GLTFLoader` parsea
  main y LOD.
- Build determinista para main y LOD; clon limpio reproduce los mismos SHA-256.
