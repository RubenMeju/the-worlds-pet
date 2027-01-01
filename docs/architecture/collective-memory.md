# Memoria colectiva — modelo, identidad, contradicciones y recuperación

> **Fase 0 (31 dic 2026):** el contrato epistémico, semántico, de curiosidad y de seguridad que gobierna la evolución cognitiva está en `docs/architecture/cognitive-contract.md`; la línea base medida está en `phase0-baseline.md`. Las reglas de este documento siguen vigentes para el comportamiento actual.

Complemento de `docs/ROADMAP_PHASE_2.md`. Base **[DECIDIDO]**: `PROJECT_SPEC.md` §7/§12 ya fijan el modelo lógico y el esquema actual lo implementa en `worldpet/0001_initial`. Este documento fija *cómo se usa* en las Fases C–E y qué extensiones hacen falta.

## 1. Estado actual del esquema (verificado)

| Tabla | Sirve para | Estado / hueco |
|---|---|---|
| `pet` / `personality` / `personality_events` | Identidad única y personalidad | Singleton por check `id=1`; eventos sin lógica aún |
| `concepts` (`canonical_key` único, `validation_status`, `confidence`) | Conceptos por identidad | Sin check de `validation_status`/`confidence` en BD → AUD-06 |
| `concept_aliases` | Palabras por idioma | Único `(concept,language,normalized_term)`; índice de búsqueda **no único** (ambigüedad legítima) — correcto |
| `knowledge_claims` | Afirmaciones tipadas | Check “exactamente un objeto” OK; sin checks de tipo/estado/confianza → AUD-06 |
| `contributions` | Aportaciones con procedencia | `original_text` nullable → AUD-09; `status` texto libre sin catálogo |
| `claim_sources` | Procedencia claim←aportación | Único por par; correcto |
| `memories` + `memory_concepts` | Experiencias/hitos | Sin escrituras todavía |
| `ai_invocations` | Coste/latencia por llamada | Sin escrituras todavía |

## 2. Identidad de conceptos (solo backend) **[DECIDIDO §7/§8]**

El modelo propone etiquetas; **el servicio de aprendizaje asigna identidad**. Orden de resolución al enseñar y al preguntar:

1. **Clave candidata:** si la propuesta trae una etiqueta cuyo slug coincide con un `canonical_key` existente *y* algún alias lo respalda → reutilizar ese concepto.
2. **Alias exacto:** buscar `(language, normalized_term)` con la normalización de `textnorm.py`. 1 candidato → reutilizar. ≥2 → desambiguar con contexto de la interacción (otros términos de la frase/pregunta) o con `resolve_alias` (refs opacas) o pedir aclaración; **nunca fusionar ni elegir al azar**.
3. **Equivalencia propuesta:** si no hay candidato, el proveedor puede proponer que el término corresponde a un concepto existente (p. ej. `octopus` al preguntar en inglés sin alias `en` previo). El backend contrasta la propuesta contra `canonical_key`/alias existentes (exacto y, en su caso, `resolve_alias`); solo entonces guarda el alias nuevo con `origin='ai_proposed'`, confianza explícita y `source_contribution` cuando exista.
4. **Concepto nuevo:** solo si nada casa. El backend genera `canonical_key` (slug ASCII estable desde la etiqueta candidata + sufijo si colisiona con otro concepto distinto). Inmutable desde su creación **[RECOMENDADO: el servicio nunca lo actualiza; la unicidad ya la garantiza BD]**.

Normalización (`textnorm.py`, decisiones I6 ya registradas): etiqueta BCP 47 canonicalizada (`zh-hans→zh-Hans`, `ES→es`), término original intacto, `normalized_term` = NFC + case-fold consciente del script + espacios normalizados + puntuación final retirada según script. Prohibido: asumir espacios (chino/japonés), plegar diacríticos con significado (`ñ`≠`n`), tokenizar por bytes.

## 3. Claims: duplicados, contradicciones, tipos

Cada claim propuesto se compara con los existentes del mismo `(subject, relation_canonical, claim_type)`:

