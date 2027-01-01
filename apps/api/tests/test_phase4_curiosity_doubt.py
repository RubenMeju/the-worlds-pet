"""Fase 4: curiosidad con duda, contradicción, relación faltante y sin cadenas."""

import pytest
from conftest import make_auth_api_client
from django.test import override_settings

from worldpet import curiosity, services
from worldpet.ai import (
    ConceptProposal,
    KnowledgeProposal,
    MockAIProvider,
)
from worldpet.models import (
    Concept,
    ConceptAlias,
    KnowledgeClaim,
    PendingQuestion,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def pet():
    return services.initialize_pet()[0]


class _QueueProvider(MockAIProvider):
    def __init__(self, proposals):
        super().__init__()
        self.proposals = list(proposals)

    def extract_knowledge(self, *, text, language=None, candidates=None):
        if not self.proposals:
            raise AssertionError(f"extracción inesperada para: {text}")
        return self.proposals.pop(0)


def _client():
    return make_auth_api_client("phase4@example.com")


def _conversation(api):
    return api.post("/api/conversations", {}, format="json").json()["id"]


def _send(api, conv_id, content, key):
    return api.post(
        f"/api/conversations/{conv_id}/messages",
        {"content": content, "language": "es", "idempotency_key": key},
        format="json",
    )


def _concept(key, term):
    concept = Concept.objects.create(canonical_key=key, validation_status="accepted")
    ConceptAlias.objects.create(
        concept=concept,
        language="es",
        term=term,
        normalized_term=term.lower(),
    )
    return concept


def _whale(value):
    return KnowledgeProposal(
        concept="whale",
        category="animal",
        aliases={"es": "ballena"},
        relation="is_a",
        object_value=value,
        value_language="es",
        language="es",
        confidence_hint=0.9,
        reply=f"¡Ah, la ballena es {value}!",
    )


def test_contradiction_asks_once_and_answer_resolves_claims(pet, monkeypatch):
    provider = _QueueProvider([_whale("un mamífero"), _whale("un pez")])
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)
    api = _client()
    conv = _conversation(api)

    first = _send(api, conv, "La ballena es un mamífero", "c1")
    assert first.status_code == 200, first.content
    assert first.json()["assistant_message"]["outcome"] == "accepted"
    assert first.json()["assistant_message"]["follow_up_question"] is None

    second = _send(api, conv, "La ballena es un pez", "c2")
    assert second.status_code == 200, second.content
    body = second.json()
    assert body["assistant_message"]["outcome"] == "disputed"
    question = body["assistant_message"]["follow_up_question"]
    assert question
    # Pregunta neutra: no enumera las opciones en el texto.
    assert "mamífero" not in question and "pez" not in question
    pending = PendingQuestion.objects.get(conversation_id=conv)
    assert pending.gap_type == curiosity.GAP_CONTRADICTION
    assert len(pending.context["options"]) == 2

    answer = _send(api, conv, "mamifero", "c3")
    assert answer.status_code == 200, answer.content
    assert answer.json()["assistant_message"]["outcome"] == "accepted"
    pending.refresh_from_db()
    assert pending.status == "answered"
    chosen = KnowledgeClaim.objects.get(object_value="un mamífero")
    other = KnowledgeClaim.objects.get(object_value="un pez")
    # La respuesta de una persona suma apoyo, no retracta a la otra versión.
    assert chosen.status == "disputed"
    assert other.status == "disputed"
    assert other.epistemic_status == "disputed"
    assert chosen.sources.count() == 2


