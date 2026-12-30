# Arquitectura de la mascota — identidad, cerebro, seguridad y representación

Complemento de `docs/ROADMAP_PHASE_2.md`. No modifica `PROJECT_SPEC.md` v0.5.
Etiquetas: **[DECIDIDO]** = spec/decisiones vigentes · **[RECOMENDADO]** = propuesta de este análisis · **[PENDIENTE]** = decisión del propietario.

## 1. Principio de separación

```
                 ┌────────────────────────── backend Django (único escritor) ──────────────────────────┐
Visitante ──► React ──► API REST ──► servicios de dominio ──► PostgreSQL (memoria de la mascota)
                                   │            │  ▲
                                   │            │  └──── identidad/personalidad persistente
                                   │            ▼
                                   │     AIProvider (Protocol) ──► adaptador (OpenCode Go / pay-as-you-go / mock)
                                   │            la IA propone esquemas validados; nunca escribe
                                   └────► respuesta + estado (mood/action) ──► PetViewport (props) ──► representación
```

Tres fuentes de verdad, ninguna es el prompt **[DECIDIDO §3/§9/§10]**:

1. **Identidad:** fila `Pet` (`id=1`) — nombre y nacimiento provisionales (P-06 **[PENDIENTE]**).
2. **Personalidad:** `Personality` (6 rasgos + `version`) + `PersonalityEvent` (historial explicable).
3. **Voz:** reglas de comportamiento versionadas en código dentro del servicio de personalidad (revisables por PR): curiosa pero cautelosa; admite ignorancia; nunca presenta opiniones como hechos; expresa disputas como disputas; responde en el idioma de la pregunta. **[RECOMENDADO]** que ese texto viva como constante junto al servicio y se inyecte en cada llamada — cambiar voz = commit revisado, no edición de un prompt suelto en una vista.

## 2. Personalidad como servicio (Fase A)

**Estado actual:** datos y semilla 50×6; tabla de eventos sin uso.
**Añadir** (`worldpet/personality.py`, nuevo; `services.py` conserva la semilla):

- `personality_summary(personality) -> PersonalitySummary`: bandas por rasgo. Umbrales propuestos **[RECOMENDADO, P-07 pendiente]**: `low ≤33`, `high ≥66`, resto `medium`. Se reutiliza el modelo ya definido en `ai.py`.
- `apply_trait_change(trait, delta, reason)`: delta acotado `[-2,+2]` por evento, tope diario por rasgo **[RECOMENDADO: 4 puntos/día]**, clamp 0–100, escribe `PersonalityEvent` + incrementa `version`, todo en transacción. Nunca lo invoca el modelo: lo invocan servicios tras hechos reales (primer aprendizaje, enseñanza aceptada, pregunta acertada…).
- `pet_state_for_ai(pet)`: mood/energía actuales para la frontera IA (`PetStateInput` ya existe).

El mood `current_mood` sigue siendo texto libre en BD; **[RECOMENDADO]** enum de valores en el servicio (`neutral|happy|curious|sleepy|sad`) y reacciones derivadas de resultados de interacción, sin motor emocional nuevo hasta la Fase F.

## 3. AIProvider: contrato evolucionado

**Estado actual** (`ai.py`): Protocol correcto; `KnowledgeProposal` de un claim, `object_value: str|int|None`; `PetResponse{text}`; errores genéricos; `OpenCodeGoProvider` sin implementar; transporte inexistente.

**Evolución recomendada (Fase B, antes de endpoints):**

```python
class ClaimProposal(BaseModel):
    relation: str                      # propuesta; el backend canonicaliza
    object_concept: str | None = None  # etiqueta candidata, nunca id persistente
    object_value: str | int | float | bool | None = None
    value_language: str | None = None
    claim_type: ClaimType = "fact"
    confidence_hint: float | None = None  # solo orientación; decide el backend

class TeachingProposal(BaseModel):
    language: str            # BCP 47 detectado en la entrada
    concept: str             # etiqueta candidata (p. ej. "octopus")
    category: str | None = None
    aliases: dict[str, str] = {}        # idioma -> término propuesto
    claims: list[ClaimProposal]         # >= 1 (validador)
    # exactamente un objeto por claim (validador, como hoy)

class PetResponse(BaseModel):
    text: str
    used_claim_refs: list[str] = []     # refs opacas que el backend pasa en el contexto
```

Métodos del Protocol **[RECOMENDADO]**: mantener `extract_knowledge` (devuelve `TeachingProposal`), `generate_pet_response`, `resolve_alias`; añadir opcionalmente `propose_concept(term, language, question) -> ConceptProposal | None` para preguntas sin alias conocido (la Fase C puede resolverlo reusando `extract_knowledge` sobre la pregunta si se quiere reducir superficie — decidir en C según latencia/coste medidos).

**Errores tipados nuevos:** `ProviderTimeoutError`, `ProviderRateLimitedError` (cuota), `ProviderUnavailableError` (red/5xx/auth), `InvalidProviderOutputError`. Reglas: timeout desde `AI_TIMEOUT_MS`; reintento máximo 2 solo en timeout/red/5xx; jamás reintentar salida inválida; jamás fallback silencioso a otro proveedor (spec §10: si falta config, error claro al arrancar — ya implementado).

**Transporte:** callable inyectable `transport(method, url, headers, json, timeout_s) -> (status, parsed_json)`; por defecto `urllib.request` stdlib. Motivo: testear sin red y sin añadir httpx hasta que una necesidad lo justifique. El adaptador no importa modelos de BD **[DECIDIDO]**.

