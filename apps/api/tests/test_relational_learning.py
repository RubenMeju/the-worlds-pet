"""S2d: aprendizaje relacional multi-concepto, comparación y consultas inversas."""

import pytest

from worldpet import learning, retrieval, services
from worldpet.ai import (
    ConceptProposal,
    KnowledgeProposal,
    MockAIProvider,
    PetResponse,
)
from worldpet.evaluation.runner import canned_provider
from worldpet.models import Concept, ConceptAlias, KnowledgeClaim
from worldpet.relations import canonicalize_relation, qualifiers_semantic_key

pytestmark = pytest.mark.django_db


@pytest.fixture
def pet():
    return services.initialize_pet()[0]


def _payload(concepts, claims, language="es"):
    return {
        "scope": "global",
        "language": language,
        "concepts": concepts,
        "confidence_hint": 0.9,
        "claims": claims,
    }


AIRPLANE_PAYLOAD = _payload(
    [
        {
            "ref": "airplane",
            "concept": "airplane",
            "category": "vehicle",
            "aliases": {"es": "avión", "en": "airplane"},
        },
        {
            "ref": "fly",
            "concept": "fly",
            "category": "action",
            "aliases": {"es": "volar", "en": "fly"},
        },
        {
            "ref": "engine",
            "concept": "engine",
            "category": "part",
            "aliases": {"es": "motor", "en": "engine"},
        },
    ],
    [
        {
            "subject_ref": "airplane",
            "relation": "can",
            "object_ref": "fly",
            "claim_type": "fact",
        },
        {
            "subject_ref": "airplane",
            "relation": "uses",
            "object_ref": "engine",
            "qualifiers": {"activity": "volar"},
            "claim_type": "fact",
        },
    ],
)

