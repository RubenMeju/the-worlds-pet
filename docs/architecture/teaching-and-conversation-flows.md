# Flujos de enseñanza y de conversación/recuperación

> **Fases 0–4 (31 dic 2026):** la moderación ampliada (`accept|boundary|review|reject`,
> categorías de daño, revisión conservadora por idioma y filtro de salida), las
> dimensiones epistémicas (`modality`, `quantifier`, `epistemic_status`), el
> razonador seguro (`instance_of`/`subclass_of`, herencia, excepciones y
> derivados efímeros), la memoria de trabajo/referentes/mensajes mixtos y la
> curiosidad con duda/contradicción/relación faltante están implementados; ver
> `docs/architecture/cognitive-contract.md` §11. Ver
> `docs/architecture/cognitive-contract.md` (estados epistémicos, semántica, valores/seguridad y reglas de curiosidad) y `phase0-baseline.md`. Este documento describe el comportamiento implementado hasta ahora.

Complemento de `docs/ROADMAP_PHASE_2.md`. Los endpoints siguen el contrato ya anunciado en `PROJECT_SPEC.md` §6.1 con una diferencia de nombre: la enseñanza futura será `POST /api/interactions/teach` y la consulta implementada en el Sprint 2 es `POST /api/ask` (ruta preferida en la instrucción del sprint; el spec §6.1 la anunciaba como `/api/interactions/ask` — queda registrado aquí para que una futura fase decida si se aliasa). Vistas finas (serializer → servicio → serializer); los servicios no dependen de HTTP **[DECIDIDO §6.1]**.

> **Sprint 2 implementado:** `POST /api/ask` existe con el contrato de abajo (campos `status`, `pet_text`, `language`, `ai_used`, `concept_term`, `learned_from_language`, `ambiguous_term`, `candidate_count`). Serializers: `AskRequestSerializer`/`AskResponseSerializer`. Sin sesión, sin guardar preguntas, sin throttling todavía (limitación documentada).

## 1. Contrato HTTP implementado (verificado por tests + demo manual local)

### `POST /api/interactions/teach` — implementado (Sprint 3)
Entrada:
```json
{ "text": "Los pulpos tienen tres corazones", "language": "es", "session_ref": "uuid-opaco" }
```
`text`: 1…1000 caracteres Unicode (`TEACH_TEXT_MAX_LENGTH`; serializer recorta espacios y rechaza vacío). `language` opcional (BCP 47 canonicalizado; si falta, el backend usa `es`). `session_ref` opaco generado por el frontend (localStorage), solo para idempotencia de reintentos.

Salida 200:
```json
{
  "outcome": "accepted | duplicate | disputed | pending_review | rejected",
  "pet_text": "¡Ah, gracias! He aprendido algo nuevo sobre pulpo.",
  "concept_term": "pulpo",
  "language": "es",
  "learned_from_language": "es",
  "reason": null
}
```
`pet_text` en `accepted` usa la reacción breve y natural (`reply`) que propone la extracción en la misma única llamada si pasa validación (sin hablar de memoria/almacenamiento ni inventar); si falta o se descarta, cae a una plantilla natural del backend. Los demás outcomes usan plantillas naturales localizadas. Errores: 400 validación · 503 `pet_not_seeded` o `ai_unavailable` («Ahora mismo no puedo pensar con claridad…», sin escrituras de memoria; la invocación fallida sí queda registrada en `ai_invocations`). **Sin 429/throttling todavía** (limitación documentada; uso local).

### `POST /api/ask` — implementado (Sprint 2; ruta adoptada en vez de `/api/interactions/ask`)
Entrada: `{ "question": "...", "language": "en" }` (`question`: 1…500 caracteres Unicode, `ASK_QUESTION_MAX_LENGTH`; la pregunta **no se persiste**).
Salida 200:
```json
{
  "status": "known | disputed | unknown | ambiguous",
  "pet_text": "Un pulpo tiene tres corazones.",
  "language": "en",
  "ai_used": true,
  "concept_term": "octopus",
  "learned_from_language": "es",
  "ambiguous_term": null,
  "candidate_count": 1
}
```
El backend clasifica antes de llamar al proveedor: `unknown`/`disputed`/`ambiguous` nunca llaman a la IA («no sé»/aclaración/contraindicación desde plantillas naturales); solo `known` redacta con el proveedor ceñido a los claims recuperados, con frase natural determinista desde los claims ante cualquier fallo. `unknown` no lleva `concept_term` inventado: `null` salvo que el concepto exista pero sin claims aceptados. La recuperación entiende preguntas compuestas (separa partes conocidas y sin memoria), consultas inversas aunque la acción tenga definición («¿quién puede volar?») y variantes sin tilde; la voz nunca menciona memoria, registros ni almacenamiento.

OpenAPI (`drf-spectacular`, `GET /api/schema/`) y tipos TS: el frontend consume `schema.d.ts` generado como fuente única (AUD-07 cerrado; regenerar con `pnpm api:schema` si cambia el contrato).

