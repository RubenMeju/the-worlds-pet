"""
Modelos Django del modelo lógico de PROJECT_SPEC.md §12.

Fase 1 (reconstrucción): esquema completo y restricciones; la lógica de
memoria/aprendizaje llega en la Fase 2, en servicios separados (§6.1).
"""

import uuid

from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.utils import timezone

PET_ID = 1

TRAIT_NAMES = ("curiosity", "sociability", "humor", "courage", "affection", "patience")

# Catálogo cerrado de tipos de hecho privado (S2a, spec §7.6/§12). Ampliarlo
# es una decisión de código + migración, nunca un valor libre del modelo.
USER_MEMORY_FACT_TYPES = (
    "user.name",
    "user.pet.name",
    "user.pet.breed",
    "user.like",
)

# Catálogo de huecos de curiosidad (S3, PROJECT_SPEC §8.1/§12).
PENDING_GAP_TYPES = (
    "missing_quantity_or_object",
    "unknown_term",
    "ambiguous_term",
    "missing_alias_language",
    "missing_private_fact",
    # Fase 4: huecos cognitivos.
    "contradiction",
    "missing_relation",
    "low_confidence",
    "unanswered_user_question",
)
PENDING_STATUSES = ("pending", "answered", "dismissed", "expired")


class Pet(models.Model):
    """La única mascota global: PK fija no autoincremental (= 1), garantizada en BD."""

    id = models.IntegerField(primary_key=True, default=PET_ID)
    name = models.TextField()
    birth_date = models.DateTimeField()
    current_mood = models.TextField(default="neutral")
    energy = models.IntegerField(default=100)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "pet"
        constraints = [
            models.CheckConstraint(condition=Q(pk=PET_ID), name="pet_singleton_id"),
            models.CheckConstraint(
                condition=Q(energy__gte=0, energy__lte=100), name="pet_energy_range"
            ),
        ]

    def __str__(self) -> str:
        return self.name


class Personality(models.Model):
    pet = models.OneToOneField(Pet, on_delete=models.CASCADE, related_name="personality")
    curiosity = models.IntegerField(default=50)
    sociability = models.IntegerField(default=50)
    humor = models.IntegerField(default=50)
    courage = models.IntegerField(default=50)
    affection = models.IntegerField(default=50)
    patience = models.IntegerField(default=50)
    version = models.IntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "personality"
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(curiosity__gte=0, curiosity__lte=100)
                    & Q(sociability__gte=0, sociability__lte=100)
                    & Q(humor__gte=0, humor__lte=100)
                    & Q(courage__gte=0, courage__lte=100)
                    & Q(affection__gte=0, affection__lte=100)
                    & Q(patience__gte=0, patience__lte=100)
                ),
                name="personality_traits_range",
            )
        ]


class PersonalityEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    trait = models.TextField()
    previous_value = models.IntegerField()
    new_value = models.IntegerField()
    reason = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "personality_events"
        constraints = [
            models.CheckConstraint(
                condition=Q(trait__in=TRAIT_NAMES), name="personality_events_trait"
            )
        ]


