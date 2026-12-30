# Fase 5 — Movimiento secundario con cinemática real (Pip V4)

Fecha: 2026-12-30 · Estado: **Fase 5 completada, validada en tests, Blender y runtime real**.

## 1. Punto de restauración

Carpeta `_backups/fase5-pre/` con copia y hashes del estado al cerrar Fase 4:

| Archivo | SHA-256 |
|---|---|
| `apps/web/src/pet3d/springs.ts` | `5844c135ae4a038aaef744a36cef5de51004ac12a8066a7f98519bf6315456fd` |
| `apps/web/src/pet3d/locomotion.ts` | `56b66d22ffdd135a3ae6e9724e7db0e682b89f4f59c607992397ff0c32467bf2` |
| `apps/web/src/pet3d/PetRoamLayer.tsx` | `c8558b3d60fafb043757f2b98c200f7fc16d16d6618d43729c37798f46cee9fa` |
| `apps/web/src/pet3d/PetCanvas3D.tsx` | `17b6ac5c5819ee6fe37bdad3df461b71823cae324b1f14822181cd63c7eb6c6f` |
| `apps/web/src/pet3d/roaming.ts` | `abcf4c5415f7235c36b126dc8ed15c03de88ec0e05f77f741299e42ff499abba` |
| `apps/web/src/pet3d/expressions.ts` | `39500a254398ba0134b3c60af4ae9734a34ce6c496f110531a3a8bdaaec83515` |
| `docs/architecture/pet-gestures.md` | `3162e6a74e2327b301e79b2cbf6de97cdcd81994c1b651fcee7ffc2d4bac8b14` |

Incluye `SHA256SUMS.txt`, `GIT_HEAD.txt`, `GIT_STATUS.txt`. El GLB y el
esqueleto **no se tocaron** en esta fase.

## 2. Resumen de cambios

### Nuevo módulo puro `apps/web/src/pet3d/secondary.ts`
`ActorMotionTracker` convierte la señal real del actor (`vx`, `vy`, `heading`,
`speed`, `active`, tamaño en px) en fuerzas de secundaria deterministas:

- **Unidades:** px de pantalla → unidades de modelo (`2.2 / actorHeight`); ejes
  de pantalla (X derecha, Y abajo) → ejes locales del modelo según `heading`.
- **Aceleración longitudinal/lateral** con clamp ±9 uds/s² y suavizado 16 Hz;
  **yaw-rate** (Δheading/dt, clamp ±7 rad/s) y **yaw-accel** suavizados 14 Hz;
  primera muestra sin impulso, señal nula resetea el tracker (sin latigazos).
- **Impulsos de inercia** opuestos a la aceleración en orejas, cola, antena y
  bufanda; **targets de viento/crucero** proporcionales a velocidad y velocidad
  lateral; **retardo de giro** (`turn`) como muelle aparte por yaw-rate/aceleración.
- Al pararse (`active=false`) la velocidad cae a 0 conservando el último rumbo
  para medir la frenada sin falso giro.

### `springs.ts`, `locomotion.ts`, `PetRoamLayer.tsx`
- `SpringTriple.step(dt, target?)` acepta target continuo por eje (compatible
  con las llamadas existentes sin target).
- `LocomotionSignal` añade `vx?`/`vy?` (opcionales); `ZERO_LOCOMOTION` = 0.
- `PetRoamLayer` copia `frame.vx`/`frame.vy` al signal en cada frame.

### `PetCanvas3D.tsx`
- Los 8 muelles existentes reciben **ambas fuentes**: (a) la aceleración de la
  raíz del clip (saltos/bobs/squash, sin cambios) y (b) los impulsos/targets del
  actor desde `ActorMotionTracker` con `locomotionRef.current`.
- Nuevo `SpringValue` de retardo de giro aplicado como yaw aditivo coherente a
  `ear_L_2/R_2`, `tail_2/3`, `antenna_2/3` y `scarf_2/3` (mismos huesos, sin
  huesos nuevos).
- `reduced-motion`: no se alimenta el tracker y los targets de giro son 0;
  comportamiento reducido intacto.
- `?debugRig=1` expone `data-rig-wind-speed`, `data-rig-accel`,
  `data-rig-accel-side`, `data-rig-yaw-rate`, `data-rig-turn-lag`.

### Documentación
- `docs/architecture/pet-gestures.md` §9 actualizado (Fase 5).

## 3. Archivos modificados / nuevos

Modificados:
- `apps/web/src/pet3d/springs.ts`
- `apps/web/src/pet3d/locomotion.ts`
- `apps/web/src/pet3d/PetRoamLayer.tsx`
- `apps/web/src/pet3d/PetCanvas3D.tsx`
- `docs/architecture/pet-gestures.md`

Nuevos:
- `apps/web/src/pet3d/secondary.ts`
- `apps/web/src/pet3d/secondary.test.ts`
- `art/mascot-design/pip-baby-v4/FASE5_REPORT.md`
- `art/mascot-design/pip-baby-v4/renders/fase5/`
- `art/mascot-design/pip-baby-v4/_backups/fase5-pre/`

Hashes SHA-256 nuevos:

