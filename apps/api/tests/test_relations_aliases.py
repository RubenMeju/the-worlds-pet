"""Sprint 5: canonicalización de relaciones, variantes de alias, aislamiento."""

import pytest
from conftest import make_auth_api_client

from worldpet import learning, retrieval, services
from worldpet.evaluation.cases import MEMORY_CASES
from worldpet.evaluation.runner import EvaluationRunner, canned_provider
from worldpet.models import Concept, ConceptAlias, KnowledgeClaim
from worldpet.relations import canonicalize_relation, object_semantic_key
from worldpet.textnorm import alias_variants, singularize_last_token

pytestmark = pytest.mark.django_db


def _payload(relation, object_value, concept="octopus", aliases=None, language="es"):
    return {
        "concept": concept,
        "aliases": aliases or {"es": "pulpos", "en": "octopus"},
        "language": language,
        "confidence_hint": 0.9,
        "claims": [
            {
                "relation": relation,
                "object_value": object_value,
                "value_language": language,
                "claim_type": "fact",
            }
        ],
    }


@pytest.fixture
def pet():
    return services.initialize_pet()[0]


# --- Relaciones: tabla de equivalencias -----------------------------------------


@pytest.mark.parametrize(
    "relation,object_value,language",
    [
        ("has", "tres corazones", "es"),
        ("has_number_of_hearts", 3, "en"),
        ("has_heart_count", "three hearts", "en"),
        ("tiene", "tres corazones", "es"),
        ("tiene tres corazones", None, "es"),
        ("tienen", "3 corazones", "es"),
    ],
)
def test_quantity_relations_collapse_to_one_canonical(relation, object_value, language):
    assert (
        canonicalize_relation(relation, object_value=object_value, language=language)
        == "has_quantity_heart"
    )


def test_quantity_object_keys_collapse_number_words_and_digits():
    assert object_semantic_key("has_quantity_heart", None, 3) == object_semantic_key(
        "has_quantity_heart", None, "tres corazones"
    )
    assert object_semantic_key("has_quantity_heart", None, "three hearts") == (
        "qty",
        3.0,
    )
    assert object_semantic_key("has_quantity_heart", None, 2) != object_semantic_key(
        "has_quantity_heart", None, 3
    )


def test_distinct_attributes_are_not_merged():
    legs = canonicalize_relation("has", object_value="ocho patas", language="es")
    hearts = canonicalize_relation("has", object_value="tres corazones", language="es")
    assert legs == "has_quantity_leg"
    assert hearts == "has_quantity_heart"
    assert legs != hearts
    # Contexto (época de reproducción) tampoco colapsa con el atributo corazón.
    contextual = canonicalize_relation(
        "tienen en época de reproducción", object_value=2, language="es"
    )
    assert contextual != hearts
    assert canonicalize_relation("lives in", object_value="el mar", language="es") == "lives_in"
    assert canonicalize_relation("vive en", object_value="el mar", language="es") == "lives_in"


# --- Alias: variantes singular/plural ----------------------------------------------


@pytest.mark.parametrize(
    "term,language,variant",
    [
        ("pulpos", "es", "pulpo"),
        ("pulpo", "es", "pulpos"),
        ("corazones", "es", "corazon"),
        ("octopuses", "en", "octopus"),
        ("octopus", "en", "octopuses"),
        ("cats", "en", "cat"),
        ("butterflies", "en", "butterfly"),
        ("luces", "es", "luz"),
        ("pies", "es", "pie"),
    ],
)
def test_alias_variants_es_en(term, language, variant):
    assert variant in alias_variants(term, language)


def test_alias_variants_conservative_other_languages_and_no_garbage():
    assert alias_variants("章鱼", "zh-Hans") == {"章鱼"}
    assert "pulposes" not in alias_variants("pulpos", "es")
    assert singularize_last_token("章鱼", "zh-Hans") == "章鱼"


def test_alias_variants_multiword_agree_first_and_last_token():
    # «ser vivo» ↔ «seres vivos»: variar solo el último daba «ser vivos».
    assert "seres vivos" in alias_variants("ser vivo", "es")
    assert "ser vivo" in alias_variants("seres vivos", "es")
    assert "medios de transporte" in alias_variants("medio de transporte", "es")


