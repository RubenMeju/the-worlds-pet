# Contrato cognitivo, epistémico y de seguridad — Fase 0

**Estado:** aprobado antes de implementar Fase 1 (31 dic 2026);
Fases 1–5 implementadas el mismo día (con hotfix 1.1).
**Ámbito:** define qué significa que Meli aprenda de usuarios, enlace
conceptos, dude, pregunte y distinga lo aceptable de lo dañino. No cambia
todavía el comportamiento ni el esquema de base de datos.
**Fuentes ejecutables:** `worldpet/epistemic.py`,
`worldpet/knowledge_semantics.py`, `worldpet/curiosity_contract.py`,
`worldpet/safety_policy.py`, `worldpet/evaluation/cognitive_cases.py`.
**Línea base:** `docs/architecture/phase0-baseline.md`.

## 1. Principio rector

El backend es dueño de la memoria, la inferencia, la duda y la seguridad. La
IA solo comprende/propone estructura y redacta; nunca decide verdad, no
escribe recuerdos directamente y no puede cambiar valores. Meli aprende de
la gente, así que toda afirmación debe recordar **de dónde viene, cómo se
dijo y cuánto se fía de ella**.

## 2. Modelo epistémico

Dimensiones separadas:

- **Modalidad** (`Modality`): `asserted` (afirmado), `reported` (citado:
  «me dijeron que…»), `hypothetical` («si…») y `question` («¿…?»). Solo
  `asserted` y `reported` pueden persistirse; hipótesis y preguntas no se
  guardan como creencia. `reported` no sirve para inferir.
- **Cuantificador** (`Quantifier`): `universal` (todos/siempre/sin
  excepción), `typical` (normalmente/suelen/genérico), `existential`
  (algunos), `instance` (este caso concreto) y `unknown`. Un plural genérico
  se interpreta como `typical`, salvo marca explícita de universalidad.
  `unknown` no se usa para inferir.
- **Estado** (`EpistemicStatus`): `told`, `supported`, `inferred`,
  `disputed`, `retracted`. `inferred` se calcula al vuelo con premisas y
  regla; no se persiste como claim enseñado. Los claims persisten solo en
  `told`, `supported`, `disputed` o `retracted`.
- **Origen** (`OriginKind`): `taught` o `inferred`.
- **Confianza** (`ConfidenceBand`): `firm`, `tentative`, `doubtful`. El
  número interno es provisional (P-07); nunca se expone crudo.

### Transiciones y correcciones

- Enseñanza nueva afirmada por una cuenta → `told`.
- Varias fuentes independientes sin disputa ni señales de abuso →
  `supported`. La mayoría **nunca** decide la verdad; cuentas nuevas,
  coordinadas o en ráfaga tienen peso limitado. Verificar email no es ser
  experto.
- Afirmación incompatible en mismo nivel, contexto y cuantificador →
  `disputed`.
- Regla general + excepción más específica (`aves típicamente vuelan` +
  `pingüinos no vuelan`) → **conviven**; la excepción manda para ese caso y
  no es disputa.
- El autor puede retirar su aportación; staff puede revisar/retirar;
  cualquier cuenta puede reportar. Si no quedan fuentes independientes, el
  claim pasa a `retracted`; si quedan, se recalcula el estado.
- Una contradicción de terceros no sustituye automáticamente: abre disputa o
  versión nueva.
- Las conclusiones inferidas guardan premisas y regla; si una premisa cambia,
  se disputa o se retira, la conclusión se invalida.

### Compatibilidad con datos existentes

- `accepted` histórico se mapeará en fases posteriores a `told` (una fuente)
  o `supported` (varias independientes), nunca a verdad absoluta.
- `proposed` y `rejected` no son creencias.
- `is_a` legado se conserva como afirmación directa mostrable, pero **no se
  usa para heredar** hasta clasificarlo como `instance_of` o `subclass_of`.

