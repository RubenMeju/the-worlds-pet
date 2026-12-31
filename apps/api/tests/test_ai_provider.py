import json

import pytest
from django.test import override_settings
from pydantic import ValidationError

from worldpet.ai import (
    GeneratePetResponseInput,
    KnowledgeProposal,
    MemoryClaim,
    MemoryContext,
    MockAIProvider,
    OpenAICompatibleConfig,
    OpenAICompatibleProvider,
    OpenCodeGoConfig,
    OpenCodeGoProvider,
    PersonalitySummary,
    PetStateInput,
    ProviderAuthenticationError,
    ProviderConnectionError,
    ProviderInvalidResponseError,
    ProviderModelUnavailableError,
    ProviderNotConfiguredError,
    ProviderQuotaExceededError,
    ProviderRateLimitError,
    ProviderServerError,
    ProviderTimeoutError,
    create_ai_provider,
)


def test_mock_extracts_octopus_fixture_without_network():
    proposal = MockAIProvider().extract_knowledge(
        text="Los pulpos tienen tres corazones", language="es"
    )
    assert proposal.concept == "octopus"
    assert proposal.aliases["en"] == "octopus"
    assert proposal.object_value == "tres corazones"


def test_mock_unknown_response_in_spanish_and_english():
    mock = MockAIProvider()
    base = {
        "user_text": "¿Qué es un avión?",
        "memory_context": MemoryContext(),
        "personality": PersonalitySummary(),
        "pet_state": PetStateInput(mood="neutral", energy=100),
    }
    assert (
        "No sé" in mock.generate_pet_response(GeneratePetResponseInput(language="es", **base)).text
    )
    assert (
        "don't know"
        in mock.generate_pet_response(GeneratePetResponseInput(language="en", **base)).text
    )


def test_proposal_requires_exactly_one_object():
    with pytest.raises(ValidationError):
        KnowledgeProposal(
            concept="octopus",
            relation="has",
            object_concept="heart",
            object_value="tres corazones",
            language="es",
        )


def test_factory_requires_opencode_key():
    with override_settings(AI_PROVIDER="opencode-go", OPENCODE_API_KEY=""):
        with pytest.raises(ProviderNotConfiguredError):
            create_ai_provider()


# --- Adaptador HTTP con transporte inyectado (sin red) --------------------------


def _ok_payload(content: dict, usage=None, model="fake-1"):
    payload = {
        "model": model,
        "choices": [{"message": {"content": json.dumps(content)}}],
    }
    if usage is not None:
        payload["usage"] = usage
    return 200, payload


def _provider(transport, **config_kwargs):
    config_kwargs.setdefault("extraction_model", "extract-1")
    config_kwargs.setdefault("conversation_model", "chat-1")
    # Los tests históricos ejercitan el formato chat-completions; el
    # formato responses (defecto Go/Ember) se prueba aparte abajo.
    config_kwargs.setdefault("api_format", "chat_completions")
    return OpenCodeGoProvider(
        OpenCodeGoConfig(api_key="test-key", transport=transport, **config_kwargs)
    )


def test_http_adapter_extract_valid_response_and_usage():
    seen = {}

    def transport(method, url, headers, body, timeout_s):
        seen.update(method=method, url=url, headers=headers, body=body)
        return _ok_payload(
            {
                "concept": "octopus",
                "category": "animal",
                "aliases": {"es": "pulpo", "en": "octopus"},
                "language": "es",
                "claims": [
                    {
                        "relation": "has",
                        "object_value": "tres corazones",
                        "value_language": "es",
                        "claim_type": "fact",
                    },
                    {
                        "relation": "lives_in",
                        "object_value": "el mar",
                        "value_language": "es",
                        "claim_type": "fact",
                    },
                ],
            },
            usage={"input_tokens": 40, "output_tokens": 25},
        )

    proposal = _provider(transport).extract_knowledge(
        text="Los pulpos tienen tres corazones y viven en el mar", language="es"
    )
    assert proposal.concept == "octopus"
    assert proposal.object_value == "tres corazones"
    assert len(proposal.all_claims) == 2  # multi-claim sin perder el segundo
    assert seen["url"].endswith("/v1/chat/completions")
    assert seen["headers"]["Authorization"] == "Bearer test-key"
    assert seen["body"]["model"] == "extract-1"


