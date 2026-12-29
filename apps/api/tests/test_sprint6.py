"""Sprint 6: fusión intra-propuesta y expansión segura de alias (simulado)."""

import pytest

from worldpet import learning, retrieval, services
from worldpet.evaluation.runner import canned_provider
from worldpet.models import Concept, ConceptAlias, KnowledgeClaim

pytestmark = pytest.mark.django_db


def _payload(concept, aliases, claims, language="es"):
    return {
        "concept": concept,
        "aliases": aliases,
        "language": language,
        "confidence_hint": 0.9,
        "claims": claims,
    }


def _fact(relation, **kw):
    claim = {"relation": relation, "claim_type": "fact"}
    claim.update(kw)
    return claim


@pytest.fixture
def pet():
    return services.initialize_pet()[0]


# 1. Doble representación en UNA extracción (el fallo real del Sprint 5-A)
def test_double_representation_fuses_to_single_claim(pet):
    payload = _payload(
        "octopus",
        {"es": "pulpos", "en": "octopus"},
        [
            _fact("has", object_concept="heart"),
            _fact("has_heart_count", object_value=3),
        ],
    )
    result = learning.teach_pet(
        "Los pulpos tienen tres corazones",
        language="es",
        provider=canned_provider([payload]),
    )
    assert result.outcome == learning.TeachOutcome.ACCEPTED
    claim = KnowledgeClaim.objects.get()
    assert claim.relation == "has_quantity_heart"
    assert claim.object_value == 3
    assert claim.status == "accepted"
    ask = retrieval.answer_question("¿Cuántos corazones tiene un pulpo?", language="es")
    assert ask.status == retrieval.KnowledgeStatus.KNOWN


# 2. Equivalencia en inglés dentro de una propuesta
def test_double_representation_fuses_in_english(pet):
    payload = _payload(
        "octopus",
        {"en": "octopus", "es": "pulpo"},
        [
            _fact("has", object_concept="heart"),
            _fact("has_count", object_value="three hearts", value_language="en"),
        ],
        language="en",
    )
    result = learning.teach_pet(
        "An octopus has three hearts",
        language="en",
        provider=canned_provider([payload]),
    )
    assert result.outcome == learning.TeachOutcome.ACCEPTED
    assert KnowledgeClaim.objects.count() == 1
    assert KnowledgeClaim.objects.get().object_value == "three hearts"


# 3. Formulaciones equivalentes fusionan sin duplicar dentro de la propuesta
def test_equivalent_formulations_merge_within_proposal(pet):
    payload = _payload(
        "octopus",
        {"es": "pulpos"},
        [
            _fact("has_number_of_hearts", object_value=3),
            _fact("tiene", object_value="tres corazones"),
        ],
    )
    learning.teach_pet(
        "Los pulpos tienen tres corazones",
        language="es",
        provider=canned_provider([payload]),
    )
    assert KnowledgeClaim.objects.count() == 1


# 4. Contradicción real entre fuentes sigue disputándose
def test_real_contradiction_not_hidden_by_fusion(pet):
    learning.teach_pet(
        "Los pulpos tienen tres corazones",
        language="es",
        provider=canned_provider(
            [
                _payload(
                    "octopus",
                    {"es": "pulpos"},
                    [_fact("has_number_of_hearts", object_value=3)],
                )
            ]
        ),
    )
    result = learning.teach_pet(
        "Los pulpos tienen dos corazones",
        language="es",
        provider=canned_provider(
            [
                _payload(
                    "octopus",
                    {"es": "pulpos"},
                    [_fact("has_two", object_concept="heart")],
                )
            ]
        ),
    )
    assert result.outcome == learning.TeachOutcome.DISPUTED
    assert KnowledgeClaim.objects.filter(status="disputed").count() == 2


# 5. Atributos diferentes no se fusionan
def test_different_attributes_coexist(pet):
    payload = _payload(
        "octopus",
        {"es": "pulpos"},
        [
            _fact("has_number_of_hearts", object_value=3),
            _fact("has", object_value="ocho patas"),
        ],
    )
    learning.teach_pet(
        "Los pulpos tienen tres corazones y ocho patas",
        language="es",
        provider=canned_provider([payload]),
    )
    relations = set(KnowledgeClaim.objects.values_list("relation", flat=True))
    assert relations == {"has_quantity_heart", "has_quantity_leg"}