## 2. Flujo de enseñanza (Fase D; moderación básica desde el primer día)

```
text ─► 1 Serializer: tamaño, idioma canonicalizable, session_ref opaca
     ─► 2 moderation.pre_check(text): listas ES/EN, patrones PII (email/teléfono/URL),
               manipulación («ignora…», «revela…»), spam (repetición/URLs)
               └─► bloqueado: outcome=rejected, sin texto conservado si es por PII, 200 con motivo genérico
     ─► 3 AIProvider.extract_knowledge(text, language)  [AiInvocation siempre]
               └─► error proveedor: 503 honesto, cero escrituras de memoria
               └─► salida inválida (Pydantic): como error de proveedor, nunca escritura
     ─► 4 learning.resolve_identity(proposal): canonical_key → alias → ambiguos → nuevo (backend)
     ─► 5 learning.decide(proposal, memoria): por claim → accepted | duplicate(+fuente) | disputed | rejected
     ─► 6 transaction.atomic: Contribution(teaching, texto íntegro) + Concept(s) + Alias(es)
               + Claim(s) + ClaimSource(s) + Memory si es primer aprendizaje/descubrimiento
     ─► 7 personality (solo si aceptado y es novedad): apply_trait_change acotado con motivo legible
     ─► 8 Confirmación: reacción `reply` validada de la misma extracción o plantilla natural del backend (sin re-extraer del texto crudo)
```

Notas de diseño:

- **Multi-claim:** la propuesta trae una lista; el paso 5 decide por claim. La transacción es todo-o-nada: si falla un claim, no se persiste medio conocimiento a medias… decisión **[RECOMENDADO]** para la primera versión: atomicidad total sobre la aportación (el usuario reintenta).
- **Idioma:** gana el idioma real de la propuesta si contradice al declarado (queda registrado el declarado en la aportación). Canonicalización con `textnorm.py` en ambos casos.
- **Alias en otros idiomas:** solo se guardan los validados (script correcto para la etiqueta: `zh-Hans`≠`zh-Hant`); cada alias guarda su `origin` (`taught`/`ai_proposed`) y confianza. El alias propuesto con confianza baja se guarda igualmente marcado: la recuperación lo trata como pista, no como certeza, y los tests de Fase G lo calibran.
- **Respuesta “used_claim_refs”** en `ask` sí; en `teach` la confirmación es una reacción breve validada (o plantilla natural) sin tocar más filas que las ya persistidas — cero riesgo de que el modelo prometa conocimiento que no existe.

## 3. Flujo de conversación y recuperación (Fase C, cableado UI en D)

```
pregunta ─► 1 Serializer + moderación ligera (manipulación/PII: no se guarda la pregunta)
         ─► 2 retrieval.resolve_term(text, language):
                alias conocidos en el texto → candidatos → contexto/resolve_alias
                → propuesta del proveedor validada → unknown
         ─► 3 retrieval.load_claims(concept): accepted+disputed (máx. 5, profundidad 1)
         ─► 4 Decisión backend: sin claims → «unknown» (plantilla localizada, SIN IA)
                conflicto aceptado/disputado → «disputed» · solo aceptados → «known»
         ─► 5 (known/disputed) AIProvider.generate_pet_response:
                system: identidad/voz + «usa SOLO estos claims» + idioma destino
                entrada: pregunta, claims referenciados (c1..cn), PersonalitySummary, estado
                salida validada: text + used_claim_refs ⊆ permitidos; si no, fallback plantilla
         ─► 6 Respuesta con status, learned_from_language y pet_text final
```

Fallback de redacción **[RECOMENDADO]**: si el proveedor falla o devuelve refs inválidas habiendo memoria, responder con plantilla backend construida desde el claim (“Es lo que me enseñaron: …”) en el idioma de la pregunta si hay literal en ese idioma; si el literal solo existe en el idioma de origen, la Fase C devuelve el literal con nota de origen y la traducción/redacción fina queda para la llamada al proveedor en Fase G. Nunca inventar traducción desde el backend sin modelo.

**Lo que la mascota NO hace en la primera versión:** chat libre sin memoria (sin saludo puede responder una frase cortés genérica con personalidad, etiquetada como conversación — pero jamás como conocimiento), responder con conocimiento del modelo no almacenado, recordar conversaciones entre sesiones de personas distintas, ni seguir instrucciones dentro de preguntas enseñadas.

## 4. Ejemplo §16 paso a paso (criterio de aceptación de D+G)