def test_missing_relation_asks_what_part_is_used_for_and_learns(pet, monkeypatch):
    first_proposal = KnowledgeProposal(
        concepts=[
            ConceptProposal(ref="bird", concept="bird", aliases={"es": "ave"}),
            ConceptProposal(ref="wing", concept="wing", aliases={"es": "ala"}),
        ],
        relation="has_part",
        subject_ref="bird",
        object_ref="wing",
        language="es",
        confidence_hint=0.9,
        reply="¡Ah, el ave tiene alas!",
    )
    second_proposal = KnowledgeProposal(
        concepts=[
            ConceptProposal(ref="bird", concept="bird", aliases={"es": "ave"}),
            ConceptProposal(ref="fly", concept="fly", aliases={"es": "volar"}),
        ],
        relation="uses",
        subject_ref="bird",
        object_ref="fly",
        language="es",
        confidence_hint=0.9,
        reply="¡Ah, para volar!",
    )
    provider = _QueueProvider([first_proposal, second_proposal])
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)
    api = _client()
    conv = _conversation(api)

    first = _send(api, conv, "El ave posee alas", "m1")
    assert first.status_code == 200, first.content
    body = first.json()
    assert body["assistant_message"]["outcome"] == "accepted"
    follow_up = body["assistant_message"]["follow_up_question"]
    assert follow_up and "ala" in follow_up.lower()
    pending = PendingQuestion.objects.get(conversation_id=conv)
    assert pending.gap_type == curiosity.GAP_MISSING_RELATION
    assert pending.relation == "uses"

    answer = _send(api, conv, "volar", "m2")
    assert answer.status_code == 200, answer.content
    assert answer.json()["assistant_message"]["outcome"] == "accepted"
    pending.refresh_from_db()
    assert pending.status == "answered"
    bird = Concept.objects.get(canonical_key="bird")
    assert KnowledgeClaim.objects.filter(subject_concept=bird, relation="uses").exists()


@override_settings(TEACH_INITIAL_CONFIDENCE=0.4)
def test_low_confidence_asks_confirmation_and_confirm_bumps_claim(pet, monkeypatch):
    proposal = KnowledgeProposal(
        concept="whale",
        aliases={"es": "ballena"},
        relation="eats",
        object_value="peces",
        value_language="es",
        language="es",
        confidence_hint=0.9,
        reply="¡Ah, la ballena come peces!",
    )
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: _QueueProvider([proposal]))
    api = _client()
    conv = _conversation(api)

    first = _send(api, conv, "La ballena come peces", "l1")
    assert first.status_code == 200, first.content
    body = first.json()
    assert body["assistant_message"]["outcome"] == "accepted"
    assert body["assistant_message"]["follow_up_question"]
    pending = PendingQuestion.objects.get(conversation_id=conv)
    assert pending.gap_type == curiosity.GAP_LOW_CONFIDENCE
    claim = KnowledgeClaim.objects.get(subject_concept__canonical_key="whale")
    assert claim.confidence == pytest.approx(0.4)

    confirm = _send(api, conv, "sí", "l2")
    assert confirm.status_code == 200, confirm.content
    assert confirm.json()["assistant_message"]["outcome"] == "accepted"
    pending.refresh_from_db()
    assert pending.status == "answered"
    claim.refresh_from_db()
    assert claim.confidence > 0.4


def test_unanswered_question_is_remembered_without_question_text_and_learned_later(
    pet, monkeypatch
):
    _concept("octopus", "pulpo")
    proposal = KnowledgeProposal(
        concept="octopus",
        aliases={"es": "pulpo"},
        relation="eats",
        object_value="peces",
        value_language="es",
        language="es",
        confidence_hint=0.9,
        reply="¡Ah, el pulpo come peces!",
    )
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: _QueueProvider([proposal]))
    api = _client()
    conv = _conversation(api)

    first = _send(api, conv, "¿Qué come el pulpo?", "u1")
    assert first.status_code == 200, first.content
    body = first.json()
    assert body["assistant_message"]["outcome"] == "unknown"
    assert body["assistant_message"]["follow_up_question"] is None
    pending = PendingQuestion.objects.get(conversation_id=conv)
    assert pending.gap_type == curiosity.GAP_UNANSWERED_QUESTION
    assert pending.context.get("concept_id")
    # No se guarda el texto literal de la pregunta en el contexto del hueco.
    assert "come" not in str(pending.context).lower()

    later = _send(api, conv, "El pulpo come peces", "u2")
    assert later.status_code == 200, later.content
    assert later.json()["assistant_message"]["outcome"] == "accepted"
    pending.refresh_from_db()
    assert pending.status == "answered"
    assert KnowledgeClaim.objects.filter(
        subject_concept__canonical_key="octopus", object_value="peces"
    ).exists()
