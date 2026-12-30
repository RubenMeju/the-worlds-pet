# Contrato de gestos y animación de la mascota

Complemento de [`pet-architecture.md`](./pet-architecture.md) §6 y `PROJECT_SPEC.md` §11.
Etiquetas: **[DECIDIDO]** = vigente en código o spec · **[RECOMENDADO]** = propuesta de este contrato · **[PENDIENTE]** = decisión del propietario.

> **Nota v0.6 (30 dic 2026, actualizada tras S1):** este documento describe el estado
> hasta el rig de Pip V4. La visión vigente añade: Pip V4 como única criatura (S1:
> retirados Claude, Pip V2/V3, avatares y selector de `public/`), director de animación
> por capas con prioridades (`error > reacción > speaking > thinking > listening >
> idle/sleep`; S4), estados `speaking` (S1) / `sleep` y acciones `eat`/`play`/`affection`
> (S4), la **capa de habla** `speechMouth` que mueve la boca (S1: reloj de habla
> estimado desde el texto; S6: RMS del TTS real; se mezcla sobre la boca del gesto base)
> y `prefers-reduced-motion` atenuando el aleteo. Ver `PROJECT_SPEC.md` §11 y
> `docs/ROADMAP_PRODUCTO_VIVO.md` (S1/S4/S6); las filas de Claude ronda 01 quedan
> históricas.

## 1. Separación de capas

```
Evento/interacción ──► Estado + Reacción ──► Gestor de gestos ──► Rig de la criatura
(App.tsx, determinista) (semántica)          (pose resuelta)       (morphs + procedural)
```

- **Estado:** situación sostenida derivada de la interacción. Hoy los 7 de `PetAction` (`idle`, `listening`, `thinking`, `happy`, `learn`, `curious`, `error`). **[DECIDIDO]**
- **Reacción:** gesto transitorio que se superpone al estado y se apaga (p. ej. `surprise` al aprender). **[DECIDIDO]** en `expressions.ts` (`REACTIONS`, `REACTION_FOR_ACTION`).
- **Gesto:** dato declarativo `{ face: pesos de morph, body: { tilt, hop } }`. Añadir un gesto no toca el canvas. **[DECIDIDO]**
- **Rig:** lo que la criatura puede hacer (morphs declarados en `PIP_V4.morphs` + movimiento procedural de raíz). **[DECIDIDO]**
- **Quién decide:** la IA nunca elige gestos ni reacciones; `App.tsx` las deriva de `outcome/status` de forma determinista. **[DECIDIDO]**
- **Personalidad:** podrá modular intensidad/duración/variedad de idle cuando los servicios de enseñanza invoquen `apply_trait_change`; nunca desbloquea gestos básicos. **[RECOMENDADO, Fase 3]**

## 2. Vocabulario canónico de morphs

`RIG_MORPHS` en `apps/web/src/pet3d/expressions.ts` es la única lista válida (vocabulario canónico; incluye los morphs históricos de Claude ronda 01 y los de Pip V4). No se inventan nombres nuevos donde ya existe uno; el rig real de Pip V4 declara `PIP_V4_RIG_MORPHS` (18).

| Familia | Morphs | Quién los tiene hoy |
|---|---|---|
| Párpado superior | `blink`, `half`, `sleepy`, `sad` | Claude ronda 01 · rig de Pip V4 |
| Párpado superior (nuevo) | `lid_raise` (ojos muy abiertos) | rig de Pip V4 |
| Párpado inferior | `blink`, `smile`, `joy` | Claude ronda 01 (Pip V4: solo `blink`) |
| Boca | `smile`, `open_happy`, `o`, `frown`, `wavy`, `tiny` | Claude ronda 01 · rig de Pip V4 |
| Cejas | `brow_up`, `brow_inner_up`, `brow_down` | rig de Pip V4 |
| Mirada (nuevos) | `gaze_left`, `gaze_right`, `gaze_up`, `gaze_down` (eje Z positivo = izquierda del personaje, +X) | rig de Pip V4 (18 morphs en total) |
| Cuerpo | `perk`, `droop` | Claude ronda 01 |

Un mismo morph se aplica a toda malla del GLB que lo declare (p. ej. `smile` afecta a boca y párpado inferior, igual que en los renders). **[DECIDIDO]**

## 3. Biblioteca de gestos por estado (`GESTURES`)