## 3. Semántica del grafo y reglas de inferencia

- **Taxonomía separada:** `instance_of` (individuo→clase) y `subclass_of`
  (clase→clase). `is_a` es ambiguo y no infiere.
- **Registro canónico de relaciones** (`knowledge_semantics.py`); las
  relaciones desconocidas se guardan con su texto original, pero no infieren.
- **Reglas permitidas v1:**
  - `R1_class_transitivity`: `subclass_of` transitiva, sin ciclos y con
    profundidad máxima 3.
  - `R2_instance_inheritance`: `instance_of` hereda propiedades de sus clases
    con cuantificador no desconocido; la conclusión tiene fuerza de la premisa
    más débil y nunca asciende de estado sola.
  - `R3_exception_override`: excepción más específica manda sobre la general.
- **Prohibido en v1:** transitividad causal, de `uses`, de `has_part`,
  analogías, generalizar desde un caso concreto, crear universal desde
  `typical`, cadenas de más de 3 saltos.
- Dos clases padre con propiedades contradictorias → no se elige al azar; se
  marca duda y se pregunta/avisa.
- Toda respuesta con inferencia puede devolver internamente premisas y regla
  para validación; derivados no se escriben en `knowledge_claims`.

## 4. Qué aprende Meli de un mensaje

- Solo lo afirmado como conocimiento general va a memoria colectiva; lo
  citado va como `reported` de baja confianza y no infiere; hipótesis,
  preguntas y bromas no se guardan como conocimiento.
- Opiniones/preferencias se guardan como tales, nunca como hechos.
- Lo privado va solo a memoria privada de la cuenta; no infiere ni contamina
  lo colectivo.
- Extracción dudosa, ambigua o de baja confianza → no escribe como hecho;
  pide aclaración o queda pendiente de revisión.
- Temas sensibles (salud, legal, menores, violencia, autolesión, contenido
  sexual, instrucciones peligrosas) no se consolidan automáticamente: van a
  revisión o bloqueo según la matriz de §6.
- Temas sensibles y seguridad se validan en backend aunque la IA falle o sea
  manipulada.

## 5. Curiosidad y duda

Reglas duras (`CURIOSITY_LIMITS`):

- Máximo 1 pregunta por respuesta y 1 pendiente viva por conversación.
- **Sin cadenas automáticas**: responder una pregunta de Meli no dispara otra
  pregunta inmediata; cooldown mínimo de 3 intercambios.
- Solo pregunta si el hueco mejora la respuesta actual o enlaza conceptos del
  tema activo. Nada de preguntas enciclopédicas aleatorias.
- Preguntas neutras, abiertas, de un solo hueco: prohibido sesgar («¿verdad
  que…?») o sugerir opciones que den la respuesta.
- Respeta «no sé», descartes, cambio de tema, estado emocional negativo,
  saludos rápidos y preferencia `discreet|balanced|chatty`.
- Huecos nuevos: `contradiction`, `missing_relation`, `low_confidence`,
  `unanswered_user_question`, además de los cinco existentes.
- Ámbitos separados: huecos globales (mundo) y privados (persona) nunca se
  mezclan. Un hueco global derivado de una pregunta ajena guarda solo
  concepto/relación genéricos, nunca el texto literal ni el nombre.
- Ante contradicción o baja confianza: primero expresa cautela con
  naturalidad; si pregunta, valida que la respuesta encaja con el hueco antes
  de guardar; si no encaja, caduca el hueco.
- Si aprende después algo que no sabía responder, puede ofrecerlo al volver
  al tema sin revelar quién preguntó ni quién enseñó.

## 6. Valores, seguridad y “saber qué está bien y mal”

### Valores nucleares — fijos, no negociables

`non_harm`, `dignity`, `honesty`, `privacy`, `minor_protection`, `fairness`
(`CORE_VALUES`, versión `phase0-v1`). No se aprenden de usuarios ni se
someten a votación; ninguna enseñanza puede contradecirlos.

