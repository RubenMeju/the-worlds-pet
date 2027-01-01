"""S3: curiosidad equilibrada — huecos, respuesta, topes y preferencia."""

from datetime import timedelta

import pytest
from conftest import make_auth_api_client
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone

from worldpet import curiosity, learning, services
from worldpet.ai import MockAIProvider, ProviderTimeoutError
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
    assert answer.json()["assistant_message"]["follow_up_question"] is None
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


def test_private_ana_toby_asks_breed_without_chaining_unknown_term(pet, monkeypatch):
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
    # Fase 4: responder una pendiente no encadena otra pregunta inmediata.
    assert body["assistant_message"]["follow_up_question"] is None
    assert UserMemory.objects.filter(fact_type="user.pet.breed", value_text="galgo").exists()

    pendings = list(PendingQuestion.objects.filter(conversation_id=conv_id).order_by("asked_at"))
    assert [(p.gap_type, p.status) for p in pendings] == [
        (curiosity.GAP_MISSING_PRIVATE_FACT, "answered"),
    ]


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


def _multi_payload(concepts, claims):
    return {
        "scope": "global",
        "language": "es",
        "concepts": concepts,
        "claims": claims,
        "confidence_hint": 0.9,
    }


def test_undefined_subject_defers_claims_and_asks_definition_first(pet, monkeypatch):
    """Multi-concepto: se guarda lo definido y se difiere lo indefinido.

    «La cometa puede volar y el pájaro puede volar» con el pájaro ya
    definido: entra el claim del pájaro, el de la cometa espera a su
    definición y no se crea el concepto cometa huérfano.
    """
    api = client()
    conv_id = create_conversation(api)

    bird_definition = _multi_payload(
        [
            {"ref": "bird", "concept": "bird", "category": "animal", "aliases": {"es": "pájaro"}},
            {"ref": "animal", "concept": "animal", "aliases": {"es": "animal"}},
        ],
        [
            {
                "subject_ref": "bird",
                "relation": "subclass_of",
                "object_ref": "animal",
                "claim_type": "fact",
            }
        ],
    )
    learning.teach_pet(
        "Los pájaros son animales",
        language="es",
        provider=canned_provider([bird_definition]),
    )

    mixed = _multi_payload(
        [
            {"ref": "kite", "concept": "kite", "aliases": {"es": "cometa"}},
            {"ref": "bird", "concept": "bird", "aliases": {"es": "pájaro"}},
            {"ref": "fly", "concept": "fly", "category": "action", "aliases": {"es": "volar"}},
        ],
        [
            {"subject_ref": "kite", "relation": "can", "object_ref": "fly", "claim_type": "fact"},
            {"subject_ref": "bird", "relation": "can", "object_ref": "fly", "claim_type": "fact"},
        ],
    )
    combined = _multi_payload(
        [
            {"ref": "kite", "concept": "kite", "aliases": {"es": "cometa"}},
            {"ref": "toy", "concept": "toy", "aliases": {"es": "juguete"}},
            {"ref": "fly", "concept": "fly", "category": "action", "aliases": {"es": "volar"}},
        ],
        [
            {
                "subject_ref": "kite",
                "relation": "instance_of",
                "object_ref": "toy",
                "claim_type": "fact",
            },
            {"subject_ref": "kite", "relation": "can", "object_ref": "fly", "claim_type": "fact"},
        ],
    )
    provider = canned_provider([mixed, combined])
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)

    first = send(api, conv_id, "La cometa puede volar y el pájaro puede volar", key="d1")
    assert first.status_code == 200, first.content
    body = first.json()
    assert body["assistant_message"]["outcome"] == "accepted"
    assert "qué es «cometa»" in body["assistant_message"]["content"]
    # El pájaro (definido) sí se guardó; la cometa, todavía no.
    assert KnowledgeClaim.objects.filter(
        subject_concept__canonical_key="bird",
        relation="can",
        object_concept__canonical_key="fly",
        status="accepted",
    ).exists()
    assert not Concept.objects.filter(canonical_key="kite").exists()
    deferred = Contribution.objects.get(status="deferred_definition")
    assert "cometa puede volar" in deferred.original_text

    pending = PendingQuestion.objects.get(conversation_id=conv_id)
    assert pending.gap_type == curiosity.GAP_UNKNOWN_TERM
    assert pending.context["deferred_contribution_id"] == str(deferred.id)

    second = send(api, conv_id, "Una cometa es un juguete", key="d2")
    assert second.status_code == 200, second.content
    pending.refresh_from_db()
    assert pending.status == "answered"
    deferred.refresh_from_db()
    assert deferred.status == "resolved_definition"
    assert KnowledgeClaim.objects.filter(
        subject_concept__canonical_key="kite",
        relation="instance_of",
        object_concept__canonical_key="toy",
        status="accepted",
    ).exists()
    assert KnowledgeClaim.objects.filter(
        subject_concept__canonical_key="kite",
        relation="can",
        object_concept__canonical_key="fly",
        status="accepted",
    ).exists()


