# Diseño de la mascota (Pip / Meli)

El **único activo vigente** es **Pip V5.1** (V5 final + pasada de animación y
contacto): reconstrucción cuadrúpeda con rig de 52 huesos y 54 animaciones
(31 corporales + 23 faciales portables).
Todo lo anterior está separado en `legado/` y no lo usa el runtime ni el build.

## Mapa rápido

| Ruta | Estado | Qué es |
|---|---|---|
| `pip-baby-v5/` | **FINAL (V5.1) — usar** | Fuentes canónicas, pasada `author_v51.py`, build reproducible, QA y manifiesto. Ver [`pip-baby-v5/README.md`](pip-baby-v5/README.md). |
| `legado/` | **HISTÓRICO — no usar** | V4, V1–V3, `animation-reference`, informes y scripts históricos. Ver [`legado/README.md`](legado/README.md). |
| `../../apps/web/public/pet/pip-baby-v5-rig.glb` | **FINAL — runtime** | Único GLB servido por la web (`?v=9`). |
| `../../apps/web/public/pet/pip-poster.*` y `avatars/pip-v5.png` | **FINAL — arte 2D** | Póster y avatar regenerados desde el V5 final. |
| `../../docs/architecture/pet-gestures.md` | **FINAL — contrato** | Contrato vigente de gestos, clips y runtime. |
| `../../docs/archivo/pet-gestures-v4.md` | **HISTÓRICO** | Contrato y bitácora V4 congelados. |

## Regla de oro

Solo `pip-baby-v5/` construye el activo. `legado/` es solo consulta: no se
importa desde el build, no se valida en CI y no se sirve en `apps/web/public/`.

## Cómo regenerar y verificar el activo final

```bash
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v5/build_glb.py
python3 art/mascot-design/pip-baby-v5/verify_glb_v5.py
python3 art/mascot-design/pip-baby-v5/verify_sources.py
flatpak run org.blender.Blender -b -P art/mascot-design/pip-baby-v5/qa_v5.py
```

## Qué pasó con lo anterior

- **V5.1**: pasada de contacto y expresividad sobre V5 final (`?v=9`), documentada en `pip-baby-v5/README.md`. La integración V5 final (`pip-v5-final`) queda como hito previo.
- **V4** (cuerpo bípedo-sentado de 37 huesos, 28 clips): legado. Sus scripts,
  informes y texturas pequeños están en `legado/pip-baby-v4/`; sus `.blend`
  salieron del HEAD y se recuperan del tag `pip-v4-legado`.
- **V1–V3** (blockouts): legado en `legado/versiones-anteriores/`.
- **`animation-reference/`** (rig de crecimiento rescatado): legado en
  `legado/animation-reference/`.
- **Histórico V5** (worklog del plan maestro, informes FASE13–16, scripts de
  autoría inicial y `character.blend` de Fase 16): `legado/pip-baby-v5-historico/`.
- **Copias locales** (`backups/`, `_backups/`, `*.blend1`, máster, `pre_*`,
  renders, GLBs duplicados): fuera del repo; ver `legado/README.md`.