class Concept(models.Model):
    class ValidationStatus(models.TextChoices):
        PROPOSED = "proposed", "Proposed"
        ACCEPTED = "accepted", "Accepted"
        DISPUTED = "disputed", "Disputed"
        REJECTED = "rejected", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    canonical_key = models.TextField(unique=True)
    category = models.TextField(null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    description_language = models.TextField(null=True, blank=True)
    validation_status = models.TextField(
        choices=ValidationStatus.choices, default=ValidationStatus.PROPOSED
    )
    confidence = models.FloatField(default=0.5)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "concepts"
        constraints = [
            models.CheckConstraint(
                condition=Q(
                    validation_status__in=[
                        "proposed",
                        "accepted",
                        "disputed",
                        "rejected",
                    ]
                ),
                name="concepts_validation_status_valid",
            ),
            models.CheckConstraint(
                condition=Q(confidence__gte=0, confidence__lte=1),
                name="concepts_confidence_range",
            ),
        ]


class Contribution(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    # Autor interno (procedencia): nunca serializado fuera de servicios.
    # NULL en aportaciones legadas anónimas; SET_NULL si la cuenta se elimina.
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="contributions",
    )
    actor_type = models.TextField(default="visitor")
    session_ref = models.TextField(null=True, blank=True)
    language = models.TextField()
    contribution_type = models.TextField()
    status = models.TextField(default="pending")
    # Texto íntegro solo cuando la aportación se utiliza para enseñar (§12).
    original_text = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "contributions"
        constraints = [
            # AUD-09: una aportación de enseñanza conservada debe traer su texto
            # original (spec §7/§12). Las aportaciones rechazadas antes de crear
            # la fila no se persisten; ver docs/architecture/ai-provider.md.
            models.CheckConstraint(
                condition=(
                    ~Q(contribution_type="teaching")
                    | (Q(original_text__isnull=False) & ~Q(original_text=""))
                ),
                name="contributions_teaching_text_required",
            )
        ]
        indexes = [models.Index(fields=["created_at"], name="contributions_created_idx")]


class ConceptAlias(models.Model):
    class Origin(models.TextChoices):
        TAUGHT = "taught", "Taught"
        AI_PROPOSED = "ai_proposed", "AI proposed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    concept = models.ForeignKey(Concept, on_delete=models.CASCADE, related_name="aliases")
    language = models.TextField()
    term = models.TextField()
    normalized_term = models.TextField()
    origin = models.TextField(choices=Origin.choices, default=Origin.TAUGHT)
    confidence = models.FloatField(default=0.5)
    source_contribution = models.ForeignKey(
        Contribution, null=True, blank=True, on_delete=models.SET_NULL
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "concept_aliases"
        constraints = [
            models.UniqueConstraint(
                fields=["concept", "language", "normalized_term"],
                name="concept_aliases_concept_lang_term_unique",
            ),
            models.CheckConstraint(
                condition=Q(origin__in=["taught", "ai_proposed"]),
                name="concept_aliases_origin_valid",
            ),
            models.CheckConstraint(
                condition=Q(confidence__gte=0, confidence__lte=1),
                name="concept_aliases_confidence_range",
            ),
        ]
        indexes = [
            # Búsqueda sin unicidad global: el mismo término puede ser ambiguo (§7).
            models.Index(
                fields=["language", "normalized_term"],
                name="concept_aliases_search_idx",
            )
        ]


class KnowledgeClaim(models.Model):
    class ClaimType(models.TextChoices):
        FACT = "fact", "Fact"
        OPINION = "opinion", "Opinion"
        PREFERENCE = "preference", "Preference"
        PROPOSAL = "proposal", "Proposal"

    class Status(models.TextChoices):
        PROPOSED = "proposed", "Proposed"
        ACCEPTED = "accepted", "Accepted"
        DISPUTED = "disputed", "Disputed"
        REJECTED = "rejected", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    subject_concept = models.ForeignKey(
        Concept, on_delete=models.CASCADE, related_name="claims_as_subject"
    )
    relation = models.TextField()
    object_concept = models.ForeignKey(
        Concept,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="claims_as_object",
    )
    object_value = models.JSONField(null=True, blank=True)
    value_language = models.TextField(null=True, blank=True)
    claim_type = models.TextField(choices=ClaimType.choices, default=ClaimType.FACT)
    status = models.TextField(choices=Status.choices, default=Status.PROPOSED)
    confidence = models.FloatField(default=0.5)
    source_count = models.IntegerField(default=0)
    # S2d: contexto/marco del claim (instrumento, actividad, lugar…) y
    # polaridad. Dos claims con distinto contexto conviven; mismo contexto
    # con objeto o polaridad distintos entra en disputa.
    qualifiers = models.JSONField(default=dict, blank=True)
    polarity = models.TextField(default="affirm")
    # Fase 1 (contrato epistémico): dimensiones separadas de `status` legado.
    # `modality` solo persiste asserted/reported; hipótesis y preguntas no se
    # guardan como conocimiento. `epistemic_status` usa el vocabulario del
    # contrato; `inferred` se calcula al vuelo y no debería persistirse aquí.
    modality = models.TextField(default="asserted")
    quantifier = models.TextField(default="typical")
    epistemic_status = models.TextField(default="told")
    # Vigencia temporal: un valor sustituido no se borra, se cierra con
    # valid_to y queda como histórico (consultas activas filtran valid_to null).
    valid_from = models.DateTimeField(default=timezone.now)
    valid_to = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "knowledge_claims"
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(object_concept__isnull=False, object_value__isnull=True)
                    | Q(object_concept__isnull=True, object_value__isnull=False)
                ),
                name="knowledge_claims_exactly_one_object",
            ),
            models.CheckConstraint(
                condition=Q(claim_type__in=["fact", "opinion", "preference", "proposal"]),
                name="knowledge_claims_type_valid",
            ),
            models.CheckConstraint(
                condition=Q(status__in=["proposed", "accepted", "disputed", "rejected"]),
                name="knowledge_claims_status_valid",
            ),
            models.CheckConstraint(
                condition=Q(confidence__gte=0, confidence__lte=1),
                name="knowledge_claims_confidence_range",
            ),
            models.CheckConstraint(
                condition=Q(source_count__gte=0),
                name="knowledge_claims_source_count_nonneg",
            ),
            models.CheckConstraint(
                condition=Q(polarity__in=["affirm", "deny"]),
                name="knowledge_claims_polarity_valid",
            ),
            models.CheckConstraint(
                condition=Q(modality__in=["asserted", "reported"]),
                name="knowledge_claims_modality_valid",
            ),
            models.CheckConstraint(
                condition=Q(
                    quantifier__in=[
                        "universal",
                        "typical",
                        "existential",
                        "instance",
                        "unknown",
                    ]
                ),
                name="knowledge_claims_quantifier_valid",
            ),
            models.CheckConstraint(
                condition=Q(
                    epistemic_status__in=[
                        "told",
                        "supported",
                        "inferred",
                        "disputed",
                        "retracted",
                    ]
                ),
                name="knowledge_claims_epistemic_status_valid",
            ),
        ]
        indexes = [
            models.Index(
                fields=["subject_concept", "relation"],
                name="claims_subject_rel_idx",
            ),
            models.Index(
                fields=["relation", "object_concept"],
                name="claims_relation_object_idx",
            ),
            models.Index(
                fields=["subject_concept", "relation", "valid_to"],
                name="claims_subject_rel_valid_idx",
            ),
        ]


