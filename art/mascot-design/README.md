# Diseño de la mascota (Pip / Meli)

El **único activo vigente** es **Pip V6**: versión final con orejas erguidas
puntiagudas, ojos más grandes, cola/pluma, bufanda de una vuelta, materiales de
peluche, 48 huesos, 31 mallas y 54 animaciones (31 corporales + 23 faciales
portables). Todo lo anterior está separado en `legado/` y no lo usa el runtime
ni el build.

## Mapa rápido

| Ruta | Estado | Qué es |
|---|---|---|
| `pip-baby-v6/` | **FINAL — usar** | Fuentes canónicas V6, `author_v6.py`, build reproducible, QA y manifiesto. Ver [`pip-baby-v6/README.md`](pip-baby-v6/README.md). |
| `legado/` | **HISTÓRICO — no usar** | V5.1/V5 final, V4, V1–V3, `animation-reference`, informes y scripts históricos. Ver [`legado/README.md`](legado/README.md). |
| `../../apps/web/public/pet/pip-baby-v6-rig.glb` | **FINAL — runtime** | Único GLB servido por la web (`?v=1`). |
| `../../apps/web/public/pet/pip-poster.*` y `avatars/pip-v6.png` | **FINAL — arte 2D** | Póster y avatar regenerados desde el V6 final. |
| `../../docs/architecture/pet-gestures.md` | **FINAL — contrato** | Contrato vigente de gestos, clips, runtime y ficha V6. |
| `../../docs/archivo/pet-gestures-v4.md` | **HISTÓRICO** | Contrato y bitácora V4 congelados. |

## Regla de oro

Solo `pip-baby-v6/` construye el activo. `legado/` es solo consulta: no se
importa desde el build, no se valida en CI y no se sirve en `apps/web/public/`.

## Cómo regenerar y verificar el activo final

```bash
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v6/build_glb.py
python3 art/mascot-design/pip-baby-v6/verify_glb_v6.py
python3 art/mascot-design/pip-baby-v6/verify_sources.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v6/qa_v6.py
```

## Historial de versiones

- **V6** (`pip-v6-final`): arte/anatomía final (orejas, ojos, cola, bufanda,
  peluche), limpieza de rig (48 huesos, sin twist ni ControlRig) y optimización
  (31 mallas, 34 primitivas, 4,89 MB). Activo actual.
- **V5.1** (`pip-v5.1-final`): pasada de contacto/expresividad/gestos y
  zancada sincronizada sobre V5 final. Archivado en
  `legado/pip-baby-v5-final/` y recuperable del tag.
- **V5 final** (`pip-v5-final`): integración reproducible y separación inicial
  del legado. Archivado en `legado/pip-baby-v5-final/`.
- **V4 y anteriores**: legado en `legado/pip-baby-v4/`,
  `legado/versiones-anteriores/` y `legado/animation-reference/`.
