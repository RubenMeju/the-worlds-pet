# Conversaciones privadas y memoria colectiva — separación e idempotencia

> **Fase 0 (31 dic 2026):** ver `docs/architecture/cognitive-contract.md` (estados epistémicos, semántica, valores/seguridad y reglas de curiosidad) y `phase0-baseline.md`. Este documento describe el comportamiento implementado hasta ahora.

Complementa `PROJECT_SPEC.md` §7–§8 y el registro en
`docs/implementation-decisions.md` (Fase 3, Sprints 1–5).

> **Nota v0.6 (30 dic 2026):** este documento refleja el estado hasta la Fase 3. La
> visión vigente añade **memoria privada por usuario** (`user_memories`, §7.6 del spec),
> conversación natural con intención/ámbito en el backend (sin `kind` cerrado en el
> cliente, §8), **curiosidad** con `pending_questions` (§8.1), moderación también en
> preguntas (PII rechazada no se conserva) y **baja de cuenta** que borra conversaciones
> y recuerdos privados y anonimiza procedencia. Las rutas legacy `/api/ask` y
> `/api/interactions/teach` quedan soportadas como wrappers finos (S2b). S2c
> añade intención `social`/estado de la persona y autoconocimiento de **Meli/Valo**
> (`self_model.py`, 0 IA, nunca se guarda como conocimiento). S2d añade claims multi-concepto con `qualifiers`/`polaridad`, predicados canónicos, comparación y consultas inversas (ver `collective-memory.md` §14). Ver
> `PROJECT_SPEC.md` §6.1/§7.6/§8/§12 y `docs/ROADMAP_PRODUCTO_VIVO.md` (S2a/S2b/S2c/S3).

## Principio

Cuentas independientes, **una sola mascota** (`pet.id = 1`), una única
memoria colectiva. El historial conversacional es privado por usuario y
nunca alimenta la memoria. Para seguir el hilo, la generación de una pregunta
recibe como mucho los últimos 4 mensajes de ESA misma conversación
(`recent_context`, truncados), además del mensaje actual y los claims
recuperados de la memoria global; el historial nunca se envía completo, no
cruza usuarios y no se guarda como conocimiento.

| Sistema | Entidades | Alcance |
|---|---|---|
| Cuenta | `accounts.User`, `EmailToken`, sesiones | Privado (dueño: el usuario) |
| Historial | `Conversation`, `Message` | Privado (`owner=request.user`) |
| Memoria | `Concept`, `ConceptAlias`, `KnowledgeClaim` | Global compartido |
| Procedencia | `Contribution`, `ClaimSource` | Interno; `submitted_by`/`session_ref`/`original_text` jamás se serializan fuera |
| Mascota | `Pet`, `Personality(+Events)` | Global (`pet.id=1`) |

## Ownership

Toda consulta de conversación parte de
`Conversation.objects.filter(owner=request.user)`; el detalle usa
`get_object_or_404` sobre ese filtro, así que un UUID ajeno responde 404
(nunca confirma su existencia). El propietario nunca viene del payload.

## Flujos

- **Preguntar**: se recupera de la memoria global (`retrieval`) y se pasa un
  contexto reciente acotado (últimos 4 turnos privados) solo a la redacción;
  se persiste el par usuario+assistant en una transacción y jamás crea
  conocimiento. Las preguntas compuestas marcan sus partes sin memoria y la
  respuesta natural admite lo que no sabe sin inventar.
- **Enseñar**: `learning.teach_pet(..., submitted_by=user)` escribe en su
  propia transacción atómica (contribución con `actor_type="user"`, claims y
  revisión según el resultado); después se persiste el par privado enlazado
  por `Message.origin_contribution` (FK interna `SET_NULL`, no serializada).
  Rechazada por moderación previa ⇒ no se guarda el texto del usuario, solo
  el mensaje assistant de rechazo. Pendiente ⇒ visible solo para el autor,
  sin claims aceptados. Proveedor caído ⇒ par con outcome `unavailable`,
  sin escritura de memoria parcial.

## Idempotencia (operación por mensaje)

Cada envío lleva `idempotency_key`; la tabla interna `MessageOperation`
garantiza unicidad `(user, conversation, key)` en BD y guarda el hash del
payload (`kind`+`content`+`language`):

- Misma clave + mismo payload completado ⇒ devuelve el resultado original
  (`replayed=true`), sin repetir IA ni mensajes.
- Misma clave + payload distinto ⇒ 409. Operación en curso ⇒ 409.
- Si la memoria ya se confirmó (`memory_recorded` con outcome/respuesta/
  `contribution_id` guardados) y falla persistir el historial, el reintento
  con la misma clave repara el par **sin** segunda extracción ni duplicados.
  No hay atomicidad total entre la transacción de memoria y la de mensajes
  (la llamada al proveedor va fuera de ambas); la recuperación es
  determinista mediante ese registro.
- Esto es distinto de la deduplicación de claims y de la corroboración por
  fuentes: dos envíos genuinos (claves distintas) de cuentas distintas
  aportan dos procedencias aunque dedupliquen el mismo claim.

## Permisos

| Estado | `GET /pet` | Preguntar | Enseñar | Historial |
|---|---|---|---|---|
| Anónimo | Sí (presentación) | No (403) | No (403) | No |
| Registrado sin verificar | Sí | Sí | **No (403)** | Sí |
| Verificado | Sí | Sí | Sí | Sí |

La misma política rige las rutas legadas (`/api/ask`, `/api/interactions/teach`,
wrappers sin persistencia de conversación) y las nuevas de conversación.
`submitted_by` es FK `SET_NULL`: al borrar una cuenta en el futuro la autoría
se desvincula sin borrar automáticamente el conocimiento; el contenido con
datos personales exige el proceso de retirada/moderación, no lo resuelve
solo la baja.

## Borrados

- **Conversación**: borrado físico de conversación y mensajes; jamás toca
  `Contribution`, claims ni conceptos. La UI lo explica antes de confirmar.
- **Cuenta** (sprint posterior): sesiones/tokens revocados, historial
  eliminado y contribuciones anonimizadas **tras** disponer de herramienta
  de redacción; no habilitado en el Sprint 5.

## Límites y notas operativas

Throttles iniciales por cuenta: crear conversación 30/día, preguntar
30/min, enseñar 10/min, lecturas 120/min (configurables en
`DEFAULT_THROTTLE_RATES`). En desarrollo/tests la caché es LocMem; fuera de
DEBUG se usa `DatabaseCache` (PostgreSQL, requiere `manage.py createcachetable`)
para compartir los límites entre workers, sin Redis/Celery (S0).

## Base de datos E2E manual

`bash scripts/e2e-local.sh prepare|start|reset` usa la BD aislada
`worlds_pet_e2e` (nunca `worlds_pet` ni `worlds_pet_test`), con guardas de
nombre y confirmación exacta para `reset`; fuerza `AI_PROVIDER=mock` y
correo por consola por entorno de proceso, sin modificar `.env`.
