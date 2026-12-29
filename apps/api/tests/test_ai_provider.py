from django.test import override_settings
from pydantic import ValidationError
import pytest

from worldpet.ai import (
    GeneratePetResponseInput,
    KnowledgeProposal,
    MemoryContext,
    MockAIProvider,
    OpenCodeGoConfig,
    OpenCodeGoProvider,
    PersonalitySummary,
    PetStateInput,
    ProviderNotConfiguredError,
    ProviderNotImplementedError,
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
        "No sé"
        in mock.generate_pet_response(
            GeneratePetResponseInput(language="es", **base)
        ).text
    )
    assert (
        "don't know"
        in mock.generate_pet_response(
            GeneratePetResponseInput(language="en", **base)
        ).text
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


def test_factory_requires_opencode_key_and_adapter_is_not_implemented_yet():
    with override_settings(AI_PROVIDER="opencode-go", OPENCODE_API_KEY=""):
        with pytest.raises(ProviderNotConfiguredError):
            create_ai_provider()

    provider = OpenCodeGoProvider(OpenCodeGoConfig(api_key="test-key"))
    assert provider.name == "opencode-go"
    with pytest.raises(ProviderNotImplementedError):
        provider.extract_knowledge(text="Los pulpos tienen tres corazones")
