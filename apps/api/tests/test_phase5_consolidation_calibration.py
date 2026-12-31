"""Fase 5: consolidación de fuentes, calibración y sinónimos léxicos."""

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.utils import timezone

from worldpet import consolidation, learning, retrieval, services
from worldpet.ai import KnowledgeProposal, MockAIProvider, PetResponse
from worldpet.models import Concept, ConceptAlias, Contribution, KnowledgeClaim

pytestmark = pytest.mark.django_db


@pytest.fixture
def pet():
    return services.initialize_pet()[0]


class _ProposalProvider(MockAIProvider):
    def __init__(self, proposal):
        super().__init__()
        self.proposal = proposal

    def extract_knowledge(self, *, text, language=None, candidates=None):
        return self.proposal


def _user(email, created_at=None):
    user = get_user_model().objects.create_user(
        email, "ClaveSegura123!", email_verified_at=timezone.now()
    )
    if created_at is not None:
        get_user_model().objects.filter(pk=user.pk).update(created_at=created_at)
    return user


def _proposal():
    return KnowledgeProposal(
        concept="whale",
        aliases={"es": "ballena"},
        relation="is_a",
        object_value="mamífero",
        value_language="es",
        language="es",
        confidence_hint=0.9,
    )


def _teach(user, provider=None):
    return learning.teach_pet(
        "La ballena es un mamífero",
        language="es",
        provider=provider or _ProposalProvider(_proposal()),
        submitted_by=user,
    )


def test_sybil_burst_does_not_promote_to_supported(pet):
    users = [_user(f"sybil{i}@example.com") for i in range(3)]
    first = _teach(users[0])
    assert first.outcome is learning.TeachOutcome.ACCEPTED
    claim = KnowledgeClaim.objects.get()
    assert claim.epistemic_status == "told"

    second = _teach(users[1])
    assert second.outcome is learning.TeachOutcome.DUPLICATE
    claim.refresh_from_db()
    assert claim.epistemic_status == "supported"
    assert claim.confidence == pytest.approx(0.60)

    third = _teach(users[2])
    assert third.outcome is learning.TeachOutcome.DUPLICATE
    claim.refresh_from_db()
    standing = consolidation.compute_claim_standing(claim)
    assert standing.suspicious_burst is True
    assert claim.epistemic_status == "told"
    assert claim.confidence < 0.60
    assert claim.source_count == 3


def test_same_account_repeated_does_not_raise_confidence(pet):
    user = _user("same@example.com")
    _teach(user)
    second = learning.teach_pet(
        "Las ballenas son mamíferos",
        language="es",
        provider=_ProposalProvider(_proposal()),
        submitted_by=user,
    )
    assert second.outcome is learning.TeachOutcome.DUPLICATE
    claim = KnowledgeClaim.objects.get()
    standing = consolidation.compute_claim_standing(claim)
    assert standing.independent_sources == 1
    assert claim.confidence == pytest.approx(0.55)
    assert claim.epistemic_status == "told"


def test_reported_source_does_not_corroborate_asserted_claim(pet):
    one = _user("reporter@example.com")
    two = _user("asserter@example.com")
    contribution = Contribution.objects.create(
        language="es", contribution_type="teaching", original_text="texto", status="accepted"
    )
    contribution2 = Contribution.objects.create(
        language="es", contribution_type="teaching", original_text="texto2", status="accepted"
    )
    concept = Concept.objects.create(canonical_key="whale", validation_status="accepted")
    ConceptAlias.objects.create(
        concept=concept, language="es", term="ballena", normalized_term="ballena"
    )
    claim = KnowledgeClaim.objects.create(
        subject_concept=concept,
        relation="is_a",
        object_value="mamífero",
        value_language="es",
        claim_type="fact",
        status="accepted",
        modality="asserted",
        confidence=0.55,
        source_count=2,
    )
    claim.sources.create(contribution=contribution, modality="reported")
    claim.sources.create(contribution=contribution2, modality="asserted")
    standing = consolidation.compute_claim_standing(claim)
    assert standing.independent_sources == 1
    assert standing.epistemic_status == "told"
    _ = (one, two)


def test_consolidate_memory_command_recomputes_sources(pet):
    users = [_user(f"cmd{i}@example.com") for i in range(2)]
    _teach(users[0])
    _teach(users[1])
    claim = KnowledgeClaim.objects.get()
    KnowledgeClaim.objects.filter(pk=claim.pk).update(confidence=0.1, epistemic_status="told")
    call_command("consolidate_memory")
    claim.refresh_from_db()
    assert claim.confidence == pytest.approx(0.60)
    assert claim.epistemic_status == "supported"


def test_confidence_band_is_passed_to_generation_context(pet):
    concept = Concept.objects.create(canonical_key="octopus", validation_status="accepted")
    ConceptAlias.objects.create(
        concept=concept, language="es", term="pulpo", normalized_term="pulpo"
    )
    KnowledgeClaim.objects.create(
        subject_concept=concept,
        relation="has_quantity_heart",
        object_value=3,
        value_language="es",
        claim_type="fact",
        status="accepted",
        confidence=0.9,
    )
    seen = {}

    class Recorder(MockAIProvider):
        def generate_pet_response(self, input):
            seen["input"] = input
            return PetResponse(text="Tiene tres corazones.", used_claim_refs=["c1"])

    retrieval.answer_question(
        "¿Cuántos corazones tiene un pulpo?",
        language="es",
        provider=Recorder(),
    )
    claim = seen["input"].memory_context.claims[0]
    assert claim.confidence_band == "firm"


def test_synonym_lexicon_resolves_query_promptly(pet):
    car = Concept.objects.create(canonical_key="car", validation_status="accepted")
    ConceptAlias.objects.create(
        concept=car, language="es", term="coche", normalized_term="coche"
    )
    knowledge = KnowledgeClaim.objects.create(
        subject_concept=car,
        relation="has_part",
        object_value="ruedas",
        value_language="es",
        claim_type="fact",
        status="accepted",
        confidence=0.55,
    )
    answer = retrieval.answer_question(
        "¿Qué es un automóvil?", language="es", provider=None
    )
    assert answer.status is retrieval.KnowledgeStatus.KNOWN
    assert "coche" in answer.pet_text.lower()
    assert "ruedas" in answer.pet_text.lower()
    _ = knowledge