class ClaimSupportSnapshot(models.Model):
    """Instantánea del apoyo social de un claim (para informes/escala).

    No sustituye al cálculo vivo de consenso: se refresca con
    `manage.py refresh_support_snapshots` (sin cron obligatorio).
    """

    claim = models.OneToOneField(
        KnowledgeClaim,
        on_delete=models.CASCADE,
        primary_key=True,
        related_name="support_snapshot",
    )
    clean_users = models.IntegerField(default=0)
    weighted_clean_users = models.FloatField(default=0.0)
    cluster_users = models.IntegerField(default=0)
    share = models.FloatField(default=0.0)
    distinct_days = models.IntegerField(default=0)
    span_days = models.FloatField(default=0.0)
    computed_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "claim_support_snapshots"


class ClaimSource(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    claim = models.ForeignKey(KnowledgeClaim, on_delete=models.CASCADE, related_name="sources")
    contribution = models.ForeignKey(
        Contribution, on_delete=models.CASCADE, related_name="claim_sources"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    # Fase 5: modalidad con la que esta fuente aportó el claim (una cita no
    # corrobora una creencia propia aunque luego otro usuario la afirme).
    modality = models.TextField(default="asserted")

    class Meta:
        db_table = "claim_sources"
        constraints = [
            models.UniqueConstraint(fields=["claim", "contribution"], name="claim_sources_unique"),
            models.CheckConstraint(
                condition=Q(modality__in=["asserted", "reported"]),
                name="claim_sources_modality_valid",
            ),
        ]


class Memory(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    kind = models.TextField()
    description = models.TextField()
    language = models.TextField()
    importance = models.IntegerField(default=1)
    event_date = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "memories"
        indexes = [models.Index(fields=["event_date"], name="memories_event_date_idx")]


class MemoryConcept(models.Model):
    memory = models.ForeignKey(Memory, on_delete=models.CASCADE)
    concept = models.ForeignKey(Concept, on_delete=models.CASCADE)

    class Meta:
        db_table = "memory_concepts"
        constraints = [
            models.UniqueConstraint(fields=["memory", "concept"], name="memory_concepts_unique")
        ]


class AiInvocation(models.Model):
    class CostKind(models.TextChoices):
        # known: lo reporta el proveedor; estimated: calculado desde precios de
        # configuración; unknown: no calculable (nunca se inventa un importe).
        KNOWN = "known", "Known"
        ESTIMATED = "estimated", "Estimated"
        UNKNOWN = "unknown", "Unknown"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    provider = models.TextField()
    model = models.TextField(null=True, blank=True)
    operation = models.TextField()
    language = models.TextField(null=True, blank=True)
    input_tokens = models.IntegerField(null=True, blank=True)
    output_tokens = models.IntegerField(null=True, blank=True)
    estimated_cost_usd = models.FloatField(null=True, blank=True)
    cost_kind = models.TextField(choices=CostKind.choices, default=CostKind.UNKNOWN)
    latency_ms = models.IntegerField(null=True, blank=True)
    status = models.TextField()
    error_code = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ai_invocations"
        constraints = [
            models.CheckConstraint(
                condition=Q(cost_kind__in=["known", "estimated", "unknown"]),
                name="ai_invocations_cost_kind_valid",
            ),
            models.CheckConstraint(
                condition=Q(estimated_cost_usd__isnull=True) | Q(estimated_cost_usd__gte=0),
                name="ai_invocations_cost_nonneg",
            ),
        ]
        indexes = [models.Index(fields=["created_at"], name="ai_invocations_created_idx")]


class Conversation(models.Model):
    """Conversación privada: pertenece a un único usuario (dueño).

    El historial es propiedad del usuario y nunca alimenta la memoria
    colectiva ni se envía como contexto al proveedor de IA.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="conversations",
    )
    title = models.CharField(max_length=200, null=True, blank=True)
    content_language = models.CharField(max_length=35, null=True, blank=True)
    # Fase 3: memoria de trabajo privada de esta conversación (referentes,
    # tema activo, última intención). Nunca es memoria colectiva.
    working_memory = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "conversations"
        ordering = ["-updated_at"]
        indexes = [models.Index(fields=["owner", "-updated_at"], name="conv_owner_updated_idx")]


class Message(models.Model):
    class Role(models.TextChoices):
        USER = "user", "User"
        ASSISTANT = "assistant", "Assistant"

    class Kind(models.TextChoices):
        ASK = "ask", "Ask"
        TEACH = "teach", "Teach"
        RESPONSE = "response", "Response"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="messages"
    )
    role = models.CharField(max_length=16, choices=Role.choices)
    kind = models.CharField(max_length=16, choices=Kind.choices)
    content = models.TextField()
    language = models.CharField(max_length=35)
    outcome = models.CharField(max_length=32, null=True, blank=True)
    concept_term = models.CharField(max_length=200, null=True, blank=True)
    learned_from_language = models.CharField(max_length=35, null=True, blank=True)
    # S3: pregunta de curiosidad (máx. 1) asociada a esta respuesta.
    follow_up_question = models.TextField(null=True, blank=True)
    origin_contribution = models.ForeignKey(
        Contribution,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="conversation_messages",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "conversation_messages"
        ordering = ["created_at", "id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(role__in=["user", "assistant"]),
                name="messages_role_valid",
            ),
            models.CheckConstraint(
                condition=Q(kind__in=["ask", "teach", "response"]),
                name="messages_kind_valid",
            ),
        ]
        indexes = [
            models.Index(
                fields=["conversation", "created_at", "id"],
                name="msg_conv_created_idx",
            )
        ]


class MessageOperation(models.Model):
    """Registro interno de idempotencia por envío de mensaje (Sprint 5).

    Una clave identifica **una** operación de un usuario en una conversación.
    La fila sobrevive entre el trabajo externo (IA/memoria, fuera de
    transacción) y la persistencia del par de mensajes, para que un reintento
    con la misma clave+payload recupere el resultado sin repetir la llamada
    ni duplicar conocimiento. Nunca se serializa fuera de servicios.
    """

    class Kind(models.TextChoices):
        ASK = "ask", "Ask"
        TEACH = "teach", "Teach"

    class Status(models.TextChoices):
        PROCESSING = "processing", "Processing"
        MEMORY_RECORDED = "memory_recorded", "Memory recorded"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="message_operations",
    )
    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="operations"
    )
    idempotency_key = models.CharField(max_length=128)
    payload_hash = models.CharField(max_length=64)
    kind = models.CharField(max_length=16, choices=Kind.choices)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.PROCESSING)
    contribution = models.ForeignKey(
        Contribution,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="message_operations",
    )
    user_message = models.ForeignKey(
        Message,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="operation_as_user",
    )
    assistant_message = models.ForeignKey(
        Message,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="operation_as_assistant",
    )
    outcome = models.CharField(max_length=32, null=True, blank=True)
    response_content = models.TextField(null=True, blank=True)
    concept_term = models.CharField(max_length=200, null=True, blank=True)
    learned_from_language = models.CharField(max_length=35, null=True, blank=True)
    response_language = models.CharField(max_length=35, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "message_operations"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "conversation", "idempotency_key"],
                name="msgop_user_conv_key_unique",
            ),
            models.CheckConstraint(
                condition=Q(kind__in=["ask", "teach"]),
                name="msgops_kind_valid",
            ),
            models.CheckConstraint(
                condition=Q(status__in=["processing", "memory_recorded", "completed", "failed"]),
                name="msgops_status_valid",
            ),
        ]


class UserMemory(models.Model):
    """Memoria privada por usuario (S2a, PROJECT_SPEC §7.6/§12).

    Hechos episódicos sobre la propia cuenta (nombre, mascota, gustos) con
    catálogo cerrado de `fact_type`. Nunca se leen para otra cuenta ni se
    mezclan con la memoria colectiva. Las versiones supersedidas conservan
    historia interna (`valid_to`) pero solo una fila vigente por
    `(owner, entity_key, fact_type)`. Si se borra la conversación de origen,
    `source_message` en cascada borra el recuerdo derivado.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="memories",
    )
    entity_key = models.CharField(max_length=120)
    fact_type = models.CharField(max_length=64)
    value_text = models.TextField()
    value_language = models.CharField(max_length=35, null=True, blank=True)
    confidence = models.FloatField(default=0.8)
    source_contribution = models.ForeignKey(
        Contribution,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="user_memories",
    )
    source_message = models.ForeignKey(
        Message,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="user_memories",
    )
    valid_from = models.DateTimeField(default=timezone.now)
    valid_to = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "user_memories"
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "entity_key", "fact_type"],
                condition=Q(valid_to__isnull=True),
                name="user_memories_one_current",
            ),
            models.CheckConstraint(
                condition=Q(fact_type__in=list(USER_MEMORY_FACT_TYPES)),
                name="user_memories_fact_type_valid",
            ),
            models.CheckConstraint(
                condition=Q(confidence__gte=0, confidence__lte=1),
                name="user_memories_confidence_range",
            ),
            models.CheckConstraint(
                condition=Q(valid_to__isnull=True) | Q(valid_to__gte=F("valid_from")),
                name="user_memories_validity_order",
            ),
        ]
        indexes = [
            models.Index(fields=["owner", "valid_to"], name="user_mem_owner_valid_idx"),
            models.Index(fields=["owner", "entity_key"], name="user_mem_owner_entity_idx"),
        ]