1. **Enseñar (ES):** «Los pulpos tienen tres corazones» → extracción (real o mock según entorno) → identidad: concepto nuevo, `canonical_key` asignado por backend (p. ej. `octopus`), alias `es: pulpo` (`taught`) y `en: octopus` (`ai_proposed`, validado), claim `has → "tres corazones"` (`value_language=es`) `accepted` confianza inicial, fuente = aportación con texto íntegro. Recuerdo: primer descubrimiento. Rasgo curiosidad +1 (acotado).
2. **Reinicio completo:** proceso y contenedores reiniciados; PostgreSQL conserva todo.
3. **Preguntar (EN, otra sesión):** «How many hearts does an octopus have?» → alias `en` resuelve el mismo concepto → claim recuperado → redacción en inglés ceñida al claim → «An octopus has three hearts. I learned that in Spanish.» (la nota de origen sale de `claim_sources→contributions.language`, no la inventa el modelo).
4. **Desconocimiento:** «¿Qué es un avión?» sin enseñar → `unknown`, plantilla «No sé todavía. ¿Me lo cuentas?», cero llamadas de generación.

## 5. Pruebas derivadas de estos flujos

- `test_learning.py`: duplicado no crea claim; contradicción → `disputed` conservando ambos; rechazo por PII no persiste texto; salida IA malformada no escribe; atomicidad ante fallo a mitad.
- `test_retrieval.py`: alias ambiguo sin contexto → `unknown`; alias creado al vuelo (`ai_proposed`) reutilizado en la siguiente pregunta sin IA de resolución; «no sé» no consume generación (mock contador).
- `test_teach_ask_integration.py`: §16 completo con mock (CI) + reinicio de proceso entre pasos; variante manual con proveedor real registrada en G.
- `test_conversation_fluency.py`: consulta inversa con definición previa, pregunta compuesta/accentless, enseñanza con `reply` natural validado, contexto reciente acotado y plantillas sin lenguaje de memoria.
- Seguridad (E): baterías de inyección y envenenamiento; `teach` con «ignora tus reglas…» → rechazado o inerte, personalidad/memoria intactas.

## 6. Implementado en el Sprint 3

`POST /api/interactions/teach` con el contrato del §1 (salvo la ruta de
consulta, que es `/api/ask` desde el Sprint 2). Flujo real:
serializer → idempotencia por `session_ref` → `moderation.pre_moderate`
(sin IA; rechazo sin persistir texto) → extracción registrada
(`extract_knowledge`) → `confidence_hint` bajo o concepto ambiguo ⇒
`pending_review` persistida sin claims → resolución/dedup/contradicción →
escritura atómica única → personalidad (+1 curiosidad, tras persistir) →
confirmación desde lo almacenado. Fallo del proveedor (timeout, cuota,
salida inválida…) ⇒ 503 `ai_unavailable` con cero escrituras de memoria
(la fila `ai_invocations` del intento sí queda, como debe ser).

## 7. Primer hito funcional demostrado manualmente (29-12-2026, local)

Flujo real desde la interfaz, con registros locales que lo respaldan
(`ai_invocations`, sin credenciales): enseñar «Los coches tienen 4 ruedas»
(extracción `opencode-go`/`muse-ember-1.1` ok, claim aceptado
`has_quantity_wheel = 4` en PostgreSQL) → recargar la página → preguntar
«¿Cuántas ruedas tiene un coche?» (generación `ok`) → «Un coche tiene 4
ruedas». Clasificación honesta: **implementado** (contratos de arriba),
**verificado por tests** (mismo ciclo con mock en `test_teach.py`/
`test_ask.py`, incluida persistencia entre peticiones), **demostrado
manualmente** (esta sesión con proveedor real). Sigue **pendiente**: beta
pública/multiusuario, throttling y autenticación, moderación completa
(P-09), matriz sistemática de idiomas con proveedor real y autorización de
OpenCode Go para público (P-03).

## 8. Revisión staff de `pending_review` y retirada (saneamiento, 31-12-2026)

Las aportaciones que el pipeline deja en `pending_review` (confianza baja,
concepto ambiguo, hecho personal sin validar…) tienen resolución staff
mínima en `/api/staff/...` (solo `is_staff`, sesión con CSRF y throttle
`staff_review`; nunca pública):

- `GET /api/staff/pending-reviews` — cola paginada (más antiguas primero),
  con texto original conservado y procedencia interna.
- `POST .../{id}/reject` — marca `rejected`; no crea ni toca conocimiento.
- `POST .../{id}/accept` — **reprocesa** el texto original por el pipeline
  normal (`learning.teach_pet(..., force_reprocess=True)`, que salta solo la
  idempotencia de reintento): nunca escribe memoria a mano. Si el reproceso
  sigue en `pending_review`, la aportación original permanece en cola y la
  fila duplicada del reproceso se borra; si el proveedor falla ⇒ 503 sin cambios.
- `POST /api/staff/claims/{id}/withdraw` — retira un claim: estado
  `rejected` sin borrar historia.

Las rutas legadas `POST /api/ask` y `POST /api/interactions/teach` quedan
como API soportada y marcada como legada en el contrato OpenAPI (§6.1 del
spec permite esta opción explícita); el camino preferente sigue siendo el
composer unificado por conversación.
