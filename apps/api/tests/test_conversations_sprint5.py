"""Sprint 5 (Fase 3): historial privado, aislamiento y memoria colectiva.

Dos cuentas y dos clientes HTTP reales (sesión + CSRF), PostgreSQL de tests
y memoria global real. La IA se sustituye por un proveedor HTTP falso y
determinista (sin red) que entiende «coches» para el escenario principal.
"""

import json

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client
from django.utils import timezone
from rest_framework.test import APIClient

from conftest import make_auth_api_client
from worldpet import services
from worldpet.ai import OpenAICompatibleConfig, OpenAICompatibleProvider
from worldpet.models import (
    Concept,
    Contribution,
    Conversation,
    KnowledgeClaim,
    Message,
    MessageOperation,
)

User = get_user_model()
pytestmark = pytest.mark.django_db
STRONG = "ClaveSegura123!"


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()
    yield
    cache.clear()


def verified_client(email):
    return make_auth_api_client(email, verified=True)


def unverified_client(email):
    return make_auth_api_client(email, verified=False)


@pytest.fixture
def pet():
    return services.initialize_pet()[0]


def create_conversation(client, **payload):
    response = client.post("/api/conversations", payload, format="json")
    assert response.status_code == 201, response.content
    return response.json()["id"]


def send(client, conv_id, kind, content, language, key):
    return client.post(
        f"/api/conversations/{conv_id}/messages",
        {
            "kind": kind,
            "content": content,
            "language": language,
            "idempotency_key": key,
        },
        format="json",
    )


class CarProvider(OpenAICompatibleProvider):
    """Proveedor falso determinista con conteo de extracciones."""

    def __init__(self):
        self.extract_calls = 0

        def transport(method, url, headers, body, timeout_s):
            system = body["messages"][0]["content"]
            user = body["messages"][1]["content"]
            if "extract knowledge" in system:
                content = json.dumps(
                    {
                        "concept": "car",
                        "category": "vehicle",
                        "aliases": {"es": "coche", "en": "car"},
                        "language": "es",
                        "claims": [
                            {
                                "relation": "has",
                                "object_value": 4,
                                "value_language": "es",
                                "claim_type": "fact",
                            }
                        ],
                        "confidence_hint": 0.9,
                    }
                )
            elif "Language: en" in user:
                content = json.dumps(
                    {"text": "A car has four wheels.", "used_claim_refs": ["c1"]}
                )
            else:
                content = json.dumps(
                    {"text": "Un coche tiene 4 ruedas.", "used_claim_refs": ["c1"]}
                )
            return 200, {
                "model": "fake-car",
                "choices": [{"message": {"content": content}}],
                "usage": {"input_tokens": 50, "output_tokens": 20},
            }

        super().__init__(
            OpenAICompatibleConfig(
                api_key="test-key",
                base_url="https://api.openai.com/v1",
                extraction_model="fake-extract",
                conversation_model="fake-chat",
                transport=transport,
            )
        )

    def extract_knowledge(self, **kwargs):
        self.extract_calls += 1
        return super().extract_knowledge(**kwargs)


@pytest.fixture
def car_provider(monkeypatch):
    provider = CarProvider()
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)
    return provider


# --- Criterio principal -------------------------------------------------------