- **Mismo objeto** (comparación normalizada; numéricos como valor, literales por `normalized_term`, conceptos por id) → duplicado: no se crea claim; se añade `ClaimSource`, `source_count++`, `confidence += Δ` con tope (propuesto ≤0,95). Δ y confianza inicial **[PENDIENTE P-07]**: recomendación conservadora inicial 0,55 aceptado / +0,05 por fuente independiente.
- **Objeto distinto** → contradicción *si* la relación es funcional o el tipo es `fact` con objeto literal único por naturaleza. **[RECOMENDADO]** registro mínimo de relaciones en el servicio (`FUNCTIONAL_RELATIONS = {"has_count", "is_a", ...}` a fijar con los primeros datos): con registro → ambos pasan a `disputed`; sin registro → también `disputed` por defecto conservador, salvo `opinion/preference` (pueden coexistir como tales, nunca como hechos). Nada se borra jamás por contradicción.
- **Nuevo sin conflicto** → `accepted` con confianza baja-media; la redacción debe expresarlo con cautela proporcional (“me enseñaron que…”) — así lo manda la plantilla de respuesta del backend, no el humor del modelo.
- **Manipulación/inapropiado** → `rejected` con motivo en la aportación; el texto sensible no se conserva (Fase E).

La `relation` propuesta se canonicaliza a slug (`snake_case`); **[RECOMENDADO]** conservar la propuesta original solo dentro del texto íntegro de la aportación (ya persistido), sin columna nueva en la primera versión. Si la telemetría muestra a la mascota confundiendo relaciones equivalentes («tiene» vs `has`), la corrección es ampliar el mapa de canonicalización del servicio, no migrar datos.

## 4. Procedencia y qué se guarda (privacidad por diseño)

- **Enseñar:** `Contribution(contribution_type='teaching', original_text=texto íntegro, language, status, created_at)` enlazada a cada claim/alias originado. Obligatorio al aceptar (AUD-09: check de servicio en D, check BD condicional en E).
- **Preguntar/conversar:** **no** se persiste el texto. Solo `AiInvocation` (operación, idioma, tokens, latencia, estado) sin contenido. **[RECOMENDADO]** sin `Contribution` para preguntas en la primera versión.
- **Sesión:** `session_ref` opaca (UUID generado por el frontend, sin identidad ni IP incrustadas). Sirve para throttle y continuidad de demo; no es una cuenta.
- **Público:** la mascota puede revelar idioma y fecha de origen de un conocimiento (“aprendido en español”), nunca la sesión que lo aportó.
- **Retención:** plazos **[PENDIENTE P-10]**; la beta pública no se abre sin ellos (Fase H). Hasta entonces, todo en local.

## 5. Recuperación (Fase C)

`retrieval.py` devuelve un objeto para la respuesta:

```python
class RetrievalResult:
    status: Literal["known", "disputed", "unknown", "ambiguous"]
    concept: ConceptRef | None
    claims: list[ClaimView]          # acotado (propuesto: máx. 5)
    learned_from_language: str | None
```

Algoritmo:

1. **Resolver el término en la pregunta**, en orden: alias conocidos presentes en el texto (coincidencia normalizada por subcadena/términos — funciona sin espacios para CJK) → si hay ambiguos, contexto/`resolve_alias` → si no hay ninguno, propuesta del proveedor (`propose_concept` o extracción sobre la pregunta) validada contra alias/`canonical_key` → si tampoco, `unknown`.
2. **Recuperar** claims `accepted` y `disputed` del concepto (profundidad 1: sujeto→relaciones→objetos literales/conceptos con su alias en el idioma pedido si existe).
3. **Decidir el estado en backend:** sin claims → `unknown` (respuesta plantilla, sin IA). Solo aceptados → `known`. Aceptado+disputado en conflicto → `disputed` (la redacción lo dice). Ambigüedad irresoluble → `unknown` con invitación a precisar.
4. **Contexto al modelo:** concepto (término en el idioma de la pregunta si hay alias; si no, `canonical_key` solo como referencia interna opaca), claims con refs `c1..cn`, resumen de personalidad, estado. Nunca la BD entera, nunca otras conversaciones.

## 6. Búsqueda: qué basta y cuándo escalar (sin tecnología por moda)

| Técnica | Cuándo | Justificación exigible |
|---|---|---|
| Exacto sobre índice `(language, normalized_term)` | Desde el día 1 | Ya existe; cubre alias enseñados/propuestos |
| Coincidencia de alias dentro de texto | Fase C | Resuelve “¿Cuántos corazones tiene un pulpo?” sin IA en lo común |
| `pg_trgm` (extensión del mismo PostgreSQL) | Si la tasa de alias no encontrados con variantes ortográficas es medible | Sin servicio nuevo; se evalúa con `ai_invocations`/métricas de `unknown` |
| Embeddings + `pgvector` (mismo PostgreSQL) | Fase 8 del spec: solo si exacto+IA pierde conceptos de forma medida | Exige modelo multilingüe verificado por idioma (P-13), migración aditiva (`vector` en alias/concepto), umbrales calibrados y margen de ambigüedad; coste de API despreciable, coste real = calibración |
| Grafo externo (Neo4j, etc.) | Nunca en la planificación actual | Los claims ya son aristas SQL; profundidad >1 no está en el producto |

