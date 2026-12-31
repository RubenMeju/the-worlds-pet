# Fuentes del activo Pip V4 / Meli

Los binarios de autoría viven versionados en este directorio desde la Fase 8
de la auditoría. El runtime consume solo la copia pública
`apps/web/public/pet/pip-baby-v4-rig.glb`.

## Archivos versionados

| Archivo | Papel |
|---|---|
| `pip_baby_v4.blend` | Escena base del personaje (geometría, materiales y texturas empaquetadas). |
| `pip_baby_v4_rig.blend` | Copia de trabajo con el rig facial inicial; entrada de `build_pip_v4_character.py`. |
| `pip_baby_v4_character.blend` | Resultado final de rigging, morphs y clips; fuente de la exportación GLB. |
| `apps/web/public/pet/pip-baby-v4-rig.glb` | GLB de runtime. |

Los `.blend1`, `_backups/` y `renders/` siguen ignorados en Git.

## Orden reproducible

1. `make_textures_v4.py` → texturas PNG/JPG maestras en `textures/`.
2. `add_pip_baby_v4_rig.py` sobre `pip_baby_v4.blend` → `pip_baby_v4_rig.blend`.
3. `build_pip_v4_character.py` sobre `pip_baby_v4_rig.blend` → `pip_baby_v4_character.blend` + `pip_baby_v4_rig.glb` (incluye `f8_fix_ground_penetration` y `f8_fix_arm_contact`).
4. `python3 optimize_fase6.py art/mascot-design/pip-baby-v4/pip_baby_v4_rig.glb` (recompresión JPEG con Pillow del host).
5. Copiar el GLB a `apps/web/public/pet/pip-baby-v4-rig.glb` y subir `?v=` en `apps/web/src/pet3d/expressions.ts` si cambia el contenido.
6. `python3 verify_glb.py ../../apps/web/public/pet/pip-baby-v4-rig.glb`
7. `python3 test_verify_glb.py`
8. `python3 verify_sources.py`

Blender de referencia: **5.3.0** (glTF Blender I/O v5.3.43).

## Integridad

`SOURCE_MANIFEST.json` es la fuente de verdad de los SHA-256. El script
`verify_sources.py` los comprueba en local y en el job `asset-qa` de CI.
Cualquier cambio en un `.blend` o en el GLB debe actualizar el manifiesto y el
cache-busting del runtime en el mismo commit.