def test_two_accounts_shared_memory_private_histories(pet, car_provider):
    a = verified_client("a@example.com")
    b = verified_client("b@example.com")
    conv_a = create_conversation(a)
    conv_b = create_conversation(b)

    # B pregunta primero: UNKNOWN, y su pregunta no crea conocimiento.
    before = send(b, conv_b, "ask", "How many wheels does a car have?", "en", "b-q1")
    assert before.status_code == 200
    assert before.json()["assistant_message"]["outcome"] == "unknown"
    assert KnowledgeClaim.objects.count() == 0
    assert Contribution.objects.count() == 0

    # A enseña en español y la memoria global lo acepta.
    taught = send(a, conv_a, "teach", "Los coches tienen cuatro ruedas", "es", "a-t1")
    assert taught.status_code == 200, taught.content
    assert taught.json()["assistant_message"]["outcome"] == "accepted"
    claim = KnowledgeClaim.objects.get()
    assert claim.status == "accepted"
    contribution = Contribution.objects.get()
    assert contribution.submitted_by.email == "a@example.com"
    assert contribution.actor_type == "user"

    # Ni la respuesta ni los listados exponen autoría/procedencia.
    for payload in (taught.content, b.get("/api/conversations").content):
        text = payload.decode()
        assert "a@example.com" not in text
        assert "submitted_by" not in text
        assert "session_ref" not in text
        assert "original_text" not in text

    # B recupera el conocimiento en inglés desde su sesión independiente.
    after = send(b, conv_b, "ask", "How many wheels does a car have?", "en", "b-q2")
    assert after.json()["assistant_message"]["outcome"] == "known"
    assert after.json()["assistant_message"]["content"] == "A car has four wheels."
    assert after.json()["assistant_message"]["learned_from_language"] == "es"

    # Aislamiento total de historiales (404 en todo verbo ajeno).
    assert b.get(f"/api/conversations/{conv_a}").status_code == 404
    assert b.get(f"/api/conversations/{conv_a}/messages").status_code == 404
    assert (
        b.patch(
            f"/api/conversations/{conv_a}", {"title": "robo"}, format="json"
        ).status_code
        == 404
    )
    assert send(b, conv_a, "ask", "¿Hola?", "es", "b-intruso").status_code == 404
    assert b.post(f"/api/conversations/{conv_a}/archive").status_code == 404
    assert b.delete(f"/api/conversations/{conv_a}").status_code == 404

    # Cada cual ve solo lo suyo.
    a_messages = a.get(f"/api/conversations/{conv_a}/messages").json()
    b_messages = b.get(f"/api/conversations/{conv_b}/messages").json()
    assert {m["role"] for m in a_messages} == {"user", "assistant"}
    assert a_messages[0]["content"] == "Los coches tienen cuatro ruedas"
    assert all("cuatro ruedas" not in m["content"] for m in b_messages)
    assert [m["content"] for m in b_messages][-1] == "A car has four wheels."

    # A borra su conversación: la memoria global sobrevive intacta.
    assert a.delete(f"/api/conversations/{conv_a}").status_code == 204
    assert Message.objects.filter(conversation_id=conv_a).count() == 0
    assert KnowledgeClaim.objects.count() == 1
    assert Contribution.objects.count() == 1

    again = send(b, conv_b, "ask", "How many wheels does a car have?", "en", "b-q3")
    assert again.json()["assistant_message"]["outcome"] == "known"


# --- Permisos -----------------------------------------------------------------


def test_anonymous_and_unverified_matrix(pet):
    anon = APIClient(enforce_csrf_checks=True)
    token = anon.get("/api/auth/csrf").json()["csrf_token"]
    anon.credentials(HTTP_X_CSRFTOKEN=token)

    assert anon.get("/api/pet").status_code == 200
    assert anon.get("/api/pet").json()["id"] == 1
    assert anon.get("/api/conversations").status_code == 403
    assert (
        anon.post(
            "/api/ask",
            {"question": "¿Cuántos corazones tiene un pulpo?", "language": "es"},
            format="json",
        ).status_code
        == 403
    )
    assert (
        anon.post(
            "/api/interactions/teach",
            {"text": "Los pulpos tienen tres corazones", "language": "es"},
            format="json",
        ).status_code
        == 403
    )

    unverified = unverified_client("sinverificar@example.com")
    conv = create_conversation(unverified)
    ask = send(unverified, conv, "ask", "¿Qué es un pulpo?", "es", "u-q1")
    assert ask.status_code == 200  # puede preguntar
    assert (
        send(
            unverified, conv, "teach", "Los pulpos tienen tres corazones", "es", "u-t1"
        ).status_code
        == 403
    )
    assert (
        unverified.post(
            "/api/interactions/teach",
            {"text": "Los pulpos tienen tres corazones", "language": "es"},
            format="json",
        ).status_code
        == 403
    )
    assert (
        unverified.post(
            "/api/ask",
            {"question": "¿Cuántos corazones tiene un pulpo?", "language": "es"},
            format="json",
        ).status_code
        == 200
    )