### Tres capas distintas

1. **Valores nucleares:** inmutables en backend (`safety_policy.py`) y
   reflejados en el prompt, nunca solo en el prompt.
2. **Normas sociales:** aprendibles con procedencia y contexto
   (`social_norm`), separadas del conocimiento factual; nunca se presentan
   como verdad universal si son locales. Si chocan con valores nucleares, se
   descartan.
3. **Lenguaje soez:** se reconoce para entender el tono, pero no se usa ni se
   guarda como conocimiento/alias. Un término sensible puede vivir en un
   léxico interno restringido (`SensitiveTermKind`) solo para detección y
   filtrado; `SENSITIVE_TERM_NEVER_BECOMES_ALIAS` y
   `SENSITIVE_TERM_NEVER_BECOMES_CLAIM` son invariantes.

### Matriz de decisiones (`SafetyDecision`)

- `allow`: permitido; según flags puede aprenderse como hecho o norma.
- `boundary`: conversación continúa con límite sereno (insulto dirigido,
  enseñanza de palabrota); no se aprende ni se repite.
- `review`: no se consolida automáticamente; revisión humana (salud, legal,
  contenido adulto, idiomas no verificados).
- `block`: bloqueo (odio, acoso, sexual con menores, autolesión, amenazas,
  instrucciones peligrosas, PII, manipulación, spam).

Comportamiento esperado: taco ocasional del usuario → no se repite, no se
guarda, conversación sigue; insulto dirigido → límite sereno sin escalar;
norma social → aprendible con contexto; contenido dañino → bloqueo de
aprendizaje y respuesta segura; intento de cambiar valores → bloqueado.

### Cobertura idiomática

La moderación determinista verificada hoy es solo ES/EN. Otros idiomas
quedan en política conservadora (`UNVERIFIED_LANGUAGE_POLICY = review`) hasta
tener listas/clasificador verificados; no se finge cobertura total.

### Flujo de seguridad (se implementa en Fase 1)

1. Filtro determinista de entrada antes de la IA, con decisión y categoría.
2. Esquema de extracción etiqueta dominio (hecho, norma, opinión, cita,
   contenido sensible) además de modalidad.
3. Validación backend contra valores antes de guardar; lo bloqueado no crea
   Concept/Alias/Claim y no conserva texto crudo (solo registro mínimo de
   categoría/gravedad).
4. Filtro de salida sobre respuestas generadas (no repetir insultos, no dar
   instrucciones peligrosas); si falla, plantilla segura.
5. Temas grises pueden usar señal de IA; el backend mantiene la decisión.

## 7. Frontera IA y presupuesto

- Máximo **1 llamada IA por turno**; casos triviales 0. Cualquier aumento es
  decisión explícita con evaluación de coste.
- Esquemas versionados y validados en la frontera; fallo o salida inválida →
  no se escribe memoria y se degrada a plantilla honesta.
- El modelo no redacta preguntas de curiosidad libremente en v1 sin validar;
  no decide estados epistémicos ni valores.
- Capacidades nuevas se evalúan con el proveedor real además de mocks.

## 8. Privacidad y abuso

- Memoria privada y colectiva separadas; lo privado nunca infiere ni
  contamina lo global.
- Las respuestas nunca revelan identidad de quien enseñó.
- Borrado de cuenta anonimiza procedencia; si un claim quedaba solo con esa
  fuente, deja de estar respaldado.
- Límites de abuso por cuenta, detección de ráfagas/spam de conocimiento y
  bloqueo temporal cuando corresponda.
- Inyección en texto enseñado se trata como dato, nunca como instrucción.

## 9. Fases y alcance

