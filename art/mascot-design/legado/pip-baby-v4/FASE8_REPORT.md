# Fase 8 — Auditoría de home, mundo y Meli: cierre de correcciones

Fecha: 2026-12-31 · Estado: **completada**. Alcance: resolver los hallazgos de
la auditoría de solo lectura del 31 dic 2026 (P1/P2/P3) sin cambiar el contrato
de producto.

## 1. Resumen de cambios

### Entrega y rendimiento
- `Caddyfile`: `encode zstd gzip` con matcher explícito que incluye
  `model/gltf-binary` (Caddy no comprime GLB por defecto); caché inmutable de
  un año para `/assets/*` y `/fonts/*`, siete días con `stale-while-revalidate`
  para `/pet/*`, y `no-cache` para HTML/fallback SPA.
- `apps/web/index.html`: preload de Fredoka 600 y Nunito 400/700.
- `apps/web/public/pet/pip-poster.webp`: póster WebP de **72 KB** (antes PNG de
  461 KB); `styles.css` usa `image-set()` con fallback PNG.

Verificación real con Caddy 2 sirviendo `apps/web/dist`:

| Recurso | Codificación | Cabecera de caché |
|---|---|---|
| `/` y fallback SPA | gzip | `no-cache` |
| `/assets/PetCanvas3D-*.js` | gzip (178 KB transferidos) / zstd | `public, max-age=31536000, immutable` |
| `/pet/pip-baby-v4-rig.glb` | gzip (3 023 259 B) / zstd (2 944 728 B) | `public, max-age=604800, stale-while-revalidate=604800` |

`caddy validate` pasa.

### Continuidad del activo
- `.gitignore`: se versionan directamente los tres `.blend` fuente de V4
  (`pip_baby_v4.blend`, `pip_baby_v4_rig.blend`, `pip_baby_v4_character.blend`);
  siguen ignorados `.blend1`, `_backups/`, `renders/` y los GLB de `art/`.
- Nuevos `SOURCE_MANIFEST.json`, `SOURCE_MANIFEST.md` y `verify_sources.py`
  (añadido al job `asset-qa` de CI).
- `art/mascot-design/README.md` actualizado con la nueva regla y el respaldo de
  `worldpet_growth.blend`.

### Runtime y accesibilidad
- `director.ts`: `setSleepAfterMs()` actualiza el umbral sin recrear el
  `PetDirector`; `App.tsx` lo usa al cambiar la fase del día, conservando
  `speaking/thinking/reaction` en curso. Test nuevo en `director.test.ts`.
- `PetCanvas3D.tsx`: con `prefers-reduced-motion` no se ejecuta el
  `IdleScheduler` ni los one-shots de idle; el render se limita a ~5 fps.
- Smoke CDP real (`scripts/qa-home-smoke.mjs`): escritorio, móvil 390×844,
  `prefers-reduced-motion` >10 s, overflow, consola, paseo. Job `home-e2e` en
  `.github/workflows/ci.yml`.
- `scripts/check-bundle-budget.mjs` + validación de `Caddyfile` en CI.

### Animación (Blender 5.3 vivo)
- `build_pip_v4_character.py` incorpora dos pasos reproducibles:
  - `f8_fix_ground_penetration()`: offset constante de `root` para que el
    mínimo de `PipV4_Body`/dedos quede a **+0.5 mm** en `error_deflate`,
    `greet_wave`, `happy_bounce`, `idle_bored`, `idle_shift`, `learn_eureka`,
    `play_jump` y `trot_loop` (bucles intactos).
  - `f8_fix_arm_contact()`: abre 0.08 rad los brazos en `idle_yawn` (clave
    frame 13) y `wake_stretch` (frames 0 y 13).
- GLB reexportado, optimizado con `optimize_fase6.py` y copiado a
  `apps/web/public/pet/`; cache-busting a **`?v=9`**.
- Nuevo `qa_blender_fase8.py`: QA estricta sin baselines de suelo ni allowances
  de contacto manos-manos. Resultado real: **pass=True, 28 clips, 0 fallos,
  0 warnings**; suelo mínimo +0.0005, colisiones faciales/brazo-brazo 0,
  `max_step_deg` 33.03 (`trot_loop:foot_R`).

### Documentación y UX móvil
- `docs/lore/MELI_AND_VALO.md`, `docs/architecture/pet-gestures.md`,
  `docs/ROADMAP_PRODUCTO_VIVO.md`, `PROJECT_SPEC.md`, `README.md` y
  traducciones afectadas: **30 morphs, 37 huesos, 28 clips corporales + 23
  faciales portables**; retirada de referencias vigentes al selector/toggle 3D.
- `docs/architecture/web-visual.md`: estado actual, póster WebP, fuentes, fases
  y mundo vivo.
- `docs/implementation-decisions.md`: nueva sección **S7**.
- `styles.css` móvil (≤44rem): `.pet-frame` de `min(100%, 15rem, 23dvh)` a
  `min(100%, 17rem, 30dvh)`. En 390×844 Meli pasa de 194×168 a **253×219 px**
  (+69 % de área), sin overflow; chat y composer siguen operativos.

