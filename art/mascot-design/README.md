# Diseño de la mascota (Pip)

Dirección de arte actual: reconstruir `ejemplo.png` (raíz del repo, local).
El documento de diseño es `CHARACTER_DESIGN_PLAN.md`.

## Estructura

| Carpeta | Qué es |
|---|---|
| `pip-baby-v4/` | **Versión actual.** Reconstrucción artística completa; en desarrollo |
| `versiones-anteriores/pip-baby-v1/` | Blockout original (primera pasada) |
| `versiones-anteriores/pip-baby-v2/` | Segunda iteración medida sobre la referencia |
| `versiones-anteriores/pip-baby-v3/` | Tercera iteración, proporciones/paleta medidas por análisis de imagen |
| `animation-reference/` | Rig y sistema de animación rescatados de las exploraciones descartadas (`worldpet_growth.blend`, `RIGGING.md`): método reutilizable para animar a Pip |

## Qué entra en git y qué no

Entran las **fuentes**: scripts `build_*.py` (reproducen blend, GLB y renders),
informes `*.md` y las texturas JPG de V4. No entran los binarios derivados
(regla en `/.gitignore`): renders PNG, `.blend`/`.blend1` y los GLB de `art/`
— los GLB que usa la web son copias idénticas en `apps/web/public/pet/`.

Ojo: `animation-reference/round-03/worldpet_growth.blend` no tiene script que
lo regenere; es la única copia local del rig rescatado. Mantener respaldo
fuera del repo.
