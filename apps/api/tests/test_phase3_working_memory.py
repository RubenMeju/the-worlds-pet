"""Fase 3: memoria de trabajo, referentes e intenciones mixtas."""

import pytest
from conftest import make_auth_api_client

from worldpet import conversation_flow, retrieval, services, working_memory
from worldpet.ai import (
    KnowledgeProposal,
    MockAIProvider,
    PetResponse,
)
from worldpet.models import (
    AiInvocation,
    Concept,
    ConceptAlias,
    Conversation,
    KnowledgeClaim,
    Message,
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
        concept=concept,
        language="es",
        term=term,
        normalized_term=term.lower(),
    )
    return concept


def _claim(subject, relation, object_value):
    return KnowledgeClaim.objects.create(
        subject_concept=subject,
        relation=relation,
        object_value=object_value,
        value_language="es",
        claim_type="fact",
        status="accepted",
    )


class _ScriptedProvider(MockAIProvider):
    def __init__(self, *, proposal=None, generate_text="respuesta", refs=None):
        super().__init__()
        self.proposal = proposal
        self.generate_text = generate_text
        self.refs = refs or ["c1"]
        self.extract_calls = 0
        self.generate_calls = 0
        self.inputs = []

    def extract_knowledge(self, *, text, language=None, candidates=None):
        self.extract_calls += 1
        if self.proposal is not None:
            return self.proposal
        return super().extract_knowledge(text=text, language=language, candidates=candidates)

    def generate_pet_response(self, input):
        self.generate_calls += 1
        self.inputs.append(input)
        return PetResponse(text=self.generate_text, used_claim_refs=self.refs)


def test_working_memory_update_is_bounded_and_recency_ordered():
    state = {}
    for index in range(12):
        state = working_memory.update_state(
            state,
            intent="teach",
            concepts=[{"id": f"id-{index}", "term": f"t{index}"}],
        )
    ids = working_memory.active_concept_ids(state)
    assert len(ids) == working_memory.MAX_ACTIVE_CONCEPTS
    assert ids[0] == "id-11"
    assert state["last_topic"]["id"] == "id-11"
    # Re-activar un concepto antiguo lo mueve al frente sin duplicarlo.
    state = working_memory.update_state(
        state, intent="question", concepts=[{"id": "id-5", "term": "t5"}]
    )
    assert working_memory.active_concept_ids(state)[0] == "id-5"
    assert working_memory.active_concept_ids(state).count("id-5") == 1
    assert state["last_intent"] == "question"


def test_split_mixed_message_cases():
    mixed = conversation_flow.split_mixed_message(
        "Los pájaros vuelan con alas, ¿y los pingüinos?"
    )
    assert mixed is not None
    assert mixed.teach_text == "Los pájaros vuelan con alas"
    assert mixed.question_text == "¿y los pingüinos?"

    mixed2 = conversation_flow.split_mixed_message(
        "Los pulpos tienen tres corazones. ¿Cuántos corazones tiene un pulpo?"
    )
    assert mixed2 is not None
    assert mixed2.teach_text == "Los pulpos tienen tres corazones"
    assert mixed2.question_text == "¿Cuántos corazones tiene un pulpo?"

    mixed3 = conversation_flow.split_mixed_message(
        "Birds fly with wings, what about penguins?"
    )
    assert mixed3 is not None
    assert mixed3.teach_text == "Birds fly with wings"
    assert mixed3.question_text == "what about penguins?"

    for text in (
        "Hola, ¿qué es un avión?",
        "No sé, ¿qué es un pulpo?",
        "Los pulpos tienen tres corazones",
        "¿Cuántos corazones tiene un pulpo?",
    ):
        assert conversation_flow.split_mixed_message(text) is None, text


def _provider_for_api(monkeypatch, provider):
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)
    return provider


def _send(api, conv_id, content, key, language="es"):
    return api.post(
        f"/api/conversations/{conv_id}/messages",
        {
            "content": content,
            "language": language,
            "idempotency_key": key,
        },
        format="json",
    )


