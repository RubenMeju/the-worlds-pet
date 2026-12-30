"""S3: curiosidad equilibrada — huecos, respuesta, topes y preferencia."""

from datetime import timedelta

import pytest
from conftest import make_auth_api_client
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone

from worldpet import curiosity, services
from worldpet.ai import MockAIProvider
from worldpet.evaluation.runner import canned_provider
from worldpet.models import (
    AiInvocation,
    Concept,
    ConceptAlias,
    Contribution,
    KnowledgeClaim,
    PendingQuestion,
    UserMemory,
)

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def pet():
    return services.initialize_pet()[0]


def client(email="curious@example.com", verified=True):
    return make_auth_api_client(email, verified=verified)


def create_conversation(api):
    response = api.post("/api/conversations", {}, format="json")
    assert response.status_code == 201, response.content
    return response.json()["id"]


def send(api, conv_id, content, *, language="es", key="k1"):
    return api.post(
        f"/api/conversations/{conv_id}/messages",
        {"content": content, "language": language, "idempotency_key": key},
        format="json",
    )


def _octopus_incomplete_payload():
    return {
        "concept": "octopus",
        "category": "animal",
        "aliases": {"es": "pulpos", "en": "octopus"},
        "language": "es",
        "confidence_hint": 0.9,
        "claims": [
            {
                "relation": "has",
                "object_value": "corazones",
                "value_language": "es",
                "claim_type": "fact",
            }
        ],
    }


def _octopus_quantity_payload(quantity=3):
    return {
        "concept": "octopus",
        "category": "animal",
        "aliases": {"es": "pulpos", "en": "octopus"},
        "language": "es",
        "confidence_hint": 0.9,
        "claims": [
            {
                "relation": "has",
                "object_value": f"{quantity} corazones",
                "value_language": "es",
                "claim_type": "fact",
            }
        ],
    }


def _cat_incomplete_payload():
    return {
        "concept": "cat",
        "category": "animal",
        "aliases": {"es": "gatos"},
        "language": "es",
        "confidence_hint": 0.9,
        "claims": [
            {
                "relation": "has",
                "object_value": "patas",
                "value_language": "es",
                "claim_type": "fact",
            }
        ],
    }


def test_incomplete_teaching_asks_quantity_once_and_answers_it(pet, monkeypatch):
    api = client()
    conv_id = create_conversation(api)
    provider = canned_provider([_octopus_incomplete_payload()])
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)

    first = send(api, conv_id, "Los pulpos tienen corazones", key="t1")
    assert first.status_code == 200, first.content
    body = first.json()
    assert body["intent"] == "teach"
    assert "¿Cuántos" in body["assistant_message"]["follow_up_question"]
    assert "corazones" in body["assistant_message"]["follow_up_question"]
    assert AiInvocation.objects.count() == 1

    pending = PendingQuestion.objects.get(conversation_id=conv_id)
    assert pending.gap_type == curiosity.GAP_MISSING_QUANTITY
    assert pending.status == "pending"

    # El siguiente mensaje se procesa contra el hueco: «Tres» completa el claim.
    answer = send(api, conv_id, "Tres", key="t2")
    assert answer.status_code == 200, answer.content
    body = answer.json()
    assert body["assistant_message"]["outcome"] == "accepted"
    assert "3" in body["assistant_message"]["content"]
    assert "corazones" in body["assistant_message"]["content"]
    assert body["assistant_message"]["follow_up_question"] is None
    assert AiInvocation.objects.count() == 1  # sin llamada extra

    claim = KnowledgeClaim.objects.get(subject_concept__canonical_key="octopus")
    assert claim.relation == "has_quantity_heart"
    assert claim.object_value == 3
    pending.refresh_from_db()
    assert pending.status == "answered"
    assert pending.answered_by_message_id is not None

    # Replay de la respuesta no crea otra pendiente ni repite trabajo.
    replay = send(api, conv_id, "Tres", key="t2")
    assert replay.status_code == 200
    assert replay.json()["replayed"] is True
    assert PendingQuestion.objects.filter(conversation_id=conv_id).count() == 1

    transcript = api.get(f"/api/conversations/{conv_id}/messages").json()
    follow_ups = [m["follow_up_question"] for m in transcript if m["role"] == "assistant"]
    assert any(item and "¿Cuántos" in item for item in follow_ups)


