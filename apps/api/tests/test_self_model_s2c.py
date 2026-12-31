"""S2c: autoconocimiento de Meli/Valo, edad terrestre/Valo y estado social."""

from datetime import datetime, timedelta, timezone

import pytest
from conftest import make_auth_api_client
from django.core.cache import cache

from worldpet import conversation_flow, self_model, services
from worldpet.models import (
    AiInvocation,
    Concept,
    Contribution,
    KnowledgeClaim,
    Pet,
    UserMemory,
)

pytestmark = pytest.mark.django_db
STRONG = "ClaveSegura123!"


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def pet():
    return services.initialize_pet()[0]


def client(email="a@example.com"):
    return make_auth_api_client(email, verified=True)


def create_conversation(api_client):
    response = api_client.post("/api/conversations", {}, format="json")
    assert response.status_code == 201, response.content
    return response.json()["id"]


def send(api_client, conv_id, content, *, language="es", key="k1"):
    return api_client.post(
        f"/api/conversations/{conv_id}/messages",
        {"content": content, "language": language, "idempotency_key": key},
        format="json",
    )


def test_intent_detection_state_and_self_questions():
    intent = conversation_flow.Intent
    for text in (
        "me encuentro bien hoy",
        "Me encuentro bien hoy",
        "Hola, me encuentro bien hoy",
        "estoy cansado",
        "estoy un poco triste",
        "no estoy bien",
        "I'm fine",
        "I'm not okay",
        "I feel tired",
        "I'm not feeling well",
        "today I feel happy",
    ):
        assert conversation_flow.detect_intent(text) is intent.SOCIAL, text

    topics = {
        "¿Qué edad tienes?": "age",
        "q edad tienes?": "age",
        "How old are you?": "age",
        "¿Cuándo naciste?": "birth",
        "When were you born?": "birth",
        "¿De dónde vienes?": "origin",
        "Where are you from?": "origin",
        "¿Tienes dueño?": "owner",
        "Who takes care of you?": "owner",
        "¿Cuánto has aprendido?": "learned",
        "What have you learned?": "learned",
        "¿Quién eres?": "identity",
        "¿Cómo te llamas?": "identity",
        "¿Qué puedes hacer?": "capabilities",
        "¿Cómo estás?": "wellbeing",
        "¿Estás ahí?": "presence",
        "¿Eres humana?": "ai",
        "¿Eres una IA?": "ai",
        "¿Qué eres?": "ai",
        "Are you human?": "ai",
        "Are you an AI?": "ai",
        "What are you?": "ai",
    }
    for text, topic in topics.items():
        assert conversation_flow.detect_intent(text) is intent.SOCIAL, text
        assert conversation_flow.social_topic(text) == topic, text

    # Preguntas reales, enseñanzas y datos personales no se tragan.
    assert conversation_flow.detect_intent("¿Estoy cansado?") is intent.QUESTION
    assert conversation_flow.detect_intent("Los pulpos tienen tres corazones") is intent.TEACH
    assert conversation_flow.detect_intent("Me llamo Ana") is intent.TEACH

    # Transparencia de IA (v0.7): respuesta determinista y honesta, 0 IA.
    assert "inteligencia artificial" in self_model.answer_self("ai", "es")
    assert "artificial intelligence" in self_model.answer_self("ai", "en")
    assert "inteligencia artificial" in self_model.answer_self("identity", "es")


