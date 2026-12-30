# Arquitectura del proveedor de IA (AIProvider) — Sprint 1 Fase 2

**Estado:** implementado en este sprint (fundamentos). Complementa `PROJECT_SPEC.md` §10 (no lo modifica). Fecha de la evaluación de proveedores: 29 de diciembre de 2026, con documentación oficial pública consultada ese día.

> **Nota v0.6 (30 dic 2026):** el spec vigente añade un **presupuesto de invocaciones
> por turno** (§10.1: 0 llamadas para saludo/cuidado/plantillas, 1 para enseñanza o
> pregunta con memoria, nunca encadenar clasificación→extracción→generación) y una capa
> hermana **`VoiceProvider`** autogestionada (§10.2: sidecar local STT/TTS en CPU, audio
> efímero, sin nube). La suscripción actual de OpenCode Go se mantiene como proveedor de
> desarrollo en local hasta terminar el producto; P-03 (compatibilidad para público) es
> puerta pre-VPS. Ver `docs/ROADMAP_PRODUCTO_VIVO.md` (S2b/S5/S6/S7).

## 1. Evaluación de OpenCode Go (P-03/P-04)

**Clasificación: APTO SOLO PARA EXPERIMENTACIÓN.** No apto (sin verificación adicional) para atender público como API de la aplicación.

Evidencias (documentación oficial de Go, consultada 29-12-2026):

- Go ($10/mes; Go Plus $40/mes) está **diseñado para OpenCode y otros coding agents**: la propia documentación pide enviar «tráfico típico de agente de código», identificarse con user-agent propio y enviar sesión estable (`x-opencode-session`). Una conversación pública de una mascota no es tráfico de coding agent en los modelos de chat generales.
- Los modelos de **decisión y embeddings** sí se documentan como utilizables por cualquier cliente (sin header de sesión), a precio de lista.
- Límites por allowance compartida entre modelos: ventana 5 h = 20% mensual, semanal = 50%, mensual según modelo (consola). Al agotarla: modelos gratuitos o saldo («Use balance»).
- Retención variable por modelo (0 a 55 días según modelo en la tabla pública): elegir modelo es elegir política de datos.
- Endpoint de inferencia documentado (`https://opencode.ai/inference/go`), sin publicar matriz de idiomas por modelo.

Conclusión: Go puede servir para prototipar en local (extracción/redacción en el spike), pero **no** se presume compatible contractual ni técnicamente para tráfico público de usuarios finales. La compatibilidad para público sigue siendo verificación pendiente (P-03) y requeriría confirmación expresa, no inferencia.

## 2. Diseño implementado (`apps/api/worldpet/ai.py`)

- **Protocol `AIProvider`** (compatibilidad Fase 1): `extract_knowledge`, `generate_pet_response`, `resolve_alias`. El proveedor propone; el backend decide (§10). Ningún adaptador conoce la BD ni asigna IDs.
- **Esquemas** Pydantic en la frontera: `KnowledgeProposal` extendido con `extra_claims` (enseñanza multi-afirmación sin perder ninguna) y `object_value` numérico/booleano; `PetResponse` con `used_claim_refs` opcionales (referencias opacas para validación posterior del backend). Salida que no valida = `ProviderInvalidResponseError`, nunca escritura.
- **Adaptadores HTTP** sobre un transporte inyectable (`Transport`: método, URL, headers, JSON, timeout → status, JSON). Por defecto `urllib` stdlib (sin dependencias nuevas); los tests inyectan falsos sin red.
  - `OpenCodeGoProvider` (experimental, ver §1) y `OpenAICompatibleProvider` (carril para producción con API oficial programática de pago por uso) comparten la base `_HTTPChatProvider`: cambian base URL, clave y modelos por entorno.
  - Selección por `AI_PROVIDER=mock|opencode-go|openai-compatible`; sin clave para el proveedor elegido, el arranque falla con error claro (sin fallback silencioso).
- **Errores tipados** (con `code` estable para `AiInvocation.error_code`): `ProviderNotConfiguredError`, `ProviderAuthenticationError` (401/403), `ProviderRateLimitError` (429), `ProviderQuotaExceededError` (429 con cuota/allowance), `ProviderTimeoutError`, `ProviderConnectionError`, `ProviderModelUnavailableError` (404/modelo), `ProviderServerError` (5xx), `ProviderInvalidResponseError`. Sin credenciales ni cuerpos sensibles en los mensajes.
- **Límites:** timeout `AI_TIMEOUT_MS`; salida acotada con `AI_MAX_OUTPUT_TOKENS` (0 = sin límite explícito) solo si se configura. Sin reintentos automáticos en este sprint (Fase B del roadmap los acota; aquí el contrato ya tipifica para hacerlo sin rehacer).

## 3. Registro de invocaciones (`apps/api/worldpet/ai_usage.py`)

`invoke_and_record(provider, operation=..., language=..., call=...)` envuelve cualquier llamada y escribe SIEMPRE su `AiInvocation` (éxito o fallo): proveedor, modelo reportado, operación, idioma BCP 47, tokens **reportados por el proveedor** (`provider.last_usage`), latencia ms, estado y `error_code`. No guarda textos de entrada ni prompts.

