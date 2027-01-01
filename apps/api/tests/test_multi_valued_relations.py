"""Relaciones multivalor: varias piezas/objetos coexisten sin disputarse.

Caso real (31-dic-2026): enseñar «un coche tiene un motor, un volante,
un pedal de acelerador y un freno» dejaba los 4 claims `disputed` y
Meli respondía «versiones contradictorias» a todo sobre el coche,
incluidas las ruedas (que estaban `accepted`).
"""

from io import StringIO

import pytest
from django.core.management import call_command

from worldpet import consolidation, learning, retrieval, services
from worldpet.evaluation.runner import canned_provider
from worldpet.knowledge_semantics import is_multi_valued_relation, values_conflict
from worldpet.models import Concept, ConceptAlias, Contribution, KnowledgeClaim
from worldpet.textnorm import normalized_term

pytestmark = pytest.mark.django_db


@pytest.fixture
def pet():
    return services.initialize_pet()[0]


def _concept(ref, key, es, en=None):
    return {
        "ref": ref,
        "concept": key,
        "category": "thing",
        "aliases": {"es": es, **({"en": en} if en else {})},
    }


def _payload(concepts, claims):
    return {
        "scope": "global",
        "language": "es",
        "concepts": concepts,
        "confidence_hint": 0.9,
        "claims": claims,
    }


CAR_CONCEPT = _concept("car", "car", "coche", "car")


def _teach_car_parts(pet):
    learning.teach_pet(
        "los coches tienen 4 ruedas",
        language="es",
        provider=canned_provider(
            [
                _payload(
                    [CAR_CONCEPT, _concept("wheel", "wheel", "rueda", "wheel")],
                    [
                        {
                            "subject_ref": "car",
                            "relation": "has_quantity_wheel",
                            "object_value": 4,
                            "claim_type": "fact",
                        }
                    ],
                )
            ]
        ),
    )
    return learning.teach_pet(
        "un coche tiene un motor tiene un volante tiene un pedal de acelerador y un freno",
        language="es",
        provider=canned_provider(
            [
                _payload(
                    [
                        CAR_CONCEPT,
                        _concept("engine", "engine", "motor", "engine"),
                        _concept("steeringwheel", "steering-wheel", "volante", "steering wheel"),
                        _concept("accelerator", "accelerator-pedal", "pedal de acelerador"),
                        _concept("brake", "brake", "freno", "brake"),
                    ],
                    [
                        {
                            "subject_ref": "car",
                            "relation": "has_part",
                            "object_ref": ref,
                            "claim_type": "fact",
                        }
                        for ref in ("engine", "steeringwheel", "accelerator", "brake")
                    ],
                )
            ]
        ),
    )


# --- Semántica de relaciones ---------------------------------------------------


def test_multi_valued_classification_and_conflict_rule():
    assert is_multi_valued_relation("has_part")
    assert is_multi_valued_relation("uses")
    assert not is_multi_valued_relation("has_quantity_wheel")
    assert not is_multi_valued_relation("lives_in")
    # Multivalor: objetos distintos coexisten; mismo objeto negado, no.
    assert not values_conflict(
        "has_part",
        existing_object_key=("concept", 1),
        existing_polarity="affirm",
        new_object_key=("concept", 2),
        new_polarity="affirm",
    )
    assert values_conflict(
        "has_part",
        existing_object_key=("concept", 1),
        existing_polarity="affirm",
        new_object_key=("concept", 1),
        new_polarity="deny",
    )
    # Funcional: otro objeto ya contradice.
    assert values_conflict(
        "has_quantity_wheel",
        existing_object_key=("qty", 4.0),
        existing_polarity="affirm",
        new_object_key=("qty", 3.0),
        new_polarity="affirm",
    )
    # Relación desconocida: no autodisputa objetos distintos; solo
    # afirma/niega el mismo objeto («recibe luz» / «recibe agua»).
    assert is_multi_valued_relation("receiv")
    assert not values_conflict(
        "receiv",
        existing_object_key=("concept", 1),
        existing_polarity="affirm",
        new_object_key=("concept", 2),
        new_polarity="affirm",
    )
    assert values_conflict(
        "receiv",
        existing_object_key=("concept", 1),
        existing_polarity="affirm",
        new_object_key=("concept", 1),
        new_polarity="deny",
    )


# --- Enseñanza y respuesta del caso real ---------------------------------------


