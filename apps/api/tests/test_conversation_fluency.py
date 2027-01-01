"""Conversación fluida: inversa, compuestas, naturalidad y contexto acotado."""

import pytest
from conftest import make_auth_api_client

from worldpet import learning, retrieval, services
from worldpet.ai import (
    ClaimProposal,
    ConceptProposal,
    KnowledgeProposal,
    MockAIProvider,
    PetResponse,
)
from worldpet.evaluation.runner import canned_provider
from worldpet.models import (
    AiInvocation,
    Concept,
    ConceptAlias,
    Contribution,
    KnowledgeClaim,
)
from worldpet.textnorm import normalized_term

pytestmark = pytest.mark.django_db


@pytest.fixture
def pet():
    return services.initialize_pet()[0]


def _concept(key, term, category=None):
    concept = Concept.objects.create(canonical_key=key, category=category)
    ConceptAlias.objects.create(
        concept=concept,
        language="es",
        term=term,
        normalized_term=normalized_term(term),
    )
    return concept


def _claim(
    subject, relation, *, object_concept=None, object_value=None, qualifiers=None, polarity="affirm"
):
    return KnowledgeClaim.objects.create(
        subject_concept=subject,
        relation=relation,
        object_concept=object_concept,
        object_value=object_value,
        value_language="es" if object_value is not None else None,
        claim_type="fact",
        status="accepted",
        qualifiers=qualifiers or {},
        polarity=polarity,
    )


def _seed_flying_definition():
    volar = _concept("fly", "volar", "action")
    avion = _concept("airplane", "avión", "vehicle")
    definition = _claim(volar, "is_a", object_value="moverse en el aire")
    can_fly = _claim(avion, "can", object_concept=volar)
    uses = _claim(avion, "uses", object_concept=_concept("engine", "motor", "part"))
    return volar, avion, definition, can_fly, uses


def test_reverse_query_works_even_when_action_has_definition(pet):
    _volar, _avion, definition, can_fly, _uses = _seed_flying_definition()

    reverse = retrieval.retrieve_knowledge("¿Quién puede volar?", language="es")
    assert reverse.status == retrieval.KnowledgeStatus.KNOWN
    assert reverse.reverse is True
    assert {item.claim.id for item in reverse.claims} == {can_fly.id}
    assert definition.id not in {item.claim.id for item in reverse.claims}

    answer = retrieval.answer_question("¿Quién puede volar?", language="es", provider=None)
    assert "avión" in answer.pet_text
    assert "puede volar" in answer.pet_text
    assert "can " not in answer.pet_text

    asking_definition = retrieval.retrieve_knowledge("¿Qué es volar?", language="es")
    assert asking_definition.reverse is False
    assert {item.claim.id for item in asking_definition.claims} == {definition.id}


def test_accentless_compound_question_answers_known_part_and_admits_missing(pet):
    _seed_flying_definition()

    question = "entonces sabes q un avion puede volar y tambien un pajaro no?"
    result = retrieval.retrieve_knowledge(question, language="es")
    assert result.status == retrieval.KnowledgeStatus.KNOWN
    assert result.claims
    assert any("pajaro" in part for part in result.unanswered_parts)

    fallback = retrieval.answer_question(question, language="es", provider=None)
    assert "avión" in fallback.pet_text
    assert "todavía no sé" in fallback.pet_text
    for raw_relation in (" can ", " uses ", " is_a "):
        assert raw_relation not in fallback.pet_text

    class Recorder(MockAIProvider):
        def __init__(self):
            super().__init__()
            self.seen = None

        def generate_pet_response(self, input):
            self.seen = input
            return PetResponse(text="El avión vuela; del pájaro aún no sé.", used_claim_refs=["c1"])

    provider = Recorder()
    answer = retrieval.answer_question(question, language="es", provider=provider)
    assert answer.ai_used is True
    assert provider.seen.memory_context.unanswered_parts
    assert any("pajaro" in p for p in provider.seen.memory_context.unanswered_parts)