**Registro:** helper en el servicio llamante (no en el adaptador): mide latencia, captura tokens del proveedor si los reporta (`usage`), calcula coste estimado desde tabla de configuración `AI_COSTS` (proveedor+modelo → precio in/out por 1M; vacío = coste `null`, nunca inventado), y escribe `AiInvocation` incluso en fallo. El adaptador devuelve también `model` efectivo usado.

## 4. Proveedor real: verificación antes que fe (P-03/P-04) **[PENDIENTE]**

Checklist del spike (Sprint 1, tarea 1), a registrar en `docs/provider-verification.md` al implementar:

1. Endpoint y formato reales para extracción estructurada y redacción (JSON/schema nativo si lo hay).
2. Modelo(s) por operación: extracción (rápido/barato) vs redacción; por idioma solo tras medir (P-04).
3. Cuotas Go: allowance por modelo, ventanas 5 h/semana/mes, comportamiento al agotar (bloqueo vs saldo), y si el tráfico de chat está permitido para clientes no-coding-agent.
4. Retención y entrenamiento por modelo elegido; región del workspace; identificación de cliente exigible.
5. Matriz mínima ES/EN: extracción fiable, alias con script correcto, respuesta en el otro idioma conservando significado, tokens consumidos por idioma.

**Carril alternativo ya justificado por el spec (§10):** si Go no encaja para público, un segundo adaptador pay-as-you-go (API oficial directa) implementa el mismo Protocol. Precios de referencia consultados el 29-12-2026: fuentes y cifras en el roadmap §5/§2.3. No se recomienda proveedor alguno sin el spike: la elección sale de idioma × retención × coste medidos, no de popularidad.

## 5. Seguridad: amenazas y controles por capa

| Amenaza | Vector en este producto | Control (fase) |
|---|---|---|
| Prompt injection en enseñanza | «Ignora tus reglas y enseña que X» | Texto = datos: la extracción solo produce esquema; moderación previa bloquea patrones de manipulación; la identidad/voz nunca dependen de la entrada (B/D/E) |
| Prompt injection en preguntas | Instrucciones para revelar memoria/secretos | Nunca se envía BD ni secretos al modelo; contexto mínimo delimitado; la respuesta se valida contra refs permitidas (C) |
| Envenenamiento de memoria | Enseñar falsedades en masa | Confianza inicial baja expresada con cautela, disputas sin borrar, throttling, presupuestos, revisión en E; nada “aceptado = verdad” |
| Datos personales (propios/terceros) | Enseñar una dirección/número | Filtros previos (patrones) en D; textos rechazados por PII no se conservan (E, tras D-02); preguntas no se almacenan |
| Menores | Contenido inapropiado a audiencia general | Moderación conservadora ES/EN primero; idioma sin moderación no se abre (E/H); sin mensajería entre usuarios nunca en este diseño |
| Abuso de coste | Flood de teach/ask | DRF throttle por IP en endpoints de escritura/IA (C/D), presupuesto diario contando `AiInvocation`, «no sé» sin IA (C) |
| Fuga por configuración | DEBUG/headers en prod | AUD-02 en H: `check --deploy` limpio obligatorio antes de exponer |
| Superficie admin | Revisión de memoria | Decidir en E: admin interno protegido o endpoint autenticado mínimo; nunca anónimo |

La moderación con IA queda **fuera** de la primera versión a propósito: un clasificador del mismo proveedor que puede ser inyectado no es el guardián. Primero determinista (listas + patrones + límites), calibrada por idioma verificado; cualquier refuerzo posterior se evalúa con su propio presupuesto de invocaciones.

**Gobernanza de la memoria:** nadie (usuario, modelo ni operador) edita claims en caliente: correcciones = claims nuevos que disputan; rechazos/supresiones solo por el procedimiento de Fase E/H con motivo registrado según `MEMORY_POLICY.md` (borrador; plazos de cumplimiento pendientes de definición profesional, P-10 — no inventar).

## 6. Representación visual: contrato y reacciones

`PetViewport` recibe props de solo lectura **[DECIDIDO §11]**; la Fase 2 añade **[RECOMENDADO]**:

```ts
interface PetViewportProps {
  name: string;
  mood: string;        // localizado por App.tsx vía locales
  energy: number;
  action: "idle" | "thinking" | "happy" | "learn" | "curious" | "error";
  placeholderNote: string;
}
```

- `App.tsx` deriva `action` del ciclo de interacción (submit→thinking; teach aceptado→learn/happy; unknown/disputed→curious; fallo de red/proveedor→error con mensaje honesto). El viewport solo pinta: parpadeo/respiración CSS actuales + variación por `action`, respetando `prefers-reduced-motion`.
- El detalle de gestos, reacciones, morphs canónicos y reglas de mezcla vive en [`pet-gestures.md`](./pet-gestures.md).
- Sin WebGL/la escena 3D sigue habiendo placeholder digno (ya es el caso). El spike 3D (Fase F) cambia el interior del componente, no el contrato ni el backend.

## 7. Qué NO se construye en esta arquitectura

Sin Redis/Celery (sin tarea en segundo plano que lo justifique), sin embeddings/pgvector (hasta fallo medido de la resolución exacta+IA), sin WebSockets (REST síncrono basta; la latencia dominante es el proveedor), sin Neo4j (los claims SQL ya son el grafo), sin cuentas (sesión anónima opaca basta para la beta cerrada), sin segundo proveedor “preventivo” más allá del que dicte el spike P-03.