| Archivo | SHA-256 |
|---|---|
| `springs.ts` | `e86c12a08937ee524aa5e8d894994c1e3eafd2fa9cb3d5085c99ecefd03ebcea` |
| `locomotion.ts` | `aeae95db34c9fe711f66f2154459cd963d9f53523c849709e13dae7ac54aff91` |
| `PetRoamLayer.tsx` | `8110efd521176d0943b0c025109411b1d055f0f5600a0ad01a582e1e9b0d562c` |
| `PetCanvas3D.tsx` | `81c48dd516b5d77313dce0f79bfac8f383e5733d07062e379f3162bb36303f77` |
| `secondary.ts` | `1b897a759122982fa8263888cb681192cb9ba41f4bea082c7028eb6019685570` |
| `secondary.test.ts` | `299b4301cc14b1c53f7f75bb52956e0c72e145074f875313f3a1e2785d849560` |
| `pet-gestures.md` | `6ff54a4887f047794634dd72190d83f81a74a7d9e726e0a7a600a05122154c3c` |

**No cambian:** `pip_baby_v4_rig.glb` (sigue `7f6d8603…1b33bd`), `expressions.ts`
(`?v=7`), `verify_glb.py`, clips, morphs, rig, skin.

## 4. Métricas de simulación (Node sobre el módulo puro)

Amplitud pico de los muelles (antes de multiplicadores de aplicación) en cada
escenario, y rotaciones aditivas resultantes:

| Escenario | Oreja L | Cola | Antena | Bufanda | Giro (`yawLag`) |
|---|---:|---:|---:|---:|---:|
| Acelerar (0→220 px/s, 18 frames) | 0,092 | 0,085 | 0,131 | 0,162 | 0 |
| Crucero 220 px/s | 0,035 | 0,023 | 0,044 | 0,058 | 0 |
| Frenar desde 220 px/s | 0,041 | 0,029 | 0,058 | 0,070 | 0 |
| Giro derecho 3,2 rad/s | 0 | 0 | 0 | 0 | −0,158 rad |
| Giro izquierdo 3,2 rad/s | 0 | 0 | 0 | 0 | +0,158 rad |

Rotaciones aditivas pico (rad): acelerar → orejas −0,10/−0,09, cola −0,09,
antena −0,17, bufanda +0,28; frenar invierte signos; giro → yaw ±0,16 en
orejas/antena, ±0,11–0,13 cola, ±0,09–0,11 bufanda.

## 5. Validación visual (Blender MCP)

Hojas en `renders/fase5/` (`secundaria_3q_antes-despues.png`, `..._side...`,
`..._rear...`) con las 5 situaciones (acelerar, crucero, frenar, giro derecha,
giro izquierda) sobre pose de pie: ANTES (sin físico de actor) / DESPUÉS
(rotaciones aditivas calculadas por `ActorMotionTracker` + muelles).
- Sin clipping con cabeza/cuerpo/bufanda; orejas, cola, antena y bufanda se
  inclinan de forma legible y coherente; amplitudes moderadas, sin aspecto
  "floppy"; el giro retrasa los apéndices en el sentido correcto.
- `secondary_scenarios.json` con los valores exactos usados en los renders.

## 6. Confirmación en runtime real (Chromium headless + CDP)

Con `vite preview` y `?debugRig=1`, se conectó CDP a Chromium, se esperó al
paseo real de Meli y se leyeron los datasets del montaje:

- En `trot_loop` (speeds ~296 px/s): `rigWindSpeed=1.62`, `rigAccel=0.03`,
  `rigYawRate≈0.18`, `rigTurnLag≈-0.043`.
- Durante giro/arranque en `walk_loop` (59 px/s): `rigWindSpeed=0.32`,
  `rigAccel=3.52`, `rigYawRate=4.76`, `rigTurnLag=-0.257`.
- En reposo/sentada: todos los valores 0.
- Captura real `renders/fase5/runtime_walk.png`; muestras en
  `debug_walk_samples.json`.

## 7. Pruebas

- `pnpm --dir apps/web typecheck` ✅
- `pnpm --dir apps/web test` ✅ **163/163** (9 archivos; 12 tests nuevos en
  `secondary.test.ts`: reposo, aceleración/frenada con signos correctos,
  `active=false`, giro izquierda/derecha, aceleración lateral, determinismo,
  `dt` variables, valores extremos sin NaN, convergencia/asentamiento de
  muelles, target por eje en `SpringTriple`).
- `pnpm --dir apps/web build` ✅ (solo aviso preexistente de chunk > 500 kB).
- `verify_glb.py` sin cambios (GLB no modificado).
- Blender recargado desde el `.blend` guardado; escena viva sin cambios.

## 8. Pendientes / siguientes fases

1. Los visemas, morphs y **Fase 6 (optimización del GLB)** siguen pendientes de
   iniciar; el GLB actual mide 10,21 MB (10.211.604 bytes) y mantiene 35
   mallas, 19 materiales, 51 animaciones.
2. Sintonización fina de ganancias de secundaria con pruebas de movimiento
   continuo en un navegador con GPU real (las pruebas actuales usan SwiftShader
   y simulación pura).
3. `verify_glb.py` sigue sin validar penetraciones/duraciones completas (Fase 7).
4. Documentación antigua (`docs/lore/MELI_AND_VALO.md` con 18 morphs) fuera de
   alcance.
5. Cambios ajenos del usuario en `App.tsx`, `AuthPages.tsx`, `styles.css`,
   `ChatTranscript.tsx`, `frontend.test.tsx`, `locales.ts` intactos y
   compatibles con tests/build.
