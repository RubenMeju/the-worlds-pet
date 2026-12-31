"""Regresiones: presencia, edad/origen, abreviatura q y preguntas sin ?."""

import pytest
from conftest import make_auth_api_client

from worldpet import self_model, services
from worldpet.ai import KnowledgeProposal, MockAIProvider
from worldpet.models import (
    AiInvocation,
    Concept,
    ConceptAlias,
    KnowledgeClaim,
    Message,
    PendingQuestion,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def pet():
    return services.initialize_pet()[0]


class _NoAIProvider(MockAIProvider):
    def __init__(self):
        super().__init__()
        self.calls = 0

    def extract_knowledge(self, *, text, language=None, candidates=None):
        self.calls += 1
        raise AssertionError("no debería extraer para una frase social")

    def generate_pet_response(self, input):
        self.calls += 1
        raise AssertionError("no debería generar para una frase social")


class _QuestionExtractionProvider(MockAIProvider):
    def __init__(self):
        super().__init__()
        self.extract_calls = 0

    def extract_knowledge(self, *, text, language=None, candidates=None):
        self.extract_calls += 1
        return KnowledgeProposal(
            concept="octopus",
            aliases={"es": "pulpo"},
            relation="has_property",
            object_value="rojo",
            value_language="es",
            language="es",
            modality="question",
        )


def _client():
    return make_auth_api_client("routing@example.com")


def _conv(api):
    return api.post("/api/conversations", {}, format="json").json()["id"]


def _send(api, conv, content, key, language="es"):
    return api.post(
        f"/api/conversations/{conv}/messages",
        {"content": content, "language": language, "idempotency_key": key},
        format="json",
    )


def test_presence_phrase_is_social_zero_ai(pet, monkeypatch):
    provider = _NoAIProvider()
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)
    api = _client()
    conv = _conv(api)
    response = _send(api, conv, "Hola, me escuchas.", "p1")
    assert response.status_code == 200, response.content
    body = response.json()
    assert body["intent"] == "social"
    assert body["assistant_message"]["outcome"] == "social"
    assert "aquí estoy" in body["assistant_message"]["content"].lower()
    assert provider.calls == 0
    assert AiInvocation.objects.count() == 0


def test_combined_state_and_age_question_uses_self_model(pet, monkeypatch):
    provider = _NoAIProvider()
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)
    api = _client()
    conv = _conv(api)
    response = _send(api, conv, "estoy bien. q edad tienes?", "a1")
    assert response.status_code == 200, response.content
    body = response.json()
    assert body["intent"] == "social"
    content = body["assistant_message"]["content"]
    assert self_model.answer_self("age", "es") in content
    assert "No sé" not in content
    assert provider.calls == 0
    assert AiInvocation.objects.count() == 0


def test_q_abbreviation_and_origin_without_question_mark(pet, monkeypatch):
    provider = _NoAIProvider()
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)
    api = _client()
    conv = _conv(api)
    first = _send(api, conv, "de q planeta eres?", "o1")
    assert first.status_code == 200, first.content
    assert first.json()["intent"] == "social"
    assert "Valo" in first.json()["assistant_message"]["content"]

    second = _send(api, conv, "de que planeta eres", "o2")
    assert second.status_code == 200, second.content
    assert second.json()["intent"] == "social"
    assert "Valo" in second.json()["assistant_message"]["content"]
    assert provider.calls == 0


def test_question_without_question_mark_detected_as_question(pet):
    from worldpet import conversation_flow

    assert (
        conversation_flow.detect_intent("de que color es un pulpo")
        is conversation_flow.Intent.QUESTION
    )
    assert (
        conversation_flow.detect_intent("de q planeta eres")
        is conversation_flow.Intent.SOCIAL
    )


def test_non_asserted_question_is_rerouted_and_user_message_preserved(pet, monkeypatch):
    pulpo = Concept.objects.create(canonical_key="octopus", validation_status="accepted")
    ConceptAlias.objects.create(
        concept=pulpo, language="es", term="pulpo", normalized_term="pulpo"
    )
    KnowledgeClaim.objects.create(
        subject_concept=pulpo,
        relation="has_property",
        object_value="rojo",
        value_language="es",
        claim_type="fact",
        status="accepted",
    )
    provider = _QuestionExtractionProvider()
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)
    api = _client()
    conv = _conv(api)

    response = _send(api, conv, "el pulpo de que color es", "r1")
    assert response.status_code == 200, response.content
    body = response.json()
    assert body["intent"] == "question"
    assert body["assistant_message"]["outcome"] == "known"
    content = body["assistant_message"]["content"]
    assert "rojo" in content.lower()
    assert "hipótesis" not in content.lower()
    assert "incorporado" not in content.lower()
    assert provider.extract_calls == 1
    assert AiInvocation.objects.count() == 1  # extracción; sin generación extra
    # El mensaje del usuario ya no se pierde en un rechazo no relacionado.
    user_message = Message.objects.get(role="user")
    assert user_message.content == "el pulpo de que color es"


def test_pending_unanswered_is_not_marked_answered_by_another_question(pet, monkeypatch):
    pulpo = Concept.objects.create(canonical_key="octopus", validation_status="accepted")
    ConceptAlias.objects.create(
        concept=pulpo, language="es", term="pulpo", normalized_term="pulpo"
    )
    provider = _QuestionExtractionProvider()
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)
    api = _client()
    conv = _conv(api)

    first = _send(api, conv, "¿Qué come el pulpo?", "q1")
    assert first.status_code == 200, first.content
    assert first.json()["assistant_message"]["outcome"] == "unknown"
    pending = PendingQuestion.objects.get(conversation_id=conv)
    assert pending.gap_type == "unanswered_user_question"

    second = _send(api, conv, "el pulpo de que color es", "q2")
    assert second.status_code == 200, second.content
    assert second.json()["assistant_message"]["outcome"] == "unknown"
    pending.refresh_from_db()
    assert pending.status != "answered"
    user_contents = list(Message.objects.filter(role="user").values_list("content", flat=True))
    assert "el pulpo de que color es" in user_contents