def test_earth_and_valo_age_phrases_with_frozen_dates(pet):
    birth = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)

    first_day = birth + timedelta(hours=23)
    assert self_model.earth_days(birth, first_day) == 0
    assert self_model.earth_age_phrase(birth, "es", first_day) == "acabo de nacer"
    assert self_model.earth_age_phrase(birth, "en", first_day) == "I was just born"
    assert "aún no habría cumplido un mes" in self_model.valo_age_phrase(birth, "es", first_day)

    day_two = birth + timedelta(days=1, hours=1)
    assert self_model.earth_age_phrase(birth, "es", day_two) == "tengo 1 día de vida"
    assert self_model.earth_age_phrase(birth, "en", day_two) == "I'm 1 day old"
    assert self_model.valo_months(birth, day_two) == 1
    assert self_model.valo_age_phrase(birth, "es", day_two) == "en Valo tendría 1 mes"

    start = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    now = datetime(2026, 3, 7, 13, 0, tzinfo=timezone.utc)  # 2 meses y 6 días
    assert "2 meses y 6 días terrestres" in self_model.earth_age_phrase(start, "es", now)
    assert "2 months and 6 days old on Earth" in self_model.earth_age_phrase(start, "en", now)

    valo_now = datetime(2026, 3, 8, 13, 0, tzinfo=timezone.utc)  # 66 días
    assert self_model.valo_age_phrase(start, "es", valo_now) == "en Valo tendría 5 años y 6 meses"
    assert "5 years and 6 months" in self_model.valo_age_phrase(start, "en", valo_now)


def test_self_knowledge_uses_real_pet_and_lore_without_ai(pet):
    Pet.objects.filter(pk=pet.pk).update(
        birth_date=datetime.now(timezone.utc) - timedelta(days=1, hours=2)
    )
    api = client()
    conv_id = create_conversation(api)

    identity = send(api, conv_id, "¿Quién eres?", key="s1")
    assert identity.status_code == 200, identity.content
    body = identity.json()
    assert body["intent"] == "social"
    assert body["assistant_message"]["outcome"] == "social"
    text = body["assistant_message"]["content"]
    assert "Meli" in text and "Valo" in text and "miel" in text

    age = send(api, conv_id, "q edad tienes?", key="s2")
    assert age.status_code == 200, age.content
    text = age.json()["assistant_message"]["content"]
    assert "1 día" in text
    assert "En Valo tendría 1 mes" in text

    birth = send(api, conv_id, "¿Cuándo naciste?", key="s3")
    assert "Nací el" in birth.json()["assistant_message"]["content"]

    origin = send(api, conv_id, "¿De dónde vienes?", key="s4")
    assert "Valo" in origin.json()["assistant_message"]["content"]

    owner = send(api, conv_id, "¿Tienes dueño?", key="s5")
    assert "comunidad" in owner.json()["assistant_message"]["content"]

    learned = send(api, conv_id, "¿Cuánto has aprendido?", key="s6")
    assert "He aprendido 0 conceptos" in learned.json()["assistant_message"]["content"]

    capabilities = send(api, conv_id, "¿Qué puedes hacer?", key="s7")
    assert "Puedo hablar contigo" in capabilities.json()["assistant_message"]["content"]

    english = send(api, conv_id, "Who are you?", language="en", key="s8")
    assert "I'm Meli" in english.json()["assistant_message"]["content"]

    assert AiInvocation.objects.count() == 0


def test_user_state_answers_with_empathy_and_zero_ai_or_learning(pet):
    api = client()
    conv_id = create_conversation(api)

    positive = send(api, conv_id, "me encuentro bien hoy", key="e1")
    assert positive.status_code == 200, positive.content
    body = positive.json()
    assert body["intent"] == "social"
    assert body["assistant_message"]["outcome"] == "social"
    assert "Me alegra" in body["assistant_message"]["content"]
    assert "No sé" not in body["assistant_message"]["content"]

    negative = send(api, conv_id, "Estoy muy cansado", key="e2")
    assert negative.status_code == 200, negative.content
    body = negative.json()
    assert body["intent"] == "social"
    assert "Siento" in body["assistant_message"]["content"]

    english = send(api, conv_id, "I'm fine", language="en", key="e3")
    assert english.status_code == 200, english.content
    body = english.json()
    assert body["intent"] == "social"
    assert "glad" in body["assistant_message"]["content"]

    english_negative = send(api, conv_id, "I feel sad", language="en", key="e4")
    body = english_negative.json()
    assert body["intent"] == "social"
    assert "sorry" in body["assistant_message"]["content"]

    assert AiInvocation.objects.count() == 0
    assert Concept.objects.count() == 0
    assert KnowledgeClaim.objects.count() == 0
    assert Contribution.objects.count() == 0
    assert UserMemory.objects.count() == 0
