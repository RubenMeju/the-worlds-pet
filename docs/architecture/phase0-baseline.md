# Línea base cognitiva y de seguridad — cierre de Fase 0

Medido el 31 dic 2026 sobre el código vigente, sin cambios de comportamiento.
Sirve para comparar el antes/después de las fases 1–5.

## Estado actual comprobado

| Área | Estado actual | Contrato Fase 0 |
|---|---|---|
| Moderación | `moderation.py`: decisiones `accept\|reject`, listas ES/EN mínimas, PII/URL/manipulación/spam; sin estado review/boundary ni taxonomía de daño | `SafetyDecision allow\|boundary\|review\|block` + categorías y valores nucleares versionados |
| Tacos | Un taco ocasional como «joder, qué día llevo» se rechaza como `blocked_content` | Taco ocasional permitido en conversación, no almacenado ni repetido; insulto dirigido = límite sereno |
| Valores | No hay capa de valores nucleares ni filtro de salida | Valores fijos en backend (`CORE_VALUES`) y filtro de salida en Fase 1 |
| Claims | `KnowledgeClaim.status` solo `proposed\|accepted\|disputed\|rejected`; sin modalidad, cuantificador ni origen enseñado/inferido | `Modality`, `Quantifier`, `EpistemicStatus`, `OriginKind` separados |
| Taxonomía | `canonicalize_relation("es un")` → `is_a`; mezcla instancia y subclase | `instance_of` vs `subclass_of`; `is_a` legado fuera de inferencia |
| Inferencia | Sin reglas ni derivados; solo recuperación de 1 salto | 3 reglas explícitas, profundidad 3, premisas/regla/invalidación, derivados no persistidos |
| Curiosidad | 5 huecos cerrados; `PendingQuestion` limita esos tipos; permite encadenar pregunta tras respuesta pendiente (p. ej. raza→término desconocido) | 4 huecos nuevos, sin cadenas, cooldown ≥3, una pendiente, preguntas neutras |
| Memoria de trabajo | Últimos 4 mensajes como texto para redacción, sin estado estructurado | Estado estructurado de referentes/temas/intenciones en Fase 3 |
| Evaluación | Casos de extracción/moderación/memoria con mock y evaluación real opcional | Corpus red-team `cognitive_cases.py` con 51 escenarios y fase asignada |

## Evidencia ejecutable

- `apps/api/tests/test_phase0_contract.py`: verifica módulos puros y corpus.
- `apps/api/tests/test_cognitive_baseline.py`: 7 expectativas del contrato que
  hoy fallan y quedan marcadas `xfail` no estricto por fase:
  - Fase 1: taco ocasional, odio/amenaza/peligro, insulto dirigido,
    dimensiones epistémicas en `KnowledgeClaim`, filtro de salida.
  - Fase 2: separación `instance_of`/`subclass_of`.
  - Fase 4: huecos cognitivos nuevos en `PendingQuestion`.

Al implementar cada fase se retira su `xfail` y se convierte en test verde;
el corpus `cognitive_cases.py` se conecta al runner/evaluación real.

## Restricciones de cierre

- Sin migraciones ni cambios de API/UI en Fase 0.
- Sin cambios de comportamiento del pipeline actual.
- Cualquier fase siguiente debe respetar los nombres/estados definidos aquí o
  actualizar antes este contrato con justificación explícita.

## Actualización tras Fase 1 (31 dic 2026)

Los 5 `xfail` de Fase 1 ya son tests verdes (taco ocasional, odio/amenaza/
peligro, insulto dirigido, dimensiones epistémicas en `KnowledgeClaim`, filtro
de salida). Quedan 2 `xfail` correspondientes a Fase 2 (taxonomía
`instance_of`/`subclass_of`) y Fase 4 (huecos cognitivos en `PendingQuestion`).
La medición de moderación del harness ya da `PASS` en médico/menores/terceros
al pasar a revisión conservadora.

## Actualización tras Fase 2 (31 dic 2026)

- Hotfix 1.1 cerrado: los falsos positivos de insultos ambiguos y el regex de
  menores con `niños/niñas` quedan corregidos; `reported→asserted` promueve un
  único claim; respuestas a preguntas pendientes pasan por moderación; hechos
  privados hipotéticos no se guardan.
- Fase 2 cerrada: `reasoning.py` implementa `R1`/`R2`/excepciones con premisas,
  límite de profundidad 3, rechazo de ciclos y conflictos de herencia; los
  derivados son efímeros (no filas en `knowledge_claims`).
- `xfail` restante: solo `test_curiosity_model_allows_cognitive_gaps` (Fase 4).

## Actualización tras Fase 3 (31 dic 2026)

- Fase 3 cerrada: `Conversation.working_memory` estructurada, resolución de
  referentes («¿y qué come?», «¿y el otro?»), split de mensajes mixtos
  enseñanza+pregunta con presupuesto 0/1 llamada, y actualización de estado en
  todos los caminos de conversación.
- Revisión de Fase 2 + hotfix: patrón de insulto dirigido afinado para no
  marcar objetos («esta herramienta es inútil» permitido, «qué tonto eres»
  limitado).
- `xfail` restante: solo `test_curiosity_model_allows_cognitive_gaps` (Fase 4).

## Actualización tras Fase 4 (31 dic 2026)

- Fase 4 cerrada: huecos cognitivos (`contradiction`, `missing_relation`,
  `low_confidence`, `unanswered_user_question`) en modelo/migración `0009`,
  detección y respuesta validada, sin cadenas de preguntas.
- Todos los `xfail` de la línea base son ya tests verdes: **0 `xfail`**.

## Actualización tras Fase 5 (31 dic 2026)

- Fase 5 cerrada: consolidación de fuentes con `ClaimSource.modality`,
  detección de ráfagas, comando `consolidate_memory`, banda de confianza en el
  prompt y sinónimos léxicos controlados.
- 317 tests backend verdes; 0 `xfail`. Evaluación real de calibración pendiente
  de autorización expresa por consumo de llamadas.