BIRD_PAYLOAD = _payload(
    [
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
    [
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
)


def test_relation_predicates_and_qualifiers_are_canonical():
    assert canonicalize_relation("can", language="es") == "can"
    assert canonicalize_relation("puede", object_concept="volar", language="es") == "can"
    assert canonicalize_relation("es un", object_concept="vehiculo", language="es") == "instance_of"
    assert canonicalize_relation("subclass_of", language="es") == "subclass_of"
    assert canonicalize_relation("is_a", language="es") == "is_a"
    assert canonicalize_relation("vuela con", object_concept="motor", language="es") == "uses"
    assert canonicalize_relation("se mueve con", object_concept="motor", language="es") == "uses"
    assert canonicalize_relation("funciona con", object_concept="motor", language="es") == "uses"
    assert canonicalize_relation("recibe", object_concept="luz", language="es") == "uses"
    assert canonicalize_relation("necesita", object_concept="agua", language="es") == "uses"
    assert canonicalize_relation("produce", object_concept="tomate", language="es") == "causes"
    assert (
        canonicalize_relation("protects", object_concept="plantas", language="es") == "related_to"
    )
    assert canonicalize_relation("protege", object_concept="plantas", language="es") == "related_to"
    # Regresión: verbo inglés con language="es" no debe trocearse a receiv/produz.
    assert canonicalize_relation("receives", language="es") == "uses"
    assert canonicalize_relation("produces", language="es") == "causes"
    assert canonicalize_relation("está en", object_concept="espana", language="es") == "located_in"
    assert qualifiers_semantic_key({"activity": "Volar"}) == qualifiers_semantic_key(
        {"activity": "volar"}
    )


def test_two_users_teach_airplane_and_bird_and_share_fly_action(pet):
    first = learning.teach_pet(
        "El avión vuela con motores",
        language="es",
        provider=canned_provider([AIRPLANE_PAYLOAD]),
    )
    assert first.outcome == learning.TeachOutcome.ACCEPTED, first
    second = learning.teach_pet(
        "El pájaro vuela con alas",
        language="es",
        provider=canned_provider([BIRD_PAYLOAD]),
    )
    assert second.outcome == learning.TeachOutcome.ACCEPTED, second

    # 5 conceptos: avión, pájaro, volar (compartido), motor y ala.
    assert Concept.objects.count() == 5
    assert Concept.objects.filter(canonical_key="fly").count() == 1
    assert KnowledgeClaim.objects.filter(status="accepted").count() == 4
    fly = Concept.objects.get(canonical_key="fly")
    fly_claims = KnowledgeClaim.objects.filter(object_concept=fly, relation="can")
    assert fly_claims.count() == 2
    assert {claim.subject_concept.canonical_key for claim in fly_claims} == {
        "airplane",
        "bird",
    }
    uses = KnowledgeClaim.objects.filter(relation="uses").order_by("qualifiers")
    assert uses.count() == 2
    assert all(claim.qualifiers == {"activity": "volar"} for claim in uses)

    # Comparación: recupera ambos marcos, no responde «ambiguo».
    comparison = retrieval.retrieve_knowledge(
        "¿En qué se parecen un avión y un pájaro?", language="es"
    )
    assert comparison.status == retrieval.KnowledgeStatus.KNOWN
    assert {concept.canonical_key for concept in comparison.concepts} == {
        "airplane",
        "bird",
    }
    assert {item.subject_text for item in comparison.claims} == {"avión", "pájaro"}
    assert any(item.claim.relation == "can" for item in comparison.claims)
    answer = retrieval.answer_question(
        "¿En qué se parecen un avión y un pájaro?", language="es", provider=None
    )
    assert answer.status == retrieval.KnowledgeStatus.KNOWN
    assert "avión" in answer.pet_text and "pájaro" in answer.pet_text
    assert "volar" in answer.pet_text

    # Consulta inversa: ¿qué puede volar? → avión y pájaro.
    reverse = retrieval.retrieve_knowledge("¿Qué puede volar?", language="es")
    assert reverse.status == retrieval.KnowledgeStatus.KNOWN
    assert reverse.reverse is True
    assert {item.subject_text for item in reverse.claims} == {"avión", "pájaro"}
    reverse_answer = retrieval.answer_question("¿Qué puede volar?", language="es", provider=None)
    assert "avión" in reverse_answer.pet_text
    assert "pájaro" in reverse_answer.pet_text


def test_reverse_query_conversational_forms_and_category_filter(pet):
    """Formas reales de chat («entonces…q pueda…», «qué animales…») invierten.

    Regresión de la conversación 2026-12-31: la inversa solo funcionaba
    con «¿Qué puede volar?» literal al inicio y con un único concepto.
    """
    learning.teach_pet(
        "El avión vuela con motores",
        language="es",
        provider=canned_provider([AIRPLANE_PAYLOAD]),
    )
    learning.teach_pet(
        "El pájaro vuela con alas",
        language="es",
        provider=canned_provider([BIRD_PAYLOAD]),
    )
    bird_animal = _payload(
        [
            {"ref": "bird", "concept": "bird", "aliases": {"es": "pájaro"}},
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
        provider=canned_provider([bird_animal]),
    )

    def can_subjects(result):
        return {
            item.subject_text
            for item in result.claims
            if item.claim is not None and item.claim.relation == "can"
        }

    for question in (
        "entonces que conoces q pueda volar?",
        "y quien puede volar?",
        "¿Quién puede volar?",
    ):
        result = retrieval.retrieve_knowledge(question, language="es")
        assert result.reverse is True, question
        assert can_subjects(result) == {"avión", "pájaro"}, question

    animals = retrieval.retrieve_knowledge("¿Qué animales pueden volar?", language="es")
    assert animals.reverse is True
    assert can_subjects(animals) == {"pájaro"}
    animals_answer = retrieval.answer_question(
        "¿Qué animales pueden volar?", language="es", provider=None
    )
    assert "pájaro" in animals_answer.pet_text
    assert "avión" not in animals_answer.pet_text

    fly_definition = _payload(
        [
            {"ref": "fly", "concept": "fly", "category": "action", "aliases": {"es": "volar"}},
            {"ref": "move", "concept": "move", "aliases": {"es": "moverse"}},
        ],
        [
            {
                "subject_ref": "fly",
                "relation": "is_a",
                "object_ref": "move",
                "claim_type": "fact",
            }
        ],
    )
    learning.teach_pet(
        "Volar es moverse",
        language="es",
        provider=canned_provider([fly_definition]),
    )
    definition = retrieval.retrieve_knowledge("¿Qué es volar?", language="es")
    assert definition.reverse is False

    # Un sujeto disputado (caballo puede/no puede) no bloquea la enumeración.
    horse_payload = _payload(
        [
            {"ref": "horse", "concept": "horse", "aliases": {"es": "caballo"}},
            {"ref": "fly", "concept": "fly", "aliases": {"es": "volar"}},
        ],
        [
            {
                "subject_ref": "horse",
                "relation": "can",
                "object_ref": "fly",
                "claim_type": "fact",
                "polarity": "deny",
            }
        ],
    )
    learning.teach_pet(
        "El caballo no puede volar",
        language="es",
        provider=canned_provider([horse_payload]),
    )
    horse_affirm = _payload(
        horse_payload["concepts"],
        [
            {
                "subject_ref": "horse",
                "relation": "can",
                "object_ref": "fly",
                "claim_type": "fact",
                "polarity": "affirm",
            }
        ],
    )
    learning.teach_pet(
        "El caballo puede volar",
        language="es",
        provider=canned_provider([horse_affirm]),
    )
    canonical = retrieval.retrieve_knowledge("¿Qué puede volar?", language="es")
    assert canonical.status == retrieval.KnowledgeStatus.KNOWN
    assert can_subjects(canonical) == {"avión", "pájaro"}


def test_homonym_two_senses_share_alias_but_not_concept(pet):
    """«Cometa» juguete y «cometa» astro: mismo alias, conceptos distintos."""
    kite_payload = _payload(
        [
            {
                "ref": "kite",
                "concept": "kite",
                "aliases": {"es": "cometa", "en": "kite", "zh-Hans": "风筝"},
            },
            {"ref": "toy", "concept": "toy", "aliases": {"es": "juguete", "en": "toy"}},
        ],
        [
            {
                "subject_ref": "kite",
                "relation": "instance_of",
                "object_ref": "toy",
                "claim_type": "fact",
            }
        ],
    )
    comet_payload = _payload(
        [
            {
                "ref": "comet",
                "concept": "comet",
                "aliases": {"es": "cometa", "en": "comet", "zh-Hans": "彗星"},
            },
            {
                "ref": "celestial",
                "concept": "celestial_body",
                "aliases": {"es": "cuerpo celeste"},
            },
        ],
        [
            {
                "subject_ref": "comet",
                "relation": "instance_of",
                "object_ref": "celestial",
                "claim_type": "fact",
            }
        ],
    )
    learning.teach_pet(
        "Una cometa es un juguete", language="es", provider=canned_provider([kite_payload])
    )
    learning.teach_pet(
        "Una cometa es un cuerpo celeste",
        language="es",
        provider=canned_provider([comet_payload]),
    )

    assert Concept.objects.filter(canonical_key__in=["kite", "comet"]).count() == 2
    alias_concepts = ConceptAlias.objects.filter(language="es", normalized_term="cometa")
    assert alias_concepts.count() == 2
    assert {alias.concept.canonical_key for alias in alias_concepts} == {"kite", "comet"}

    ambiguous = retrieval.retrieve_knowledge("¿Qué es una cometa?", language="es")
    assert ambiguous.status == retrieval.KnowledgeStatus.AMBIGUOUS

    with_toy = retrieval.retrieve_knowledge("¿Qué es una cometa de juguete?", language="es")
    assert with_toy.status == retrieval.KnowledgeStatus.KNOWN
    assert any(
        item.subject_text == "cometa"
        and (item.claim is not None and item.claim.subject_concept.canonical_key == "kite")
        for item in with_toy.claims
    )

    english = retrieval.retrieve_knowledge("What is a comet?", language="en")
    assert [concept.canonical_key for concept in english.concepts] == ["comet"]

    chinese = retrieval.retrieve_knowledge("什么是彗星？", language="zh-Hans")
    assert [concept.canonical_key for concept in chinese.concepts] == ["comet"]


class _PromptRecorder(MockAIProvider):
    def __init__(self):
        super().__init__()
        self.seen_input = None

    def generate_pet_response(self, input):
        self.seen_input = input
        return PetResponse(
            text="Ambos pueden volar: el avión con motor y el pájaro con alas.",
            used_claim_refs=["c1", "c2", "c3", "c4"],
        )


def test_comparison_generation_receives_subject_qualifiers_and_polarity(pet):
    learning.teach_pet(
        "El avión vuela con motores",
        language="es",
        provider=canned_provider([AIRPLANE_PAYLOAD]),
    )
    learning.teach_pet(
        "El pájaro vuela con alas",
        language="es",
        provider=canned_provider([BIRD_PAYLOAD]),
    )
    provider = _PromptRecorder()
    answer = retrieval.answer_question(
        "¿En qué se parecen un avión y un pájaro?",
        language="es",
        provider=provider,
    )
    assert answer.ai_used is True
    assert answer.pet_text.startswith("Ambos pueden volar")
    context = provider.seen_input.memory_context
    assert len(context.claims) == 4
    subjects = {claim.subject for claim in context.claims}
    assert subjects == {"avión", "pájaro"}
    assert any(claim.qualifiers == {"activity": "volar"} for claim in context.claims)
    assert all(claim.polarity == "affirm" for claim in context.claims)


def test_same_concept_accumulates_partial_knowledge_and_corroborates(pet):
    # Dos aportaciones distintas sobre el mismo concepto avión: se acumulan.
    plane_vehicle = _payload(
        [
            {
                "ref": "airplane",
                "concept": "airplane",
                "category": "vehicle",
                "aliases": {"es": "avión"},
            },
            {
                "ref": "vehicle",
                "concept": "vehicle",
                "category": "class",
                "aliases": {"es": "vehículo"},
            },
        ],
        [
            {
                "subject_ref": "airplane",
                "relation": "is_a",
                "object_ref": "vehicle",
                "claim_type": "fact",
            }
        ],
    )
    learning.teach_pet(
        "El avión es un vehículo",
        language="es",
        provider=canned_provider([plane_vehicle]),
    )
    duplicate = learning.teach_pet(
        "Los aviones son vehículos",
        language="es",
        provider=canned_provider([plane_vehicle]),
    )
    assert duplicate.outcome == learning.TeachOutcome.DUPLICATE
    # El plural «aviones» resuelve el mismo concepto vía variantes de alias.
    assert Concept.objects.filter(canonical_key="airplane").count() == 1
    claim = KnowledgeClaim.objects.get(subject_concept__canonical_key="airplane", relation="is_a")
    assert claim.source_count == 2
    assert claim.confidence > 0.55


def test_contexts_coexist_and_polarity_conflicts_are_disputed(pet):
    base_concepts = [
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
    ]

    def payload(polarity="affirm", qualifiers=None):
        return _payload(
            base_concepts,
            [
                {
                    "subject_ref": "airplane",
                    "relation": "can",
                    "object_ref": "fly",
                    "claim_type": "fact",
                    "polarity": polarity,
                    "qualifiers": qualifiers or {},
                }
            ],
        )

    # Mismo claim en contexto «de día» (affirm) y «de noche» (deny): conviven
    # como contextos distintos, sin disputa.
    first = learning.teach_pet(
        "El avión vuela de día",
        language="es",
        provider=canned_provider([payload(qualifiers={"momento": "día"})]),
    )
    second = learning.teach_pet(
        "El avión no vuela de noche",
        language="es",
        provider=canned_provider([payload(polarity="deny", qualifiers={"momento": "noche"})]),
    )
    assert first.outcome == learning.TeachOutcome.ACCEPTED
    assert second.outcome == learning.TeachOutcome.ACCEPTED
    assert KnowledgeClaim.objects.filter(status="accepted").count() == 2
    assert KnowledgeClaim.objects.filter(status="disputed").count() == 0

    # Misma relación/objeto/contexto con polaridad opuesta: disputa.
    conflict = learning.teach_pet(
        "El avión no puede volar de día",
        language="es",
        provider=canned_provider([payload(polarity="deny", qualifiers={"momento": "día"})]),
    )
    assert conflict.outcome == learning.TeachOutcome.DISPUTED
    disputed = KnowledgeClaim.objects.filter(
        subject_concept__canonical_key="airplane",
        relation="can",
        qualifiers={"momento": "día"},
    )
    assert disputed.count() == 2
    assert set(disputed.values_list("status", flat=True)) == {"disputed"}
    assert set(disputed.values_list("polarity", flat=True)) == {"affirm", "deny"}


class _CandidateLinkingProvider(MockAIProvider):
    def __init__(self):
        super().__init__()
        self.seen_candidates = None

    def extract_knowledge(self, *, text, language=None, candidates=None):
        self.seen_candidates = candidates
        assert candidates
        airplane = next(c for c in candidates if c.canonical_key == "airplane")
        return KnowledgeProposal(
            concepts=[
                ConceptProposal(
                    ref="plane",
                    concept="aircraft-new-label",
                    aliases={"es": "aeronave"},
                    candidate_id=airplane.id,
                ),
                ConceptProposal(
                    ref="fly",
                    concept="fly",
                    aliases={"es": "volar"},
                ),
            ],
            relation="can",
            subject_ref="plane",
            object_ref="fly",
            language=language or "es",
            confidence_hint=0.9,
        )


def test_quantity_with_action_style_normalizes_to_canonical_quantity(pet):
    payload = _payload(
        [
            {
                "ref": "octopus",
                "concept": "octopus",
                "category": "animal",
                "aliases": {"es": "pulpo", "en": "octopus"},
            },
            {
                "ref": "heart",
                "concept": "heart",
                "aliases": {"es": "corazón", "en": "heart"},
            },
        ],
        [
            {
                "subject_ref": "octopus",
                "relation": "has_part",
                "object_ref": "heart",
                "qualifiers": {"quantity": 3},
                "claim_type": "fact",
            }
        ],
    )
    result = learning.teach_pet(
        "Los pulpos tienen tres corazones",
        language="es",
        provider=canned_provider([payload]),
    )
    assert result.outcome == learning.TeachOutcome.ACCEPTED
    claim = KnowledgeClaim.objects.get(subject_concept__canonical_key="octopus")
    assert claim.relation == "has_quantity_heart"
    assert claim.object_value == 3
    assert claim.qualifiers == {}


def test_backend_passes_candidates_and_validates_candidate_link(pet):
    learning.teach_pet(
        "El avión vuela con motores",
        language="es",
        provider=canned_provider([AIRPLANE_PAYLOAD]),
    )
    existing = Concept.objects.get(canonical_key="airplane")
    provider = _CandidateLinkingProvider()
    result = learning.teach_pet(
        "El avión puede volar",
        language="es",
        provider=provider,
    )
    assert result.outcome == learning.TeachOutcome.DUPLICATE, result
    assert provider.seen_candidates
    assert str(existing.id) in {candidate.id for candidate in provider.seen_candidates}
    # candidate_id enlazado al concepto existente: no se crea otro avión.
    assert Concept.objects.filter(canonical_key__icontains="aircraft").count() == 0
    assert Concept.objects.filter(canonical_key="airplane").count() == 1
    assert existing.aliases.filter(language="es", normalized_term="aeronave").exists()
    assert (
        KnowledgeClaim.objects.filter(
            subject_concept=existing,
            relation="can",
            object_concept__canonical_key="fly",
        ).count()
        == 1
    )