def test_dismissal_marks_pending_dismissed_and_does_not_ask_again(pet, monkeypatch):
    api = client()
    conv_id = create_conversation(api)
    provider = canned_provider([_octopus_incomplete_payload()])
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)
    first = send(api, conv_id, "Los pulpos tienen corazones", key="t1")
    assert first.json()["assistant_message"]["follow_up_question"]

    dismiss = send(api, conv_id, "no", key="t2")
    assert dismiss.status_code == 200, dismiss.content
    body = dismiss.json()
    assert body["intent"] == "social"
    assert body["assistant_message"]["content"] == "De acuerdo."
    pending = PendingQuestion.objects.get(conversation_id=conv_id)
    assert pending.status == "dismissed"
    assert pending.resolved_at is not None

    # El mismo asunto no vuelve a preguntarse en esa conversación.
    from worldpet.models import Conversation

    conversation = Conversation.objects.get(pk=conv_id)
    assert curiosity._dedupe_exists(conversation, pending.context["dedupe_key"])


def test_ignored_pending_expires_silently_and_does_not_repeat(pet, monkeypatch):
    api = client()
    conv_id = create_conversation(api)
    provider = canned_provider(
        [
            _octopus_incomplete_payload(),
            {"text": "Recuerdo que tienen corazones.", "used_claim_refs": ["c1"]},
        ]
    )
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)
    first = send(api, conv_id, "Los pulpos tienen corazones", key="t1")
    assert first.json()["assistant_message"]["follow_up_question"]
    pending = PendingQuestion.objects.get(conversation_id=conv_id)
    PendingQuestion.objects.filter(pk=pending.pk).update(
        asked_at=timezone.now() - timedelta(minutes=10),
        expires_at=timezone.now() - timedelta(minutes=1),
    )

    # Nuevo tema: la pendiente caduca en silencio y se responde a lo nuevo.
    second = send(api, conv_id, "¿Cuántos corazones tiene un pulpo?", key="t2")
    assert second.status_code == 200, second.content
    pending.refresh_from_db()
    assert pending.status == "expired"
    assert second.json()["assistant_message"]["follow_up_question"] is None


@override_settings(CURIOSITY_COOLDOWN_EXCHANGES=3)
def test_cooldown_prevents_asking_on_every_turn(pet, monkeypatch):
    api = client()
    conv_id = create_conversation(api)
    dog_payload = {
        "concept": "dog",
        "category": "animal",
        "aliases": {"es": "perros"},
        "language": "es",
        "confidence_hint": 0.9,
        "claims": [
            {
                "relation": "has",
                "object_value": "patas",
                "value_language": "es",
                "claim_type": "fact",
            }
        ],
    }
    provider = canned_provider(
        [_octopus_incomplete_payload(), _cat_incomplete_payload(), dog_payload]
    )
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)
    first = send(api, conv_id, "Los pulpos tienen corazones", key="t1")
    assert first.json()["assistant_message"]["follow_up_question"]
    answer = send(api, conv_id, "Tres", key="t2")
    assert answer.status_code == 200
    immediate = send(api, conv_id, "Los gatos tienen patas", key="t3")
    assert immediate.status_code == 200, immediate.content
    assert immediate.json()["assistant_message"]["follow_up_question"] is None
    send(api, conv_id, "Hola", key="t4")
    later = send(api, conv_id, "Los perros tienen patas", key="t5")
    assert later.status_code == 200, later.content
    assert later.json()["assistant_message"]["follow_up_question"] is not None