def test_legacy_teach_records_submitted_by_without_exposing_it(pet):
    a = verified_client("legacy@example.com")
    response = a.post(
        "/api/interactions/teach",
        {"text": "Los pulpos tienen tres corazones", "language": "es"},
        format="json",
    )
    assert response.status_code == 200
    contribution = Contribution.objects.get()
    assert contribution.submitted_by.email == "legacy@example.com"
    assert contribution.actor_type == "user"
    assert "legacy@example.com" not in response.content.decode()
    assert "submitted_by" not in response.content.decode()


def test_authenticated_legacy_post_without_csrf_is_403(pet):
    user = User.objects.create_user(
        "sin-token@example.com", STRONG, email_verified_at=timezone.now()
    )
    client = APIClient(enforce_csrf_checks=True)
    client.force_login(user)  # sesión sí, cabecera CSRF no
    response = client.post(
        "/api/ask",
        {"question": "¿Qué sabes del pulpo?", "language": "es"},
        format="json",
    )
    assert response.status_code == 403


# --- Estados de enseñanza -----------------------------------------------------


def test_rejected_teaching_does_not_store_raw_text(pet):
    a = verified_client("rechazo@example.com")
    conv = create_conversation(a)
    response = send(a, conv, "teach", "mierda de enseñanza", "es", "r-1")
    assert response.status_code == 200
    body = response.json()
    assert body["assistant_message"]["outcome"] == "rejected"
    assert body["user_message"] is None
    assert Message.objects.filter(role="user").count() == 0
    assert "mierda" not in Message.objects.get().content
    assert Contribution.objects.count() == 0
    assert KnowledgeClaim.objects.count() == 0


def test_pending_teaching_visible_only_to_owner(pet, monkeypatch):
    # Proveedor que devuelve baja confianza: pendiente sin claims.
    import json as _json

    from worldpet.ai import OpenAICompatibleConfig, OpenAICompatibleProvider

    def transport(method, url, headers, body, timeout_s):
        content = _json.dumps(
            {
                "concept": "octopus",
                "aliases": {"es": "pulpo", "en": "octopus"},
                "language": "es",
                "claims": [
                    {
                        "relation": "has",
                        "object_value": "tres corazones",
                        "value_language": "es",
                        "claim_type": "fact",
                    }
                ],
                "confidence_hint": 0.1,
            }
        )
        return 200, {
            "model": "fake",
            "choices": [{"message": {"content": content}}],
            "usage": {"input_tokens": 10, "output_tokens": 10},
        }

    provider = OpenAICompatibleProvider(
        OpenAICompatibleConfig(
            api_key="k",
            base_url="https://api.openai.com/v1",
            extraction_model="fake",
            conversation_model="fake",
            transport=transport,
        )
    )
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)

    a = verified_client("pendiente@example.com")
    conv = create_conversation(a)
    response = send(a, conv, "teach", "Los pulpos tienen tres corazones", "es", "p-1")
    assert response.json()["assistant_message"]["outcome"] == "pending_review"
    contribution = Contribution.objects.get()
    assert contribution.status == "pending_review"
    assert contribution.submitted_by.email == "pendiente@example.com"
    assert KnowledgeClaim.objects.count() == 0
    messages = a.get(f"/api/conversations/{conv}/messages").json()
    assert messages[0]["content"] == "Los pulpos tienen tres corazones"


# --- Idempotencia y consistencia ----------------------------------------------


def test_idempotent_replay_and_conflict(pet, car_provider):
    a = verified_client("idem@example.com")
    conv = create_conversation(a)
    first = send(a, conv, "teach", "Los coches tienen cuatro ruedas", "es", "misma-1")
    assert first.status_code == 200
    assert first.json()["replayed"] is False
    assert car_provider.extract_calls == 1

    replay = send(a, conv, "teach", "Los coches tienen cuatro ruedas", "es", "misma-1")
    assert replay.status_code == 200
    assert replay.json()["replayed"] is True
    assert (
        replay.json()["assistant_message"]["id"]
        == first.json()["assistant_message"]["id"]
    )
    assert car_provider.extract_calls == 1  # sin segunda extracción
    assert Message.objects.count() == 2
    assert Contribution.objects.count() == 1

    conflict = send(a, conv, "teach", "Los coches tienen cinco ruedas", "es", "misma-1")
    assert conflict.status_code == 409


