"""Estilo natural: fallback sin relaciones crudas, saludos únicos y mixed."""

import pytest
from conftest import make_auth_api_client

from worldpet import retrieval, services, style_guard
from worldpet.ai import KnowledgeProposal, MockAIProvider, PetResponse
from worldpet.models import (
    Concept,
    ConceptAlias,
    Conversation,
    KnowledgeClaim,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def pet():
    return services.initialize_pet()[0]


def _concept(key, term):
    concept = Concept.objects.create(
        canonical_key=key, validation_status="accepted"
    )
    ConceptAlias.objects.create(
        concept=concept, language="es", term=term, normalized_term=term.lower()
    )
    return concept


def _claim(subject, relation, *, object_value=None, object_concept=None, polarity="affirm", quantifier="typical"):
    return KnowledgeClaim.objects.create(
        subject_concept=subject,
        relation=relation,
        object_value=object_value,
        object_concept=object_concept,
        value_language="es" if object_value is not None else None,
        claim_type="fact",
        status="accepted",
        polarity=polarity,
        quantifier=quantifier,
    )


def test_style_guard_strips_repeated_greeting_and_vocative():
    assert (
        style_guard.sanitize_assistant_text(
            "¡Hola, Rubén! La verdad es que no lo sé.", allow_greeting=False, user_name="Rubén"
        )
        == "La verdad es que no lo sé."
    )
    assert (
        style_guard.sanitize_assistant_text(
            "Rubén, sí, el pulpo vive en el mar.", allow_greeting=False, user_name="Rubén"
        )
        == "Sí, el pulpo vive en el mar."
    )
    assert (
        style_guard.sanitize_assistant_text(
            "Hola, me alegra verte.", allow_greeting=False
        )
        == "Me alegra verte."
    )
    assert (
        style_guard.sanitize_assistant_text(
            "¡Hola, Rubén!", allow_greeting=True, user_name="Rubén"
        )
        == "¡Hola, Rubén!"
    )


def test_fallback_taxonomy_lives_in_articles_and_no_raw_relations(pet):
    axolote = _concept("axolote", "axolote")
    anfibio = _concept("anfibio", "anfibio")
    _claim(axolote, "subclass_of", object_concept=anfibio)
    _claim(axolote, "lives_in", object_value="agua")

    what = retrieval.answer_question("¿Qué es un axolote?", language="es", provider=None)
    assert "El axolote pertenece al grupo de anfibios." in what.pet_text
    assert "subclass" not in what.pet_text.lower()
    assert "instance" not in what.pet_text.lower()
    assert "Normalmente" not in what.pet_text

    where = retrieval.answer_question("¿Dónde vive el axolote?", language="es", provider=None)
    assert "El axolote vive en el agua." in where.pet_text


def test_fallback_prioritizes_relevant_claim_and_natural_derived_caution(pet):
    volar = _concept("volar", "volar")
    pinguino = _concept("pinguino", "pingüino")
    ave = _concept("ave", "ave")
    canario = _concept("canario", "canario")
    _claim(volar, "is_a", object_value="moverse en el aire")
    _claim(pinguino, "can", object_concept=volar, polarity="deny")
    _claim(pinguino, "instance_of", object_concept=ave)
    _claim(ave, "can", object_concept=volar, quantifier="typical")
    _claim(canario, "instance_of", object_concept=ave)

    penguin = retrieval.answer_question(
        "¿Puede volar un pingüino?", language="es", provider=None
    )
    assert "El pingüino no puede volar." in penguin.pet_text
    assert "moverse" not in penguin.pet_text
    assert "Normalmente" not in penguin.pet_text

    canary = retrieval.answer_question(
        "¿Puede volar un canario?", language="es", provider=None
    )
    assert "Normalmente, el canario puede volar." in canary.pet_text


class _QueueProvider(MockAIProvider):
    def __init__(self, proposals=None, generate_text=None):
        super().__init__()
        self.proposals = list(proposals or [])
        self.generate_text = generate_text
        self.extract_calls = 0
        self.generate_calls = 0
        self.inputs = []

    def extract_knowledge(self, *, text, language=None, candidates=None):
        self.extract_calls += 1
        return self.proposals.pop(0)

    def generate_pet_response(self, input):
        self.generate_calls += 1
        self.inputs.append(input)
        return PetResponse(text=self.generate_text, used_claim_refs=["c1"])


def _api_conv():
    api = make_auth_api_client("style@example.com")
    conv = api.post("/api/conversations", {}, format="json").json()["id"]
    return api, conv


def _send(api, conv, content, key):
    return api.post(
        f"/api/conversations/{conv}/messages",
        {"content": content, "language": "es", "idempotency_key": key},
        format="json",
    )


def test_mixed_axolote_answer_is_natural_without_raw_relations(pet, monkeypatch):
    proposal = KnowledgeProposal(
        concepts=[
            {"ref": "axolote", "concept": "axolote", "aliases": {"es": "axolote"}},
            {"ref": "anfibio", "concept": "anfibio", "aliases": {"es": "anfibio"}},
        ],
        relation="instance_of",
        subject_ref="axolote",
        object_ref="anfibio",
        language="es",
        confidence_hint=0.9,
        reply="¡Qué interesante! No sabía que el axolote es un anfibio.",
    )
    provider = _QueueProvider(proposals=[proposal])
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)
    api, conv = _api_conv()
    response = _send(
        api,
        conv,
        "El axolote es un anfibio, ¿qué es un axolote?",
        "mix1",
    )
    assert response.status_code == 200, response.content
    text = response.json()["assistant_message"]["content"]
    assert "No sabía que el axolote es un anfibio" in text
    assert "El axolote pertenece al grupo de anfibios." in text
    assert "subclass" not in text.lower()
    assert "instance" not in text.lower()
    assert "Normalmente" not in text
    assert provider.extract_calls == 1
    assert provider.generate_calls == 0


def test_generated_repeated_greeting_is_removed_after_first_turn(pet, monkeypatch):
    pulpo = _concept("octopus", "pulpo")
    _claim(pulpo, "lives_in", object_value="el mar")
    provider = _QueueProvider(generate_text="Hola Rubén, el pulpo vive en el mar.")
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)
    api, conv = _api_conv()

    first = _send(api, conv, "Hola", "s1")
    assert first.status_code == 200, first.content
    assert "Hola" in first.json()["assistant_message"]["content"]

    second = _send(api, conv, "¿Dónde vive el pulpo?", "s2")
    assert second.status_code == 200, second.content
    content = second.json()["assistant_message"]["content"]
    assert content == "El pulpo vive en el mar."
    assert "Hola" not in content
    assert provider.inputs[0].memory_context.greeting_allowed is False
    state = Conversation.objects.get(pk=conv).working_memory
    assert state["assistant_turns"] == 2