def test_extraction_uses_its_own_longer_timeout():
    seen_timeouts = []

    def transport(method, url, headers, body, timeout_s):
        seen_timeouts.append(timeout_s)
        if body.get("model") == "extract-1":
            return _ok_payload(
                {
                    "concept": "octopus",
                    "aliases": {"es": "pulpo"},
                    "language": "es",
                    "claims": [
                        {
                            "relation": "has",
                            "object_value": "tres corazones",
                            "claim_type": "fact",
                        }
                    ],
                }
            )
        return _ok_payload({"text": "Hola", "used_claim_refs": []})

    provider = _provider(transport, timeout_ms=30_000, extraction_timeout_ms=60_000)
    provider.extract_knowledge(text="Los pulpos tienen tres corazones", language="es")
    provider.generate_pet_response(
        GeneratePetResponseInput(
            user_text="¿Qué sabes?",
            language="es",
            memory_context=MemoryContext(),
            personality=PersonalitySummary(),
            pet_state=PetStateInput(mood="neutral", energy=100),
        )
    )
    assert seen_timeouts == [60.0, 30.0]


def test_http_adapter_accepts_multi_concept_schema_and_candidates():
    seen = {}

    def transport(method, url, headers, body, timeout_s):
        seen["body"] = body
        return _ok_payload(
            {
                "scope": "global",
                "language": "es",
                "concepts": [
                    {
                        "ref": "airplane",
                        "concept": "airplane",
                        "category": "vehicle",
                        "aliases": {"es": "avión", "en": "airplane"},
                    },
                    {
                        "ref": "fly",
                        "concept": "fly",
                        "aliases": {"es": "volar", "en": "fly"},
                    },
                    {
                        "ref": "engine",
                        "concept": "engine",
                        "aliases": {"es": "motor"},
                    },
                ],
                "claims": [
                    {
                        "subject_ref": "airplane",
                        "relation": "can",
                        "object_ref": "fly",
                        "claim_type": "fact",
                        "polarity": "affirm",
                    },
                    {
                        "subject_ref": "airplane",
                        "relation": "uses",
                        "object_ref": "engine",
                        "qualifiers": {"activity": "volar"},
                        "claim_type": "fact",
                    },
                ],
                "confidence_hint": 0.9,
            }
        )

    from worldpet.ai import ConceptRef

    proposal = _provider(transport).extract_knowledge(
        text="El avión vuela con motores",
        language="es",
        candidates=[ConceptRef(id="c-id-1", canonical_key="airplane")],
    )
    assert [item.ref for item in proposal.all_concepts] == ["airplane", "fly", "engine"]
    assert proposal.concept == "airplane"
    claims = proposal.all_claims
    assert len(claims) == 2
    assert claims[0].subject_ref == "airplane"
    assert claims[0].object_ref == "fly"
    assert claims[1].qualifiers == {"activity": "volar"}
    user_text = seen["body"]["messages"][1]["content"]
    assert "Existing candidate concepts" in user_text
    assert "c-id-1" in user_text and "airplane" in user_text