def test_car_parts_coexist_and_are_recalled(pet):
    result = _teach_car_parts(pet)
    assert result.outcome is learning.TeachOutcome.ACCEPTED
    assert KnowledgeClaim.objects.filter(status="disputed").count() == 0
    parts = set(
        KnowledgeClaim.objects.filter(relation="has_part").values_list(
            "object_concept__canonical_key", flat=True
        )
    )
    assert parts == {"engine", "steering-wheel", "accelerator-pedal", "brake"}

    wheels = retrieval.answer_question(
        "¿Cuántas ruedas tiene un coche?", language="es", provider=None
    )
    assert wheels.status is retrieval.KnowledgeStatus.KNOWN
    assert "4 ruedas" in wheels.pet_text

    listing = retrieval.answer_question("¿Qué tiene un coche?", language="es", provider=None)
    assert listing.status is retrieval.KnowledgeStatus.KNOWN
    for term in ("motor", "volante", "acelerador", "freno"):
        assert term in listing.pet_text


def test_car_questions_with_messy_typing_are_known(pet):
    _teach_car_parts(pet)
    # «coche¿» con la ¿ final pegada: antes el token no casaba con el alias.
    answer = retrieval.answer_question(
        "que es lo q sabes o te han contado sobre un coche¿", language="es", provider=None
    )
    assert answer.status is retrieval.KnowledgeStatus.KNOWN
    known = retrieval.answer_question("Sabes que es un coche.", language="es", provider=None)
    assert known.status is retrieval.KnowledgeStatus.KNOWN


def test_normalized_term_strips_inverted_marks():
    assert normalized_term("coche¿") == "coche"


def test_report_duplicate_claims_lists_qualifier_duplicates_read_only(pet):
    import io

    from django.core.management import call_command

    from worldpet.models import KnowledgeClaim

    car = Concept.objects.create(canonical_key="car")
    move = Concept.objects.create(canonical_key="move")
    for qualifiers in ({}, {"cause": "engine"}):
        KnowledgeClaim.objects.create(
            subject_concept=car,
            relation="can",
            object_concept=move,
            claim_type="fact",
            status="accepted",
            qualifiers=qualifiers,
        )
    before = KnowledgeClaim.objects.count()
    out = io.StringIO()
    call_command("report_duplicate_claims", stdout=out)
    text = out.getvalue()
    assert "duplicado:" in text
    assert "grupos=1" in text
    assert "claims_duplicados=2" in text
    assert KnowledgeClaim.objects.count() == before
    assert normalized_term("¿Coche?") == "coche"
    assert normalized_term("¡coche!") == "coche"


def test_uses_with_same_qualifier_coexist(pet):
    learning.teach_pet(
        "los aviones vuelan con motores y con alas",
        language="es",
        provider=canned_provider(
            [
                _payload(
                    [
                        _concept("airplane", "airplane", "avión", "airplane"),
                        _concept("engine", "engine", "motor", "engine"),
                        _concept("wing", "wing", "ala", "wing"),
                    ],
                    [
                        {
                            "subject_ref": "airplane",
                            "relation": "uses",
                            "object_ref": ref,
                            "qualifiers": {"activity": "volar"},
                            "claim_type": "fact",
                        }
                        for ref in ("engine", "wing")
                    ],
                )
            ]
        ),
    )
    assert KnowledgeClaim.objects.filter(status="disputed").count() == 0
    assert KnowledgeClaim.objects.filter(relation="uses").count() == 2


# --- Lo que SÍ debe seguir disputándose ----------------------------------------


def test_functional_quantity_contradiction_still_disputed(pet):
    for text, value in (
        ("Los pulpos tienen tres corazones", 3),
        ("Los pulpos tienen dos corazones", 2),
    ):
        learning.teach_pet(
            text,
            language="es",
            provider=canned_provider(
                [
                    _payload(
                        [_concept("octopus", "octopus", "pulpo", "octopus")],
                        [
                            {
                                "subject_ref": "octopus",
                                "relation": "has_number_of_hearts",
                                "object_value": value,
                                "claim_type": "fact",
                            }
                        ],
                    )
                ]
            ),
        )
    assert KnowledgeClaim.objects.filter(status="disputed").count() == 2
    answer = retrieval.answer_question(
        "¿Cuántos corazones tiene un pulpo?", language="es", provider=None
    )
    assert answer.status is retrieval.KnowledgeStatus.DISPUTED