# 6. Contextos diferentes no se fusionan ni se disputan
def test_different_contexts_coexist(pet):
    learning.teach_pet(
        "Los pulpos tienen tres corazones",
        language="es",
        provider=canned_provider(
            [
                _payload(
                    "octopus",
                    {"es": "pulpos"},
                    [_fact("has_number_of_hearts", object_value=3)],
                )
            ]
        ),
    )
    learning.teach_pet(
        "Los pulpos tienen dos corazones en época de reproducción",
        language="es",
        provider=canned_provider(
            [
                _payload(
                    "octopus",
                    {"es": "pulpos"},
                    [
                        _fact(
                            "has_number_of_hearts_during_reproduction_season",
                            object_value=2,
                        )
                    ],
                )
            ]
        ),
    )
    assert KnowledgeClaim.objects.filter(status="disputed").count() == 0
    assert KnowledgeClaim.objects.count() == 2


# 7. Conceptos distintos no se fusionan
def test_distinct_concepts_stay_separate(pet):
    learning.teach_pet(
        "Los pulpos tienen tres corazones",
        language="es",
        provider=canned_provider(
            [
                _payload(
                    "octopus",
                    {"es": "pulpos"},
                    [_fact("has_number_of_hearts", object_value=3)],
                )
            ]
        ),
    )
    learning.teach_pet(
        "Los gatos tienen cuatro patas",
        language="es",
        provider=canned_provider(
            [
                _payload(
                    "cat",
                    {"es": "gatos"},
                    [_fact("has_number_of_legs", object_value=4)],
                )
            ]
        ),
    )
    assert Concept.objects.filter(canonical_key__in=["octopus", "cat"]).count() == 2


# 8. Alias ES->EN seguro desde el lexicón controlado + por canonical_key
def test_spanish_teach_retrievable_in_english(pet):
    # La propuesta solo trae alias ES (sin en): el backend debe poder
    # responder en inglés igualmente (lexicón pulpo->octopus y/o canonical).
    payload = _payload(
        "octopus", {"es": "pulpos"}, [_fact("has_number_of_hearts", object_value=3)]
    )
    learning.teach_pet(
        "Los pulpos tienen tres corazones",
        language="es",
        provider=canned_provider([payload]),
    )
    result = retrieval.answer_question(
        "How many hearts does an octopus have?", language="en"
    )
    assert result.status == retrieval.KnowledgeStatus.KNOWN
    assert result.concept_term == "octopus"


def test_lexicon_cat_spanish_to_english(pet):
    payload = _payload(
        "cat", {"es": "gatos"}, [_fact("has_number_of_legs", object_value=4)]
    )
    learning.teach_pet(
        "Los gatos tienen cuatro patas",
        language="es",
        provider=canned_provider([payload]),
    )
    result = retrieval.answer_question("How many legs does a cat have?", language="en")
    assert result.status == retrieval.KnowledgeStatus.KNOWN


# 9. Homónimos: el lexicón no inventa y la ambigüedad se conserva
def test_homonyms_not_merged_by_alias_expansion(pet):
    for key in ("bank-river", "bank-money"):
        concept = Concept.objects.create(canonical_key=key)
        ConceptAlias.objects.create(
            concept=concept, language="en", term="bank", normalized_term="bank"
        )
    result = retrieval.answer_question("What is a bank?", language="en")
    assert result.status == retrieval.KnowledgeStatus.AMBIGUOUS
    assert result.candidate_count == 2


# 10. Sin traducción fiable en el lexicón: no se inventa alias EN
def test_no_reliable_translation_no_invented_alias(pet):
    payload = _payload(
        "ornitorrinco",
        {"es": "ornitorrincos"},
        [_fact("is", object_value="un mamífero")],
    )
    learning.teach_pet(
        "Los ornitorrincos son mamíferos",
        language="es",
        provider=canned_provider([payload]),
    )
    concept = Concept.objects.get(canonical_key="ornitorrinco")
    assert not ConceptAlias.objects.filter(concept=concept, language="en").exists()
    # Y en español se sigue recuperando con normalidad.
    result = retrieval.answer_question("¿Qué es un ornitorrinco?", language="es")
    assert result.status == retrieval.KnowledgeStatus.KNOWN