def test_http_adapter_generate_and_resolve():
    def transport(method, url, headers, body, timeout_s):
        if "Which concept" in str(body) or "candidate" in str(body).lower():
            return _ok_payload({"candidate_id": "b"})
        return _ok_payload(
            {"text": "An octopus has three hearts.", "used_claim_refs": ["c1"]},
            usage={"prompt_tokens": 90, "completion_tokens": 9},
        )

    provider = _provider(transport)
    response = provider.generate_pet_response(
        GeneratePetResponseInput(
            user_text="How many hearts?",
            language="en",
            memory_context=MemoryContext(
                claims=[
                    MemoryClaim(relation="has", object_text="tres corazones", status="accepted")
                ]
            ),
            personality=PersonalitySummary(),
            pet_state=PetStateInput(mood="neutral", energy=100),
        )
    )
    assert response.text == "An octopus has three hearts."
    assert response.used_claim_refs == ["c1"]
    assert provider.last_usage.input_tokens == 90

    from worldpet.ai import ConceptRef

    chosen = provider.resolve_alias(
        term="bank",
        language="en",
        candidates=[
            ConceptRef(id="a", canonical_key="bank-river"),
            ConceptRef(id="b", canonical_key="bank-money"),
        ],
    )
    assert chosen is not None and chosen.id == "b"


def test_http_adapter_typed_errors():
    def raising(exc):
        def transport(*args):
            raise exc

        return transport

    with pytest.raises(ProviderTimeoutError):
        _provider(raising(TimeoutError())).extract_knowledge(text="x")
    with pytest.raises(ProviderConnectionError):
        _provider(raising(ConnectionError("down"))).extract_knowledge(text="x")

    def status_transport(status, payload):
        def transport(*args):
            return status, payload

        return transport

    with pytest.raises(ProviderAuthenticationError):
        _provider(status_transport(401, {})).extract_knowledge(text="x")
    with pytest.raises(ProviderRateLimitError):
        _provider(status_transport(429, {"error": "slow down"})).extract_knowledge(text="x")
    with pytest.raises(ProviderQuotaExceededError):
        _provider(
            status_transport(429, {"error": "monthly allowance quota exceeded"})
        ).extract_knowledge(text="x")
    with pytest.raises(ProviderModelUnavailableError):
        _provider(status_transport(404, {})).extract_knowledge(text="x")
    with pytest.raises(ProviderServerError):
        _provider(status_transport(500, {})).extract_knowledge(text="x")


def test_http_adapter_malformed_responses_are_invalid_not_stored():
    def not_json(*args):
        return 200, {"choices": [{"message": {"content": "esto no es json"}}]}

    with pytest.raises(ProviderInvalidResponseError):
        _provider(not_json).extract_knowledge(text="x")

    def wrong_schema(*args):
        return _ok_payload({"concept": "x"})  # faltan claims/language

    with pytest.raises(ProviderInvalidResponseError):
        _provider(wrong_schema).extract_knowledge(text="x")


def test_http_adapter_requires_model_and_key():
    with pytest.raises(ProviderNotConfiguredError):
        OpenCodeGoProvider(OpenCodeGoConfig(api_key=""))
    provider = _provider(lambda *a: _ok_payload({}), extraction_model="")
    with pytest.raises(ProviderNotConfiguredError):
        provider.extract_knowledge(text="x")


def test_generic_openai_compatible_provider_uses_its_config():
    def transport(method, url, headers, body, timeout_s):
        assert url == "https://api.openai.com/v1/chat/completions"
        return _ok_payload({"text": "Hola.", "used_claim_refs": []})

    provider = OpenAICompatibleProvider(
        OpenAICompatibleConfig(
            api_key="k",
            base_url="https://api.openai.com/v1",
            conversation_model="chat-1",
            max_output_tokens=128,
            transport=transport,
        )
    )
    assert provider.name == "openai-compatible"
    response = provider.generate_pet_response(
        GeneratePetResponseInput(
            user_text="hola",
            language="es",
            memory_context=MemoryContext(),
            personality=PersonalitySummary(),
            pet_state=PetStateInput(mood="neutral", energy=100),
        )
    )
    assert response.text == "Hola."


# --- Responses API (defecto Go para muse-ember-1.1) -------------------------------