class PendingQuestion(models.Model):
    """Pregunta de curiosidad de Meli (S3, PROJECT_SPEC §8.1/§12).

    Una sola `pending` viva por conversación (constraint parcial). Guarda el
    hueco, la plantilla localizada y el contexto mínimo para resolverlo; las
    filas históricas (answered/dismissed/expired) sirven de métrica y
    anti-repetición. Nunca es conocimiento: la respuesta entra por el pipeline
    normal o por validación determinista del hueco.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ANSWERED = "answered", "Answered"
        DISMISSED = "dismissed", "Dismissed"
        EXPIRED = "expired", "Expired"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="pending_questions"
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="pending_questions",
    )
    gap_type = models.TextField()
    status = models.TextField(choices=Status.choices, default=Status.PENDING)
    subject_concept = models.ForeignKey(
        Concept,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pending_questions",
    )
    relation = models.TextField(null=True, blank=True)
    attribute = models.TextField(null=True, blank=True)
    language = models.TextField(default="es")
    question_text = models.TextField()
    context = models.JSONField(default=dict, blank=True)
    asked_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField()
    attempts = models.IntegerField(default=1)
    answered_by_message = models.ForeignKey(
        Message,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="answered_pending_questions",
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "pending_questions"
        constraints = [
            models.UniqueConstraint(
                fields=["conversation"],
                condition=Q(status="pending"),
                name="pending_questions_one_alive_per_conversation",
            ),
            models.CheckConstraint(
                condition=Q(gap_type__in=list(PENDING_GAP_TYPES)),
                name="pending_questions_gap_type_valid",
            ),
            models.CheckConstraint(
                condition=Q(status__in=list(PENDING_STATUSES)),
                name="pending_questions_status_valid",
            ),
            models.CheckConstraint(
                condition=Q(attempts__gte=0),
                name="pending_questions_attempts_nonneg",
            ),
            models.CheckConstraint(
                condition=Q(expires_at__gt=F("asked_at")),
                name="pending_questions_expiry_after_asked",
            ),
        ]
        indexes = [
            models.Index(
                fields=["conversation", "status"],
                name="pending_conv_status_idx",
            ),
            models.Index(
                fields=["owner", "asked_at"],
                name="pending_owner_asked_idx",
            ),
        ]
