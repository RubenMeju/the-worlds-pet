# Fase 15 — Coherencia de locomoción, margen de GLB, vitalidad e idle rico

Fecha: 2026-12-31 · Estado: **completada y validada en Blender, contrato y web**. Nota: reporte histórico de su fase; el estado vigente de assets es `FASE16_REPORT.md` y `SOURCE_MANIFEST.json`.

## 1. Coherencia sentarse/levantarse (WP1)

- **Problema:** `LocomotionDirector` asumía reposo sentado en casa; los clips
  base de reposo son de pie desde Fase 14 → dos pops de pose por paseo.
- **Solución:** fases `resting / standing / walk / trot / turn_*`. En casa se
  reproduce el clip base sin override; al llegar hay una pausa de
  `stand_idle` (`ARRIVAL_SETTLE_SECONDS = 0.5 s`) y se vuelve a `resting`; al
  salir se va directo a la marcha (sin `sit_to_stand`). Los clips
  `sit_to_stand`/`stand_to_sit` quedan solo para la secuencia de descanso
  `sit_rest`.
- `standingUp` de la señal queda como legado (lo escribe `RoamController`,
  el director lo ignora).
- `locomotion.test.ts` reescrito y ampliado (11 tests).

## 2. Margen de GLB (WP2)

- La pasada de asentado por frame cuantiza a 1 mm y guarda claves dispersas
  (tolerancia de interpolación 1,2 mm, extremos incluidos, cierre exacto de
  bucles). Ejemplo: `idle_breath` pasa de 121 claves de raíz a 6.
- Se añaden 3 clips nuevos y aun así el GLB queda en **5 330 352 bytes**
  (≤ 5,5 MB; 170 KB de margen) con 31 clips corporales + 23 faciales =
  **54 animaciones**.

## 3. Vitalidad runtime y muelles base (WP3)

- `pet3d/vitality.ts` (puro): respiración (≤ 0.006 rad), micro-peso y vaivén
  de bufanda aplicados sobre cualquier clip; más profunda/lenta con poca
  energía, nula en `sleep` y `reducedMotion`. Tests en `vitality.test.ts`.
- `PetCanvas3D.tsx`: los mismos muelles existentes se aplican escalados a
  `ear_*_1`, `tail_1` y `scarf_1` (sin nuevas simulaciones).

## 4. Idle rico (WP4)

- **Clips nuevos** (autoría en `build_pip_v5.py`, con apoyo por regiones):
  - `sit_idle` (4.2 s loop, soporte `sit`): sentada natural respirando y
    mirando alrededor.
  - `idle_sniff` (2.2 s): olfatea el suelo de pie.
  - `idle_bow` (2.0 s): reverencia de juego con patas delanteras estiradas y
    plantadas (bufanda recostada para no tocar el suelo).
- `IdleScheduler` devuelve `IdlePick` (`clip` o `sequence`):
  `sit_rest` (`stand_to_sit → sit_idle 8 s → sit_to_stand`) y `lie_rest`
  (`sleep_enter → sleep_loop 11 s → wake_stretch`, solo con energía < 45 o
  mood sleepy), con pesos por personalidad y sin repetición inmediata.
- `PetCanvas3D` gestiona secuencias multi-etapa (`idleAct`) por reloj de
  mixer, interrumpibles por cualquier cambio de acción. Overlays faciales
  para `idle_sniff` e `idle_bow`.
- Contrato: `performance.ts` (+3 clips), `assetContract.test.ts`
  (54 animaciones, `?v=3`), `verify_glb_v5.py` (conteo dinámico
  `len(clips) + 23`), `qa_v5.py` (`sit_idle` soporte `sit` y bucle).

## 5. Locomoción pulida (WP5)

- `leanTarget()` + muelle en `PetCanvas3D`: el cuerpo se inclina al girar en
  marcha (cota ±0.08 rad, nulo parado y en `reducedMotion`).
- `StrideSync`: suaviza el `timeScale` de la marcha (~120 ms) y acota el
  desfase acumulado entre desplazamiento real y avance del clip; se resetea
  al cambiar de marcha. Tests de convergencia, cotas y `dt` extremo.

## 6. QA de raíz sin Blender (WP6)

- `verify_glb_v5.py` comprueba en el GLB por clip corporal: rango vertical de
  la raíz (contacto ≤ 0.08 / ≥ −0.22; saltos ≤ 0.40), desplazamiento
  horizontal ≤ 0.08 y desviación máxima de la curva de raíz respecto a la
  cuerda de vecinos ≤ 0.02 (anti-jitter). Corre en CI (`asset-qa`).

## 7. Validación

- `qa_v5.py`: **31/31 clips OK** (hueco de apoyo ≤ 0.0044, sin penetración,
  bucles ≤ 0.04°, paso máximo 10.3°). `qa_v5_report.json` regenerado.
- `verify_glb_v5.py`: `valid: true` — 5 330 352 bytes, 90 nodos, 37 mallas,
  30 morphs, 52 joints, 54 animaciones (16 `face_*` + 7 visemas).
- Web: **228/228 tests** (16 archivos), `typecheck`, `build` y `qa:budget`
  OK (PetCanvas3D gzip 166.4 KB < 220 KB).
- `SOURCE_MANIFEST.json` actualizado; caché `?v=3`.

## 8. Hashes

| Archivo | SHA-256 |
|---|---|
| `art/mascot-design/pip-baby-v5/pip_baby_v5_character.blend` | `8ead26d5a7ac2d29608e78da0869f5a741cae556a3dd6468c52a5966982c70dc` |
| `apps/web/public/pet/pip-baby-v5-rig.glb` | `97aeec38b9f8e0394186e435a1425349b319e33075049ecc94e80e5991782592` |