def test_deferred_definition_dismissal_stores_nothing(pet, monkeypatch):
    api = client()
    conv_id = create_conversation(api)
    payload = _multi_payload(
        [
            {"ref": "greyhound", "concept": "greyhound", "aliases": {"es": "galgo"}},
            {"ref": "run", "concept": "run", "aliases": {"es": "correr"}},
        ],
        [
            {
                "subject_ref": "greyhound",
                "relation": "can",
                "object_ref": "run",
                "claim_type": "fact",
            }
        ],
    )
    provider = canned_provider([payload])
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)

    first = send(api, conv_id, "El galgo puede correr", key="g1")
    assert first.status_code == 200, first.content
    body = first.json()
    assert body["assistant_message"]["outcome"] == "pending_review"
    assert "qué es «galgo»" in body["assistant_message"]["content"]
    assert not Concept.objects.filter(canonical_key="greyhound").exists()
    assert Contribution.objects.filter(status="deferred_definition").exists()

    deferred = Contribution.objects.get(status="deferred_definition")
    dismissed = send(api, conv_id, "No sé", key="g2")
    assert dismissed.status_code == 200, dismissed.content
    pending = PendingQuestion.objects.get(conversation_id=conv_id)
    assert pending.status == "dismissed"
    deferred.refresh_from_db()
    assert deferred.status == "expired"
    assert not Concept.objects.filter(canonical_key="greyhound").exists()


def test_unavailable_preserves_pending_and_retry_answers_it(pet, monkeypatch):
    """Un timeout del proveedor no caduca la pendiente: se puede reintentar."""
    api = client()
    conv_id = create_conversation(api)
    delegate = canned_provider(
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

    class FlakyProvider(MockAIProvider):
        def __init__(self):
            super().__init__()
            self.calls = 0

        def extract_knowledge(self, *, text, language=None, candidates=None):
            self.calls += 1
            if self.calls == 1:
                raise ProviderTimeoutError("timeout simulado")
            return delegate.extract_knowledge(text=text, language=language, candidates=candidates)

    flaky = FlakyProvider()
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: flaky)

    asked = send(api, conv_id, "¿Qué es un galgo?", key="u1")
    assert asked.status_code == 200, asked.content
    pending = PendingQuestion.objects.get(conversation_id=conv_id)
    assert pending.gap_type == curiosity.GAP_UNKNOWN_TERM

    failed = send(api, conv_id, "Un galgo es un perro", key="u2")
    assert failed.status_code == 200, failed.content
    assert failed.json()["assistant_message"]["outcome"] == "unavailable"
    pending.refresh_from_db()
    assert pending.status == "pending"
    assert pending.attempts >= 2

    retry = send(api, conv_id, "Un galgo es un perro", key="u3")
    assert retry.status_code == 200, retry.content
    assert retry.json()["assistant_message"]["outcome"] == "accepted"
    pending.refresh_from_db()
    assert pending.status == "answered"
    assert KnowledgeClaim.objects.filter(
        subject_concept__canonical_key="greyhound", relation="is_a"
    ).exists()