def test_teaching_bird_after_definition_makes_both_flyers_known(pet):
    volar, _avion, _definition, _can_fly, _uses = _seed_flying_definition()
    bird_payload = {
        "scope": "global",
        "language": "es",
        "concepts": [
            {
                "ref": "bird",
                "concept": "bird",
                "category": "animal",
                "aliases": {"es": "pájaro", "en": "bird"},
            },
            {
                "ref": "fly",
                "concept": "fly",
                "category": "action",
                "aliases": {"es": "volar", "en": "fly"},
            },
            {
                "ref": "wing",
                "concept": "wing",
                "category": "part",
                "aliases": {"es": "ala", "en": "wing"},
            },
        ],
        "claims": [
            {
                "subject_ref": "bird",
                "relation": "can",
                "object_ref": "fly",
                "claim_type": "fact",
            },
            {
                "subject_ref": "bird",
                "relation": "uses",
                "object_ref": "wing",
                "qualifiers": {"activity": "volar"},
                "claim_type": "fact",
            },
        ],
        "confidence_hint": 0.9,
    }
    result = learning.teach_pet(
        "Los pájaros vuelan con sus alas",
        language="es",
        provider=canned_provider([bird_payload]),
    )
    assert result.outcome is learning.TeachOutcome.ACCEPTED
    assert Concept.objects.filter(canonical_key="fly").count() == 1
    assert Concept.objects.get(canonical_key="fly").pk == volar.pk
    assert KnowledgeClaim.objects.filter(
        subject_concept__canonical_key="bird", relation="uses"
    ).exists()

    reverse = retrieval.retrieve_knowledge("quien puede volar", language="es")
    assert reverse.reverse is True
    assert {item.subject_text for item in reverse.claims} == {"avión", "pájaro"}
    answer = retrieval.answer_question("quien puede volar", language="es", provider=None)
    assert "avión" in answer.pet_text and "pájaro" in answer.pet_text


class _ReplyProvider(MockAIProvider):
    def __init__(self, proposal):
        super().__init__()
        self.proposal = proposal

    def extract_knowledge(self, *, text, language=None, candidates=None):
        return self.proposal


def test_teaching_uses_natural_provider_reply_and_validates_it(pet):
    proposal = KnowledgeProposal(
        concepts=[
            ConceptProposal(ref="bird", concept="bird", aliases={"es": "pájaro"}),
            ConceptProposal(ref="fly", concept="fly", aliases={"es": "volar"}),
            ConceptProposal(ref="wing", concept="wing", aliases={"es": "ala"}),
        ],
        relation="can",
        subject_ref="bird",
        object_ref="fly",
        extra_claims=[
            ClaimProposal(
                relation="uses",
                subject_ref="bird",
                object_ref="wing",
                qualifiers={"activity": "volar"},
            )
        ],
        language="es",
        confidence_hint=0.9,
        reply="¡Ah, no sabía que los pájaros vuelan con alas!",
    )
    result = learning.teach_pet(
        "Los pájaros vuelan con alas", language="es", provider=_ReplyProvider(proposal)
    )
    assert result.outcome is learning.TeachOutcome.ACCEPTED
    assert result.pet_text == "¡Ah, no sabía que los pájaros vuelan con alas!"
    assert AiInvocation.objects.count() == 1

    meta_reply = KnowledgeProposal(
        concept="cow",
        category="animal",
        aliases={"es": "vaca"},
        relation="is_a",
        object_value="mamífero",
        language="es",
        reply="Lo guardaré en mi memoria como referencia.",
    )
    fallback = learning.teach_pet(
        "La vaca es un mamífero", language="es", provider=_ReplyProvider(meta_reply)
    )
    assert fallback.outcome is learning.TeachOutcome.ACCEPTED
    assert "memoria" not in fallback.pet_text.lower()
    assert "referencia" not in fallback.pet_text.lower()
    assert fallback.pet_text.startswith("¡Ah, gracias!")


def test_http_provider_parses_reply_field():
    payload = {
        "scope": "global",
        "language": "es",
        "concept": "octopus",
        "aliases": {"es": "pulpo"},
        "claims": [{"relation": "has", "object_value": "tres corazones"}],
        "reply": "¡Ah, qué curioso!",
    }
    proposal = canned_provider([payload]).extract_knowledge(
        text="Los pulpos tienen tres corazones", language="es"
    )
    assert proposal.reply == "¡Ah, qué curioso!"

    bad_reply = dict(payload, reply={"not": "a string"})
    proposal = canned_provider([bad_reply]).extract_knowledge(
        text="Los pulpos tienen tres corazones", language="es"
    )
    assert proposal.reply is None