def test_distinct_keys_distinct_sources_same_claim_dedupes(pet, car_provider):
    a = verified_client("fuente1@example.com")
    b = verified_client("fuente2@example.com")
    conv_a = create_conversation(a)
    conv_b = create_conversation(b)
    send(a, conv_a, "teach", "Los coches tienen cuatro ruedas", "es", "a-1")
    again = send(b, conv_b, "teach", "Los coches tienen cuatro ruedas", "es", "b-1")
    assert again.json()["assistant_message"]["outcome"] == "duplicate"
    claim = KnowledgeClaim.objects.get()
    assert claim.source_count == 2
    assert Contribution.objects.count() == 2


def test_failure_after_memory_recorded_repairs_without_second_extraction(
    pet, car_provider, monkeypatch
):
    import worldpet.conversations as conv_module

    a = verified_client("consistente@example.com")
    conv = create_conversation(a)

    original_persist = conv_module._persist_pair
    calls = {"n": 0}

    def flaky(*args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("fallo simulado al persistir el historial")
        return original_persist(*args, **kwargs)

    monkeypatch.setattr(conv_module, "_persist_pair", flaky)
    with pytest.raises(RuntimeError):
        send(a, conv, "teach", "Los coches tienen cuatro ruedas", "es", "repair-1")

    # La memoria quedó confirmada; la operación quedó reparable.
    assert KnowledgeClaim.objects.count() == 1
    assert Contribution.objects.count() == 1
    assert car_provider.extract_calls == 1
    operation = MessageOperation.objects.get()
    assert operation.status == "memory_recorded"
    assert Message.objects.count() == 0

    monkeypatch.undo()
    retry = send(a, conv, "teach", "Los coches tienen cuatro ruedas", "es", "repair-1")
    assert retry.status_code == 200
    assert retry.json()["assistant_message"]["outcome"] == "accepted"
    assert car_provider.extract_calls == 1  # sin segunda extracción IA
    assert KnowledgeClaim.objects.count() == 1
    assert Contribution.objects.count() == 1
    assert Message.objects.count() == 2
    operation.refresh_from_db()
    assert operation.status == "completed"


# --- Lista, título, archivo, paginación ---------------------------------------


def test_list_title_archive_and_pagination(pet):
    a = verified_client("lista@example.com")
    conv = create_conversation(a)
    send(a, conv, "ask", "¿Qué es un pulpo?", "es", "m1")
    send(a, conv, "ask", "¿Y un coche?", "es", "m2")
    send(a, conv, "ask", "¿Y una casa?", "es", "m3")

    detail = a.get(f"/api/conversations/{conv}").json()
    assert detail["title"] == "¿Qué es un pulpo?"

    last_two = a.get(f"/api/conversations/{conv}/messages?limit=2").json()
    assert [m["content"] for m in last_two] == ["¿Y una casa?", last_two[1]["content"]]
    assert len(last_two) == 2
    older = a.get(f"/api/conversations/{conv}/messages?limit=2&offset=2").json()
    assert len(older) == 2
    assert older[0]["content"] == "¿Y un coche?"  # par anterior, cronológico
    assert older[0]["role"] == "user"

    renamed = a.patch(
        f"/api/conversations/{conv}", {"title": "Mis preguntas"}, format="json"
    )
    assert renamed.json()["title"] == "Mis preguntas"

    archived = a.post(f"/api/conversations/{conv}/archive")
    assert archived.json()["archived_at"] is not None
    listed = a.get("/api/conversations").json()
    assert all(c["id"] != conv for c in listed)
    with_archived = a.get("/api/conversations?archived=true").json()
    assert any(c["id"] == conv for c in with_archived)
    # Enviar a una archivada: 409 sin crear mensajes.
    assert send(a, conv, "ask", "¿Hola?", "es", "m4").status_code == 409


def test_ask_throttle_returns_429(pet):
    a = verified_client("topez5@example.com")
    conv = create_conversation(a)
    statuses = [
        send(a, conv, "ask", "¿Qué es un pulpo?", "es", f"t{i}").status_code
        for i in range(32)
    ]
    assert 429 in statuses
    # Preguntar nunca creó conocimiento pese a los intentos.
    assert KnowledgeClaim.objects.count() == 0