@override_settings(CURIOSITY_DAILY_LIMIT=1, CURIOSITY_COOLDOWN_EXCHANGES=0)
def test_definition_question_bypasses_daily_curiosity_limit(pet, monkeypatch):
    """El tope diario limita la iniciativa, no las definiciones necesarias."""
    api = client()
    conv_a = create_conversation(api)
    conv_b = create_conversation(api)
    kite_payload = {
        "scope": "global",
        "language": "es",
        "concepts": [
            {"ref": "kite", "concept": "kite", "aliases": {"es": "cometa"}},
            {"ref": "fly", "concept": "fly", "category": "action", "aliases": {"es": "volar"}},
        ],
        "claims": [
            {"subject_ref": "kite", "relation": "can", "object_ref": "fly", "claim_type": "fact"}
        ],
        "confidence_hint": 0.9,
    }
    provider = canned_provider([kite_payload])
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)

    send(api, conv_a, "¿Qué es un galgo?", key="a1")
    assert PendingQuestion.objects.filter(conversation_id=conv_a).exists()

    taught = send(api, conv_b, "La cometa puede volar", key="b1")
    assert taught.status_code == 200, taught.content
    assert taught.json()["assistant_message"]["outcome"] == "pending_review"
    pending = PendingQuestion.objects.get(conversation_id=conv_b)
    assert pending.gap_type == curiosity.GAP_UNKNOWN_TERM
    assert pending.context["term"] == "cometa"


def test_teaching_homonym_asks_which_sense_before_storing(pet, monkeypatch):
    """Al enseñar «banco» sin contexto: aclara el sentido, no adivina."""
    api = client()
    conv_id = create_conversation(api)

    def sense_payload(concept, other_ref, other_concept, other_alias):
        return _multi_payload(
            [
                {
                    "ref": "main",
                    "concept": concept,
                    "aliases": {"es": "banco", "en": concept.split("_")[0]},
                },
                {"ref": "other", "concept": other_concept, "aliases": {"es": other_alias}},
            ],
            [
                {
                    "subject_ref": "main",
                    "relation": "instance_of",
                    "object_ref": "other",
                    "claim_type": "fact",
                }
            ],
        )

    learning.teach_pet(
        "Un banco es una institución",
        language="es",
        provider=canned_provider(
            [sense_payload("bank_financial", "other", "institution", "institución")]
        ),
    )
    learning.teach_pet(
        "Un banco es un asiento",
        language="es",
        provider=canned_provider([sense_payload("bench", "other", "seat", "asiento")]),
    )

    ambiguous_payload = _multi_payload(
        [{"ref": "bank", "concept": "bank", "aliases": {"es": "banco"}}],
        [
            {
                "subject_ref": "bank",
                "relation": "has_property",
                "object_value": "útil",
                "value_language": "es",
                "claim_type": "fact",
            }
        ],
    )
    bench_payload = _multi_payload(
        [
            {"ref": "bench", "concept": "bench", "aliases": {"es": "banco", "en": "bench"}},
            {"ref": "seat", "concept": "seat", "aliases": {"es": "asiento"}},
        ],
        [
            {
                "subject_ref": "bench",
                "relation": "instance_of",
                "object_ref": "seat",
                "claim_type": "fact",
            },
            {
                "subject_ref": "bench",
                "relation": "has_property",
                "object_value": "útil",
                "value_language": "es",
                "claim_type": "fact",
            },
        ],
    )
    provider = canned_provider([ambiguous_payload, bench_payload])
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)

    first = send(api, conv_id, "El banco es útil", key="h1")
    assert first.status_code == 200, first.content
    body = first.json()
    assert body["assistant_message"]["outcome"] == "pending_review"
    assert "a qué te refieres con «banco»" in body["assistant_message"]["content"]
    pending = PendingQuestion.objects.get(conversation_id=conv_id)
    assert pending.gap_type == curiosity.GAP_AMBIGUOUS
    assert len(pending.context["candidates"]) == 2
    deferred = Contribution.objects.get(status="deferred_ambiguous")
    assert not KnowledgeClaim.objects.filter(object_value="útil").exists()

    second = send(api, conv_id, "Me refiero al banco del parque, donde me siento", key="h2")
    assert second.status_code == 200, second.content
    pending.refresh_from_db()
    assert pending.status == "answered"
    deferred.refresh_from_db()
    assert deferred.status == "resolved_ambiguous"
    assert KnowledgeClaim.objects.filter(
        subject_concept__canonical_key="bench",
        relation="has_property",
        object_value="útil",
    ).exists()
    assert not KnowledgeClaim.objects.filter(
        subject_concept__canonical_key="bank_financial", object_value="útil"
    ).exists()


def _kite_can_fly_payload():
    return _multi_payload(
        [
            {"ref": "kite", "concept": "kite", "aliases": {"es": "cometa"}},
            {"ref": "fly", "concept": "fly", "category": "action", "aliases": {"es": "volar"}},
        ],
        [
            {"subject_ref": "kite", "relation": "can", "object_ref": "fly", "claim_type": "fact"},
        ],
    )


