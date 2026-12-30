# THE WORLD'S PET — Roadmap Fase 2: de la fundación a la primera mascota funcional

> **Nota v0.6 (30 dic 2026):** este documento es histórico de la Fase 2 (Sprints 1–7).
> El plan vigente del producto vivo está en `docs/ROADMAP_PRODUCTO_VIVO.md` y las
> decisiones cerradas en `PROJECT_SPEC.md` v0.6 + `docs/implementation-decisions.md`
> (sección «Visión de producto v0.6»). Las fases seguras S0–S7 no contradicen este
> roadmap: lo retoman después de la Fase 3 (cuentas, 3D Pip V4).

**Fecha:** 29 de diciembre de 2026 · **Estado:** documento de planificación + registro de ejecución (Sprints 1–7 implementados en el árbol local, **sin commits todavía** a la espera de la propuesta de commits aprobada por el propietario; primer hito funcional demostrado manualmente el 29-12-2026)
**Base verificada:** repositorio local en `main` @ `3e812b8` («chore: prepare public release of Phase 1»), `PROJECT_SPEC.md` v0.5 (congelado, no modificado), `docs/implementation-decisions.md`, `docs/legal/*`, auditorías locales `docs/final-audit-report.md` y `docs/github-readiness-audit.md`.
**Documentos complementarios:** `docs/architecture/pet-architecture.md`, `docs/architecture/collective-memory.md`, `docs/architecture/teaching-and-conversation-flows.md` (en esta entrega de planificación residen junto a este documento; al aprobarse deben copiarse a `docs/` del repo).

> Este documento **no** redefine `PROJECT_SPEC.md`. Donde el spec deja decisiones pendientes (§17 P-01…P-14), este roadmap las marca como **pendientes de decisión del propietario** y no las inventa. Se distinguen tres clases de afirmaciones: **[DECIDIDO]** (spec/decisiones ya aprobadas), **[RECOMENDADO]** (propuesta de este análisis) y **[PENDIENTE]** (requiere aprobación o verificación).
>
> **Nota de actualización (29-12-2026, tarde):** las secciones 0–10 fueron redactadas como plan antes de implementar la Fase 2; sus afirmaciones en presente («hoy no se puede enseñar…») describen ese momento y quedan **superadas** por los apéndices de estado de ejecución al final del documento (Sprints 2–7 + primer hito funcional). Leyenda de evidencia usada en esos apéndices: **implementado** ≠ **verificado por tests** ≠ **demostrado manualmente** ≠ público/multiusuario (esto último sigue sin existir).

---

## 0. Resumen ejecutivo

**Qué existe realmente.** Una Fase 1 sólida y comprobada: monorepo React/Vite/TS + Django 5.2/DRF/PostgreSQL 17, esquema completo de memoria en una migración (`0001_initial`), mascota singleton garantizada en BD (`id=1`, check + PK no autoincremental), semilla transaccional/idempotente, API de solo lectura (`GET /health`, `GET /api/pet`, OpenAPI `/api/schema/`), abstracción `AIProvider` con mock determinista y estructura `OpenCodeGoProvider` (sin llamadas reales), placeholder visual CSS tras `PetViewport`, i18n ES/EN básico y Docker de producción preparado (no desplegado). Verificado hoy: `manage.py check` OK, pytest **14/14**, Vitest **2/2**, typecheck OK.

**Qué falta.** Todo el bucle vivo: proveedor real, servicios de aprendizaje/recuperación/personalidad evolutiva, endpoints `teach`/`ask`, moderación, throttling, escritura de memoria y cualquier conversación. **Hoy no se puede enseñar nada a la mascota; el mock del pulpo solo existe como fixture de test.**

**Recomendación.** Construir el bucle en seis entregas verticales (A–E + G con F en paralelo acotado): identidad/personalidad como servicio → adaptador real tras `AIProvider` con registro de coste → recuperación desde memoria → enseñanza → validación/moderación → pruebas de continuidad entre idiomas/sesiones. La primera experiencia funcional real llega al cerrar la **Fase D** (enseñar en español → reiniciar → preguntar en inglés en otra sesión). La 3D definitiva sigue después (Fase F), como manda el spec §15/§16.

**Primer trabajo técnico recomendado:** el **Sprint 1** (§10): cerrar AUD-06/AUD-09 antes de la primera escritura, crear el servicio de personalidad, verificar P-03 y hundir el adaptador real con errores tipados + registro `AiInvocation`. Es el trabajo que desbloquea todo lo demás sin crear un chatbot desechable.

---

## 1. Estado real verificado (evidencia, no documentación)

Comprobado sobre el árbol actual (29-12-2026): `git log` = 1 commit en `main` con remoto `origin` configurado; `manage.py check` sin issues; `check --deploy` con 5 warnings en dev (W002/W004/W008/W016/W018 por `DEBUG=true`); `pytest -q` → **14 passed**; `pnpm --filter @worldspet/web run test` → **2 passed**; `typecheck` OK. Inventario de endpoints: solo `health`, `api/pet`, `api/schema/`. Grep en `apps/`: ningún servicio usa `KnowledgeClaim`, `Concept`, `AiInvocation` ni `PersonalityEvent` fuera de modelos/migración/tests del mock.

### 1.1 Clasificación de capacidades

Leyenda: **1**=implementada y comprobada · **2**=parcialmente implementada · **3**=diseñada, no implementada · **4**=pendiente de decisión · **5**=no necesaria todavía.

| Capacidad | Clase | Evidencia |
|---|---|---|
| Estructura monorepo, uv/pnpm, settings por entorno (P-01/P-02 resueltos en `implementation-decisions.md`) | 1 | `pyproject.toml`, `package.json`, `settings.py` |
| Esquema memoria §12 (pet, personality, events, concepts, aliases, claims, contributions, sources, memories, ai_invocations) | 1 (esquema) / 2 (garantías) | `0001_initial.py`; faltan checks AUD-06 |
| Mascota única singleton + semilla concurrente/idempotente | 1 | `services.py:14-57`, `test_pet.py` (6 tests) |
| API lectura + OpenAPI reproducible | 1 | `views.py`, `serializers.py`, `schema.d.ts` regenera idéntico (auditoría 29-12) |
| `AIProvider` Protocol + esquemas Pydantic de frontera | 2 | `ai.py:29-111`; propuesta de un solo claim, respuesta solo texto |
| `MockAIProvider` (pulpo ES/EN, «no sé») | 1 (tests/dev) | `ai.py:114-159`, tests verdes |
| `OpenCodeGoProvider` real | 3 | `ai.py:171-202` lanza `ProviderNotImplementedError`; config validada, claves por env |
| Pipeline de enseñanza §8 / endpoints `teach`/`ask` (§6.1) | 3 | No existen rutas ni servicios; grep = 0 usos de memoria |
| Recuperación de memoria §7 | 3 | Sin código; `MemoryContext` solo lo consume el mock |
| Personalidad persistente (rasgos 50×6, versión) | 2 | Datos + `PersonalityEvent`; sin reglas de evolución ni efecto en tono/animación |
| Frontend shell + `PetViewport` separado del estado | 2 | Placeholder CSS por props (`name/mood/energy`); sin 3D, sin chat |
| i18n ES/EN, `lang` dinámico | 2 | `locales.ts`; `dir` fijo `ltr`, `mood` crudo en inglés visible (AUD-12) |
| Contrato API↔TS | 2 | Tipos manuales usados; `schema.d.ts` generado pero sin importar (AUD-07) |
| Infra Docker dev (solo PG loopback) / prod preparada | 1 preparada / 3 despliegue | Compose validados y builds `--no-cache` RC=0 (auditoría 29-12); sin dominio/TLS/backups reales |
| Seguridad base (secretos fail-closed, CORS acotado, errores genéricos) | 2 | `settings.py:52-58` exige `DJANGO_SECRET_KEY` siempre; sin headers `--deploy` (AUD-02), sin throttling |
| Moderación, anti-spam, retención | 3/4 | Diseñado §14 + drafts legales; P-09/P-10 pendientes |
| Cuentas/identidad de visitante | 3 (Fase 6 spec) | `session_ref` opaca prevista; sin uso |
| 3D (Three.js vs R3F), asset, animaciones | 3/4 | Spike Fase 3 spec (P-05); contrato `PetViewport` ya separa representación |
| Embeddings/pgvector, Celery/Redis, WebSockets, caché | 5 | Descartados hasta medir necesidad (P-13) |
| Nombre/nacimiento/valores semilla definitivos (P-06) | 4 | Provisionales: «Mascota», 50×6, energía 100 |