| Estado | Cara | Raíz | Notas |
|---|---|---|---|
| `idle` | `smile 0.25` | — | Ambiente: respiración, parpadeo y deriva ocular lenta (ver §8) |
| `listening` | `perk 0.7`, `o 0.6`, `smile 0.15` | — | Deriva ocular reducida |
| `thinking` | `half 0.55`, `wavy 0.7`, `droop 0.25`, `gaze_up 0.5`, `gaze_left 0.3` | — | Base de «intrigado» (ojos arriba-izquierda, boca oblicua) |
| `speaking` | `smile 0.3` + **capa de habla** | — | S1: la boca la mueve `speechMouth` (reloj estimado en texto; RMS del TTS en S6). No toca ojos/cejas/mirada |
| `happy` | `open_happy 0.85`, `smile 0.4`, `joy 0.8`, `perk 0.4` | `hop 0.045` | |
| `learn` | `open_happy 1`, `smile 0.4`, `joy 0.9`, `perk 0.8` | `hop 0.045` | Dispara reacción `surprise` |
| `curious` | `o 0.75`, `perk 0.6`, `smile 0.2`, `gaze_up 0.25` | `tilt -0.05` | Curiosidad / enseñanza en revisión; la inclinación es pose, no oscilación |
| `confused` | `half 0.45`, `wavy 0.85`, `brow_inner_up 0.7`, `o 0.3`, `droop 0.2`, `gaze_right 0.35`, `gaze_down 0.1` | `tilt 0.035` | Duda de conocimiento (disputado/ambiguo/desconocido); ladeo contrario a `curious`. En Pip V4 se lee con `half` + `brow_inner_up` + boca oblicua/redonda |
| `error` | `frown 0.8`, `sad 0.7`, `droop 0.7`, `tiny 0.3`, `gaze_down 0.25` | — | Solo fallo técnico (red/proveedor/timeout), no decepción |

`EXPRESSION_FOR_ACTION` se deriva de `GESTURES` (una sola fuente de verdad). Los morphs `gaze_*` solo tienen efecto en rigs que los declaren (Pip V4); en las Claude ronda 01 se omiten por capacidades.

## 4. Reacciones transitorias (`REACTIONS`)

| Reacción | Cara | Raíz | Duración | Disparo |
|---|---|---|---|---|
| `surprise` | `brow_up 1`, `lid_raise 0.7`, `o 0.9` | `hop 0.035` | 450 ms | Entrar en `learn` |

La pose base se mezcla hacia la reacción con la envolvente `sin(π·p)` y vuelve sola al terminar. Una acción nueva cancela la reacción en curso. **[DECIDIDO]** En Claude ronda 01 solo se aplica `o` (las cejas no existen en esos GLB).

## 5. Reglas de composición (`pet3d/rig.ts`)

1. **Suavizado:** interpolación exponencial `1 − e^(−7·dt)` hacia la pose objetivo; las claves retiradas desvanecen a 0.
2. **Parpadeo superpuesto:** pulso de 0,22 s cada 2,6–4,8 s (primer pulso a 1,6 s). Se atenúa por oclusión: `blink·(1 − max(half, sleepy, joy))` para no sumar dos deformaciones de párpado.
3. **Boca:** si `o + open_happy + tiny > 1`, se normalizan proporcionalmente.
4. **Acotado:** todo peso en `[0, 1]`.
5. **Capacidades:** solo se aplican morphs declarados en `creature.morphs` **y** presentes en los `targetNames` reales del GLB. Sin rig facial, el gesto degrada a solo movimiento procedural (Pip V2/V3 hoy; Pip V4 aplica párpados, cejas, boca y mirada, y omite `perk`/`droop` de cuerpo hasta que los tenga).
6. **Reducción de movimiento:** `prefers-reduced-motion` desactiva respiración, salto, parpadeo y oscilación, pero **mantiene la pose** (inclinación, pesos faciales del estado/reacción, sin reacción animada). Tampoco se anima la boca de habla (`speechMouth(..., { reducedMotion: true })` devuelve la pose base) ni se ralentiza el revelado del texto (S1).
7. **Capa de habla (S1):** `speechMouth(base, level, options)` en `rig.ts` mezcla la apertura de boca sobre la boca del gesto base sin sustituirla (`smile`/`open_happy`/`frown` sobreviven; `wavy` cede protagonismo) usando `o`, `tiny` y `wavy`; la suma de apertura se normaliza después en `composeMorphWeights`. El reloj `speech.ts` es puro y determinista: duración ∝ texto + pausas por puntuación, revelado progresivo por code points y nivel 0..1 en pausas/antes/después.

## 6. Fases y estado

| Fase | Contenido | Estado |
|---|---|---|
| 0 | Este contrato | ✅ Hecho |
| 1 | `rig.ts` puro + `GESTURES`/`REACTIONS` + capacidades + tests | ✅ Hecho |
| 2 | Rig facial de Pip V4 en Blender: párpados (`blink`, `half`, `sleepy`, `sad`, `lid_raise`), cejas (`brow_*`), boca (`smile`, `open_happy`, `o`, `frown`, `wavy`, `tiny`) y mirada (`gaze_*`) | ✅ Hecho (18 morphs) |
| 3 | Separar `confused` de `error`, paridad CSS del fallback, firma de personalidad | ✅ Hecho |
| 3b (S1 v0.6) | Pip V4 única criatura en runtime (fuera selector/evaluación/assets temporales), estado `speaking`, capa `speechMouth`, reloj `speech.ts` con revelado progresivo y boca animada en texto | ✅ Hecho |

**Fuera de alcance explícito:** seguimiento de mirada con cursor, `perk/droop` de cuerpo en Pip V4, rig de V2/V3, XP/niveles. El diseño los admite sin rehacer el motor.