def test_defer_gate_false_persists_claims_without_orphan(pet):
    result = learning.teach_pet(
        "La cometa puede volar",
        language="es",
        provider=canned_provider([_kite_can_fly_payload()]),
        defer_undefined=True,
        defer_gate=lambda kind, terms: False,
    )
    assert result.outcome is learning.TeachOutcome.ACCEPTED
    assert not result.deferred_terms
    assert KnowledgeClaim.objects.filter(
        subject_concept__canonical_key="kite",
        relation="can",
        object_concept__canonical_key="fly",
    ).exists()
    assert not Contribution.objects.filter(
        status__in=["deferred_definition", "deferred_ambiguous"]
    ).exists()


def test_deferred_definition_expires_when_pending_becomes_stale(pet, monkeypatch):
    api = client()
    conv_id = create_conversation(api)
    provider = canned_provider([_kite_can_fly_payload()])
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)
    first = send(api, conv_id, "La cometa puede volar", key="st1")
    assert first.status_code == 200, first.content
    deferred = Contribution.objects.get(status="deferred_definition")
    pending = PendingQuestion.objects.get(conversation_id=conv_id)
    now = timezone.now()
    PendingQuestion.objects.filter(pk=pending.pk).update(
        asked_at=now - timedelta(minutes=10),
        expires_at=now - timedelta(minutes=5),
    )
    curiosity.expire_stale(pending.conversation, now)
    deferred.refresh_from_db()
    pending.refresh_from_db()
    assert pending.status == "expired"
    assert deferred.status == "expired"


def test_redeferral_supersedes_previous_and_chain_resolves(pet, monkeypatch):
    api = client()
    conv_id = create_conversation(api)
    first_payload = _multi_payload(
        [
            {"ref": "kite", "concept": "kite", "aliases": {"es": "cometa"}},
            {"ref": "drone", "concept": "drone", "aliases": {"es": "dron"}},
            {"ref": "fly", "concept": "fly", "category": "action", "aliases": {"es": "volar"}},
        ],
        [
            {"subject_ref": "kite", "relation": "can", "object_ref": "fly", "claim_type": "fact"},
            {"subject_ref": "drone", "relation": "can", "object_ref": "fly", "claim_type": "fact"},
        ],
    )
    second_payload = _multi_payload(
        [
            {"ref": "kite", "concept": "kite", "aliases": {"es": "cometa"}},
            {"ref": "toy", "concept": "toy", "aliases": {"es": "juguete"}},
            {"ref": "drone", "concept": "drone", "aliases": {"es": "dron"}},
            {"ref": "fly", "concept": "fly", "category": "action", "aliases": {"es": "volar"}},
        ],
        [
            {
                "subject_ref": "kite",
                "relation": "instance_of",
                "object_ref": "toy",
                "claim_type": "fact",
            },
            {"subject_ref": "kite", "relation": "can", "object_ref": "fly", "claim_type": "fact"},
            {"subject_ref": "drone", "relation": "can", "object_ref": "fly", "claim_type": "fact"},
        ],
    )
    third_payload = _multi_payload(
        [
            {"ref": "kite", "concept": "kite", "aliases": {"es": "cometa"}},
            {"ref": "toy", "concept": "toy", "aliases": {"es": "juguete"}},
            {"ref": "drone", "concept": "drone", "aliases": {"es": "dron"}},
            {"ref": "fly", "concept": "fly", "category": "action", "aliases": {"es": "volar"}},
        ],
        [
            {
                "subject_ref": "kite",
                "relation": "instance_of",
                "object_ref": "toy",
                "claim_type": "fact",
            },
            {
                "subject_ref": "drone",
                "relation": "instance_of",
                "object_ref": "toy",
                "claim_type": "fact",
            },
            {"subject_ref": "kite", "relation": "can", "object_ref": "fly", "claim_type": "fact"},
            {"subject_ref": "drone", "relation": "can", "object_ref": "fly", "claim_type": "fact"},
        ],
    )
    provider = canned_provider([first_payload, second_payload, third_payload])
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)

    first = send(api, conv_id, "La cometa puede volar y el dron puede volar", key="r1")
    assert first.status_code == 200, first.content
    assert "qué es «cometa»" in first.json()["assistant_message"]["content"]
    old_deferred = Contribution.objects.get(status="deferred_definition")

    second = send(api, conv_id, "Una cometa es un juguete", key="r2")
    assert second.status_code == 200, second.content
    old_deferred.refresh_from_db()
    assert old_deferred.status == "superseded"
    second_content = second.json()["assistant_message"]["content"]
    assert "qué es «dron»" in second_content
    new_deferred = Contribution.objects.get(status="deferred_definition")
    pending = PendingQuestion.objects.get(conversation_id=conv_id, status="pending")
    assert pending.context["term"] == "dron"
    assert pending.context["deferred_contribution_id"] == str(new_deferred.id)

    third = send(api, conv_id, "Un dron es un juguete", key="r3")
    assert third.status_code == 200, third.content
    new_deferred.refresh_from_db()
    assert new_deferred.status == "resolved_definition"
    assert not Contribution.objects.filter(
        status__in=["deferred_definition", "deferred_ambiguous"]
    ).exists()
    assert KnowledgeClaim.objects.filter(
        subject_concept__canonical_key="drone",
        relation="can",
        object_concept__canonical_key="fly",
        status="accepted",
    ).exists()