## 7. Experiencias derivadas (`memories`)

Se escriben **dentro de la misma transacción** que causa el hecho, con `kind` de un catálogo corto: `learning` (primer claim de un concepto), `discovery` (primer alias en un idioma), `milestone` (hitos 10/100/1000 conceptos cuando existan), `dispute` (primera contradicción de un concepto). `description` en el idioma del hecho + `language` de origen. Sin eventos por usuario ni por sesión: son hitos de la mascota, no un feed social. El diario público se expone en Fase F/G.

## 8. Implementado en el Sprint 2 (solo lectura)

Servicio `apps/api/worldpet/retrieval.py` + endpoint `POST /api/ask`:

- **Resolución:** coincidencia exacta normalizada de alias dentro de la
  pregunta (token completo en escrituras con espacios; subcadena en
  CJK/RTL), primero en el idioma declarado y, si no hay candidatos, en
  cualquier idioma. Sin IA en la resolución (la propuesta de concepto por
  IA queda para la fase de enseñanza).
- **Ambigüedad:** si un término apunta a varios conceptos, se desambigua
  solo con alias únicos presentes en la pregunta (contexto); sin ganador
  claro → `AMBIGUOUS` (sin mezclar claims, sin elegir el primero, sin IA).
- **Clasificación (backend):** `KNOWN` si hay ≥1 claim aceptado sin objetos
  distintos para la misma relación+tipo; `DISPUTED` si hay objetos
  distintos en un grupo o si solo existen claims disputados; `UNKNOWN` si
  no hay concepto o no hay claims aceptados/disputados. Se consideran como
  máximo 5 claims (`MAX_RETRIEVED_CLAIMS`, provisional).
- **Generación:** solo en `KNOWN`, vía `generate_pet_response` +
  `invoke_and_record`, con refs opacas `c1..cn`; refs fuera de lo permitido
  o cualquier error del proveedor → plantilla conservadora desde el claim
  almacenado (`ai_used=false`). `UNKNOWN`/`DISPUTED`/`AMBIGUOUS` responden
  con plantilla localizada sin llamar al proveedor.
- **Procedencia:** interna vía `claim_sources` (de ahí sale
  `learned_from_language`); la API nunca expone personas, sesiones ni IDs.
- **Limitaciones:** sin alias en el idioma de la pregunta → `unknown`;
  la clasificación no infiere la relación exacta preguntada; la validación
  de la redacción es estructural (refs), no semántica perfecta.

## 9. Evolución del esquema (migraciones futuras, aditivas)

- `0002` (Fase A): checks AUD-06 + higiene AUD-03 (solo settings).
- `0003` (candidata, Fase E): catálogo BD de estados de `Contribution` si la moderación lo necesita; check condicional de `original_text`. Índices nuevos solo si `EXPLAIN` lo pide.
- Sin migraciones de embeddings en esta planificación (Fase 8, P-13).

## 10. Implementado en el Sprint 3 (enseñanza)

`worldpet/learning.py` + `POST /api/interactions/teach` (detalle de flujo en
`teaching-and-conversation-flows.md`):

- Resolución backend por `canonical_key`/alias exacto; varios candidatos sin
  ganador ⇒ aportación guardada `pending_review`, cero claims. Nunca se
  fusionan conceptos por nombre parecido.
- Dedup por (sujeto, relación canonicalizada, tipo, objeto normalizado):
  duplicado ⇒ nueva `ClaimSource`, `source_count` recalculado; confianza
  +0.05 (tope 0.95) solo si la sesión difiere de las fuentes existentes.
  Reintento de la misma sesión con el mismo texto: respuesta `duplicate`
  inmediata, sin llamada IA ni filas nuevas (idempotencia).
- Contradicción (mismo grupo, objeto distinto): el claim nuevo nace
  `disputed` y los aceptados del grupo pasan a `disputed`; la recuperación
  del Sprint 2 lo clasifica `DISPUTED` sin elegir versión.