Coste en tres niveles (`cost_kind`, nunca inventado):

- `known`: solo si el proveedor reporta coste real en USD.
- `estimated`: tokens entrada+salida presentes **y** precios configurados (`AI_PRICE_INPUT_PER_1M`, `AI_PRICE_OUTPUT_PER_1M`, USD/1M).
- `unknown`: cualquier otro caso (mock, tokens ausentes, precios sin configurar, planes por suscripción tipo Go cuya allowance no se desglosa en USD por llamada).

Si la escritura del registro falla, la excepción de registro se propaga encadenada a la del proveedor (con log): no se oculta la pérdida de trazabilidad. Limitación: el registro es posterior a la llamada externa; nada impide que un proveedor facture antes de que Django escriba la fila.

Tokens en el mock: no se reportan (`None` → coste unknown). En adaptadores HTTP se toman de `usage` de la respuesta (`input_tokens`/`prompt_tokens`, `output_tokens`/`completion_tokens`); si el proveedor no los da, quedan `None`.

## 4. Variables de entorno

| Variable | Uso |
|---|---|
| `AI_PROVIDER` | `mock` (defecto) \| `opencode-go` \| `openai-compatible` |
| `AI_TIMEOUT_MS` | Timeout por llamada (defecto 20000) |
| `AI_MAX_OUTPUT_TOKENS` | `max_tokens` si > 0 (defecto 0 = sin límite explícito) |
| `AI_PRICE_INPUT_PER_1M` / `AI_PRICE_OUTPUT_PER_1M` | Precios opcionales para coste estimado; vacíos = unknown |
| `OPENCODE_*` | Clave/base/modelos del carril experimental Go |
| `AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL_EXTRACTION`, `AI_MODEL_CONVERSATION` | Carril OpenAI-compatible (API oficial) |

Las credenciales solo se exigen cuando el proveedor correspondiente está activado. Nada de claves en código ni en el repo (verificado: `.env.example` solo placeholders).

## 5. Cómo probar sin conexión

```bash
uv --directory apps/api run pytest -q   # transporte falso inyectado; el mock no usa red
```

Ningún test llama a un proveedor real. La verificación con clave real (spike P-03, matriz de idiomas §16) es manual en local y sus resultados se registran aparte; no forma parte de CI.

## 6. Decisiones aplazadas y riesgos

- **P-03/P-04 abiertos:** compatibilidad pública de Go, modelos por operación/idioma y matriz §16 — del spike de la Fase B/G del roadmap, no de este sprint.
- Reintentos/backoff y modo de salida estructurada nativa del proveedor: cuando el spike mida tasas de fallo.
- Riesgo principal: elegir modelo sin registrar retención (0–55 días en Go) ni coste por idioma; el registro `ai_invocations.language` ya permite medirlo por idioma.
- Siguiente paso tras este contrato: servicios de recuperación/enseñanza (Fases C/D del roadmap) consumiendo `invoke_and_record`.

## 7. Uso en el Sprint 2 (POST /api/ask)

`retrieval.answer_question` es el primer consumidor real del contrato:
solo en estado KNOWN llama a `generate_pet_response` envuelto en
`invoke_and_record` (operación `generate_pet_response`, idioma de la
respuesta, sin guardar la pregunta). UNKNOWN/DISPUTED/AMBIGUOUS no generan
invocación. Ante error tipado del proveedor, respuesta malformada o refs
`used_claim_refs` fuera de lo permitido, el servicio responde con una
plantilla construida desde el claim almacenado (`ai_used=false` en la API):
la memoria responde aunque el proveedor falle, sin inventar.

## 8. Uso en el Sprint 3 (extracción para enseñar)

`learning.teach_pet` consume `extract_knowledge` vía `invoke_and_record`
(operación `extract_knowledge`, idioma declarado). La propuesta admite
varias afirmaciones (`extra_claims`) y una `confidence_hint` opcional del
modelo (0–1, validada por Pydantic): por debajo de
`TEACH_MIN_CONFIDENCE_HINT` la aportación va a `pending_review` sin crear
memoria; la pista nunca acepta nada por sí sola. Moderación previa es
determinista y no consume invocaciones (`worldpet/moderation.py`).

## 9. Sprint 4 (preparación): Responses + evaluación

El metadata de Go para `muse-ember-1.1` recomienda **Responses API**
(`POST {base}/responses` con `instructions` + `input`; texto en
`output[].content[].text`). El adaptador lo soporta vía
`OPENCODE_API_FORMAT=responses` (defecto en Go; `chat_completions` sigue
disponible para el genérico y como alternativa configurable en Go).
`OPENCODE_BASE_URL` por defecto pasa a
`https://opencode.ai/inference/go/openai/v1`. Header opcional
`x-opencode-session` desde `OPENCODE_SESSION_ID`.

Harness de evaluación en `worldpet/evaluation/` +
`manage.py evaluate_ai` (simulado por defecto; real solo con
`--authorize-real`, credenciales, BD aislada y baseline de allowance de
Go). Ver `docs/provider-verification.md`. Ninguna inferencia real se ha
ejecutado en la fase de preparación.