## 7. Rig facial de Pip V4 (Fase 2)

- **Artefactos:** `art/mascot-design/pip-baby-v4/pip_baby_v4_rig.glb` y `.blend` (no se sobrescribe `pip_baby_v4.*`), copiado a `apps/web/public/pet/pip-baby-v4-rig.glb`; la entrada `pip-v4` de `expressions.ts` apunta al rig y declara `PIP_V4_RIG_MORPHS`. Reproducible con `add_pip_baby_v4_rig.py` sobre la escena `Meli_V4`; renders de verificación en `renders/v4_rig/`.
- **Técnica (solo shape keys sobre mallas existentes, sin geometría nueva):**
  - `blink`: globo y brillos se aplastan en Z y se retiran atrás; `UpperLid` rota ~96° alrededor del eje X del ojo (línea de pestaña curva cerrada) y `UpperLidFold` ~74° (pliegue por encima); `LowerLid` sube.
  - `half`/`sleepy`/`sad`: mismos giros/apastado parciales (38°/55°/24°).
  - `lid_raise`: abre más el ojo (giro negativo de pestaña/pliegue y globo 1,06× en Z).
  - `brow_up`/`brow_inner_up`/`brow_down`: desplazamientos en Z ponderados hacia el extremo interno.
  - `smile`/`open_happy`/`o`/`frown`/`wavy`/`tiny`: transformaciones de boca + labio inferior + lengua ancladas en el borde superior (z=0,684): ensanchar, abrir hacia abajo, redondear/estrechar, bajar comisuras (con el labio separado y la boca adelantada para no quedar oculta tras el hocico), inclinar la boca (`wavy`) y encoger (`tiny`). La lengua se encoge/retira cuando la boca se cierra o redondea.
  - `gaze_left`/`gaze_right`/`gaze_up`/`gaze_down`: rotación del globo y sus brillos alrededor del centro del ojo (±13° horizontal, ±10° vertical); los párpados no se mueven.
- **Exportación:** `export_apply=False` + `export_morph=True` (con `export_apply=True` el exportador omite las shape keys; las mallas de la criatura ya tienen los modificadores aplicados). `verify_glb.py` exige por defecto los 18 morphs cuando el archivo contiene «rig» y falla si falta alguno.

**[PENDIENTE]** `perk/droop` de cuerpo en Pip V4 (los gestos lo piden y se omite por capacidades).

## 8. Estados y evolución (Fase 3)

- **`confused` ≠ `error`:** `confused` es duda de conocimiento; `error` queda solo para fallos técnicos. `PetAction` tiene 8 estados y el fallback CSS cubre los 8 (`data-action`): `confused` ladea +2°, entrecierra ojos y encoge/tuerce la boca; `error` desatura y pone boca triste.
- **Mapeo determinista** (`ACTION_FOR_OUTCOME` / `actionForOutcome` en `expressions.ts`; `App.tsx` lo usa tras `sendMessage`):

| Outcome/status | Estado |
|---|---|
| `accepted` | `learn` (dispara reacción `surprise`) |
| `known`, `duplicate` | `happy` |
| `pending_review` | `curious` |
| `rejected` | `idle` |
| `disputed`, `ambiguous`, `unknown` | `confused` |
| `unavailable` | `error` |
| fallo de red/proveedor (catch) | `error` |
| otro valor / sin outcome | `curious` |

- **Personalidad (`resolveGesture` en `rig.ts`):** `PetViewport`/`PetCanvas3D` reciben `personality?: PersonalityBands`; `App.tsx` lo deriva de `pet.personality` con `personalityBands()` usando los mismos umbrales que el backend (`low ≤ 33`, `high ≥ 66`; `personality.py`). El canvas solo ve bandas, nunca números crudos.
  - Sin bandas o todo `medium`: factores 1, gesto base exacto.
  - `curiosity` modula `curious`/`confused`/`thinking` y la duración de la reacción `surprise` (×0,85 / ×1,15); `humor` modula `happy`/`learn` (cara y salto); `sociability` modula `listening`; `intensity` explícita (0,6–1,25) escala cara y cuerpo.
  - La modulación nunca desbloquea morphs que el rig no tenga (se sigue filtrando por capacidades) y la IA sigue sin elegir gestos. Los rasgos aún no cambian por enseñanza hasta que los servicios C–E invoquen `apply_trait_change`; el frontend ya reacciona solo cuando llegue ese dato.
- **Deriva ocular ambiental (`ambientGaze` en `rig.ts`):** si el rig tiene `gaze_*` y no hay movimiento reducido, en `idle` los ojos pasean muy despacio (máx. 0,38 ≈ 4,5° horiz. y 0,22 ≈ 2,2° vert., dos senos desfasados) y en `listening` con el 45 % de amplitud; los estados con mirada propia (`thinking`, `curious`, `confused`, `error`) no se alteran. Se filtra por capacidades, así que Nimbo y las demás Claude no se ven afectadas.