def test_recent_turns_are_bounded_context_not_world_claims(pet):
    _concept("octopus", "pulpo", "animal")
    octopus = Concept.objects.get(canonical_key="octopus")
    _claim(octopus, "has_quantity_heart", object_value=3)

    class Recorder(MockAIProvider):
        def __init__(self):
            super().__init__()
            self.seen = None

        def generate_pet_response(self, input):
            self.seen = input
            return PetResponse(text="Un pulpo tiene tres corazones.", used_claim_refs=["c1"])

    provider = Recorder()
    answer = retrieval.answer_question(
        "¿Cuántos corazones tiene el pulpo?",
        language="es",
        provider=provider,
        recent_messages=[
            ("user", "Hablemos de pulpos"),
            ("assistant", "Me gustan los pulpos."),
        ],
    )
    assert answer.ai_used is True
    context = provider.seen.memory_context
    assert context.recent_context == [
        "user: Hablemos de pulpos",
        "assistant: Me gustan los pulpos.",
    ]
    # Los turnos recientes son solo contexto: no se convierten en claims.
    assert len(context.claims) == 1
    assert all("Hablemos" not in claim.object_text for claim in context.claims)


def test_conversation_passes_bounded_recent_turns_to_next_answer(pet, monkeypatch):
    _concept("octopus", "pulpo", "animal")
    octopus = Concept.objects.get(canonical_key="octopus")
    _claim(octopus, "has_quantity_heart", object_value=3)

    seen_inputs = []

    class Recorder(MockAIProvider):
        def generate_pet_response(self, input):
            seen_inputs.append(input)
            return PetResponse(text="Un pulpo tiene tres corazones.", used_claim_refs=["c1"])

    provider = Recorder()
    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: provider)
    client = make_auth_api_client("fluency@example.com")
    conv = client.post("/api/conversations", {}, format="json").json()["id"]
    first = client.post(
        f"/api/conversations/{conv}/messages",
        {
            "content": "¿Cuántos corazones tiene el pulpo?",
            "language": "es",
            "idempotency_key": "f1",
        },
        format="json",
    )
    assert first.status_code == 200, first.content
    second = client.post(
        f"/api/conversations/{conv}/messages",
        {
            "content": "¿Y el pulpo vive en el mar?",
            "language": "es",
            "idempotency_key": "f2",
        },
        format="json",
    )
    assert second.status_code == 200, second.content
    assert len(seen_inputs) == 2
    second_context = seen_inputs[1].memory_context.recent_context
    assert any("¿Cuántos corazones tiene el pulpo?" in line for line in second_context)
    assert any("Un pulpo tiene tres corazones." in line for line in second_context)


def test_default_templates_never_mention_memory_or_storage(pet):
    unknown = retrieval.answer_question("¿Qué es un aerodeslizador?", language="es", provider=None)
    assert "No sé" in unknown.pet_text
    assert "memoria" not in unknown.pet_text.lower()

    volar, _avion, _definition, _can_fly, _uses = _seed_flying_definition()
    _claim(volar, "is_a", object_value="otra cosa")
    disputed = retrieval.answer_question("¿Qué es volar?", language="es", provider=None)
    assert "contradictoria" in disputed.pet_text
    assert "memoria" not in disputed.pet_text.lower()

    duplicate = learning.teach_pet(
        "El avión puede volar",
        language="es",
        provider=canned_provider(
            [
                {
                    "scope": "global",
                    "language": "es",
                    "concepts": [
                        {
                            "ref": "airplane",
                            "concept": "airplane",
                            "aliases": {"es": "avión"},
                        },
                        {
                            "ref": "fly",
                            "concept": "fly",
                            "aliases": {"es": "volar"},
                        },
                    ],
                    "claims": [
                        {
                            "subject_ref": "airplane",
                            "relation": "can",
                            "object_ref": "fly",
                        }
                    ],
                }
            ]
        ),
    )
    assert duplicate.outcome is learning.TeachOutcome.DUPLICATE
    assert "memoria" not in duplicate.pet_text.lower()
    assert "referencia" not in duplicate.pet_text.lower()