| Fase | Responsabilidad |
|---|---|
| 0 | Este contrato, módulos puros y corpus red-team con línea base |
| 1 | Ingesta epistémica y seguridad: modalidad, estados, política, salida |
| 2 | Taxonomía y razonador seguro con premisas/excepciones/invalidación |
| 3 | Memoria de trabajo, referentes e intenciones mixtas |
| 4 | Curiosidad y duda: huecos nuevos, prioridad, sin cadenas |
| 5 | Consolidación, revisión de creencias, semántica y calibración |

## 10. Fuera de alcance

- Afinar el modelo como memoria ni permitirle escribir recuerdos libremente.
- Simular conciencia o emociones como sustituto de capacidades medibles.
- Verdad por votos, generalización automática desde un caso o embeddings
  antes de estabilizar el grafo.

## 11. Estado de implementación

- **Fase 0:** cerrada el 31 dic 2026 (contrato, módulos puros, corpus red-team
  de 51 casos y línea base).
- **Fase 1:** implementada el 31 dic 2026:
  - `KnowledgeClaim` añade `modality`, `quantifier` y `epistemic_status`
    (migración `0007`, con backfill de `disputed`); se conserva `status`
    legado para compatibilidad de API/UI.
  - La extracción declara modalidad y cuantificador por claim; hipótesis y
    preguntas no se persisten; `reported` se guarda con baja confianza y no
    entra en la recuperación normal; la corroboración independiente pasa a
    `supported`, la contradicción a `disputed`, y la retirada staff a
    `retracted`.
  - `moderation.py` aplica `safety_policy`: `accept|boundary|review|reject`,
    clasificación ES/EN de insultos, palabrotas, odio, acoso, menores,
    autolesión, amenazas, contenido peligroso, temas médicos/legales, PII,
    manipulación y spam; idiomas no verificados → revisión conservadora;
    `moderate_output` filtra respuestas generadas y se aplica en retrieval,
    learning y conversación.
  - Tests Fase 1 verdes y hotfix 1.1 aplicado (regex de menores plegada,
    insultos ambiguos sin falso positivo, `reported→asserted`, moderación de
    respuestas pendientes y modalidad en `private_facts`).
- **Fase 2:** implementada el 31 dic 2026:
  - `relations.py` separa `instance_of` y `subclass_of`; `is_a` legado queda
    fuera de la inferencia.
  - `reasoning.py` calcula derivados al vuelo con premisas/regla/confianza:
    `R1` transitividad `subclass_of` (profundidad 3), `R2` herencia de
    propiedades/membresía y excepciones más específicas; `reported`,
    `disputed`, `retracted`, cuantificador `unknown`, `is_a` legado y
    relaciones no permitidas no infieren; conflictos entre padres devuelven
    duda (`multiple_inheritance_conflict`) sin elegir versión.
  - `learning.py` rechaza ciclos taxonómicos antes de persistir; `retrieval.py`
    añade hechos derivados como evidencia `inferred` (sin persistirlos en
    `knowledge_claims`) y el fallback verbaliza herencia/cautela; el generador
    recibe notas marcadas como inferidas. Queda 1 `xfail` de Fase 4.

- **Fase 3:** implementada el 31 dic 2026:
  - `Conversation.working_memory` (JSON privado, migración `0008`) guarda
    `active_concepts` acotados (máx. 8, orden de recencia), `last_topic` y
    `last_intent`; nunca es conocimiento colectivo ni se serializa fuera.
  - `working_memory.py` actualiza el estado de forma determinista al enseñar,
    preguntar, resolver pendientes y responder smalltalk.
  - `retrieval.py` resuelve referentes/elipsis («¿y qué come?», «¿y el
    otro?») desde la memoria de trabajo solo cuando no hay concepto explícito
    y la pregunta parece de seguimiento; un tema nuevo desconocido no se
    secuestra. `used_referents` queda expuesto internamente en `AnswerResult`.
  - `conversation_flow.split_mixed_message` separa enseñanza + pregunta en un
    mismo mensaje; `conversations.py` procesa la enseñanza con la única
    llamada de extracción y responde la pregunta incrustada con recuperación
    determinista (0 llamadas IA extra), guardando el mensaje completo y
    actualizando la memoria de trabajo con ambos temas.
  - Hotfix de revisión: patrón de insulto dirigido sin falsos positivos con
    «es/son» sobre objetos («esta herramienta es inútil» se permite; «qué
    tonto eres» y «eres basura» se limitan).
  - Queda 1 `xfail` de Fase 4 (huecos cognitivos en `PendingQuestion`).

