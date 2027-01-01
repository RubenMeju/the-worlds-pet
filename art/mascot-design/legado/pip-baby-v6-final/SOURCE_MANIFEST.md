# Fuentes del activo Pip V6

`SOURCE_MANIFEST.json` es la fuente de verdad de los SHA-256. Solo contiene
archivos **versionados** (lo comprueba `verify_sources.py`): un clon limpio
puede regenerar el GLB y verificar el activo sin copias locales ignoradas.

## Archivos y papel

| Archivo | Papel |
|---|---|
| `apps/web/public/pet/pip-baby-v6-rig.glb` | **Único GLB de runtime** (V6, `?v=1`, 4.887.960 B). |
| `sources/pip_baby_v6_character.blend` | **Fuente única de verdad V6**: geometría, orejas nuevas, rig de 48 huesos, pesos, morphs, materiales, texturas empaquetadas y 31 clips (`pip_anim_version = 6.0`). |
| `sources/pip_baby_v5_base.blend` | Base de autoría histórica sin clips; no la usa el build. |
| `author_v6.py` | Pasada V6 de una sola vez sobre la fuente V5.1 (arte, orejas, rig, materiales, unión de mallas). |
| `build_glb.py` | Exportación canónica `.blend` → GLB + 16 `face_*` + 7 `viseme_*` + compactado de `bufferViews`. |
| `face_clips.py` | Generador autocontenido de clips faciales portables (espejo de `GESTURES`; `sleep.droop = 0.72`). |

## Cómo regenerar el GLB final

Requisitos: Blender 5.3 (Flatpak `org.blender.Blender` o binario `blender`).

```bash
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v6/build_glb.py
python3 art/mascot-design/pip-baby-v6/verify_glb_v6.py
python3 art/mascot-design/pip-baby-v6/verify_sources.py
```

El build escribe directamente en `apps/web/public/pet/pip-baby-v6-rig.glb`, es
determinista (mismo SHA-256 en dos ejecuciones) y no guarda cambios en el
`.blend`.

## QA adicional

```bash
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v6/qa_v6.py
python3 art/mascot-design/pip-baby-v6/glb_pose_report.py
```

- `qa_v6.py`: contacto por pata, penetración, bucles, pasos, despegue de
  marcha/trote, pata levantada en `think_paw`/`greet_wave`, rangos mínimos de
  gesto y pose de dormir; escribe `qa/qa_v6_report.json`.
- `verify_glb_v6.py`: contrato completo del GLB V6 (≤5,5 MB, 31 mallas,
  30 morphs, 48 joints, 54 animaciones, duraciones/bucles, pose de sueño,
  pesos, ausencia de ControlRig/twist, manifiesto).

## Procedencia

1. V5.1 (`pip-v5.1-final`): fuente canónica con las 31 acciones mejoradas y el
   GLB `89136f…` (`?v=9`). Se conserva en
   `art/mascot-design/legado/pip-baby-v5-final/` y en el tag.
2. V6 (`pip-v6-final`): `author_v6.py` transformó la fuente V5.1 en
   `sources/pip_baby_v6_character.blend`; `build_glb.py` generó el GLB
   `a3c7df…` (`?v=1`):
   - **Arte:** orejas nuevas erguidas/puntiagudas (792 tris cada una, parche
     interno limpio, `perk`/`droop`), cabeza +6 %, ojos +12 % solidarios con
     párpados/brillos, cejas/nariz/boca algo mayores, copete 1,55×, cola
     +16/12/22 % (elevada 2 cm), bufanda de una vuelta, paleta más clara y
     materiales de peluche (roughness 0,90–0,92, sheen 0,92), backface culling
     en 16 de 19 materiales.
   - **Rig:** 4 huesos twist inertes eliminados (y sus f-curves) +
     `PipV5_ControlRig` retirado del `.blend`; 52 → 48 joints.
   - **Optimización:** 37 → 31 mallas, 39 → 34 primitivas, 54.938 → 46.470
     triángulos, 19 → 3 materiales a doble cara, 5.138 → 4.766 canales,
     5.425.236 → 4.887.960 bytes.
   - **Clips:** los 31 corporales V5.1 y los 23 faciales portables se
     conservan (54 animaciones); solo cambia `sleep.droop` 0,3 → 0,72 y se
     actualizan los clips `face_sleep`/`viseme_*` portables.
3. Historial anterior (V4, V1–V3, `animation-reference`, V5 final y V5.1) en
   `art/mascot-design/legado/` y tags `pip-v4-legado`, `pip-v5-final`,
   `pip-v5.1-final`.
