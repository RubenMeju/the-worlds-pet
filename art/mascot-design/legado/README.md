# Legado de la mascota — NO USAR EN RUNTIME, BUILD NI CI

Esta carpeta conserva **solo documentación, scripts e informes históricos**.
Nada de aquí construye el activo final ni se sirve en la web. El activo vigente
está en [`../pip-baby-v5/`](../pip-baby-v5/).

## Contenido

| Ruta | Qué es | Estado |
|---|---|---|
| `pip-baby-v4/` | Última versión V4: scripts, informes, manifiesto, `verify_glb.py` histórico y texturas JPG de origen. | **Legado** (sustituido por V5) |
| `versiones-anteriores/pip-baby-v1..v3/` | Blockouts y sus evaluaciones. | **Legado** |
| `animation-reference/` | Notas de los experimentos `round-02`/`round-03` de crecimiento. | **Referencia histórica** |
| `pip-baby-v5-historico/` | Worklog del plan maestro, informes FASE13–FASE16, `candidate_validation.json`, scripts de autoría inicial (`build_pip_v5_core.py`, `build_pip_v5.py`) y `pip_baby_v5_character.blend` de Fase 16. | **Histórico** (no es la fuente canónica) |
| `CHARACTER_DESIGN_PLAN.md` | Plan de diseño de la etapa V4 (30 dic 2026). | **Histórico** |

## Binarios históricos (no están en el HEAD)

Para que el clon sea ligero, los binarios grandes de versiones anteriores no se
versionan en el árbol actual. Se recuperan del tag **`pip-v4-legado`** (último
commit que contiene V4, V1–V3, `worldpet_growth.blend` y el GLB V4):

```bash
# Ver qué había en el tag
git ls-tree -r --name-only pip-v4-legado art/mascot-design apps/web/public/pet

# Recuperar un archivo concreto sin cambiar de rama
git show pip-v4-legado:art/mascot-design/pip-baby-v4/pip_baby_v4_character.blend > /tmp/pip_baby_v4_character.blend
git show pip-v4-legado:apps/web/public/pet/pip-baby-v4-rig.glb > /tmp/pip-baby-v4-rig.glb
```

Los tags disponibles son:

- `pip-v5-final-base`: estado inmediatamente anterior a la integración final de V5.
- `pip-v4-legado`: último commit con los activos V4/V1–V3 y binarios históricos.
- `pip-v5-final`: cierre de la integración (V5 final + legado separado).

En el equipo pueden existir además copias locales fuera del repo en
`../../../la-mascota-del-mundo-archivo-local/` (backups, máster, copias
`pre_*`, renders, GLBs duplicados y V1–V3). No son necesarias para construir ni
verificar el activo final.

## Por qué se separó

- El V4 y anteriores ya no los usa el runtime; mantenerlos en `public/` o en CI
  hacía creer que seguían activos.
- El máster de V5 (`pip_baby_v5_character_master.blend`) tenía animaciones
  antiguas distintas del GLB publicado; la fuente canónica actual es
  `../pip-baby-v5/sources/pip_baby_v5_character.blend`, generada y verificada
  contra el golden.
- La carpeta activa `../pip-baby-v5/` debe contener solo lo que reproduce el
  GLB final.