def test_discourse_led_request_without_marks_is_question_not_teaching(pet, monkeypatch):
    """«entonces dime todo lo que conoces q puede volar» (sin ¿?) es pregunta.

    Regresión 2026-12-31: entraba como enseñanza, la extracción quedaba en
    pending_review y Meli no enumeraba lo que sabía que vuela.
    """
    volar, _avion, _definition, _can_fly, _uses = _seed_flying_definition()
    bird = _concept("bird", "pájaro", "animal")
    kite = _concept("kite", "cometa", "object")
    _claim(bird, "can", object_concept=volar)
    _claim(kite, "can", object_concept=volar)

    class Recorder(MockAIProvider):
        def generate_pet_response(self, input):
            subjects = ", ".join(
                f"{claim.subject} puede volar" for claim in input.memory_context.claims
            )
            return PetResponse(
                text=subjects,
                used_claim_refs=[f"c{i + 1}" for i in range(len(input.memory_context.claims))],
            )

    monkeypatch.setattr("worldpet.views.create_ai_provider", lambda: Recorder())
    client = make_auth_api_client("dime@example.com")
    conv = client.post("/api/conversations", {}, format="json").json()["id"]
    response = client.post(
        f"/api/conversations/{conv}/messages",
        {
            "content": "entonces dime todo lo que conoces q puede volar",
            "language": "es",
            "idempotency_key": "dime1",
        },
        format="json",
    )
    assert response.status_code == 200, response.content
    body = response.json()
    assert body["intent"] == "question"
    assert body["assistant_message"]["outcome"] == "known"
    content = body["assistant_message"]["content"]
    assert "avión" in content
    assert "pájaro" in content
    assert "cometa" in content
    # Nada quedó como enseñanza en revisión: fue pregunta desde el inicio.
    assert not Contribution.objects.filter(status="pending_review").exists()


def test_category_enumeration_is_transitive_for_seres_vivos(pet):
    """«¿Qué seres vivos conoces?» resuelve el plural y enlaza 2 saltos."""
    living = _concept("living-thing", "ser vivo", "class")
    plant = _concept("plant", "planta", "class")
    tomato = _concept("tomato-plant", "tomatera")
    _claim(plant, "instance_of", object_concept=living)
    _claim(tomato, "instance_of", object_concept=plant)

    result = retrieval.retrieve_knowledge("¿Qué seres vivos conoces?", language="es")
    assert result.status == retrieval.KnowledgeStatus.KNOWN
    assert result.reverse is True
    subjects = {
        item.subject_text
        for item in result.claims
        if item.claim is not None and item.claim.relation == "instance_of"
    }
    assert {"planta", "tomatera"} <= subjects


def test_canonical_key_with_hyphen_resolves_multilingual_question(pet):
    """`tomato-plant` casa con el bigramo inglés «tomato plant»."""
    plant = _concept("plant", "planta", "class")
    tomato = _concept("tomato-plant", "tomatera")
    sun = _concept("sunlight", "luz del sol")
    _claim(tomato, "instance_of", object_concept=plant)
    _claim(tomato, "uses", object_concept=sun)

    result = retrieval.retrieve_knowledge("What does a tomato plant need to grow?", language="en")
    assert "tomato-plant" in {concept.canonical_key for concept in result.concepts}


def test_unknown_relation_does_not_self_dispute_two_inputs(pet):
    """«recibe luz y agua»: lo desconocido no se autodisputa."""
    from worldpet.ai import KnowledgeProposal

    class Provider(MockAIProvider):
        def extract_knowledge(self, *, text, language=None, candidates=None):
            return KnowledgeProposal(
                concepts=[
                    ConceptProposal(
                        ref="tomato", concept="tomato-plant", aliases={"es": "tomatera"}
                    ),
                    ConceptProposal(ref="sun", concept="sunlight", aliases={"es": "luz del sol"}),
                    ConceptProposal(ref="water", concept="water", aliases={"es": "agua"}),
                ],
                relation="receiv",
                subject_ref="tomato",
                object_ref="sun",
                extra_claims=[
                    ClaimProposal(relation="receiv", subject_ref="tomato", object_ref="water")
                ],
                language="es",
                confidence_hint=0.9,
            )

    result = learning.teach_pet(
        "La tomatera recibe luz del sol y agua", language="es", provider=Provider()
    )
    assert result.outcome is learning.TeachOutcome.ACCEPTED
    assert KnowledgeClaim.objects.filter(relation="receiv", status="accepted").count() == 2


