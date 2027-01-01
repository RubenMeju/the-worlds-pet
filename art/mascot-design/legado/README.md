# Legado de la mascota — NO USAR EN RUNTIME, BUILD NI CI

Esta carpeta conserva **solo documentación, scripts e informes históricos**.
Nada de aquí construye el activo final ni se sirve en la web. El activo vigente
está en [`../pip-baby-v6/`](../pip-baby-v6/).

## Contenido

| Ruta | Qué es | Estado |
|---|---|---|
| `pip-baby-v5-final/` | V5 final + V5.1 (fuente canónica V5.1, `author_v51.py`, GLB ignorado, QA e informes). | **Legado** (sustituido por V6) |
| `pip-baby-v5-historico/` | Worklog del plan maestro, informes FASE13–FASE16, `candidate_validation.json`, scripts de autoría inicial (`build_pip_v5_core.py`, `build_pip_v5.py`) y `pip_baby_v5_character.blend` de Fase 16. | **Histórico** |
| `pip-baby-v4/` | Última versión V4: scripts, informes, manifiesto, `verify_glb.py` histórico y texturas JPG de origen. | **Legado** |
| `versiones-anteriores/pip-baby-v1..v3/` | Blockouts y sus evaluaciones. | **Legado** |
| `animation-reference/` | Notas de los experimentos `round-02`/`round-03` de crecimiento. | **Referencia histórica** |
| `CHARACTER_DESIGN_PLAN.md` | Plan de diseño de la etapa V4 (30 dic 2026). | **Histórico** |

## Binarios históricos (no están en el HEAD)

Para que el clon sea ligero, los binarios grandes de versiones anteriores no se
versionan en el árbol actual. Se recuperan de los tags:

- `pip-v5.1-final`: último commit con el GLB V5.1 (`pip-baby-v5-rig.glb?v=9`),
  el avatar V5 y la carpeta `pip-baby-v5/` activa.
- `pip-v5-final`: GLB V5 final (`fbdc0a…`, `?v=8`).
- `pip-v4-legado`: último commit con V4, V1–V3, `worldpet_growth.blend` y el
  GLB V4.
- `pip-v5-final-base`: estado previo a la integración final de V5.

```bash
# Ver qué había en un tag
git ls-tree -r --name-only pip-v5.1-final art/mascot-design apps/web/public/pet

# Recuperar un archivo concreto sin cambiar de rama
git show pip-v5.1-final:apps/web/public/pet/pip-baby-v5-rig.glb > /tmp/pip-baby-v5-rig.glb
git show pip-v4-legado:art/mascot-design/pip-baby-v4/pip_baby_v4_character.blend > /tmp/pip_baby_v4_character.blend
```

En el equipo pueden existir además copias locales fuera del repo en
`../../../la-mascota-del-mundo-archivo-local/` (backups, máster, copias
`pre_*`, renders, GLBs duplicados y V1–V3). No son necesarias para construir ni
verificar el activo final.

## Por qué se separó

- V5.1 y anteriores ya no los usa el runtime; mantenerlos en `public/` o en CI
  hacía creer que seguían activos.
- El máster de V5 tenía animaciones antiguas distintas del GLB publicado; la
  fuente canónica V6 es `../pip-baby-v6/sources/pip_baby_v6_character.blend`,
  generada desde V5.1 con `author_v6.py` y verificada de forma reproducible.
- La carpeta activa `../pip-baby-v6/` contiene solo lo que reproduce el GLB
  final.
