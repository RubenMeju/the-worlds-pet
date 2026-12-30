"""
Modelos Django del modelo lógico de PROJECT_SPEC.md §12.

Fase 1 (reconstrucción): esquema completo y restricciones; la lógica de
memoria/aprendizaje llega en la Fase 2, en servicios separados (§6.1).
"""

import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q

PET_ID = 1

TRAIT_NAMES = ("curiosity", "sociability", "humor", "courage", "affection", "patience")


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
    pet = models.OneToOneField(
        Pet, on_delete=models.CASCADE, related_name="personality"
    )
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
        indexes = [
            models.Index(fields=["created_at"], name="contributions_created_idx")
        ]


class ConceptAlias(models.Model):
    class Origin(models.TextChoices):
        TAUGHT = "taught", "Taught"
        AI_PROPOSED = "ai_proposed", "AI proposed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    concept = models.ForeignKey(
        Concept, on_delete=models.CASCADE, related_name="aliases"
    )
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
                condition=Q(
                    claim_type__in=["fact", "opinion", "preference", "proposal"]
                ),
                name="knowledge_claims_type_valid",
            ),
            models.CheckConstraint(
                condition=Q(
                    status__in=["proposed", "accepted", "disputed", "rejected"]
                ),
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
        ]
        indexes = [
            models.Index(
                fields=["subject_concept", "relation"],
                name="claims_subject_rel_idx",
            )
        ]


class ClaimSource(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    claim = models.ForeignKey(
        KnowledgeClaim, on_delete=models.CASCADE, related_name="sources"
    )
    contribution = models.ForeignKey(
        Contribution, on_delete=models.CASCADE, related_name="claim_sources"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "claim_sources"
        constraints = [
            models.UniqueConstraint(
                fields=["claim", "contribution"], name="claim_sources_unique"
            )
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
            models.UniqueConstraint(
                fields=["memory", "concept"], name="memory_concepts_unique"
            )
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
                condition=Q(estimated_cost_usd__isnull=True)
                | Q(estimated_cost_usd__gte=0),
                name="ai_invocations_cost_nonneg",
            ),
        ]
        indexes = [
            models.Index(fields=["created_at"], name="ai_invocations_created_idx")
        ]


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
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "conversations"
        ordering = ["-updated_at"]
        indexes = [
            models.Index(fields=["owner", "-updated_at"], name="conv_owner_updated_idx")
        ]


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
    status = models.CharField(
        max_length=24, choices=Status.choices, default=Status.PROCESSING
    )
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
                condition=Q(
                    status__in=["processing", "memory_recorded", "completed", "failed"]
                ),
                name="msgops_status_valid",
            ),
        ]