@override_settings(CURIOSITY_DAILY_LIMIT=1, CURIOSITY_COOLDOWN_EXCHANGES=0)
def test_daily_limit_stops_more_questions(pet, monkeypatch):
    api = client()
    conv_a = create_conversation(api)
    conv_b = create_conversation(api)
    provider = canned_provider([_octopus_incomplete_payload(), _cat_incomplete_payload()])
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)
    first = send(api, conv_a, "Los pulpos tienen corazones", key="a1")
    assert first.json()["assistant_message"]["follow_up_question"]
    # En otra conversación del mismo usuario ya no se pregunta hoy.
    second = send(api, conv_b, "Los gatos tienen patas", key="b1")
    assert second.status_code == 200, second.content
    assert second.json()["assistant_message"]["follow_up_question"] is None
    assert PendingQuestion.objects.count() == 1


def test_private_ana_toby_asks_breed_then_unknown_breed_term(pet, monkeypatch):
    api = client("ana@example.com")
    conv_id = create_conversation(api)

    # MockAIProvider extrae user.name y user.pet.name del mensaje compuesto.
    import worldpet.views as views

    monkeypatch.setattr(views, "create_ai_provider", lambda: MockAIProvider())
    first = send(api, conv_id, "Me llamo Ana y mi perro se llama Toby", key="t1")
    assert first.status_code == 200, first.content
    body = first.json()
    assert body["intent"] == "teach"
    assert body["assistant_message"]["follow_up_question"] == "¿Qué raza es Toby?"
    pending = PendingQuestion.objects.get(conversation_id=conv_id)
    assert pending.gap_type == curiosity.GAP_MISSING_PRIVATE_FACT
    assert UserMemory.objects.filter(fact_type="user.pet.name", value_text="Toby").exists()

    second = send(api, conv_id, "Es un galgo", key="t2")
    assert second.status_code == 200, second.content
    body = second.json()
    assert "Toby" in body["assistant_message"]["content"]
    assert "galgo" in body["assistant_message"]["content"]
    assert "galgo" in (body["assistant_message"]["follow_up_question"] or "")
    assert UserMemory.objects.filter(fact_type="user.pet.breed", value_text="galgo").exists()

    pendings = list(PendingQuestion.objects.filter(conversation_id=conv_id).order_by("asked_at"))
    assert [(p.gap_type, p.status) for p in pendings] == [
        (curiosity.GAP_MISSING_PRIVATE_FACT, "answered"),
        (curiosity.GAP_UNKNOWN_TERM, "pending"),
    ]

    third = send(api, conv_id, "Un galgo es un perro", key="t3")
    assert third.status_code == 200, third.content
    assert (
        PendingQuestion.objects.filter(conversation_id=conv_id, gap_type=curiosity.GAP_UNKNOWN_TERM)
        .get()
        .status
        == "answered"
    )


def test_unknown_term_question_creates_pending_and_teaching_answers_it(pet, monkeypatch):
    api = client()
    conv_id = create_conversation(api)
    provider = canned_provider(
        [
            {
                "concept": "greyhound",
                "category": "animal",
                "aliases": {"es": "galgo", "en": "greyhound"},
                "language": "es",
                "confidence_hint": 0.9,
                "claims": [
                    {
                        "relation": "is_a",
                        "object_concept": "dog",
                        "claim_type": "fact",
                    }
                ],
            }
        ]
    )
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)
    question = send(api, conv_id, "¿Qué es un galgo?", key="q1")
    assert question.status_code == 200, question.content
    body = question.json()
    assert body["intent"] == "question"
    assert body["assistant_message"]["outcome"] == "unknown"
    # La respuesta principal ya pregunta; no se duplica en el campo follow-up.
    assert body["assistant_message"]["follow_up_question"] is None
    pending = PendingQuestion.objects.get(conversation_id=conv_id)
    assert pending.gap_type == curiosity.GAP_UNKNOWN_TERM
    assert "galgo" in pending.question_text

    answer = send(api, conv_id, "Un galgo es un perro", key="t1")
    assert answer.status_code == 200, answer.content
    assert answer.json()["intent"] == "teach"
    pending.refresh_from_db()
    assert pending.status == "answered"