def test_followup_question_resolves_previous_topic_referent(pet, monkeypatch):
    pulpo = _concept("octopus", "pulpo")
    _claim(pulpo, "lives_in", "el mar")
    _claim(pulpo, "eats", "peces")
    provider = _provider_for_api(
        monkeypatch,
        _ScriptedProvider(generate_text="El pulpo vive en el mar.", refs=["c1"]),
    )
    api = make_auth_api_client("wm@example.com")
    conv_id = api.post("/api/conversations", {}, format="json").json()["id"]

    first = _send(api, conv_id, "¿Dónde vive el pulpo?", "w1")
    assert first.status_code == 200, first.content
    conv = Conversation.objects.get(pk=conv_id)
    assert str(pulpo.id) in {
        entry["id"] for entry in conv.working_memory["active_concepts"]
    }

    # «¿y qué come?» no nombra ningún concepto: se resuelve con el referente.
    second = _send(api, conv_id, "¿y qué come?", "w2")
    assert second.status_code == 200, second.content
    body = second.json()
    assert body["intent"] == "question"
    assert body["assistant_message"]["outcome"] == "known"
    assert body["assistant_message"]["content"] == "El pulpo vive en el mar."
    assert len(provider.inputs) == 2
    assert "pulpo" in provider.inputs[1].memory_context.concepts
    # No se llama a IA extra por resolver el referente.
    assert AiInvocation.objects.count() == 2  # 1 generación por turno

    # Un tema nuevo desconocido no se secuestra con el referente anterior.
    third = _send(api, conv_id, "¿Qué es un aerodesilizador?", "w3")
    assert third.status_code == 200, third.content
    assert third.json()["assistant_message"]["outcome"] == "unknown"
    assert "No sé" in third.json()["assistant_message"]["content"]
    assert len(provider.inputs) == 2  # 0 llamadas para unknown


def test_followup_can_pick_second_referent_when_asked_for_other(pet):
    pulpo = _concept("octopus", "pulpo")
    calamar = _concept("squid", "calamar")
    _claim(pulpo, "eats", "peces")
    _claim(calamar, "eats", "camarones")
    state = working_memory.update_state(
        {},
        intent="question",
        concepts=[
            {"id": str(pulpo.id), "term": "pulpo"},
            {"id": str(calamar.id), "term": "calamar"},
        ],
    )
    answer = retrieval.answer_question(
        "¿y el otro qué come?", language="es", provider=None, working_memory_state=state
    )
    assert answer.used_referents is True
    assert "calamar" in answer.pet_text.lower()
    assert "camarones" in answer.pet_text.lower()


def test_mixed_teach_and_question_uses_one_call_and_updates_working_memory(pet, monkeypatch):
    proposal = KnowledgeProposal(
        concept="octopus",
        category="animal",
        aliases={"es": "pulpo"},
        relation="lives_in",
        object_value="el mar",
        value_language="es",
        language="es",
        reply="¡Ah, el pulpo vive en el mar!",
    )
    provider = _provider_for_api(
        monkeypatch, _ScriptedProvider(proposal=proposal)
    )
    api = make_auth_api_client("mixed@example.com")
    conv_id = api.post("/api/conversations", {}, format="json").json()["id"]

    response = _send(
        api,
        conv_id,
        "El pulpo vive en el mar, ¿dónde vive el pulpo?",
        "m1",
    )
    assert response.status_code == 200, response.content
    body = response.json()
    assert body["intent"] == "teach"
    assert body["assistant_message"]["outcome"] == "accepted"
    text = body["assistant_message"]["content"]
    assert "pulpo" in text.lower()
    assert "mar" in text.lower()
    # La extracción gastó la única llamada; no hubo generación adicional.
    assert provider.extract_calls == 1
    assert provider.generate_calls == 0
    assert AiInvocation.objects.count() == 1
    assert KnowledgeClaim.objects.filter(relation="lives_in").exists()
    # El mensaje del usuario conserva el texto completo.
    user_message = Message.objects.get(role="user")
    assert user_message.content == "El pulpo vive en el mar, ¿dónde vive el pulpo?"
    conv = Conversation.objects.get(pk=conv_id)
    assert conv.working_memory["active_concepts"]
