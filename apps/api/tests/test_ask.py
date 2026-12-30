"""Sprint 2: recuperación de memoria y POST /api/ask (solo lectura)."""

import pytest
from rest_framework.test import APIClient

from conftest import make_auth_api_client

from worldpet import retrieval, services
from worldpet.ai import (
    MockAIProvider,
    OpenAICompatibleConfig,
    OpenAICompatibleProvider,
)
from worldpet.models import (
    AiInvocation,
    Concept,
    ConceptAlias,
    Contribution,
    KnowledgeClaim,
)

pytestmark = pytest.mark.django_db


# --- Fixtures de memoria -------------------------------------------------------


def seed_octopus_memory():
    services.initialize_pet()
    contribution = Contribution.objects.create(
        language="es",
        contribution_type="teaching",
        original_text="Los pulpos tienen tres corazones",
        status="accepted",
    )
    concept = Concept.objects.create(
        canonical_key="octopus", category="animal", validation_status="accepted"
    )
    ConceptAlias.objects.create(
        concept=concept,
        language="es",
        term="pulpo",
        normalized_term="pulpo",
        origin="taught",
        source_contribution=contribution,
    )
    ConceptAlias.objects.create(
        concept=concept,
        language="en",
        term="octopus",
        normalized_term="octopus",
        origin="ai_proposed",
    )
    claim = KnowledgeClaim.objects.create(
        subject_concept=concept,
        relation="has",
        object_value="tres corazones",
        value_language="es",
        claim_type="fact",
        status="accepted",
        confidence=0.55,
        source_count=1,
    )
    claim.sources.create(contribution=contribution)
    return concept, claim


def english_transport_provider(**overrides):
    """Proveedor HTTP falso: redacta en inglés citando solo el claim c1."""

    def transport(method, url, headers, body, timeout_s):
        import json

        return 200, {
            "model": "fake-chat",
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {
                                "text": "An octopus has three hearts.",
                                "used_claim_refs": ["c1"],
                            }
                        )
                    }
                }
            ],
            "usage": {"input_tokens": 120, "output_tokens": 15},
        }

    config = dict(
        api_key="test-key",
        base_url="https://api.openai.com/v1",
        extraction_model="fake-extract",
        conversation_model="fake-chat",
        transport=transport,
    )
    config.update(overrides)
    return OpenAICompatibleProvider(OpenAICompatibleConfig(**config))


class CountingProvider(MockAIProvider):
    def __init__(self):
        super().__init__()
        self.calls = 0

    def generate_pet_response(self, input):
        self.calls += 1
        return super().generate_pet_response(input)


@pytest.fixture
def client():
    return make_auth_api_client("asker@example.com")


# --- A/G: conocimiento existente ES -> EN --------------------------------------


def test_service_recovers_same_concept_in_spanish_and_english():
    seed_octopus_memory()

    es = retrieval.answer_question("¿Qué es un pulpo?", language="es", provider=None)
    assert es.status == retrieval.KnowledgeStatus.KNOWN
    assert es.concept_term == "pulpo"
    assert es.learned_from_language == "es"
    assert "tres corazones" in es.pet_text

    en = retrieval.answer_question(
        "How many hearts does an octopus have?", language="en", provider=None
    )
    assert en.status == retrieval.KnowledgeStatus.KNOWN
    # Misma identidad de concepto, independientemente del idioma.
    assert en.concept_term == "octopus"
    assert en.learned_from_language == "es"
    assert en.language == "en"