def _responses_payload(content: dict, usage=None, model="muse-ember-1.1"):
    payload = {
        "id": "resp_fake",
        "model": model,
        "status": "completed",
        "output": [
            {"type": "reasoning", "summary": []},
            {
                "type": "message",
                "role": "assistant",
                "content": [{"type": "output_text", "text": json.dumps(content)}],
            },
        ],
    }
    if usage is not None:
        payload["usage"] = usage
    return 200, payload


def test_go_provider_defaults_to_responses_format():
    seen = {}

    def transport(method, url, headers, body, timeout_s):
        seen.update(url=url, headers=headers, body=body)
        return _responses_payload(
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
            },
            usage={"input_tokens": 44, "output_tokens": 21},
        )

    provider = OpenCodeGoProvider(
        OpenCodeGoConfig(
            api_key="test-key",
            base_url="https://opencode.ai/inference/go/openai/v1",
            extraction_model="muse-ember-1.1",
            conversation_model="muse-ember-1.1",
            transport=transport,
            session_id="eval-sprint4",
        )
    )
    proposal = provider.extract_knowledge(text="Los pulpos tienen tres corazones", language="es")
    assert proposal.concept == "octopus"
    assert proposal.object_value == "tres corazones"
    assert seen["url"] == "https://opencode.ai/inference/go/openai/v1/responses"
    assert seen["body"]["model"] == "muse-ember-1.1"
    assert "instructions" in seen["body"] and "input" in seen["body"]
    # Sprint 4: el prompt exige canonical_key candidata singular en inglés.
    assert "candidate canonical_key" in seen["body"]["instructions"]
    assert "singular, English, lowercase" in seen["body"]["instructions"]
    assert seen["headers"]["x-opencode-session"] == "eval-sprint4"
    assert provider.last_usage.input_tokens == 44
    assert provider.last_usage.model == "muse-ember-1.1"


def test_go_provider_responses_generate():
    def transport(method, url, headers, body, timeout_s):
        return _responses_payload(
            {"text": "Un pulpo tiene tres corazones.", "used_claim_refs": ["c1"]}
        )

    provider = OpenCodeGoProvider(
        OpenCodeGoConfig(
            api_key="test-key",
            conversation_model="muse-ember-1.1",
            transport=transport,
        )
    )
    response = provider.generate_pet_response(
        GeneratePetResponseInput(
            user_text="¿Cuántos corazones tiene un pulpo?",
            language="es",
            memory_context=MemoryContext(
                claims=[
                    MemoryClaim(
                        relation="has",
                        object_text="tres corazones",
                        status="accepted",
                    )
                ]
            ),
            personality=PersonalitySummary(),
            pet_state=PetStateInput(mood="neutral", energy=100),
        )
    )
    assert response.text == "Un pulpo tiene tres corazones."
    assert response.used_claim_refs == ["c1"]


def test_go_provider_responses_errors_are_typed():
    def transport(*args):
        return 403, {"error": {"type": "EntitlementError", "message": "no entitlement"}}

    provider = OpenCodeGoProvider(
        OpenCodeGoConfig(
            api_key="test-key",
            extraction_model="muse-ember-1.1",
            transport=transport,
        )
    )
    with pytest.raises(ProviderAuthenticationError):
        provider.extract_knowledge(text="x")


def test_provider_http_error_logged_with_status_and_no_secrets(caplog):
    def transport(*args):
        return 502, {"error": "fallo interno: cuerpo-secreto-no-debe-salir"}

    provider = _provider(transport)
    with caplog.at_level("WARNING", logger="worldpet.ai"):
        with pytest.raises(ProviderServerError):
            provider.extract_knowledge(text="x")
    assert "status=502" in caplog.text
    assert "operation=extract_knowledge" in caplog.text
    assert "model=extract-1" in caplog.text
    assert "test-key" not in caplog.text
    assert "cuerpo-secreto-no-debe-salir" not in caplog.text
