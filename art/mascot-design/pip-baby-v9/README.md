# Pip V9 — cuerpo continuo, rig profesional y exportación optimizada

Activo actual servido por la web:
`apps/web/public/pet/pip-baby-v9-rig.glb` (`?v=1`) + LOD móvil
`pip-baby-v9-lod.glb` (`?v=1`). V8 se conserva como referencia histórica.

## Ficha

| Dato | V9 main | V9 LOD móvil |
|---|---|---|
| Archivo | `pip-baby-v9-rig.glb?v=1` | `pip-baby-v9-lod.glb?v=1` |
| SHA-256 | `09463155967ee2207760864c11805061011987de18ce179dbb19fb76e1531653` | `beea68029ba77af92ce6f2a4032c2d2ad8ac6c554769e0dd85b165fe61b20547` |
| Tamaño | **4.442.836 B** | **3.083.236 B** |
| Triángulos | **46.962** | **23.649** (50,4 %) |
| Mallas / primitivas | 25 / 28 | 25 / 28 |
| Esqueleto | **53 joints** (52 deformantes + `root`) | 53 |
| Morphs | 30 canónicos | 30 (mismos por malla) |
| Animaciones | 54 (31 corporales + 16 `face_*` + 7 `viseme_*`) | 54 |
| Materiales / imágenes | 18 bloques (17 nombres) / 6 imágenes | igual |
| JSON + accesorios | 1.483 accessors / 1.510 bufferViews | igual |

## Qué cambia respecto a V8

1. **Cuerpo continuo `PipV9_Body`.** Sustituye torso + cuatro patas
   independientes por una única superficie continua de **5.930 vértices, 5.928
   caras, 100 % quads y 11.856 tris**. El voxel remesh elimina solapes entre
   piezas y el suavizado conserva la estética plush. Incluye un cuello real
   bajo la bufanda, UV box para el normal map de peluche y plantas asentadas al
   suelo. Los pesos se transfieren desde las mallas originales por vértice
   fuente más cercano: 100 % de vértices cubiertos, ≤4 influencias y suma 1,0.
2. **Rig V9 de 53 joints.** Conserva todos los nombres de huesos del runtime y
   añade `jaw`, `tongue_01` y `tongue_02`, con pesos de boca/labio/lengua
   preparados para autoría. Los 30 morphs canónicos y los 31 clips corporales
   se mantienen sin cambios de contrato.
3. **Orejas redondeadas V5 conservadas.** Se mantiene exactamente la malla
   original elegida en V8 (2.187 vértices / 4.370 tris por oreja), con sus
   morphs `perk`/`droop` y materiales `PlushBody` + `EarInner`.
4. **Animaciones y contacto.** Los 31 clips originales se conservan para no
   romper la compensación de hombros/patas; `qa_v9.py` se adapta a la malla
   única midiendo cada apoyo por sus grupos de huesos: **31/31 clips OK**.
5. **Exportación optimizada sin cambiar poses.** `build_glb.py`:
   - poda solo canales que permanecen en el rest pose en los 31 clips
     (**106 canales**);
   - elimina accessors sin referencias, bufferViews sin uso y duplicados;
   - deduplica accessors y samplers idénticos;
   - compacta JSON a ~462 KB (antes ~1,0 MB) y reduce el GLB principal de
     5,54 MB a **4,44 MB**; LOD a **3,08 MB**.
6. **Texturas de bufanda optimizadas.** `scarf_normal.jpg` y
   `scarf_albedo.jpg` pasan de 1024 a 512 px dentro de la fuente V9, reduciendo
   imágenes sin pérdida visible en runtime.
7. **LOD móvil.** Decima cuerpo (0,45), cara, orejas y accesorios con
   transferencia de morphs: **23.649 tris (50,4 %)**, mismos 53 joints, 30
   morphs por malla y 54 clips.

## Runtime

- `PIP_V9` / `PIP_V9_RIG_MORPHS`, `id: "pip-v9"`.
- `url: /pet/pip-baby-v9-rig.glb?v=1`,
  `lodUrl: /pet/pip-baby-v9-lod.glb?v=1`,
  `avatar: /pet/avatars/pip-v9.png?v=1`.
- Póster `pip-poster.png/.webp` (`?v=7`) y avatar `avatars/pip-v9.png`
  regenerados desde la fuente V9.
- `shouldUseLod()` elige el LOD con `saveData`/`deviceMemory <= 2 GB`, o
  forzando `?lod=1`/`?lod=0`.

## Regenerar y verificar

```bash
# Reautoría V9 desde la fuente V8 (idempotente por marca pip_body_v9)
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v9/author_v9.py -- \
  --in art/mascot-design/pip-baby-v8/sources/pip_baby_v8_character.blend \
  --decimate 1.0 --out art/mascot-design/pip-baby-v9/sources/pip_baby_v9_character.blend

python3 art/mascot-design/pip-baby-v9/make_plush_textures.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v9/build_glb.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v9/build_glb.py -- --lod
python3 art/mascot-design/pip-baby-v9/verify_glb_v9.py
python3 art/mascot-design/pip-baby-v9/verify_glb_v9.py apps/web/public/pet/pip-baby-v9-lod.glb
python3 art/mascot-design/pip-baby-v9/verify_visual_v9.py
python3 art/mascot-design/pip-baby-v9/verify_sources.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v9/qa_v9.py
```

`author_v9.py` se niega a reaplicarse si el `.blend` ya tiene
`pip_body_v9 = continuous`. Cualquier cambio del `.blend`, build o GLB exige
actualizar `SOURCE_MANIFEST.json` y subir el `?v=` del runtime cuando toque el
GLB.

## QA

- `verify_glb_v9.py`: `valid: true` en main y LOD (25 mallas, **53 joints**,
  30 morphs, 54 animaciones, 16 `face_*`).
- `verify_visual_v9.py`: `VISUAL_CONTRACT_OK` (silueta con orejas V5
  redondeadas, proporciones cabeza/cuerpo, materiales, LOD y morphs).
- `qa_v9.py`: **31/31 clips OK**, con contacto por apoyo en la malla continua.
- Runtime: tests web, `tsc --noEmit`, build y `qa:budget`.