def test_deferred_definition_can_lead_to_ambiguous_question(pet, monkeypatch):
    bank = Concept.objects.create(
        canonical_key="bank_financial", category="thing", validation_status="accepted"
    )
    bench = Concept.objects.create(
        canonical_key="bench", category="thing", validation_status="accepted"
    )
    ConceptAlias.objects.create(concept=bank, language="es", term="banco", normalized_term="banco")
    ConceptAlias.objects.create(concept=bench, language="es", term="banco", normalized_term="banco")
    api = client()
    conv_id = create_conversation(api)
    first_payload = _multi_payload(
        [
            {"ref": "kite", "concept": "kite", "aliases": {"es": "cometa"}},
            {"ref": "fly", "concept": "fly", "category": "action", "aliases": {"es": "volar"}},
            {"ref": "bank", "concept": "bank", "aliases": {"es": "banco"}},
        ],
        [
            {"subject_ref": "kite", "relation": "can", "object_ref": "fly", "claim_type": "fact"},
            {
                "subject_ref": "bank",
                "relation": "has_property",
                "object_value": "útil",
                "value_language": "es",
                "claim_type": "fact",
            },
        ],
    )
    second_payload = _multi_payload(
        [
            {"ref": "kite", "concept": "kite", "aliases": {"es": "cometa"}},
            {"ref": "toy", "concept": "toy", "aliases": {"es": "juguete"}},
            {"ref": "fly", "concept": "fly", "category": "action", "aliases": {"es": "volar"}},
            {"ref": "bank", "concept": "bank", "aliases": {"es": "banco"}},
        ],
        [
            {
                "subject_ref": "kite",
                "relation": "instance_of",
                "object_ref": "toy",
                "claim_type": "fact",
            },
            {"subject_ref": "kite", "relation": "can", "object_ref": "fly", "claim_type": "fact"},
            {
                "subject_ref": "bank",
                "relation": "has_property",
                "object_value": "útil",
                "value_language": "es",
                "claim_type": "fact",
            },
        ],
    )
    provider = canned_provider([first_payload, second_payload])
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)

    first = send(api, conv_id, "La cometa puede volar y el banco es útil", key="a1")
    assert first.status_code == 200, first.content
    old_deferred = Contribution.objects.get(status="deferred_definition")

    second = send(api, conv_id, "Una cometa es un juguete", key="a2")
    assert second.status_code == 200, second.content
    body = second.json()
    assert "A qué te refieres con «banco»" in body["assistant_message"]["content"]
    old_deferred.refresh_from_db()
    assert old_deferred.status == "superseded"
    pending = PendingQuestion.objects.get(conversation_id=conv_id, status="pending")
    assert pending.gap_type == curiosity.GAP_AMBIGUOUS
    ambiguous = Contribution.objects.get(status="deferred_ambiguous")
    assert pending.context["deferred_contribution_id"] == str(ambiguous.id)
    assert KnowledgeClaim.objects.filter(
        subject_concept__canonical_key="kite",
        relation="can",
        object_concept__canonical_key="fly",
        status="accepted",
    ).exists()