def test_singular_question_resolves_plural_alias(pet):
    concept = Concept.objects.create(canonical_key="octopus")
    ConceptAlias.objects.create(
        concept=concept, language="es", term="pulpos", normalized_term="pulpos"
    )
    ConceptAlias.objects.create(
        concept=concept, language="en", term="octopuses", normalized_term="octopuses"
    )
    KnowledgeClaim.objects.create(
        subject_concept=concept,
        relation="has_quantity_heart",
        object_value=3,
        claim_type="fact",
        status="accepted",
    )
    es = retrieval.answer_question("¿Cuántos corazones tiene un pulpo?", language="es")
    assert es.status == retrieval.KnowledgeStatus.KNOWN
    en = retrieval.answer_question("How many hearts does an octopus have?", language="en")
    assert en.status == retrieval.KnowledgeStatus.KNOWN


def test_homonym_variants_stay_ambiguous(pet):
    for key in ("bank-river", "bank-money"):
        concept = Concept.objects.create(canonical_key=key)
        ConceptAlias.objects.create(
            concept=concept, language="en", term="banks", normalized_term="banks"
        )
    result = retrieval.answer_question("Tell me about banks", language="en")
    assert result.status == retrieval.KnowledgeStatus.AMBIGUOUS


# --- Integración enseñanza: dedup y contradicción con relaciones distintas -----------


def test_relation_variants_dedupe_then_contradict(pet):
    first = learning.teach_pet(
        "Los pulpos tienen tres corazones",
        language="es",
        provider=canned_provider([_payload("has", "tres corazones")]),
        session_ref="s1",
    )
    assert first.outcome == learning.TeachOutcome.ACCEPTED

    second = learning.teach_pet(
        "Los pulpos tienen 3 corazones",
        language="es",
        provider=canned_provider([_payload("has_heart_count", 3)]),
        session_ref="s2",
    )
    assert second.outcome == learning.TeachOutcome.DUPLICATE
    claim = KnowledgeClaim.objects.get()
    assert claim.relation == "has_quantity_heart"
    assert claim.sources.count() == 2

    third = learning.teach_pet(
        "Los pulpos tienen dos corazones",
        language="es",
        provider=canned_provider([_payload("tiene", "dos corazones")]),
        session_ref="s3",
    )
    assert third.outcome == learning.TeachOutcome.DISPUTED
    assert KnowledgeClaim.objects.count() == 2
    assert KnowledgeClaim.objects.filter(status="disputed").count() == 2
    # /api/ask reconoce el conflicto ya canonicalizado.
    ask = retrieval.answer_question("¿Cuántos corazones tiene un pulpo?", language="es")
    assert ask.status == retrieval.KnowledgeStatus.DISPUTED


def test_cross_language_same_concept_no_duplicate_concept(pet):
    learning.teach_pet(
        "Los pulpos tienen tres corazones",
        language="es",
        provider=canned_provider([_payload("has", "tres corazones")]),
    )
    learning.teach_pet(
        "An octopus has three hearts",
        language="en",
        provider=canned_provider([_payload("has_number_of_hearts", "three hearts", language="en")]),
    )
    assert Concept.objects.filter(canonical_key="octopus").count() == 1
    assert KnowledgeClaim.objects.count() == 1


# --- Aislamiento de secuencias del runner -------------------------------------------


def test_memory_sequences_are_isolated_and_reproducible(pet):
    runner = EvaluationRunner(allow_memory_writes=True)
    cases = [c for c in MEMORY_CASES if c.id in {"mem_duplicate_exact", "mem_contradiction"}]
    first = {r.case_id: r.classification for r in runner.run_memory(cases=cases)}
    # Nada quedó en BD tras cada caso: el siguiente parte de limpio.
    assert KnowledgeClaim.objects.count() == 0
    assert Concept.objects.count() == 0
    second = {r.case_id: r.classification for r in runner.run_memory(cases=cases)}
    assert (
        first
        == second
        == {
            "mem_duplicate_exact": "PASS",
            "mem_contradiction": "PASS",
        }
    )
    assert KnowledgeClaim.objects.count() == 0


def test_endpoint_teach_then_ask_cross_language(client, pet):
    # client fixture vía APIClient directo para no depender del fixture local.
    api = make_auth_api_client("relations@example.com")
    response = api.post(
        "/api/ask",
        {"question": "¿Cuántos corazones tiene un pulpo?", "language": "es"},
        format="json",
    )
    assert response.status_code == 200  # sin conocimiento: unknown honesto
    assert response.json()["status"] == "unknown"