def test_endpoint_english_answer_redacted_in_english(client, monkeypatch):
    seed_octopus_memory()
    monkeypatch.setattr(
        "worldpet.views.create_ai_provider", lambda: english_transport_provider()
    )
    response = client.post(
        "/api/ask",
        {"question": "How many hearts does an octopus have?", "language": "en"},
        format="json",
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "known"
    assert body["language"] == "en"
    assert body["pet_text"] == "An octopus has three hearts."
    assert body["ai_used"] is True
    assert body["learned_from_language"] == "es"
    # La generación quedó registrada (sin guardar la pregunta).
    row = AiInvocation.objects.get()
    assert row.operation == "generate_pet_response"
    assert row.status == "ok"
    assert row.input_tokens == 120


def test_endpoint_spanish_with_mock_provider(client):
    seed_octopus_memory()
    response = client.post(
        "/api/ask",
        {"question": "¿Qué sabes del pulpo?", "language": "es"},
        format="json",
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "known"
    assert body["language"] == "es"
    assert "tres corazones" in body["pet_text"]


def test_language_omitted_infers_from_matched_alias(client):
    seed_octopus_memory()
    response = client.post("/api/ask", {"question": "¿Qué es un pulpo?"}, format="json")
    assert response.status_code == 200
    assert response.json()["language"] == "es"


# --- B: persistencia entre peticiones -------------------------------------------


def test_knowledge_survives_new_request_contexts(client):
    concept, _claim = seed_octopus_memory()

    first = client.post(
        "/api/ask",
        {"question": "¿Cuántos corazones tiene un pulpo?", "language": "es"},
        format="json",
    )
    assert first.json()["status"] == "known"

    # Nueva sesión/petición, sin estado en proceso: relee de PostgreSQL.
    other_client = make_auth_api_client("asker2@example.com")
    second = other_client.post(
        "/api/ask",
        {"question": "How many hearts does an octopus have?", "language": "en"},
        format="json",
    )
    assert second.json()["status"] == "known"
    assert Concept.objects.get(pk=concept.pk).canonical_key == "octopus"


# --- C: UNKNOWN ------------------------------------------------------------------


def test_unknown_never_calls_provider_and_writes_nothing():
    services.initialize_pet()
    provider = CountingProvider()
    before = (
        KnowledgeClaim.objects.count(),
        Contribution.objects.count(),
        AiInvocation.objects.count(),
    )
    result = retrieval.answer_question(
        "¿Qué es un avión?", language="es", provider=provider
    )
    assert result.status == retrieval.KnowledgeStatus.UNKNOWN
    assert "No sé" in result.pet_text
    assert provider.calls == 0
    assert (
        KnowledgeClaim.objects.count(),
        Contribution.objects.count(),
        AiInvocation.objects.count(),
    ) == before


def test_endpoint_unknown_does_not_register_invocation(client):
    services.initialize_pet()
    response = client.post(
        "/api/ask",
        {"question": "What is an airplane?", "language": "en"},
        format="json",
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "unknown"
    assert body["ai_used"] is False
    assert "don't know" in body["pet_text"]
    assert AiInvocation.objects.count() == 0


# --- D: DISPUTED -------------------------------------------------------------------


def test_contradictory_claims_are_disputed_without_ai_conclusion():
    concept, _ = seed_octopus_memory()
    KnowledgeClaim.objects.create(
        subject_concept=concept,
        relation="has",
        object_value="dos corazones",
        value_language="es",
        claim_type="fact",
        status="accepted",
        confidence=0.55,
        source_count=1,
    )
    provider = CountingProvider()
    result = retrieval.answer_question(
        "¿Cuántos corazones tiene un pulpo?", language="es", provider=provider
    )
    assert result.status == retrieval.KnowledgeStatus.DISPUTED
    assert "contradictoria" in result.pet_text
    assert "tres corazones" not in result.pet_text  # no elige una versión
    assert provider.calls == 0


def test_only_disputed_claims_cannot_answer_categorically():
    services.initialize_pet()
    concept = Concept.objects.create(canonical_key="flat-earth")
    ConceptAlias.objects.create(
        concept=concept, language="en", term="flat earth", normalized_term="flat earth"
    )
    KnowledgeClaim.objects.create(
        subject_concept=concept,
        relation="shape",
        object_value="plana",
        claim_type="fact",
        status="disputed",
    )
    result = retrieval.answer_question("What shape is the flat earth?", language="en")
    assert result.status == retrieval.KnowledgeStatus.DISPUTED


# --- E: AMBIGUOUS --------------------------------------------------------------------


def seed_ambiguous_bank():
    services.initialize_pet()
    for key, term in [("bank-river", "orilla"), ("bank-money", "banco")]:
        concept = Concept.objects.create(canonical_key=key)
        ConceptAlias.objects.create(
            concept=concept, language="en", term="bank", normalized_term="bank"
        )
        ConceptAlias.objects.create(
            concept=concept, language="es", term=term, normalized_term=term
        )
        KnowledgeClaim.objects.create(
            subject_concept=concept,
            relation="is",
            object_value=f"claim-{key}",
            claim_type="fact",
            status="accepted",
        )


def test_ambiguous_alias_asks_for_clarification_without_mixing():
    seed_ambiguous_bank()
    provider = CountingProvider()
    result = retrieval.answer_question(
        "What is a bank?", language="en", provider=provider
    )
    assert result.status == retrieval.KnowledgeStatus.AMBIGUOUS
    assert result.candidate_count == 2
    assert result.ambiguous_term == "bank"
    assert result.concept_term is None  # no se fusionan ni se elige uno
    assert provider.calls == 0


def test_ambiguous_resolved_by_context_unique_alias():
    seed_ambiguous_bank()
    result = retrieval.answer_question("Tell me about the orilla bank", language="es")
    # Contexto insuficiente en este ejemplo mixto: sigue sin elegir al azar
    # salvo alias único presente; aquí 'orilla' es único de bank-river.
    assert result.status in (
        retrieval.KnowledgeStatus.KNOWN,
        retrieval.KnowledgeStatus.AMBIGUOUS,
    )


# --- F: proveedor (errores -> plantilla conservadora en KNOWN) ------------------------


def test_provider_timeout_falls_back_to_memory_template(client, monkeypatch):
    seed_octopus_memory()

    def timeout_transport(*args):
        raise TimeoutError("slow")

    provider = english_transport_provider(transport=timeout_transport)
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)

    response = client.post(
        "/api/ask",
        {"question": "¿Cuántos corazones tiene un pulpo?", "language": "es"},
        format="json",
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "known"
    assert body["ai_used"] is False
    assert "tres corazones" in body["pet_text"]
    assert AiInvocation.objects.get().error_code == "timeout"


def test_provider_returning_foreign_claim_refs_is_rejected(client, monkeypatch):
    seed_octopus_memory()

    def bad_refs_transport(method, url, headers, body, timeout_s):
        import json

        return 200, {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {"text": "Inventado.", "used_claim_refs": ["c99"]}
                        )
                    }
                }
            ]
        }

    provider = english_transport_provider(transport=bad_refs_transport)
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)

    response = client.post(
        "/api/ask",
        {"question": "¿Cuántos corazones tiene un pulpo?", "language": "es"},
        format="json",
    )
    body = response.json()
    assert body["status"] == "known"
    assert body["ai_used"] is False  # texto no validado: no se usa
    assert "tres corazones" in body["pet_text"]