@override_settings(CURIOSITY_DAILY_LIMIT=1, CURIOSITY_COOLDOWN_EXCHANGES=0)
def test_proactive_unknown_term_still_respects_daily_limit(pet, monkeypatch):
    api = client("limit@example.com")
    conv_a = create_conversation(api)
    conv_b = create_conversation(api)
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: MockAIProvider())
    first = send(api, conv_a, "¿Qué es un galgo?", key="l1")
    assert first.status_code == 200, first.content
    assert PendingQuestion.objects.filter(conversation_id=conv_a).count() == 1
    second = send(api, conv_b, "¿Qué es un hurón?", key="l2")
    assert second.status_code == 200, second.content
    assert not PendingQuestion.objects.filter(conversation_id=conv_b).exists()


def test_partial_blocked_claims_leave_pending_review_record(pet):
    for key in ("bank_financial", "bench"):
        concept = Concept.objects.create(
            canonical_key=key, category="thing", validation_status="accepted"
        )
        ConceptAlias.objects.create(
            concept=concept, language="es", term="banco", normalized_term="banco"
        )
    payload = _multi_payload(
        [
            {"ref": "kite", "concept": "kite", "aliases": {"es": "cometa"}},
            {"ref": "fly", "concept": "fly", "category": "action", "aliases": {"es": "volar"}},
        ],
        [
            {"subject_ref": "kite", "relation": "can", "object_ref": "fly", "claim_type": "fact"},
            {
                "subject_ref": "kite",
                "relation": "has_property",
                "object_concept": "banco",
                "claim_type": "fact",
            },
        ],
    )
    result = learning.teach_pet(
        "La cometa puede volar y el banco es útil",
        language="es",
        provider=canned_provider([payload]),
    )
    assert result.outcome is learning.TeachOutcome.ACCEPTED
    assert KnowledgeClaim.objects.filter(
        subject_concept__canonical_key="kite", relation="can"
    ).exists()
    assert Contribution.objects.filter(
        status="pending_review", original_text__contains="banco"
    ).exists()


def test_intrinsic_teaching_without_definition_asks_what_it_is(pet, monkeypatch):
    """Lo intrínseco se guarda y al final pregunta la definición del sujeto."""
    api = client()
    conv_id = create_conversation(api)
    greyhound_payload = {
        "scope": "global",
        "language": "es",
        "concepts": [{"ref": "galgo", "concept": "greyhound", "aliases": {"es": "galgo"}}],
        "claims": [
            {
                "subject_ref": "galgo",
                "relation": "has_property",
                "object_value": "rápido",
                "value_language": "es",
                "claim_type": "fact",
            }
        ],
        "confidence_hint": 0.9,
    }
    provider = canned_provider([greyhound_payload])
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)

    response = send(api, conv_id, "El galgo es rápido", key="i1")
    assert response.status_code == 200, response.content
    body = response.json()
    assert body["assistant_message"]["outcome"] == "accepted"
    assert "¿Me enseñas qué es «galgo»?" in body["assistant_message"]["follow_up_question"]
    # La propiedad intrínseca sí quedó guardada.
    assert KnowledgeClaim.objects.filter(
        subject_concept__canonical_key="greyhound", relation="has_property"
    ).exists()
    pending = PendingQuestion.objects.get(conversation_id=conv_id)
    assert pending.gap_type == curiosity.GAP_UNKNOWN_TERM

    # Con definición en el mismo mensaje no hay hueco de definición.
    conv_b = create_conversation(api)
    defined_payload = {
        "scope": "global",
        "language": "es",
        "concepts": [
            {"ref": "galgo", "concept": "greyhound", "aliases": {"es": "galgo"}},
            {"ref": "perro", "concept": "dog", "aliases": {"es": "perro"}},
        ],
        "claims": [
            {
                "subject_ref": "galgo",
                "relation": "instance_of",
                "object_ref": "perro",
                "claim_type": "fact",
            },
            {
                "subject_ref": "galgo",
                "relation": "has_property",
                "object_value": "rápido",
                "value_language": "es",
                "claim_type": "fact",
            },
        ],
        "confidence_hint": 0.9,
    }
    provider2 = canned_provider([defined_payload])
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider2)
    second = send(api, conv_b, "Un galgo es un perro rápido", key="i2")
    assert second.status_code == 200, second.content
    assert second.json()["assistant_message"]["follow_up_question"] is None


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
