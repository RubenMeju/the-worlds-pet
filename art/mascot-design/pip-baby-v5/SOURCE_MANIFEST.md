# Fuentes del activo Pip V5.1 (V5 final + pasada de animación)

`SOURCE_MANIFEST.json` es la fuente de verdad de los SHA-256. Solo contiene
archivos **versionados** (lo comprueba `verify_sources.py`): un clon limpio
puede regenerar el GLB y verificar el activo sin copias locales ignoradas.

## Archivos y papel

| Archivo | Papel |
|---|---|
| `apps/web/public/pet/pip-baby-v5-rig.glb` | **Único GLB de runtime** (V5.1, `?v=9`, 5.425.236 B). |
| `sources/pip_baby_v5_character.blend` | **Fuente única de verdad**: geometría, rig, pesos, morphs, materiales empaquetados y los 31 clips corporales V5.1 a 30 fps (`pip_anim_version = 5.1`). |
| `sources/pip_baby_v5_base.blend` | Base de autoría histórica de V5 (sin clips); referencia de procedencia, no la usa el build final. |
| `author_v51.py` | Pasada V5.1 de una sola vez sobre la fuente V5: contacto por pata, respiración/vida, `think_paw` real, nuzzle/comida/escucha/habla y zancada real en marcha/trote. |
| `build_glb.py` | Exportación canónica `.blend` → GLB + 16 `face_*` + 7 `viseme_*` + compactado de `bufferViews`. |
| `face_clips.py` | Generador autocontenido de clips faciales portables (extraído de V4; espejo de `GESTURES`). |
| `sync_from_glb.py` | Herramienta de procedencia usada una vez para sustituir las 31 acciones del máster por las del GLB golden `607eb5…`. |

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

- `qa_v5.py`: contacto por pata, penetración, bucles, pasos, despegue de
  marcha/trote, pata levantada en `think_paw`/`greet_wave` y rangos mínimos de
  gesto sobre el `.blend` canónico; escribe `qa/qa_v5_report.json`.
- `glb_pose_report.py`: informe de la pose de dormir directamente sobre el GLB.
- `verify_glb_v5.py`: contrato completo del GLB (presupuesto ≤ 5,5 MB, 37
  mallas, 30 morphs, 52 joints, 54 animaciones, duraciones/bucles, pose de
  sueño, pesos, manifiesto).

## Procedencia

1. V5 final (`pip-v5-final`): el GLB público `?v=7` (`607eb5…`) era un híbrido.
   `sync_from_glb.py` importó sus 31 acciones corporales en el máster con la
   geometría/pesos finales y `build_glb.py` regeneró el GLB `fbdc0a…` (`?v=8`).
2. V5.1 (`pip-v5.1-final`): `author_v51.py` aplicó sobre la fuente V5 las capas
   de contacto y expresividad; `build_glb.py` (con normalización de fin de NLA
   y compactado de `bufferViews`) generó el GLB `89136f…` (`?v=9`).
   - Clips faciales/visemas: diferencia máxima de pesos **0** respecto al golden.
   - `think_paw`: la pata delantera derecha llega a 28,6 cm y las otras tres
     quedan a 2 mm del suelo.
   - Marcha/trote: patas en apoyo a ≤3 mm y despegue 8,5/6,5 cm (paso) y
     10,0/7,5 cm (trote); zancada real de 0,164 m y 0,151 m por paso.
3. La historia anterior (V4, V1–V3, exploratory growth, máster y copias `pre_*`)
   está en `art/mascot-design/legado/` y en el tag `pip-v4-legado`.