## 2. GLB final

| Métrica | Valor |
|---|---|
| Archivo | `apps/web/public/pet/pip-baby-v4-rig.glb` |
| Bytes | **4 826 100** (antes 4 810 268) |
| SHA-256 | `14f82b679e0e22d89d6e7a546a4dbc3e29203520928beb4dac91c719ab3b22de` |
| Triángulos / vértices | 49 378 / 25 490 |
| Mallas / primitivas / materiales | 22 / 23 / 19 |
| Imágenes embebidas | 5 JPEG, 317 197 B |
| Esqueleto / morphs / animaciones | 37 joints / 30 morphs / 51 animaciones |
| `verify_glb.py` | `valid: true`, 0 errores, 0 warnings |
| `max_step_deg` | 33.03 (`trot_loop:foot_R`) |

`verify_glb.py` y `test_verify_glb.py` (13 casos negativos) verdes;
`verify_sources.py` verde.

## 3. Pruebas ejecutadas

- `pnpm --dir apps/web test`: **194/194** (12 archivos).
- `pnpm --dir apps/web typecheck`: limpio.
- `pnpm --dir apps/web build`: limpio (aviso preexistente de chunk >500 kB).
- `node scripts/check-bundle-budget.mjs`: OK
  - PetCanvas3D JS gzip 165.3 KB (límite 220)
  - index JS gzip 99.1 KB (límite 140)
  - index CSS gzip 12.3 KB (límite 25)
  - póster WebP 72.0 KB (límite 180)
- `python3 scripts/check_docs_i18n.py`: OK (42 archivos, 14 idiomas).
- `qa_blender_fase8.py` en Blender vivo: `pass=True`, 28 clips, 0 fallos,
  0 warnings (informe en `renders/fase8/qa_blender_report.json`, ignorado en
  git).
- `APP_URL=http://127.0.0.1:5173 node scripts/qa-home-smoke.mjs`: **pass=True**
  - escritorio: canvas listo, sin overflow, paseo detectado (`sit_to_stand`,
    speed 76, wind 0.34), 0 errores;
  - `reduced-motion`: clip estable `idle_breath` durante 12 s, speed/wind 0,
    0 errores;
  - móvil 390×844: sin overflow, frame 253×219, 0 errores.
- Caddy 2 real: compresión y caché verificadas con `curl` para HTML, JS y GLB.

## 4. Hashes de referencia

| Archivo | SHA-256 |
|---|---|
| `apps/web/public/pet/pip-baby-v4-rig.glb` | `14f82b679e0e22d89d6e7a546a4dbc3e29203520928beb4dac91c719ab3b22de` |
| `art/mascot-design/pip-baby-v4/pip_baby_v4_character.blend` | `0d01f09f7e600aed9f78bfab2b0200f77a87c440438c646e4d8b9d2cead842c5` |
| `art/mascot-design/pip-baby-v4/SOURCE_MANIFEST.json` | `6e2feccfeb0bc58464b1905edf283e6a84b8540e0235e43fa562f2455dbf8c6f` |
| `Caddyfile` | `23755b4259634add93f862e03c8f9749678cbe4a39687654f91a610336e89c4c` |
| `apps/web/public/pet/pip-poster.webp` | `4d31e338d958f619d15d18d6fb702c8d5140255e5b9f0574f2c2ba6ad44c9ceb` |
| `scripts/qa-home-smoke.mjs` | `557454afa22c75d056766ad8da353d3d3697a86ed03eb13f7c1e4fa4e90ae3e0` |
| `scripts/check-bundle-budget.mjs` | `6191e9ef450e446a2fb17762defedab6673afb3e7f3494902e5da9fcfea8d05c` |

Los hashes de los `.blend` fuente y del GLB público están fijados en
`SOURCE_MANIFEST.json` (los dos primeros `.blend` no cambiaron).

## 5. Decisiones y pendientes conocidos

- Los 23 clips faciales portables se conservan: pesan 15.6 KB y mantienen el
  contrato de 51 animaciones.
- No se construye un mundo 3D navegable: se mantiene el escenario CSS/SVG +
  canvas transparente + paseo DOM.
- La voz real con RMS del TTS sigue fuera de alcance hasta que exista el
  sidecar.
- `qa_blender_fase8.py` y `optimize_fase6.py` requieren Blender/Pillow del host
  para regenerar el activo; el pipeline queda documentado en
  `SOURCE_MANIFEST.md`.
- El job `home-e2e` se ha validado localmente con el mismo script; no se ha
  ejecutado todavía en GitHub Actions (requiere push/PR).
- El rendimiento se verificó con SwiftShader/CPU; no sustituye una medición de
  FPS con GPU real en móvil de gama baja.
- Los dos documentos de producto que el usuario ya tenía modificados
  (`docs/product/FUNDING_AND_LAUNCH_PLAN.md` y
  `docs/product/LANDING_WAITLIST_COPY.md`) no se han tocado.
