# Pip V5 final — activo vigente

Único activo de la mascota (runtime: `apps/web/public/pet/pip-baby-v5-rig.glb`,
`?v=8`). Esta carpeta es autocontenida: no importa nada de `legado/`.

## Ficha del activo

| Dato | Valor |
|---|---|
| GLB público | `apps/web/public/pet/pip-baby-v5-rig.glb` |
| SHA-256 | `fbdc0a07c64c2badb32c83269d7593cd53d3520524782e24de5e93021ef8474b` |
| Tamaño | 5.411.028 bytes (presupuesto ≤ 5.500.000) |
| Mallas / vértices / triángulos | 37 / 27.589 / 54.938 |
| Esqueleto | 52 joints (47 deformantes + `root` + 4 twist inertes) |
| Morphs | 30 canónicos (153 shape keys no-Basis en el `.blend`) |
| Animaciones | 54 = 31 corporales + 16 `face_*` + 7 `viseme_*` |
| Materiales / texturas | 19 / 5 imágenes embebidas |
| FPS de autoría | 30 |
| Pose de dormir | 3/4, cabeza sobre las patas; contactos verificados en el GLB |

## Estructura

```text
pip-baby-v5/
├── README.md                     # este archivo
├── build_glb.py                  # build canónico .blend -> GLB (+ clips faciales)
├── face_clips.py                 # generador autocontenido de face_*/viseme_*
├── sync_from_glb.py              # herramienta de procedencia (una vez)
├── qa_v5.py                      # QA de contacto/bucles/pasos en el .blend canónico
├── glb_pose_report.py            # informe de la pose de dormir sobre el GLB
├── verify_glb_v5.py              # contrato completo del GLB
├── verify_sources.py             # hashes + archivos versionados del manifiesto
├── SOURCE_MANIFEST.json/.md      # hashes, papeles y cómo regenerar
├── sources/
│   ├── pip_baby_v5_character.blend   # FUENTE ÚNICA (geometría, rig, 31 clips)
│   └── pip_baby_v5_base.blend        # base de autoría sin clips (referencia)
└── qa/qa_v5_report.json          # último QA (31/31 clips OK)
```

## Regenerar el GLB final

Requisitos: Blender 5.3 (Flatpak `org.blender.Blender` o binario `blender`).

```bash
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v5/build_glb.py
python3 art/mascot-design/pip-baby-v5/verify_glb_v5.py
python3 art/mascot-design/pip-baby-v5/verify_sources.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v5/qa_v5.py
```

- El build escribe directamente en `apps/web/public/pet/pip-baby-v5-rig.glb` y
  es determinista (mismo SHA-256 en dos ejecuciones).
- Para una salida de prueba: `... build_glb.py -- --out /tmp/pip-v5-test.glb`.
- Si se toca el `.blend` canónico, hay que actualizar su hash en
  `SOURCE_MANIFEST.json`; si cambia el GLB, también `?v=` en
  `apps/web/src/pet3d/expressions.ts` y los tests de contrato.

## Procedencia y relación con el golden

El GLB publicado hasta la integración (`607eb5…`, `?v=7`) era un híbrido entre
el GLB de Fase 16 y tres clips enriquecidos a mano. Para que exista una fuente
única reproducible:

1. Se partió del máster con la geometría/pesos finales (orejas limpias, pesos
   de dedos corregidos).
2. `sync_from_glb.py` importó las 31 acciones corporales del golden a 30 fps,
   eliminó las acciones antiguas y dejó los morphs a cero: nació
   `sources/pip_baby_v5_character.blend`.
3. `build_glb.py` exporta ese `.blend` y añade los 23 clips faciales portables
   desde los presets de `face_clips.py`.
4. Verificación frente al golden: clips faciales/visemas con diferencia máxima
   de pesos **0**; clips corporales con **p95 < 1 mm** (media ≈ 0,17 mm); pose
   de sueño con los mismos contactos. El GLB final cambia de SHA-256
   (`fbdc0a…`) y sube a `?v=8`.

## QA de la integración final

- `verify_glb_v5.py`: `valid: true` (37 mallas, 30 morphs, 52 joints, 54
  animaciones, 16 `face_*`, presupuesto y pose de sueño).
- `qa_v5.py` sobre el `.blend` canónico: 31/31 clips OK; informe en
  `qa/qa_v5_report.json`.
- `verify_sources.py`: hashes OK y solo archivos versionados.
- Runtime: tests `pet3d` + frontend en verde, `tsc --noEmit` limpio; incluye
  regresión de `lieRestPhase` (la secuencia `lie_rest` del idle muestra cara de
  sueño y despertar).

## Qué NO se tocó en esta integración

El contrato de 52 joints, 30 morphs y 54 animaciones se congela tal cual. La
mejora artística (fidelidad a `ejemplo.png`, malla, peluche, orejas/cola) y la
mejora de expresividad corporal (despegue de patas, `think_paw`, etc.) quedan
para una versión posterior V6. Los informes históricos que originaron V5 están
en `../legado/pip-baby-v5-historico/`.