- Atomicidad total en `transaction.atomic()` (aportación → concepto/alias →
  claims/fuentes → recuerdo). Un fallo a mitad revierte todo (test con
  inyección de fallo). `get_or_create` + uniques de BD para carreras de
  creación de concepto/alias.
- Lo enseñado queda en la MISMA memoria que lee `/api/ask`: enseñar ES y
  preguntar EN recupera el mismo concepto si hay alias (probado E2E).

## 11. Evaluación Sprint 4 (preparación)

El harness (`worldpet/evaluation/`) incluye secuencias de memoria sobre la
BD de tests: duplicado exacto y semántico sin claims extra, contradicción
conservada como `disputed`, y el caso de **contextos diferentes** que hoy
también se marca `disputed` (limitación: el esquema no guarda contexto;
resolverlo exigiría decisión del propietario, no se ha hecho). Los casos
se ejecutan en tests con transporte simulado; en modo real exigen BD
aislada. Resultados simulados en `docs/provider-verification.md`.

## 12. Canonicalización de relaciones y variantes de alias (Sprint 5)

Las relaciones propuestas por el modelo ya no se guardan como texto libre:
`relations.canonicalize_relation` las convierte en claves del backend —
`has_quantity_<atributo>` para cantidad/posesión (con diccionario de
atributos ES→EN: corazón/corazones/heart(s)→heart; desconocidos sin
fusionar), `lives_in` para hábitat y slug conservador para el resto— y la
igualdad de objeto cuantitativa (`3` ≡ `"tres corazones"` ≡
`"three hearts"`) permite deduplicar y disputar entre formulaciones e
idiomas. Esto corrige el fallo de la batería real (relaciones
`has`/`has_number_of_hearts`/`has_heart_count`/`has_two` dispares).

Los alias se resuelven además por variantes morfológicas singular/plural
ES/EN deterministas (`textnorm.alias_variants`, con excepciones; sin
toque a otros idiomas), calculadas al buscar: guardar `pulpos` ya
responde a «pulpo» sin fusionar homónimos (`bank` sigue ambiguo).

Las secuencias de evaluación de memoria se aíslan por caso con savepoint
y rollback en el runner. Sin migración: la relación original sigue
trazable en el texto íntegro de la aportación.

## 13. Fusión intra-propuesta y alias seguros (Sprint 6)

Una extracción puede emitir el mismo hecho dos veces (`has -> heart` y
`has_heart_count -> 3`). `learning._fuse_proposal_claims` lo normaliza
antes de persistir: en grupos `has_quantity_*` con cantidades presentes,
las claims de solo-atributo se absorben en las cuantitativas y las
cantidades iguales se reducen a una; incompatibles se conservan para el
paso de contradicción. Nunca entre atributos, contextos ni conceptos
distintos.

Para alias: lexicón ES<->EN acotado en `textnorm` (sin traducciones
inventadas ni homónimos); al enseñar se inserta el alias equivalente solo
si está en el lexicón, y la recuperación además admite la
`canonical_key` como término de búsqueda. Verificado solo en simulado;
la confirmación real del escenario A queda pendiente de autorización.

## 14. Aprendizaje relacional (S2d)

- **Esquema:** `knowledge_claims` añade `qualifiers` (contexto/marco) y
  `polarity` (`affirm|deny`) más el índice inverso `(relation, object_concept)`.
  No se crean tablas nuevas: acciones y propiedades son conceptos normales
  (`volar`, `motor`, `ala`) y los predicados canónicos (`is_a`, `can`,
  `has_part`, `uses`, `lives_in`, `located_in`, `made_of`, `causes`,
  `has_quantity_*`, `has_property`, `related_to`) viven en `relations.py`.
- **Extracción:** una propuesta puede traer varios conceptos con `ref` local y
  varias claims con `subject_ref`/`object_ref`, `qualifiers` y `polarity`.
  Antes de llamar al extractor, el backend busca conceptos existentes
  mencionados en el texto y se los pasa como `ConceptRef`; el proveedor puede
  devolver `candidate_id` solo si es uno de los suyos y el backend lo valida.
- **Fusión:** mismo sujeto+relación+tipo+contexto+objeto+polaridad = duplicado
  (fuente/confianza); mismo contexto con objeto o polaridad distintos = disputa;
  distinto `qualifiers` = contextos que conviven. Los alias se resuelven también
  por variantes singular/plural ES/EN; los homónimos siguen siendo ambiguos.
