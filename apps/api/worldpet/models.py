"""
Modelos Django del modelo lógico de PROJECT_SPEC.md §12.

Fase 1 (reconstrucción): esquema completo y restricciones; la lógica de
memoria/aprendizaje llega en la Fase 2, en servicios separados (§6.1).
"""

import uuid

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
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    canonical_key = models.TextField(unique=True)
    category = models.TextField(null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    description_language = models.TextField(null=True, blank=True)
    validation_status = models.TextField(default="proposed")
    confidence = models.FloatField(default=0.5)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "concepts"


class Contribution(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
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
            )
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
            )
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
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    provider = models.TextField()
    model = models.TextField(null=True, blank=True)
    operation = models.TextField()
    language = models.TextField(null=True, blank=True)
    input_tokens = models.IntegerField(null=True, blank=True)
    output_tokens = models.IntegerField(null=True, blank=True)
    estimated_cost_usd = models.FloatField(null=True, blank=True)
    latency_ms = models.IntegerField(null=True, blank=True)
    status = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "ai_invocations"
        indexes = [
            models.Index(fields=["created_at"], name="ai_invocations_created_idx")
        ]