def test_same_part_affirmed_and_denied_is_disputed(pet):
    for text, polarity in (
        ("un coche tiene un motor", "affirm"),
        ("un coche no tiene motor", "deny"),
    ):
        learning.teach_pet(
            text,
            language="es",
            provider=canned_provider(
                [
                    _payload(
                        [CAR_CONCEPT, _concept("engine", "engine", "motor", "engine")],
                        [
                            {
                                "subject_ref": "car",
                                "relation": "has_part",
                                "object_ref": "engine",
                                "polarity": polarity,
                                "claim_type": "fact",
                            }
                        ],
                    )
                ]
            ),
        )
    assert KnowledgeClaim.objects.filter(status="disputed").count() == 2
    answer = retrieval.answer_question("¿Qué tiene un coche?", language="es", provider=None)
    assert answer.status is retrieval.KnowledgeStatus.DISPUTED


def test_unrelated_dispute_does_not_block_specific_question(pet):
    _teach_car_parts(pet)
    for text, place in (
        ("los coches viven en el garaje", "el garaje"),
        ("los coches viven en la calle", "la calle"),
    ):
        learning.teach_pet(
            text,
            language="es",
            provider=canned_provider(
                [
                    _payload(
                        [CAR_CONCEPT],
                        [
                            {
                                "subject_ref": "car",
                                "relation": "lives_in",
                                "object_value": place,
                                "value_language": "es",
                                "claim_type": "fact",
                            }
                        ],
                    )
                ]
            ),
        )
    wheels = retrieval.answer_question(
        "¿Cuántas ruedas tiene un coche?", language="es", provider=None
    )
    assert wheels.status is retrieval.KnowledgeStatus.KNOWN
    assert "4 ruedas" in wheels.pet_text
    place = retrieval.answer_question("¿Dónde vive un coche?", language="es", provider=None)
    assert place.status is retrieval.KnowledgeStatus.DISPUTED


# --- Reparación de disputes falsos ya persistidos -------------------------------


def _seed_claim(
    subject,
    relation,
    *,
    object_concept=None,
    object_value=None,
    polarity="affirm",
    status="disputed",
):
    contribution = Contribution.objects.create(
        language="es",
        contribution_type="teaching",
        original_text="semilla de prueba",
        status="accepted",
    )
    claim = KnowledgeClaim.objects.create(
        subject_concept=subject,
        relation=relation,
        object_concept=object_concept,
        object_value=object_value,
        value_language="es" if object_concept is None else None,
        claim_type="fact",
        status=status,
        epistemic_status="disputed" if status == "disputed" else "told",
        polarity=polarity,
        confidence=0.55,
        source_count=1,
    )
    claim.sources.create(contribution=contribution)
    return claim


@pytest.fixture
def seeded_car():
    car = Concept.objects.create(
        canonical_key="car", category="thing", validation_status="accepted"
    )
    ConceptAlias.objects.create(concept=car, language="es", term="coche", normalized_term="coche")
    parts = {}
    for key, term in (("engine", "motor"), ("wing", "ala"), ("brake", "freno")):
        concept = Concept.objects.create(canonical_key=key, validation_status="accepted")
        ConceptAlias.objects.create(concept=concept, language="es", term=term, normalized_term=term)
        parts[key] = concept
    return car, parts


def test_repair_false_disputes_dry_run_and_apply(pet, seeded_car):
    car, parts = seeded_car
    engine_claim = _seed_claim(car, "has_part", object_concept=parts["engine"])
    wing_claim = _seed_claim(car, "has_part", object_concept=parts["wing"])
    brake_yes = _seed_claim(car, "has_part", object_concept=parts["brake"])
    brake_no = _seed_claim(car, "has_part", object_concept=parts["brake"], polarity="deny")
    hearts = _seed_claim(car, "has_quantity_wheel", object_value=4)

    out = StringIO()
    call_command("repair_false_disputes", "--dry-run", stdout=out)
    assert "reparables=2" in out.getvalue()
    engine_claim.refresh_from_db()
    assert engine_claim.status == "disputed"  # dry-run no guarda

    out = StringIO()
    call_command("repair_false_disputes", stdout=out)
    assert "reparados=2" in out.getvalue()
    for claim in (engine_claim, wing_claim):
        claim.refresh_from_db()
        assert claim.status == "accepted"
        assert claim.epistemic_status == "told"
    for claim in (brake_yes, brake_no, hearts):
        claim.refresh_from_db()
        assert claim.status == "disputed"  # disputa real / funcional: intacta

    # Idempotente: una segunda pasada no encuentra nada reparable.
    assert consolidation.find_false_disputes() == []