def test_numeric_fidelity_guard_rejects_numbers_outside_claims(pet):
    """Una cifra inventada por el generador cae al fallback determinista."""
    car = _concept("car", "coche")
    _claim(car, "has_quantity_wheel", object_value=4)

    class InventiveProvider(MockAIProvider):
        def generate_pet_response(self, input):
            return PetResponse(text="Un coche tiene 7 ruedas.", used_claim_refs=["c1"])

    answer = retrieval.answer_question(
        "¿Cuántas ruedas tiene un coche?", language="es", provider=InventiveProvider()
    )
    assert answer.status is retrieval.KnowledgeStatus.KNOWN
    assert "7" not in answer.pet_text
    assert "4" in answer.pet_text

    class FaithfulProvider(MockAIProvider):
        def generate_pet_response(self, input):
            return PetResponse(text="Un coche tiene 4 ruedas.", used_claim_refs=["c1"])

    faithful = retrieval.answer_question(
        "¿Cuántas ruedas tiene un coche?", language="es", provider=FaithfulProvider()
    )
    assert faithful.pet_text == "Un coche tiene 4 ruedas."
    assert faithful.ai_used is True


def test_category_enumeration_lists_known_members(pet):
    """«¿Qué vehículos conoces?» enumera los instance_of, no solo define."""
    vehicle = _concept("vehicle", "vehículo", "class")
    transport = _concept("transport-medium", "medio de transporte")
    move = _concept("move", "moverse", "action")
    _claim(vehicle, "subclass_of", object_concept=transport)
    _claim(vehicle, "can", object_concept=move)
    for key, term in (("car", "coche"), ("motorcycle", "moto"), ("bicycle", "bicicleta")):
        _claim(_concept(key, term), "instance_of", object_concept=vehicle)

    for question in ("que vehiculos conoces?", "dime q mas vehiculos conoces?"):
        result = retrieval.retrieve_knowledge(question, language="es")
        assert result.status == retrieval.KnowledgeStatus.KNOWN, question
        assert result.reverse is True, question
        members = {
            item.subject_text
            for item in result.claims
            if item.claim is not None and item.claim.relation == "instance_of"
        }
        assert members == {"coche", "moto", "bicicleta"}, question

    answer = retrieval.answer_question("que vehiculos conoces?", language="es", provider=None)
    assert "bicicleta" in answer.pet_text

    definition = retrieval.retrieve_knowledge("¿Qué es un vehículo?", language="es")
    assert definition.reverse is False


def test_multi_concept_claims_interleave_so_last_subject_is_not_starved(pet):
    """La comparación incluye a todos: nada de concatenar hasta el tope."""
    vehicle = _concept("vehicle", "vehículo", "class")
    motor = _concept("engine", "motor", "part")
    car = _concept("car", "coche")
    motorcycle = _concept("motorcycle", "moto")
    bicycle = _concept("bicycle", "bicicleta")
    for index in range(8):
        _claim(car, "has_part", object_value=f"pieza{index}")
    _claim(motorcycle, "has_quantity_wheel", object_value=2)
    _claim(motorcycle, "instance_of", object_concept=vehicle)
    _claim(bicycle, "has_part", object_concept=motor, polarity="deny")
    _claim(bicycle, "instance_of", object_concept=vehicle)

    answer = retrieval.answer_question(
        "¿Qué diferencia hay entre un coche, una moto y una bicicleta?",
        language="es",
        provider=None,
    )
    assert answer.status == retrieval.KnowledgeStatus.KNOWN
    assert "bicicleta" in answer.pet_text
    assert "moto" in answer.pet_text

    result = retrieval.retrieve_knowledge(
        "¿Qué diferencia hay entre un coche, una moto y una bicicleta?", language="es"
    )
    assert any(
        item.claim is not None
        and item.claim.subject_concept.canonical_key == "bicycle"
        and item.claim.relation == "has_part"
        and item.claim.polarity == "deny"
        for item in result.claims
    )
