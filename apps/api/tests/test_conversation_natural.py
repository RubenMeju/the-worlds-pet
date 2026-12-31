"""S2b: conversación natural unificada — intención/ámbito y presupuesto IA."""

import pytest
from conftest import make_auth_api_client
from django.core.cache import cache

from worldpet import conversation_flow, services
from worldpet.models import (
    AiInvocation,
    Concept,
    Contribution,
    KnowledgeClaim,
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


def verified_client(email):
    return make_auth_api_client(email, verified=True)


def unverified_client(email):
    return make_auth_api_client(email, verified=False)


def create_conversation(client):
    response = client.post("/api/conversations", {}, format="json")
    assert response.status_code == 201, response.content
    return response.json()["id"]


def send(client, conv_id, content, language="es", key="k1"):
    """Envío único del composer: SIN `kind` (el backend clasifica)."""
    return client.post(
        f"/api/conversations/{conv_id}/messages",
        {"content": content, "language": language, "idempotency_key": key},
        format="json",
    )


def test_intent_detection_rules():
    intent = conversation_flow.Intent
    assert conversation_flow.detect_intent("Hola") is intent.GREETING
    assert conversation_flow.detect_intent("¿Qué tal?") is intent.GREETING
    assert conversation_flow.detect_intent("Hello Meli!") is intent.GREETING
    assert conversation_flow.detect_intent("Gracias") is intent.EMOTION
    assert conversation_flow.detect_intent("thank you!") is intent.EMOTION
    # Social/cortesía o sobre Meli: NO son preguntas de conocimiento.
    for text in (
        "¿Cómo estás?",
        "como estas?",
        "How are you?",
        "Hola, ¿cómo estás?",
        "¿Quién eres?",
        "¿Cómo te llamas?",
        "Who are you?",
        "what's your name?",
        "cuéntame algo de ti",
        "¿Qué puedes hacer?",
        "What can you do?",
        "¿Estás ahí?",
        "Are you there?",
    ):
        assert conversation_flow.detect_intent(text) is intent.SOCIAL, text
    assert conversation_flow.detect_intent("¿Cuántos corazones tiene un pulpo?") is intent.QUESTION
    assert (
        conversation_flow.detect_intent("How many hearts does an octopus have?") is intent.QUESTION
    )
    assert conversation_flow.detect_intent("¿Qué es un avión?") is intent.QUESTION
    assert conversation_flow.detect_intent("Hola, ¿qué es un avión?") is intent.QUESTION
    assert conversation_flow.detect_intent("que es un pulpo") is intent.QUESTION
    # Muletilla delante de la petición, sin signos ¿?: sigue siendo pregunta
    # (regresión 2026-12-31: «entonces dime todo lo que conoces q puede volar»
    # entraba como enseñanza y quedaba en pending_review).
    assert (
        conversation_flow.detect_intent("entonces dime todo lo que conoces q puede volar")
        is intent.QUESTION
    )
    assert conversation_flow.detect_intent("y quien puede volar") is intent.QUESTION
    assert conversation_flow.detect_intent("vale, dime qué es un avión") is intent.QUESTION
    # Sin marcas ni arranque interrogativo es ambiguo: sigue siendo enseñanza.
    assert conversation_flow.detect_intent("entonces un caballo puede volar") is intent.TEACH
    assert conversation_flow.detect_intent("Los pulpos tienen tres corazones") is intent.TEACH
    # Saludo con contenido personal NO se traga como saludo corto: debe extraer.
    assert conversation_flow.detect_intent("Hola soy Ana") is intent.TEACH
    assert (
        conversation_flow.detect_intent("Hola, soy Ana, y mi perro se llama Toby") is intent.TEACH
    )


def test_greeting_and_emotion_zero_ai_and_personalized_name(pet):
    a = verified_client("a@example.com")
    conv_a = create_conversation(a)

    taught = send(a, conv_a, "Me llamo Ana", key="t1")
    assert taught.status_code == 200
    assert taught.json()["intent"] == "teach"
    assert taught.json()["assistant_message"]["outcome"] == "accepted"
    assert UserMemory.objects.get().fact_type == "user.name"
    assert AiInvocation.objects.count() == 1  # solo la extracción de la enseñanza

    greeting = send(a, conv_a, "Hola", key="g1")
    assert greeting.status_code == 200
    body = greeting.json()
    assert body["intent"] == "greeting"
    assert body["assistant_message"]["outcome"] == "greeting"
    assert "Ana" in body["assistant_message"]["content"]
    assert AiInvocation.objects.count() == 1  # 0 llamadas nuevas

    thanks = send(a, conv_a, "Gracias", key="e1")
    assert thanks.status_code == 200
    body = thanks.json()
    assert body["intent"] == "emotion"
    assert body["assistant_message"]["outcome"] == "emotion"
    assert body["assistant_message"]["content"]
    assert AiInvocation.objects.count() == 1  # 0 llamadas nuevas

    # Pregunta desconocida: plantilla del backend, 0 llamadas.
    unknown = send(a, conv_a, "¿Qué es un avión?", key="q1")
    assert unknown.status_code == 200
    body = unknown.json()
    assert body["intent"] == "question"
    assert body["assistant_message"]["outcome"] == "unknown"
    assert "No sé" in body["assistant_message"]["content"]
    assert AiInvocation.objects.count() == 1


def test_social_questions_are_answered_without_knowledge_unknown_or_ai(pet):
    a = verified_client("a@example.com")
    conv_a = create_conversation(a)

    how = send(a, conv_a, "¿Cómo estás?", key="s1")
    assert how.status_code == 200, how.content
    body = how.json()
    assert body["intent"] == "social"
    assert body["assistant_message"]["outcome"] == "social"
    assert "Estoy bien" in body["assistant_message"]["content"]
    assert "No sé" not in body["assistant_message"]["content"]

    who = send(a, conv_a, "Who are you?", language="en", key="s2")
    assert who.status_code == 200
    body = who.json()
    assert body["intent"] == "social"
    assert "Meli" in body["assistant_message"]["content"]
    assert "Valo" in body["assistant_message"]["content"]

    skills = send(a, conv_a, "¿Qué puedes hacer?", key="s3")
    assert "Puedo hablar contigo" in skills.json()["assistant_message"]["content"]

    here = send(a, conv_a, "¿Estás ahí?", key="s4")
    assert "aquí estoy" in here.json()["assistant_message"]["content"]

    assert AiInvocation.objects.count() == 0  # ninguna llamada de IA

    # El chip de «no lo sabe» no aparece; la conversación sigue siendo natural.
    transcript = a.get(f"/api/conversations/{conv_a}/messages").json()
    assert [m["outcome"] for m in transcript if m["role"] == "assistant"] == [
        "social",
        "social",
        "social",
        "social",
    ]

    # Una pregunta de conocimiento real sigue siendo QUESTION/UNKNOWN.
    unknown = send(a, conv_a, "¿Qué es un avión?", key="s5")
    assert unknown.json()["intent"] == "question"
    assert unknown.json()["assistant_message"]["outcome"] == "unknown"
    assert AiInvocation.objects.count() == 0


def test_teach_then_ask_auto_intents_one_call_each(pet):
    a = verified_client("a@example.com")
    conv_a = create_conversation(a)

    taught = send(a, conv_a, "Los pulpos tienen tres corazones", key="t1")
    assert taught.status_code == 200, taught.content
    body = taught.json()
    assert body["intent"] == "teach"
    assert body["assistant_message"]["outcome"] == "accepted"
    assert KnowledgeClaim.objects.count() == 1
    assert AiInvocation.objects.count() == 1  # 1 extracción, sin generación extra
    assert AiInvocation.objects.get().operation == "extract_knowledge"

    asked = send(a, conv_a, "¿Cuántos corazones tiene un pulpo?", key="q1")
    assert asked.status_code == 200, asked.content
    body = asked.json()
    assert body["intent"] == "question"
    assert body["assistant_message"]["outcome"] == "known"
    assert AiInvocation.objects.count() == 2  # 1 generación para el turno
    assert AiInvocation.objects.order_by("created_at").last().operation == "generate_pet_response"


def test_unverified_account_can_teach_private_but_not_global(pet):
    u = unverified_client("u@example.com")
    conv_u = create_conversation(u)

    private = send(u, conv_u, "Me llamo Bea", key="t1")
    assert private.status_code == 200, private.content
    body = private.json()
    assert body["intent"] == "teach"
    assert body["assistant_message"]["outcome"] == "accepted"
    assert UserMemory.objects.get().value_text == "Bea"
    assert Concept.objects.count() == 0
    assert KnowledgeClaim.objects.count() == 0
    assert AiInvocation.objects.count() == 1

    global_teach = send(u, conv_u, "Los pulpos tienen tres corazones", key="t2")
    assert global_teach.status_code == 200, global_teach.content
    body = global_teach.json()
    assert body["intent"] == "teach"
    assert body["assistant_message"]["outcome"] == "rejected"
    assert "verifi" in body["assistant_message"]["content"]
    assert Concept.objects.count() == 0
    assert KnowledgeClaim.objects.count() == 0
    # Ni contribución global ni escritura: la extracción falló en el ámbito.
    assert Contribution.objects.count() == 1  # solo la privada de Bea
    assert AiInvocation.objects.count() == 2  # 1 extracción por turno, nunca 2

    # El `kind` legado explícito mantiene la puerta estricta para no verificados.
    legacy = u.post(
        f"/api/conversations/{conv_u}/messages",
        {
            "kind": "teach",
            "content": "Los pulpos tienen tres corazones",
            "language": "es",
            "idempotency_key": "t-legacy",
        },
        format="json",
    )
    assert legacy.status_code == 403


def test_auto_private_answer_zero_ai(pet):
    a = verified_client("a@example.com")
    conv_a = create_conversation(a)
    taught = send(a, conv_a, "Mi perro se llama Toby", key="t1")
    assert taught.status_code == 200
    assert taught.json()["assistant_message"]["outcome"] == "accepted"
    assert UserMemory.objects.count() == 1
    assert AiInvocation.objects.count() == 1

    asked = send(a, conv_a, "¿Cómo se llama mi perro?", key="q1")
    assert asked.status_code == 200
    body = asked.json()
    assert body["intent"] == "question"
    assert body["assistant_message"]["outcome"] == "known"
    assert "Toby" in body["assistant_message"]["content"]
    assert AiInvocation.objects.count() == 1  # respuesta privada sin IA


def test_replay_preserves_intent_without_extra_calls(pet):
    a = verified_client("a@example.com")
    conv_a = create_conversation(a)
    first = send(a, conv_a, "Hola", key="same-key")
    assert first.status_code == 200
    first_body = first.json()
    assert first_body["intent"] == "greeting"
    assert first_body["replayed"] is False

    replay = send(a, conv_a, "Hola", key="same-key")
    assert replay.status_code == 200
    replay_body = replay.json()
    assert replay_body["replayed"] is True
    assert replay_body["intent"] == "greeting"
    assert replay_body["assistant_message"]["id"] == first_body["assistant_message"]["id"]
    assert AiInvocation.objects.count() == 0

    conflict = send(a, conv_a, "Gracias", key="same-key")
    assert conflict.status_code == 409
