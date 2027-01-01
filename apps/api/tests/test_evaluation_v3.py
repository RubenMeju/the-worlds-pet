"""Fase 0: banco de evaluación, métricas y línea base canned."""

import pytest

from worldpet import retrieval, services
from worldpet.evaluation.learning_cases import LEARNING_CASES
from worldpet.evaluation.learning_runner import run_learning_evaluation
from worldpet.evaluation.metrics import meets_learning_slo
from worldpet.evaluation.reasoning_cases import REASONING_CASES
from worldpet.evaluation.reasoning_runner import run_reasoning_evaluation

pytestmark = pytest.mark.django_db


@pytest.fixture
def pet():
    return services.initialize_pet()[0]


def test_learning_corpus_has_dev_and_test_and_expected_claims():
    assert len(LEARNING_CASES) >= 120
    splits = {case.split for case in LEARNING_CASES}
    assert splits == {"dev", "test"}
    languages = {case.language for case in LEARNING_CASES}
    assert languages == {"es", "en"}
    for case in LEARNING_CASES:
        assert case.expected_claims, case.id


def test_reasoning_corpus_has_core_categories():
    assert len(REASONING_CASES) >= 80
    categories = {case.category for case in REASONING_CASES}
    assert {"inherit", "exception", "reverse", "enumeration", "quantity", "howto"} <= categories


def test_learning_canned_baseline_passes_postprocessing(pet):
    report = run_learning_evaluation(provider_mode="canned", split="test")
    metrics = report["metrics"]
    assert metrics["cases"] > 0
    assert metrics["precision"] >= 0.95
    assert metrics["evidence_valid_rate"] == 1.0
    slo = meets_learning_slo(metrics)
    assert all(slo.values()), slo


def test_reasoning_canned_baseline_meets_slo(pet):
    report = run_reasoning_evaluation()
    metrics = report["metrics"]
    assert metrics["cases"] > 0
    assert metrics["accuracy"] >= 0.85, [
        (case["id"], case["missing"], case["answer"])
        for case in report["cases"]
        if not case["passed"]
    ]


def test_question_type_classification_covers_core_types():
    assert retrieval.classify_question("¿Qué es un avión?") == "definition"
    assert retrieval.classify_question("¿Cuántos corazones tiene un pulpo?") == "quantity"
    assert retrieval.classify_question("¿Qué vehículos conoces?") == "enumeration"
    assert retrieval.classify_question("¿Por qué los peces viven en el agua?") == "why"
    assert retrieval.classify_question("¿Cómo protejo mis tomateras?") == "howto"
    assert (
        retrieval.classify_question("¿Qué diferencia hay entre un coche y una moto?")
        == "comparison"
    )
    assert retrieval.classify_question("¿Puede volar un pingüino?") == "yes_no"
    assert retrieval.classify_question("What is a kite?") == "definition"


def test_derived_answer_explains_premise_chain(pet):
    from worldpet.models import Concept, ConceptAlias, KnowledgeClaim

    def concept(key, term):
        item = Concept.objects.create(canonical_key=key)
        ConceptAlias.objects.create(concept=item, language="es", term=term, normalized_term=term)
        return item

    perro = concept("perro", "perro")
    animal = concept("animal", "animal")
    volar = concept("volar", "volar")
    KnowledgeClaim.objects.create(
        subject_concept=perro,
        relation="instance_of",
        object_concept=animal,
        claim_type="fact",
        status="accepted",
        confidence=0.55,
        source_count=1,
    )
    KnowledgeClaim.objects.create(
        subject_concept=animal,
        relation="can",
        object_concept=volar,
        claim_type="fact",
        status="accepted",
        confidence=0.55,
        source_count=1,
    )
    answer = retrieval.answer_question("¿Puede volar un perro?", language="es", provider=None)
    assert "puede volar" in answer.pet_text
    assert "porque" in answer.pet_text
    assert "animal" in answer.pet_text