- **Recuperación:** varios conceptos mencionados con términos propios se
  recuperan juntos (comparación); una pregunta de sujetos («¿quién/qué puede
  volar?») ejecuta consulta inversa aunque la acción ya tenga definición
  («¿qué es volar?» sigue devolviendo la definición). La resolución de alias
  admite variantes sin tilde como pista de búsqueda (sin crear alias ni
  fusionar conceptos). Las preguntas compuestas separan partes conocidas y
  partes sin memoria para responder ambas con honestidad. La generación recibe
  `concepts`, sujeto, `qualifiers` y `polarity` por claim, con refs validadas;
  sin proveedor hay una frase natural determinista desde los claims (nunca
  relaciones crudas).
- **Razonador Fase 2 (`reasoning.py`):** `instance_of` y `subclass_of` son
  relaciones separadas; `is_a` legado se muestra pero no infiere. Reglas
  explícitas: transitividad de `subclass_of` (máx. 3 saltos), herencia de
  propiedades (`INHERITABLE_RELATIONS`) con excepciones más específicas que
  mandan sin disputa, y pertenencia transitiva. Los derivados no se persisten
  en `knowledge_claims`: llevan premisas, regla y confianza mínima, y se
  invalidan al retirar/disputar una premisa. `reported`, `disputed`,
  `retracted`, cuantificador `unknown`, `is_a` legado y relaciones no
  permitidas nunca son premisa. Dos padres en conflicto devuelven duda
  (`multiple_inheritance_conflict`) sin elegir al azar; el fallback verbaliza
  herencia y cautela (`Normalmente, ...`).
- **Consolidación Fase 5:** `ClaimSource.modality` separa fuentes afirmadas
  de citas; la confianza se recalcula desde identidades independientes con
  bonus decreciente y tope, detectando ráfagas coordinadas (≥3 en 30 min) que
  no promueven a `supported`. `manage.py consolidate_memory [--dry-run]`.
  Runbook manual recomendado (sin cron/Celery mientras no se mida la
  necesidad): `consolidate_memory --dry-run` y aplicar si procede;
  `repair_false_disputes [--dry-run]` tras cambios de semántica de
  relaciones; `report_duplicate_claims` (solo lectura) para revisar
  duplicados por `qualifiers` antes de decidir cualquier fusión.
  **Consenso social (v3):** `consensus.py` calcula apoyo por claim con
  postura vigente por cuenta (una persona = un apoyo en el grupo), ventana
  temporal, días distintos y clústeres anti-ráfaga/copia; promueve a
  `accepted` solo con umbrales configurables (`CONSENSUS_*`, provisionales
  P-07/P-15), con guarda extra en conceptos centrales e histéresis para
  revertir; la minoría queda `disputed` (no se borra). `answer_contradiction`
  aporta apoyo, no retracta; las disputas responden con tendencia por apoyo
  (sin IA). `manage.py consolidate_consensus` / `report_claim_support`;
  `refresh_support_snapshots` materializa apoyo (`claim_support_snapshots`)
  para informes/escala; peso de fiabilidad opaco y acotado por cuenta
  (`RELIABILITY_MIN_WEIGHT..MAX_WEIGHT`, cuenta nueva = mínimo).
  Vigencia: `valid_from/valid_to` cierran valores sustituidos con marcas
  explícitas de cambio («ahora», «ya no»), conservando el histórico.
  Sinónimos léxicos ES/EN controlados amplían solo la búsqueda (nunca crean
  alias ni fusionan conceptos).
- **Evaluación v4:** banco ES/EN (`evaluation/learning_cases.py`,
  `reasoning_cases.py`), métricas (`evaluation/metrics.py`), runners y comandos
  `evaluate_learning` / `evaluate_reasoning` (`canned` en CI; `live` manual con
  BD test/eval y corte de llamadas). Rúbrica en
  `docs/architecture/evaluation-rubric.md`; el split `test` no se toca al ajustar
  prompts/reglas. Evidencia reforzada: cita literal + mención del objeto literal;
  cobertura de cifras/negaciones se registra como aviso. La autocorrección con
  «ahora…/ya no…» solo cierra claims del propio autor; una cuenta distinta no
  sobrescribe hechos globales ajenos. Hechos derivados explican sus premisas y
  `classify_question` enruta tipos de pregunta sin IA.
- **Límites v1:** sin corrección/supersesión explícita todavía; sin
  transitividad causal/uses/has_part; qualifiers como JSON normalizado sin
  catálogo cerrado; `has_quantity_*` no se hereda aún; la evaluación
  multi-dominio real con OpenCode Go queda pendiente de prueba manual
  autorizada.