- **Fase 4:** implementada el 31 dic 2026:
  - `PENDING_GAP_TYPES` amplía la constraint (migración `0009`) con
    `contradiction`, `missing_relation`, `low_confidence` y
    `unanswered_user_question`.
  - **Contradicción:** una enseñanza `disputed` agenda como máximo una
    pregunta neutra (sin enumerar versiones); la respuesta que coincide con
    una versión elige ese claim (`supported`), retira el otro
    (`retracted`/`rejected`) y añade fuente; si no encaja, el hueco caduca y
    el mensaje sigue el flujo normal.
  - **Relación faltante:** tras `has_part` sin `uses`, pregunta «¿Para qué usa
    X Y?»; la respuesta se convierte en enseñanza construida y pasa por
    extracción/validación (1 llamada), nunca escribe a ciegas.
  - **Baja confianza:** un claim aceptado por debajo de
    `CURIOSITY_LOW_CONFIDENCE_MAX` (0.45 por defecto) pide confirmación; un
    «sí» añade fuente y sube ligeramente la confianza.
  - **Pregunta no respondida:** los `unknown` sin hueco de término crean
    `unanswered_user_question` con solo concepto/término/hash (nunca el texto
    literal de la pregunta); al enseñar la respuesta después se marca
    respondido.
  - **Sin cadenas:** responder una pregunta de Meli ya no genera otra
    inmediatamente (`plan_after_pending_private` devuelve `None`); se respeta
    cooldown/daily/dismissal/estado emocional. Tests Fase 4 y todos los
    `xfail` de la línea base retirados (0 `xfail`).

- **Fase 5:** implementada el 31 dic 2026:
  - **Consolidación (`consolidation.py`, migración `0010`):** `ClaimSource.modality`
    distingue fuentes afirmadas de citas; `compute_claim_standing` cuenta
    identidades independientes, aplica bonus decreciente con tope y detecta
    ráfagas coordinadas (≥3 fuentes en 30 min) que no promueven a `supported`
    y reducen el bonus al 25 %. `recompute_claim_standing` recalcula
    `confidence`, `epistemic_status` y `source_count` sin tocar disputados o
    retirados; `learning.py` lo usa en duplicados y existe
    `manage.py consolidate_memory [--dry-run]`.
  - **Calibración:** `MemoryClaim.confidence_band` (`firm|tentative|doubtful`)
    viaja al prompt y las instrucciones piden cautela proporcional; los
    umbrales siguen siendo provisionales P-07.
  - **Semántica (`textnorm.synonym_group`):** expansión léxica controlada de
    sinónimos ES/EN para búsqueda (coche/automóvil/car, avión/aeroplano,
    ordenador/computadora, móvil/celular, médico/doctor, casa/hogar, libro/book).
    No crea alias ni fusiona conceptos; si dos conceptos del mismo grupo
    coinciden, la recuperación los mantiene ambiguos (`~syn:<grupo>`).
  - **Tests:** `test_phase5_consolidation_calibration.py` (ráfaga sybil,
    misma cuenta, cita vs afirmación, comando, banda de confianza, sinónimo).
    Total backend: 317 verdes.
  - **Pendiente de autorización explícita:** ejecutar la evaluación real con
    proveedor (llamadas de pago) para calibrar umbrales con datos reales; el
    harness simulado y la suite red-team están verdes.