def test_ambiguous_question_pending_and_answer_clarifies(pet, monkeypatch):
    api = client()
    conv_id = create_conversation(api)
    contribution = Contribution.objects.create(
        language="es", contribution_type="teaching", original_text="texto", status="accepted"
    )
    for key, term in (("bank-river", "banco"), ("bank-money", "banco")):
        concept = Concept.objects.create(
            canonical_key=key, validation_status="accepted", confidence=0.55
        )
        ConceptAlias.objects.create(
            concept=concept,
            language="es",
            term=term,
            normalized_term=term,
            origin="taught",
        )
        claim = KnowledgeClaim.objects.create(
            subject_concept=concept,
            relation="has_property",
            object_value=f"contexto {key}",
            value_language="es",
            claim_type="fact",
            status="accepted",
            confidence=0.55,
            source_count=1,
        )
        claim.sources.create(contribution=contribution)

    question = send(api, conv_id, "¿Qué es un banco?", key="q1")
    assert question.status_code == 200, question.content
    body = question.json()
    assert body["assistant_message"]["outcome"] == "ambiguous"
    pending = PendingQuestion.objects.get(conversation_id=conv_id)
    assert pending.gap_type == curiosity.GAP_AMBIGUOUS
    assert len(pending.context["candidates"]) == 2

    clarify = send(api, conv_id, "bank-money", key="q2")
    assert clarify.status_code == 200, clarify.content
    body = clarify.json()
    assert body["assistant_message"]["outcome"] == "known"
    assert "bank-money" in body["assistant_message"]["content"]
    pending.refresh_from_db()
    assert pending.status == "answered"


def test_missing_alias_language_question_and_answer(pet, monkeypatch):
    api = client()
    conv_id = create_conversation(api)
    contribution = Contribution.objects.create(
        language="es", contribution_type="teaching", original_text="texto", status="accepted"
    )
    concept = Concept.objects.create(
        canonical_key="octopus", validation_status="accepted", confidence=0.55
    )
    ConceptAlias.objects.create(
        concept=concept,
        language="es",
        term="pulpo",
        normalized_term="pulpo",
        origin="taught",
        source_contribution=contribution,
    )
    claim = KnowledgeClaim.objects.create(
        subject_concept=concept,
        relation="has_quantity_heart",
        object_value=3,
        value_language="es",
        claim_type="fact",
        status="accepted",
        confidence=0.55,
        source_count=1,
    )
    claim.sources.create(contribution=contribution)

    question = send(api, conv_id, "What is a pulpo?", language="en", key="q1")
    assert question.status_code == 200, question.content
    body = question.json()
    assert body["assistant_message"]["outcome"] == "known"
    follow_up = body["assistant_message"]["follow_up_question"]
    assert follow_up and "English" in follow_up
    pending = PendingQuestion.objects.get(conversation_id=conv_id)
    assert pending.gap_type == curiosity.GAP_MISSING_ALIAS

    answer = send(api, conv_id, "octopus", language="en", key="t1")
    assert answer.status_code == 200, answer.content
    body = answer.json()
    assert "octopus" in body["assistant_message"]["content"]
    assert ConceptAlias.objects.filter(
        concept=concept, language="en", normalized_term="octopus"
    ).exists()
    pending.refresh_from_db()
    assert pending.status == "answered"


def test_initiative_level_profile_and_limits(pet):
    api = client("prefs@example.com")
    me = api.get("/api/auth/me").json()
    assert me["initiative_level"] == "balanced"

    updated = api.patch("/api/auth/me", {"initiative_level": "discreet"}, format="json")
    assert updated.status_code == 200, updated.content
    assert updated.json()["initiative_level"] == "discreet"
    invalid = api.patch("/api/auth/me", {"initiative_level": "max"}, format="json")
    assert invalid.status_code == 400

    from django.contrib.auth import get_user_model

    user = get_user_model().objects.get(email="prefs@example.com")
    assert (
        curiosity.limits_for(user).cooldown
        > curiosity.limits_for(type("U", (), {"initiative_level": "balanced"})()).cooldown
    )