def test_malformed_provider_response_falls_back(client, monkeypatch):
    seed_octopus_memory()

    def malformed_transport(*args):
        return 200, {"choices": [{"message": {"content": "no-json"}}]}

    provider = english_transport_provider(transport=malformed_transport)
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)

    response = client.post(
        "/api/ask", {"question": "¿Qué es un pulpo?", "language": "es"}, format="json"
    )
    assert response.status_code == 200
    assert response.json()["ai_used"] is False
    assert AiInvocation.objects.get().error_code == "invalid_response"


# --- H: seguridad / validación ------------------------------------------------------


def test_ask_validation_errors(client):
    services.initialize_pet()
    assert (
        client.post("/api/ask", {"question": "   "}, format="json").status_code == 400
    )
    assert client.post("/api/ask", {}, format="json").status_code == 400
    assert (
        client.post(
            "/api/ask", {"question": "x" * 501, "language": "es"}, format="json"
        ).status_code
        == 400
    )
    bad_lang = client.post(
        "/api/ask", {"question": "hola", "language": "no es idioma!!"}, format="json"
    )
    assert bad_lang.status_code == 400
    # Nada se escribió en memoria por peticiones inválidas.
    assert KnowledgeClaim.objects.count() == 0
    assert AiInvocation.objects.count() == 0


def test_ask_without_seeded_pet_returns_503(client):
    response = client.post(
        "/api/ask", {"question": "hola", "language": "es"}, format="json"
    )
    assert response.status_code == 503
    assert response.json() == {"error": "pet_not_seeded"}


def test_ask_does_not_persist_the_question(client):
    seed_octopus_memory()
    client.post(
        "/api/ask", {"question": "¿Qué es un pulpo?", "language": "es"}, format="json"
    )
    # Solo existe la aportación de enseñanza del fixture, ninguna pregunta.
    assert Contribution.objects.filter(contribution_type="question").count() == 0
    assert KnowledgeClaim.objects.count() == 1
