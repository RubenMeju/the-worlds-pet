# Legado de la mascota — NO USAR EN RUNTIME, BUILD NI CI

Esta carpeta conserva **solo documentación, scripts e informes históricos**.
Nada de aquí construye el activo final ni se sirve en la web. El activo vigente
está en [`../pip-baby-v7/`](../pip-baby-v7/).

## Contenido

| Ruta | Qué es | Estado |
|---|---|---|
| `pip-baby-v6-final/` | V6: orejas erguidas, ojos grandes, cola/bufanda, peluche base, 48 huesos, 31 mallas y GLB 4,89 MB. | **Legado** (sustituido por V7) |
| `pip-baby-v5-final/` | V5 final + V5.1 (fuente canónica V5.1, `author_v51.py`, QA e informes). | **Legado** |
| `pip-baby-v5-historico/` | Worklog del plan maestro, informes FASE13–16, `candidate_validation.json`, scripts de autoría inicial y `pip_baby_v5_character.blend` de Fase 16. | **Histórico** |
| `pip-baby-v4/` | Última versión V4: scripts, informes, manifiesto, `verify_glb.py` histórico y texturas JPG de origen. | **Legado** |
| `versiones-anteriores/pip-baby-v1..v3/` | Blockouts y sus evaluaciones. | **Legado** |
| `animation-reference/` | Notas de los experimentos `round-02`/`round-03` de crecimiento. | **Referencia histórica** |
| `CHARACTER_DESIGN_PLAN.md` | Plan de diseño de la etapa V4 (30 dic 2026). | **Histórico** |

## Binarios históricos (no están en el HEAD)

Para que el clon sea ligero, los binarios grandes de versiones anteriores no se
versionan en el árbol actual. Se recuperan de los tags:

- `pip-v6-final`: GLB V6 (`pip-baby-v6-rig.glb?v=1`, avatar V6 y carpeta
  `pip-baby-v6/` activa).
- `pip-v5.1-final`: GLB V5.1 (`pip-baby-v5-rig.glb?v=9`), avatar V5 y
  `pip-baby-v5/`.
- `pip-v5-final`: GLB V5 final (`fbdc0a…`, `?v=8`).
- `pip-v4-legado`: V4, V1–V3, `worldpet_growth.blend` y GLB V4.
- `pip-v5-final-base`: estado previo a la integración final de V5.

```bash
git ls-tree -r --name-only pip-v6-final art/mascot-design apps/web/public/pet
git show pip-v6-final:apps/web/public/pet/pip-baby-v6-rig.glb > /tmp/pip-baby-v6-rig.glb
```

En el equipo pueden existir además copias locales fuera del repo en
`../../../la-mascota-del-mundo-archivo-local/`. No son necesarias para
construir ni verificar el activo final.

## Por qué se separó

- V6 y anteriores ya no los usa el runtime; mantenerlos en `public/` o en CI
  hacía creer que seguían activos.
- La carpeta activa `../pip-baby-v7/` contiene solo lo que reproduce el GLB
  final y su LOD móvil.