### 1.2 Discrepancias detectadas entre auditorías previas y el código actual

La evidencia manda sobre los informes. Dos hallazgos que las auditorías locales daban por abiertos **aparecen cerrados en el HEAD actual**: **AUD-01** — `settings.py:52-58` ahora *falla siempre* sin `DJANGO_SECRET_KEY` (sin fallback conocido); **AUD-04** — `.gitignore` ya incluye `*.dump/*.sql/*.sqlite3/*.bak`. Además, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` y `SECURITY.md` ya existen en HEAD (la auditoría de GitHub los daba ausentes). Se recomienda actualizar ambos informes locales en su momento; **no** afecta a este roadmap salvo en que AUD-01/AUD-04 no deben reabrirse como trabajo. AUD-10 (banner v0.4 desactualizado en `implementation-decisions.md`) sigue siendo cosmético y queda para cuando se edite ese documento.

### 1.3 ¿Permite la arquitectura actual evolucionar sin reconstruir?

**Sí, con extensiones aditivas acotadas.** A favor: servicios separados de vistas (`services.py` sin HTTP), `AIProvider` como Protocol con frontera Pydantic, esquema §12 ya creado con la ambigüedad de alias bien resuelta (único por concepto, índice no único de búsqueda), `canonical_key` único controlado por backend, procedencia (`claim_sources`, `source_contribution_id`) y `PetViewport` por props. Puntos que hay que extender *antes* de la primera escritura pública (baratos ahora, caros después):

1. `KnowledgeProposal` admite **un solo claim** y `object_value: str|int` — insuficiente para enseñar varias afirmaciones o valores numéricos/booleanos. **[RECOMENDADO]** ampliar a propuesta con lista de claims antes del endpoint de enseñanza.
2. `PetResponse{text}` no permite auditar qué memoria se usó — extender con referencias opacas a claims usados y estado `known|unknown|disputed` decidido por el backend.
3. Checks de BD para `choices`/`confidence` (AUD-06) y `original_text` obligatorio al enseñar (AUD-09).
4. `services.py` (57 líneas) se quedará pequeño: **[RECOMENDADO]** módulos nuevos `personality.py`, `learning.py`, `retrieval.py`, `moderation.py`, `textnorm.py` junto al existente, sin renombrar lo que funciona.
5. Sin throttling ni límite de cuerpo más allá del defecto de Django; `AllowAny` global — aceptable en solo-lectura, **inaceptable** al abrir escrituras (ver §6 y AUD-02).

---

## 2. Arquitectura funcional propuesta (resumen)

Detalle en `docs/architecture/*.md`. Principio rector **[DECIDIDO, spec §3]**: *la IA propone; el backend decide*. La mascota no es un prompt: su identidad vive en PostgreSQL + reglas de voz versionadas en código.

### 2.1 Identidad y personalidad (fuente persistente, no prompt)

- **Ya persiste:** fila `Pet` (id=1) + `Personality` (6 rasgos 0–100 + `version`) + `PersonalityEvent` (valor anterior/nuevo/motivo). **[RECOMENDADO]** añadir el servicio `personality.py`: (a) resumen cualitativo por bandas (`low/medium/high`, umbrales propuestos 33/66 — P-07 pendiente de calibración) reutilizando el `PersonalitySummary` ya definido en `ai.py`; (b) `apply_trait_change(trait, delta, reason)` con delta acotado (±1–2) y tope por periodo, escribiendo siempre el evento; (c) «voz» de la mascota como constantes de servicio versionadas en el repo (tono curioso/cauteloso, nunca inventar, admitir ignorancia), revisables por PR — no texto libre editable por usuarios ni por el modelo.
- **Mood/energía** siguen separados de los rasgos **[DECIDIDO §9]**: mood como estado calculado por el backend a partir de acciones/tiempo; en la primera versión funcional se mantiene `neutral` salvo reacciones transitorias derivadas de la interacción (aprendido=alegre, desconocido=curiosa), sin motor emocional nuevo.
- Cada respuesta al modelo se genera en el backend desde esa fuente: rasgos→bandas + reglas de voz + estado. Cambiar personalidad = cambiar datos/eventos, nunca reescribir prompts a mano por endpoint.

### 2.2 Cerebro: qué resuelve el modelo y qué resuelve el backend

| El modelo (vía `AIProvider`) | El backend (servicios Django) |
|---|---|
| Extraer propuesta estructurada de la enseñanza (concepto, alias, relación, objeto, tipo, idioma) | Canonicalizar idioma/términos (NFC, case-fold), resolver identidad de conceptos, **asignar `id`/`canonical_key`** |
| Proponer alias equivalentes y resolver ambigüedad entre candidatos opacos | Validar cada alias, deduplicar, detectar contradicciones, decidir aceptar/disputar/rechazar |
| Redactar la respuesta **solo** con los claims recuperados y el resumen de personalidad | Decidir si hay memoria suficiente; si no la hay, responder «no sé» **sin llamar al modelo** |
| Identificar idioma/concepto de una pregunta cuando no hay alias conocido | Registrar `AiInvocation` (tokens, latencia, estado), límites, moderación previa, persistencia transaccional |

Claves de diseño **[RECOMENDADO]**:

- **Honestidad por construcción:** desconocido/disputado lo decide el servicio de recuperación, no el modelo. Si no hay claim aceptado → plantilla localizada «no sé» del backend (cero coste IA, cero invención). Si hay claim, el modelo redacta indicando qué referencias de claim usó; el backend valida que solo cita las permitidas.
- **Salida IA siempre validada** con Pydantic en la frontera; salida inválida = fallo del proveedor, nunca escritura.
- **Errores tipados** nuevos: `ProviderTimeoutError`, `ProviderRateLimitedError`, `ProviderUnavailableError`, `InvalidProviderOutputError` (esta última ya implícita). Reintentos acotados (máx. 2, solo ante timeout/red/5xx, nunca ante validación) con timeout de `AI_TIMEOUT_MS` existente.
- **Proveedor intercambiable:** factoría por `AI_PROVIDER` ya existe (`ai.py:205`). El transporte HTTP se implementa con inyección (callable de transporte con `urllib` stdlib por defecto) para tests sin red y **sin añadir dependencias** en esta fase.
- **Registro obligatorio:** cada llamada (éxito o fallo) crea su `AiInvocation` con proveedor, modelo, operación, idioma, tokens si el proveedor los reporta, latencia y estado. El coste estimado se calcula desde una tabla de precios de configuración (proveedor/modelo), no cableada en la lógica.

### 2.3 Proveedor: evaluación honesta de OpenCode Go (P-03/P-04)

**[DECIDIDO en spec §10]** `OpenCodeGoProvider` es el primer adaptador real del prototipo; el mock queda para tests/dev. La documentación oficial consultada el **29-12-2026** (`https://opencode.ai/docs/go/`) confirma el riesgo ya anotado en el spec:

- Go ($10/mes; Go Plus $40/mes) está **diseñado para coding agents**: exige tráfico «típico de agente de código», user-agent propio y header de sesión `x-opencode-session`. Una conversación pública de una mascota **no es ese tráfico** en los modelos de chat generales.
- **Decisión y embeddings sí** se documentan como utilizables por cualquier cliente (sin header de sesión), a precio de lista.
- Límites: ventana 5 h = 20% de la allowance mensual, semanal = 50%, mensual según modelo (consola); al agotarla, modelos gratuitos o saldo pay-as-you-go («Use balance»).
- Retención por modelo muy variable (0 a 55 días según modelo) — elegir modelo es elegir política de datos.

**[RECOMENDADO]** Estrategia en dos carriles, sin tocar el núcleo:
1. **Prototipo local (Fases A–G en local):** verificar P-03 en un spike corto y documentado (`docs/provider-verification.md` al implementar): endpoint/modelos concretos para extracción y redacción, cuotas reales, retención, identificación de cliente y matriz de idiomas §16 para `es`/`en` primero. Si Go sirve para extracción/redacción *en local*, se usa; si solo encaja decisión/embeddings, la extracción se apoya en esos modelos o se usa el segundo carril.
2. **Público (Fase H):** adaptador pay-as-you-go directo (p. ej. OpenAI/Gemini/Anthropic vía API oficial) tras la misma interfaz `AIProvider`, elegido tras el spike con criterios de idioma, retención y coste — nunca por moda. La memoria en PostgreSQL no se entera del cambio.

Precios de referencia consultados el 29-12-2026 (oficiales; verificar antes de contratar): OpenAI `gpt-5-mini` $0,25/$2,00 por 1M tokens in/out y `text-embedding-3-small` $0,02/1M (`developers.openai.com/api/docs/pricing`); Google Gemini 2.5 Flash-Lite $0,10/$0,40 y Gemini Embedding $0,15/1M (`ai.google.dev/gemini-api/docs/pricing`); Anthropic Claude Haiku 4.5 $1/$5 por 1M (`docs.anthropic.com/en/docs/about-claude/pricing.md`); OpenCode Go: suscripción $10/$40 con allowance incluida (importes exactos por modelo/chat en consola, **no** se inventan aquí). Ver §8 para escenarios.

### 2.4 Memoria colectiva (resumen)

Una sola memoria en PostgreSQL **[DECIDIDO §7]**: conceptos por identidad, alias multilingües no únicos en búsqueda (ambigüedad legítima), claims tipados (`fact|opinion|preference|proposal`) con estado y confianza, fuentes siempre. **[RECOMENDADO]** para la primera versión:

- **Resolución de identidad (solo backend):** `canonical_key` → alias exacto normalizado → candidatos ambiguos (contexto o `resolve_alias` con refs opacas) → propuesta IA de equivalencia validada. Nunca fusionar dos conceptos por compartir palabra ni crear identidad desde el modelo.
- **Relaciones:** el modelo propone `relation`; el backend la canonicaliza (slug estable) manteniendo el texto original en la propuesta registrada vía la aportación. Un registro mínimo de relaciones funcionales (p. ej. cardinalidad) decide cuándo dos objetos distintos = contradicción; sin registro, la regla conservadora es disputar.
- **Contradicciones:** mismo sujeto+relación+tipo con objeto distinto ⇒ ambos `disputed`, ninguno se borra; la mascota lo expresa con cautela. **Duplicados:** nueva fuente, `source_count++`, confianza +Δ acotada (valores exactos: P-07, ajuste empírico tras datos reales).
- **Búsqueda:** exacta sobre `normalized_term` (índice ya existente) + coincidencia de alias dentro del texto de la pregunta. `pg_trgm` solo si la tasa de fallos lo justifica; **embeddings/`pgvector` solo en Fase 8 del spec** contra necesidad medida (P-13) — el coste de embeddings es casi cero; el coste real es complejidad de calibración por idioma. Nada de Neo4j: los claims ya son aristas consultables en SQL con profundidad 1 (suficiente para preguntar por un concepto y sus afirmaciones).
- **Procedencia pública sin personas:** la mascota puede decir «me lo enseñaron en español» (idioma/fecha de la fuente), nunca quién.

### 2.5 Enseñanza y recuperación (resumen)

Flujos paso a paso en `teaching-and-conversation-flows.md`. Reglas no negociables **[RECOMENDADO, alineado con §8/§14]**:

- Enseñar: validar → moderación previa determinista → extracción IA validada → resolución/dedup/contradicción en backend → escritura **atómica** (aportación con texto íntegro + concepto/alias/claims/fuentes/recuerdo) → respuesta de la mascota construida desde lo ya almacenado.
- Preguntar: no se guarda el texto de la pregunta por defecto (metadatos de invocación sí) → resolver término (alias conocido o propuesta IA) → recuperar claims aceptados/disputados acotados → si no hay memoria, «no sé» sin IA → si la hay, redacción IA ceñida a esos claims.
- **Ninguna salida libre del modelo escribe en BD.** Solo los servicios, tras validación.

### 2.6 Experiencias colectivas

`Memory` ya existe. **[RECOMENDADO]** eventos mínimos derivados de actividad real, sin red social: primer concepto aprendido, primer alias en un idioma nuevo, primera disputa, hitos de conteo (10/100 conceptos) cuando existan. Cada evento nace dentro de la transacción que lo causa. El diario público (`GET /api/pet/history`) llega en Fase F/G; la mascota «participa» expresándolo en respuestas al preguntar por novedades, no con un feed.

### 2.7 Visual

`PetViewport` mantiene el contrato (§11 **[DECIDIDO]**): estado → props → representación. En la Fase 2 funcional basta el placeholder CSS actual evolucionado: **[RECOMENDADO]** añadir prop `action` (`idle|thinking|happy|learn|curious`) derivada del resultado de la interacción (la calcula `App.tsx`, no el viewport), ojos que siguen el estado y micro-animaciones CSS (`prefers-reduced-motion` respetado), fallback sin WebGL intacto. El spike Three.js vs React Three Fiber y el asset GLB siguen siendo la Fase 3 del spec (= Fase F aquí, tras demostrar el bucle), con los criterios de §11.

---

## 3. Primera experiencia funcional mínima (objetivo de la Fase D)

Flujo completo y real, sin simulaciones:

1. La persona entra y ve a la única mascota (placeholder expresivo), su nombre provisional y rasgos semilla.
2. Escribe «Hoy te voy a enseñar: los pulpos tienen tres corazones» y pulsa **Enseñar**.
3. El backend modera, extrae con el proveedor configurado (real si `AI_PROVIDER` no es `mock`; el mock solo en tests/dev sin consumo), resuelve la identidad y guarda atómicamente: concepto `octopus` (creado por el backend), alias `pulpo` (es) y `octopus` (en) si la propuesta los trae validados, claim `has → "tres corazones"` aceptado a confianza baja-media con su fuente.
4. La mascota confirma con personalidad usando lo almacenado y registra el recuerdo «primer descubrimiento».
5. En otra sesión (otro `session_ref`, misma BD), pregunta en inglés «How many hearts does an octopus have?».
6. El sistema resuelve `octopus` → mismo concepto, recupera el claim y responde en inglés, pudiendo notar que lo aprendió en español. Tras reiniciar la app, sigue sabiéndolo (persistencia real).
7. Si pregunta por algo nunca enseñado, responde «No sé qué es eso todavía. ¿Me lo enseñas?» sin inventar.

Alcance honesto de esta primera versión: interfaz ES/EN, conversación verificada primero en `es`/`en`, moderación básica ES/EN, sin cuentas, sin 3D, con límites de tasa locales. Nada de esto finge ser el producto final; todo el código es el definitivo (servicios, esquema y proveedor reales).

---

## 4. Seguridad, privacidad y gobernanza (resumen operativo)

Detalle y matriz de amenazas en `pet-architecture.md` §5. Decisiones que deben tomarse **antes de abrir la enseñanza fuera de local** (Fase H), sin inventar obligaciones legales — los textos de `docs/legal/` son borradores provisionales y requieren revisión profesional:

- **P-09 Moderación:** herramienta/listas por idioma verificado, umbrales y quién revisa la cola (propietario/procesos). Un idioma sin moderación adecuada no se declara soportado públicamente.
- **P-10 Retención:** plazos para textos de enseñanza, logs e `AiInvocation`; tratamiento del texto **rechazado** (propuesto: no conservar texto si el rechazo es por datos personales/contenido inapropiado; solo metadatos y motivo) — requiere aprobación expresa.
- **Proveedor de IA público:** compatibilidad contractual de Go para tráfico público (P-03) o migración al carril pay-as-you-go; retención por modelo elegido; datos enviados = contexto mínimo, nunca BD completa ni historiales.
- **Corrección/supresión:** procedimiento para retirar conocimiento o procedencia ante obligación legal/derechos de terceros (principios ya en `MEMORY_POLICY.md`; plazos y verificación pendientes de definir, no inventados).
- **Menores:** audiencia general, sin cuentas en la beta cerrada, sin chat entre usuarios, moderación conservadora por defecto.

Medidas técnicas desde el primer endpoint de escritura **[RECOMENDADO]**: throttling DRF por IP en `teach`/`ask`, `max_length` de serializers (en caracteres Unicode), moderación previa determinista (listas mínimas + patrones de email/teléfono/URL + frases de manipulación), tratamiento de todo texto de usuario y de memoria como **datos, nunca instrucciones** para el modelo, y registro de invocaciones para detectar abuso de coste. El panel de administración de Django **no** está instalado hoy; si la Fase E necesita cola de revisión, se decide entonces entre admin interno protegido o endpoint mínimo autenticado (nunca público anónimo).

---

## 5. Costes y escalabilidad (estimaciones con hipótesis explícitas)

Hipótesis de tokens por operación (a medir en el spike con `AiInvocation`): *preguntar* ≈ 450 in / 80 out; *enseñar* ≈ 350 in / 120 out (una sola llamada de extracción; la confirmación se compone en backend). Factor de seguridad ×1,3 por reintentos/desambiguación. Precios 29-12-2026 (§2.3). Sin embeddings en la primera versión.

| Escenario | Gemini 2.5 Flash-Lite | GPT-5-mini | Claude Haiku 4.5 | OpenCode Go |
|---|---|---|---|---|
| 1.000 interacciones/mes (≈70% ask) | ≈ $0,08 | ≈ $0,29 | ≈ $0,88 | $0 dentro de allowance* |
| 10.000 /mes | ≈ $0,79 | ≈ $2,89 | ≈ $8,80 | $0–10 según modelo/cuota* |
| 100.000 /mes | ≈ $7,90 | ≈ $28,90 | ≈ $88 | valorar Plus/saldo* |
| 1.000.000 /mes | ≈ $79 | ≈ $289 | ≈ $880 | pay-as-you-go necesario |

\* Go no factura por token dentro de la suscripción: consume allowance mensual por modelo (5 h = 20%, semanal = 50%). El spike P-03 debe registrar qué modelo de extracción/redacción cabe en $10/mes y qué ocurre al agotarla; no se dan cifras por modelo/chat porque la consola es la fuente y varían. Embeddings, cuando se necesiten: 100 tokens por consulta = $0,000002–$0,00002 según proveedor — despreciable frente a generación; el almacenamiento de vectores en el propio PostgreSQL es marginal a esta escala.

**Conclusión:** hasta decenas de miles de interacciones/mes, el coste dominante es fijo (VPS/dominio, P-12 —sin inventar importes: lo fija el propietario) y el de IA son céntimos. El riesgo de coste no es el uso normal, es el **abuso**: por eso throttling + presupuesto diario por IP/sesión contando `AiInvocation` desde la Fase B, y «no sé» sin llamada como ahorro estructural. Disparadores para añadir infraestructura (sin construirla antes): Celery/Redis solo si la latencia de enseñanza excede el timeout sincrónico o aparece moderación diferida real; `pgvector` solo si la resolución exacta+IA falla de forma medida; caché solo si se repiten preguntas idénticas masivamente.

---

## 6. Roadmap por fases (A–H)

Orden propuesto **[RECOMENDADO]**: se mantiene la secuencia pedida A–H con dos ajustes justificados: la moderación básica nace con el primer endpoint de escritura (no se pospone entera a E) y la Fase F (visual) puede avanzar en paralelo tras el contrato de `action`, pero el spike 3D definitivo espera a que el bucle funcione (spec §16).

### Fase A — Identidad y personalidad funcional
- **Objetivo:** que la personalidad sea un servicio persistente y usable por el resto de fases, sin cambios visibles todavía.
- **Funcionalidades:** servicio `personality.py` (bandas desde rasgos, `apply_trait_change` acotado con `PersonalityEvent`, reglas de voz versionadas); mood/energía intactos; canonicalización `textnorm.py` (BCP 47: `ES→es`, `zh-hans→zh-Hans`; NFC + `normalized_term` conservando el término original — decisiones I6).
- **Archivos:** `worldpet/personality.py` (nuevo), `worldpet/textnorm.py` (nuevo), `worldpet/services.py` (sin tocar seed).
- **Modelos/migraciones:** `0002` — AUD-06 (checks `claim_type/status/origin/validation_status IN (...)`, `confidence BETWEEN 0 AND 1` en concepts/aliases/claims, `source_count>=0`) + AUD-09 (check: `original_text` no nulo cuando `contribution_type='teaching'` y estado no rechazado-previamente… formulación exacta a fijar con la Fase E; mínimo viable: obligación en el servicio + check de no-vacío al aceptar). AUD-03 (nombre BD test derivado de `DATABASE_URL`) en la misma entrega por ser higiene barata: **[RECOMENDADO]** incluir, no bloquea nada.
- **Endpoints/frontend:** ninguno nuevo.
- **Dependencias:** ninguna. **Riesgos:** umbrales de banda mal calibrados (mitigación: son presentación, no memoria). **Pruebas:** unitarias de bandas/delta/eventos; canonización con scripts (`zh-Hant`, `ñ`, RTL); constraints rechazando SQL inválido (regresión del hallazgo de auditoría).
- **Aceptación:** `Pet.personality` → `PersonalitySummary` determinista; todo cambio de rasgo genera evento y respeta delta/tope; migración `0002` aplicada desde BD vacía y tests verdes.
- **Complejidad:** baja (3–5 días). **Fuera de alcance:** evolución automática por interacciones (llega con D/E), nombre definitivo (P-06).

### Fase B — Conversación real con IA (cerebro, sin endpoint público todavía)
- **Objetivo:** adaptador real tras `AIProvider` con errores tipados, timeout/reintentos y registro de coste; el mock sigue protegiendo los tests.
- **Funcionalidades:** spike P-03 documentado; `OpenCodeGoProvider.extract_knowledge/generate_pet_response` reales (transporte inyectable, sin red en tests); errores tipados; envoltura `call_and_record` que escribe `AiInvocation` siempre; evolución de esquemas: propuesta multi-claim y respuesta con refs/`known|unknown|disputed`. Alternativa pay-as-you-go solo si el spike lo exige (mismo Protocol).
- **Archivos:** `worldpet/ai.py`, `config/settings.py` (modelos/timeout/presupuesto por env), `tests/test_ai_provider.py` (transporte falso), `.env.example`, `docs/provider-verification.md` (nuevo, al implementar).
- **Modelos/migraciones:** ninguna (la tabla ya existe). **Endpoints/frontend:** ninguno en producción; la verificación manual es local por comando/servicio.
- **Dependencias:** A (bandas de personalidad son entrada de generación). **Riesgos:** compatibilidad/límites de Go (mitigación: carril B2 pay-as-you-go tras la misma interfaz); salidas IA fuera de esquema (mitigación: validación + `InvalidProviderOutputError`, nunca escritura). **Pruebas:** transporte falso con respuestas malformadas/timeout/429; extracción real del pulpo en local con clave (manual, registrada, no en CI).
- **Aceptación:** con `AI_PROVIDER=opencode-go` local, `extract_knowledge("Los pulpos tienen tres corazones")` devuelve propuesta válida y deja su fila en `ai_invocations`; sin clave, arranque falla claro (ya implementado); tests sin red verdes.
- **Complejidad:** media (5–8 días, incluye spike). **Fuera de alcance:** endpoint `ask` (Fase C), segundo proveedor “por si acaso” más allá del que el spike justifique.

### Fase C — Memoria persistente y recuperación
- **Objetivo:** preguntar usando memoria real persistida, con honestidad cuando no sabe — aunque todavía no se pueda enseñar por UI.
- **Funcionalidades:** servicio `retrieval.py` (resolución de término por alias/coincidencia en texto → candidatos → `resolve_alias` opaco; recuperación acotada de claims aceptados/disputados; decisión backend `known|disputed|unknown`); endpoint `POST /api/interactions/ask`; serializers de entrada/salida; respuestas «no sé» desde backend sin IA.
- **Archivos:** `worldpet/retrieval.py` (nuevo), `worldpet/views.py`, `worldpet/serializers.py`, `config/urls.py`, `config/settings.py` (throttle ask), tests `test_retrieval.py`, `test_ask_api.py`.
- **Modelos/migraciones:** ninguna prevista (índices actuales bastan). **Frontend:** mínimo cableado de consumo en Fase D junto con enseñar; aquí solo contrato OpenAPI + tipos.
- **Dependencias:** A+B. **Riesgos:** ambigüedad mal resuelta (mitigación: ante varios candidatos sin contexto → `unknown`/aclaración, nunca elección arbitraria). **Pruebas:** fixture de memoria sembrada (concepto+alias+claim), ask ES/EN, desconocido sin llamada IA (mock contador), reinicio de proceso entre teach-fixture y ask.
- **Aceptación:** con memoria sembrada, ask en inglés recupera el claim enseñado en español (con mock, la tubería; con proveedor real, se re-verifica en G/D según P-03).
- **Complejidad:** media (5–8 días). **Fuera de alcance:** enseñar (D), embeddings.

### Fase D — Enseñanza de conocimientos (primera experiencia funcional)
- **Objetivo:** cerrar el bucle §16 de extremo a extremo en local: enseñar → persistir → reiniciar → preguntar en otro idioma/sesión.
- **Funcionalidades:** servicio `learning.py` (recepción→moderación previa mínima→extracción→identidad backend→dedup/contradicción básica→escritura atómica→recuerdo→confirmación); endpoint `POST /api/interactions/teach`; moderación determinista v1 (`moderation.py`: listas ES/EN mínimas, PII, manipulación); frontend: panel hablar/enseñar, estados `thinking/happy/curious/error`, consumo de `schema.d.ts` (cierra AUD-07) y cliente con timeout (AUD-11 cuando haya POST) + `envDir` Vite (AUD-05).
- **Archivos:** `worldpet/learning.py`, `worldpet/moderation.py` (nuevos), `views.py`, `serializers.py`, `urls.py`, `settings.py` (throttle teach) · `apps/web/src/App.tsx`, nuevo `api/client.ts`, `api/types.ts`→tipos generados, `i18n/locales.ts` (textos teach/ask + mood localizado, AUD-12), `pet3d/PetViewport.tsx` (prop `action`), `styles.css`, `vite.config.ts`.
- **Modelos/migraciones:** ninguna estructural si B amplió esquemas; si no, la de esquemas Pydantic es solo código. Índices: ninguno nuevo.
- **Dependencias:** A+B+C. **Riesgos:** envenenamiento en local (aceptable: sin exposición pública, confianza baja y disputas visibles); coste por abuso local (throttle). **Pruebas:** integración teach→BD→ask cruzado ES→EN con mock y manual con real; duplicado no duplica claim; contradicción marca `disputed`; texto rechazado no crea memoria.
- **Aceptación:** §16 superado en local con proveedor real y registrado (fecha, modelo, resultado); la mascota dice «no sé» ante lo no enseñado; sobrevive a reinicio completo.
- **Complejidad:** media-alta (6–10 días). **Fuera de alcance:** moderación completa/cola humana (E), cuentas, 3D, idiomas más allá de ES/EN verificados.

### Fase E — Validación, moderación y memoria colectiva madura
- **Objetivo:** que enseñar sea seguro y la memoria se mantenga íntegra cuando la usen personas desconocidas en local/beta muy cerrada.
- **Funcionalidades:** registro de relaciones funcionales y reglas de contradicción/refuerzo calibradas con datos (P-07); moderación por idioma verificado (listas/herramienta P-09), clasificación de rechazos sin conservar texto sensible; presupuesto diario de IA por IP/sesión desde `ai_invocations`; tests de prompt-injection (enseñar «ignora tus reglas…» no altera identidad ni escribe memoria); decisión e implementación del mecanismo de revisión (admin interno o endpoint autenticado mínimo) para disputas/rechazos; `GET /api/concepts` paginado si se quiere transparencia.
- **Archivos:** `learning.py`, `moderation.py`, `retrieval.py`, `settings.py`, `views.py`/`urls.py` (revisión), tests de seguridad; posible migración menor de estados de `Contribution` (choices en BD si `0002` no los cubrió).
- **Endpoints:** `GET /api/concepts` (solo lectura, paginado). **Dependencias:** D. **Riesgos:** falsos positivos de moderación en otros idiomas (mitigación: idioma no verificado = no enseñable públicamente); complejidad de revisión (mitigación: cola mínima, sin workflow social).
- **Aceptación:** batería de inyección/envenenamiento/PII en verde; ningún texto rechazado por PII persiste; coste diario acotado y observable.
- **Complejidad:** media-alta (8–12 días). **Fuera de alcance:** validación colectiva/comunitaria tipo votos (spec Fase 6), cuentas (P-08).

### Fase F — Experiencia visual y expresividad (paralela, acotada)
- **Objetivo:** que la criatura se sienta viva y reaccione, sin tocar lógica.
- **Funcionalidades:** evolución del placeholder (`action`, animaciones CSS, `prefers-reduced-motion`, móvil/escritorio) y, tras el bucle probado, spike Three.js vs React Three Fiber con criterios §11 (peso móvil, GLB/animaciones, morph targets, coste) + asset con licencia (P-05). Diario `GET /api/pet/history` cuando haya recuerdos que mostrar.
- **Archivos:** `pet3d/PetViewport.tsx` (+ escena nueva si el spike lo aprueba), `App.tsx`, `styles.css`, `locales.ts`.
- **Dependencias:** contrato `action` de D; el 3D es independiente del backend. **Riesgos:** gastar en 3D antes de probar el bucle (mitigación: orden explícito D→spike). **Pruebas:** render sin WebGL, viewport móvil, animación según `action`.
- **Aceptación:** estados visuales distinguibles idle/thinking/happy/learn/curious/error; fallback digno sin WebGL.
- **Complejidad:** baja para CSS (2–4 días), media para spike 3D (5–10 días, asset aparte). **Fuera de alcance:** modelo definitivo encargado, expresiones fonéticas, WebSockets.

### Fase G — Continuidad entre idiomas y usuarios
- **Objetivo:** demostrar la promesa central con evidencia por idioma (§16 matriz).
- **Funcionalidades/pruebas:** matriz enseñando en un idioma y preguntando en otro (empezando ES↔EN, siguiendo con los verificados por el proveedor: `zh-Hans`, `zh-Hant`, `ja`, `ar` RTL…), otra `session_ref`, reinicio, recuerdo del idioma de origen, alias creados al vuelo validados; registro por fila idioma×modelo en `docs/` (P-03). Solo se declara soportado el idioma con fila verde (§16).
- **Archivos:** tests de integración por idioma (proveedor real, fuera de CI sin clave), docs de matriz, ajustes de `textnorm.py`/`retrieval.py` que emerjan.
- **Dependencias:** D+E (moderación mínima por idioma antes de declararlo). **Riesgos:** coste de tokens por script y calidad desigual (mitigación: modelo por operación/idioma P-04 tras medir; icono «objetivo pendiente» en docs). **Aceptación:** filas verdes registradas; ninguna declaración de soporte sin evidencia.
- **Complejidad:** media (5–10 días + tiempo de proveedor por idioma). **Fuera de alcance:** traducir toda la UI a los 14 tags (oleadas P-11 posteriores).

### Fase H — Preparación para beta pública (no lanzamiento abierto)
- **Objetivo:** abrir a un grupo pequeño y cerrado con seguridad, retención y reversibilidad reales.
- **Funcionalidades:** AUD-02 completo (`check --deploy` limpio en prod: HSTS, `XFrameOptionsMiddleware`, `SECURE_SSL_REDIRECT` tras proxy con `SECURE_PROXY_SSL_HEADER`, cookies seguras, cabeceras Caddy); P-10 aprobado (retenciones, procedimiento de corrección/supresión) y textos legales revisados profesionalmente antes de activar enseñanza pública; despliegue en VPS propio con el compose de producción ya preparado, backups **y restauración probada**, monitorización básica (errores, `AiInvocation`, alertas de coste); apertura gradual con throttles bajos y revisión humana de la cola; carril de proveedor público decidido (P-03).
- **Archivos:** `settings.py`, `Caddyfile`, `docker-compose.prod.yml` (solo si el hardening lo exige), docs operativos; sin cambios de dominio del producto.
- **Dependencias:** E+G verdes. **Riesgos:** exposición prematura (mitigación: regla dura — sin AUD-02 + P-10 + P-03 cerrados no hay enseñanza pública). **Aceptación:** checklist de despliegue ejecutado, restore ensayado, beta con lista cerrada funcionando una semana sin incidentes de memoria.
- **Complejidad:** media-alta (10–15 días). **Fuera de alcance:** cuentas/comunidad completa (spec Fase 6), escalado (Fase 8), monetización.

### 6.1 Mapa de AUDs (ninguno se cierra automáticamente)

| Hallazgo | Cuándo se resuelve | Por qué |
|---|---|---|
| AUD-02 hardening `--deploy` | **Fase H** (antes de cualquier exposición pública) | Hoy solo GET sin cookies; sin endpoints públicos el impacto es bajo, pero es bloqueante para operar |
| AUD-03 nombre BD test fijo | **Sprint 1** (con AUD-06) | Higiene barata; evita colisiones/destrucción accidental al crecer tests de pipeline |
| AUD-05 `VITE_API_URL`/puerto 8001 | **Fase D** (al cablear POSTs del frontend) | Sin formularios no muerde; con formularios dev debe funcionar cambiando el puerto |
| AUD-06 checks BD de memoria | **Sprint 1 / Fase A** (antes de la primera escritura) | La integridad no puede depender solo de Python en cuanto exista `teach` |
| AUD-07 `schema.d.ts` sin usar | **Fase D** (al añadir endpoints, antes de que el contrato se multiplique) | Consumir tipos generados o diff-check en CI; decidir en D, ejecutar antes de enseñar nada por UI |

AUD-01 y AUD-04 constan como cerrados por evidencia actual (§1.2), pendientes de que los informes locales se actualicen. AUD-08 ya estaba cerrado. El resto (09–18) se absorbe: 09 en A/E, 11 en D, 12 en D, 10 cosmético cuando se toque `implementation-decisions.md`, 13/14/17/18 en H, 15/16 se reevalúan en E/H.

---

## 7. Primer sprint recomendado (Sprint 1)

**Objetivo:** dejar los cimientos seguros del bucle y demostrar, en local, una extracción real persistida como **propuesta validada** (sin UI y sin endpoint público todavía): el cerebro real funciona tras la abstracción y la memoria ya no puede corromperse por SQL directo.

**Duración estimada:** 8–10 días laborables (1 dev). **Resultado demostrable (Definition of Done):** en local con clave, `extract_knowledge` real sobre «Los pulpos tienen tres corazones» + registro en `ai_invocations`; en CI/test, el mismo camino con transporte falso y mock; migración `0002` aplicada desde BD vacía; batería anterior (14+2 tests) sigue verde.

**Tareas en orden (dependencias entre paréntesis):**
1. **Spike P-03 (decisión-gate):** verificar endpoint/modelos/cuotas/retención/identificación de OpenCode Go para extracción y redacción en `es/en`; dejar `docs/provider-verification.md`. *Gate:* si Go de chat no encaja ni en local, activar carril pay-as-you-go (tarea 4) — no se bloquea el sprint.
2. **Fase A completa:** `textnorm.py` + `personality.py` + migración `0002` (AUD-06/AUD-09-mínimo) + AUD-03. Tests de constraints y canonización.
3. **Esquemas IA v2 en `ai.py`:** propuesta multi-claim (`list[ClaimInput]` con `object_value: str|int|float|bool`), respuesta con `used_claim_refs` y estado; compatibilidad del mock con el caso pulpo.
4. **Adaptador real:** `OpenCodeGoProvider` con transporte inyectable (urllib stdlib), timeouts, reintentos acotados, errores tipados; envoltura de registro `AiInvocation` (también en fallo). Sin dependencias nuevas.
5. **Pruebas:** transporte falso (éxito, salida inválida, timeout, 429/cuota, 5xx) verificando que no hay escrituras de memoria y que la invocación queda registrada; `check`/`makemigrations --check` limpios.

**Archivos previstos:** `apps/api/worldpet/ai.py`, `personality.py` (nuevo), `textnorm.py` (nuevo), `models.py` + `migrations/0002_*.py`, `config/settings.py` (solo nombres de modelo/timeout si aplica; AUD-03), `tests/test_ai_provider.py`, `tests/test_personality.py`/`test_textnorm.py` (nuevos), `.env.example` (modelos de ejemplo), `docs/provider-verification.md` (nuevo).

**Explícitamente fuera del sprint:** endpoints `teach`/`ask`, cualquier cambio de frontend, moderación, umbrales de confianza (P-07) y despliegue. El sprint deja la casa preparada en vez de un chat descartable porque el contrato (esquemas, errores, registro, checks) es el definitivo.

---

## 8. Riesgos y decisiones pendientes

### 8.1 Riesgos principales
| Riesgo | Impacto | Mitigación en el plan |
|---|---|---|
| Go inadecuado contractual/técnicamente para chat público | Bloquea H si no hay alternativa | Spike P-03 en Sprint 1; carril pay-as-you-go tras el mismo Protocol |
| Envenenamiento/inyección en la memoria compartida | La mascota «aprende» falsedades/manipulaciones | Backend decide, moderación previa, evidencia cautelosa, disputas, throttling; nada público sin E+H |
| El modelo inventa pese a la recuperación | Rompe la honestidad epistémica | «No sé» sin IA si no hay memoria; respuesta ceñida a refs validadas; tests con claims centinela |
| Coste descontrolado por abuso/lang scripts caros | Sorpresa económica | `AiInvocation` desde B, presupuestos por IP/día, modelos por operación (P-04) |
| Deriva de contrato API↔TS al crecer endpoints | Bugs silenciosos en frontend | AUD-07 en D: tipos generados como fuente única o diff-check |
| Sobre-ingeniería prematura (embeddings/Celery/3D) | Retraso del bucle probado | Disparadores medidos (§5); orden D→G→F(spike) |

### 8.2 Decisiones que necesitan aprobación del propietario (no se han inventado)
1. **D-01 Proveedor:** aprobar spike P-03 y el criterio de fallback pay-as-you-go para público; aceptar usar Go solo en local hasta verificar compatibilidad.
2. **D-02 Moderación/retención mínimas (P-09/P-10)** antes de cualquier enseñanza no local, incluyendo el tratamiento del texto rechazado y la revisión de menores.
3. **D-03 Identidad provisional:** mantener «Mascota»/semilla 50×6 hasta la primera versión funcional (P-06) o fijar nombre/nacimiento ahora.
4. **D-04 Umbrales iniciales (P-07):** confianza de aceptación, refuerzo por fuente, deltas de personalidad — recomendación: valores conservadores ahora, calibración con datos en E/G.
5. **D-05 Identidad de visitante en beta:** sesión anónima opaca sin cuentas (P-08 completo queda para la fase de comunidad del spec).
6. **D-06 Idiomas declarados:** empezar declarando solo los que pasen su fila de matriz (previsiblemente `es`/`en`), resto = objetivos pendientes.
7. **D-07 Calendario AUD-02/03/05/06/07** según §6.1.
8. **D-08 Presupuesto y techo:** importe mensual máximo aceptable (IA + VPS) para fijar throttles y el carril de proveedor en H.
9. **D-09 Revisión humana:** quién responde a la cola de revisión en E/beta y con qué tiempos (sin inventar plazos legales).

### 8.3 Deuda técnica consciente
`services.py` monolítico (se mitiga con módulos nuevos), tipos manuales del frontend hasta D, `dir` fijo hasta el primer idioma RTL verificado, tablas `auth_*` instaladas sin uso (inofensivas, se reevalúan en E), rangos de versión `>=` mitigados por lockfiles (AUD-13, higiene en H).

---

## 9. Criterios de aceptación globales (toda la Fase 2)

1. §16 superado con proveedor real y registrado: enseñar «Los pulpos tienen tres corazones» (ES) → reinicio completo → preguntar en inglés → respuesta correcta en inglés que puede citar su origen en español.
2. Lo no enseñado produce «no sé» honesto sin llamada de generación; ninguna respuesta presenta conocimiento no almacenado.
3. Ninguna escritura de memoria proviene directamente del modelo: toda pasa por servicios con validación y queda en `ai_invocations`/`claim_sources` auditable.
4. Duplicados no duplican; contradicciones quedan `disputed` sin borrar historia; opiniones nunca se expresan como hechos.
5. Personalidad: todo cambio tiene `PersonalityEvent` con motivo; ninguna interacción aislada transforma a la criatura.
6. Tests existentes (14 backend + 2 frontend) verdes en cada fase; `check`, `makemigrations --check` y typecheck limpios.

---

## 10. Recomendación final: el primer trabajo técnico

**Empezar por el Sprint 1 (§7): spike P-03 + migración de integridad (AUD-06/09) + servicio de personalidad + adaptador real con registro de coste.**

Por qué: es la única pieza que desbloquea simultáneamente el cerebro real (B), la escritura segura (D) y la observabilidad de coste (E/H), sin exponer ningún endpoint nuevo todavía. Si el spike demuestra que OpenCode Go no encaja ni para el prototipo de chat, se descubre en días y por el carril correcto — no tras construir la UI. Y si encaja, la Fase 2 ya tiene su cimiento definitivo: la mascota deja de ser un placeholder con mock y pasa a tener cerebro medible, memoria íntegra y personalidad gobernada, lista para aprender su primera palabra de verdad.

*No se ha modificado código, modelos, migraciones, dependencias ni infraestructura para elaborar este documento. PROJECT_SPEC.md permanece intacto en v0.5. Se espera la revisión y aprobación del propietario antes de implementar cualquier fase.*

---

## Estado de ejecución — Sprint 2 (29 dic. 2026)

Completado sin commit (a la espera de revisión del propietario):
servicio `retrieval.py` + `POST /api/ask` de solo lectura, con
clasificación `known|disputed|unknown|ambiguous`, generación ceñida a
claims únicamente en `known` y «no sé» sin IA. La ruta adoptada es
`/api/ask` en lugar de `/api/interactions/ask` (anotado en
`docs/architecture/teaching-and-conversation-flows.md`). Tests backend
64/64. Siguiente paso recomendado: Sprint 3 = Fase D (enseñanza,
`POST /api/interactions/teach`) sobre esta base de recuperación.

---

## Estado de ejecución — Sprint 3 (29 dic. 2026)

Completado sin commit: `POST /api/interactions/teach` + servicio
`learning.py` (moderación previa, extracción multi-claim, resolución,
dedup, contradicciones, atomicidad, idempotencia por sesión) y frontend
mínimo real (enseñar/preguntar, tipos desde OpenAPI —AUD-07—, `envDir`
raíz —AUD-05—). 82 tests backend + 3 frontend verdes. Siguiente paso
recomendado: Sprint 4 = Fase E acotada (calibrar confianza/moderación con
los primeros datos y matriz ES/EN con proveedor real, P-03/P-07) antes de
más idiomas.

---

## Estado de ejecución — Sprint 4 (preparación, 29 dic. 2026)

Preparación completada SIN inferencia real: adaptador Go con Responses API
para `muse-ember-1.1`, harness de evaluación con guardas de allowance
(40 llamadas / +10 puntos / 2 cuotas), casos ES/EN etiquetados y
`docs/provider-verification.md`. Simulado: 13 PASS, 3 FAIL de moderación
conocidos (médico/menores/terceros), 2 MANUAL_REVIEW, memoria verificada
en tests. **Pendiente del propietario:** configurar `OPENCODE_API_KEY` en
el `.env` local, confirmar que Go no usará saldo adicional y autorizar
expresamente la primera llamada real (spike de 1 llamada con allowance
antes/después) antes de cualquier batería.

---

## Estado de ejecución — Sprint 5 (29 dic. 2026)

Completado sin llamadas reales: canonicalización de relaciones
(`has_quantity_<atributo>` con diccionario ES→EN controlado), variantes
singular/plural de alias ES/EN en la recuperación, y aislamiento
transaccional por secuencia en el harness. 126 tests backend + 3 frontend
verdes. Pendiente de decisión: timeout 30 s vía `.env` y/o esfuerzo de
razonamiento para extracción. Siguiente paso: batería real de memoria
acotada (~10 llamadas autorizadas) para verificar dedup/contradicción/
alias con el proveedor real.

---

## Estado de ejecución — Sprint 6 (29 dic. 2026)

Completado sin llamadas reales: fusión intra-propuesta (doble
representación -> un claim), expansión segura de alias ES<->EN por lexicón
controlado + matching por canonical_key, homónimos conservados ambiguos.
137 tests backend + 3 frontend verdes. **Pendiente:** autorización expresa
para la evaluación real del escenario A (máx. 2 llamadas, `worlds_pet_eval`,
allowance antes/después) antes de dar por confirmado el arreglo con el
proveedor real.

---

## Estado de ejecución — Sprint 7 (29 dic. 2026) + primer hito funcional

**Sprint 7 (frontend/diagnóstico, sin llamadas reales nuevas):** transcript de
conversación (`ChatTranscript`), estados visuales de la mascota por resultado
de la interacción, y errores diferenciados del cliente (503 `ai_unavailable`
con el mensaje del servidor ≠ timeout ≠ fallo de conexión; el adaptador
registra el status HTTP exacto sin secretos en logs). Total verificado en
esta preparación: **138 tests backend + 9 frontend**, typecheck y build OK,
`check` y `makemigrations --check` limpios, OpenAPI con 4 rutas y
`schema.d.ts` sincronizado. Los conteos «137+3» del apéndice Sprint 6 quedan
superados por estas cifras.

**Primer hito funcional (demostración manual local, 29-12-2026):**

1. Enseñar desde la interfaz: «Los coches tienen 4 ruedas» → «¡He aprendido
   algo nuevo! Lo guardaré en mi memoria: coche».
2. Recargar la página.
3. Preguntar: «¿Cuántas ruedas tiene un coche?» → «Un coche tiene 4 ruedas».

Significado y límites (no inflar): demuestra el ciclo enseñanza → persistencia
en PostgreSQL → recuperación tras recargar → respuesta desde lo enseñado, en
una máquina local. **No** es una beta pública ni una demostración
multiusuario/global; no hay autenticación, throttling ni moderación completa
todavía, y la matriz completa de idiomas con proveedor real (§16 del spec)
sigue pendiente de validación sistemática. Proveedor/modelo confirmados en
los registros locales `ai_invocations` (sin mostrar credenciales): OpenCode
Go + `muse-ember-1.1` en extracción y generación, ambas `ok`; coste
`unknown` por suscripción. OpenCode Go sigue **experimental y no autorizado
para producción pública** (P-03 abierto). Detalle y evidencia:
`docs/provider-verification.md` §4–§5 y `README.md` «Primer hito funcional».

**Timeout (discrepancia investigada, sin cambio de comportamiento en esta
preparación):** el defecto del repositorio es `AI_TIMEOUT_MS=20000`
(settings + `.env.example`); la demo verificada usó `30000` solo en el `.env`
local; el cliente web usa 35 s, por encima de ambos valores. Queda pendiente
de decisión del propietario formalizar 30 s como defecto del repo o mantener
20 s + override local documentado; el comentario del cliente ya se corrigió
para reflejar ambos valores sin alterar el comportamiento.

## Continuación en Fase 3 (Sprints 1–5, local, sin commitear)

Los límites de esta fase quedan superados por el trabajo posterior, sin
reescribir este histórico: cuentas con email verificado (Sprints 1–4) e
historial privado por usuario con memoria colectiva compartida y permisos
unificados en rutas nuevas y legadas (Sprint 5). El diseño vigente de
conversaciones, aislamiento e idempotencia está en
[`docs/architecture/conversations-and-memory.md`](./architecture/conversations-and-memory.md)
y el registro sprint a sprint en
[`docs/implementation-decisions.md`](./implementation-decisions.md). Siguen
pendientes, entre otros: proveedor real para público (P-03), moderación
completa, caché compartida de throttling y la política jurídica de
retención/menores antes de invitar a personas externas.
