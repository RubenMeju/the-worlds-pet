# Fuentes del activo Pip V5 final

`SOURCE_MANIFEST.json` es la fuente de verdad de los SHA-256. Solo contiene
archivos **versionados** (lo comprueba `verify_sources.py`): un clon limpio
puede regenerar el GLB y verificar el activo sin copias locales ignoradas.

## Archivos y papel

| Archivo | Papel |
|---|---|
| `apps/web/public/pet/pip-baby-v5-rig.glb` | **Único GLB de runtime** (V5 final, `?v=8`). |
| `sources/pip_baby_v5_character.blend` | **Fuente única de verdad**: geometría, rig, pesos, morphs, materiales empaquetados y los 31 clips corporales a 30 fps. |
| `sources/pip_baby_v5_base.blend` | Base de autoría histórica de V5 (sin clips); referencia de procedencia, no la usa el build final. |
| `build_glb.py` | Exportación canónica `.blend` → GLB + 16 `face_*` + 7 `viseme_*`. |
| `face_clips.py` | Generador autocontenido de clips faciales portables (extraído de V4; espejo de `GESTURES`). |
| `sync_from_glb.py` | Herramienta de procedencia usada una vez para sustituir las 31 acciones del máster por las del GLB publicado (golden `607eb5…`). |

## Cómo regenerar el GLB final

Requisitos: Blender 5.3 (Flatpak `org.blender.Blender` o binario `blender`).

```bash
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v5/build_glb.py
python3 art/mascot-design/pip-baby-v5/verify_glb_v5.py
python3 art/mascot-design/pip-baby-v5/verify_sources.py
```

El build escribe directamente en `apps/web/public/pet/pip-baby-v5-rig.glb`, es
determinista (mismo SHA-256 en dos ejecuciones) y no guarda cambios en el
`.blend`. Para probar sin sobrescribir:

```bash
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v5/build_glb.py -- --out /tmp/pip-v5-test.glb
```

## QA adicional

```bash
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v5/qa_v5.py
python3 art/mascot-design/pip-baby-v5/glb_pose_report.py
```

- `qa_v5.py`: contacto, penetración, bucles y pasos de los 31 clips sobre el
  `.blend` canónico; escribe `qa/qa_v5_report.json`.
- `glb_pose_report.py`: informe de la pose de dormir directamente sobre el GLB.
- `verify_glb_v5.py`: contrato completo del GLB (presupuesto ≤ 5,5 MB, 37
  mallas, 30 morphs, 52 joints, 54 animaciones, duraciones/bucles, pose de
  sueño, pesos, manifiesto).

## Procedencia

1. El 31 dic 2026 el GLB público `?v=7` (`607eb5…`) era un híbrido: animaciones
   corporales de un GLB anterior + 3 clips enriquecidos. Se guardó como golden.
2. `sync_from_glb.py` partió del máster con la geometría/pesos finales
   (orejas limpias, pesos de dedos corregidos) y le importó los 31 clips del
   golden a 30 fps, eliminando las acciones antiguas y dejando los morphs a
   cero. Resultado: `sources/pip_baby_v5_character.blend`.
3. `build_glb.py` regenera el GLB desde esa fuente. Frente al golden:
   - clips faciales/visemas: diferencia máxima de pesos 0;
   - 31 clips corporales: p95 < 1 mm, media ≈ 0,17 mm (diferencia por
     interpolación/re-exportación de Blender);
   - pose de sueño verificada: mismos contactos que el golden.
4. La historia anterior (V4, V1–V3, exploratory growth, máster y copias `pre_*`)
   está en `art/mascot-design/legado/` y en el tag `pip-v4-legado`.
