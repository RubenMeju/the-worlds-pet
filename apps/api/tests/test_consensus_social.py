"""Consenso social: apoyo, tendencia, promoción con guardas y anti-manipulación."""

from datetime import timedelta

import pytest
from django.test import override_settings
from django.utils import timezone

from accounts.models import User
from worldpet import consensus, learning, retrieval, services
from worldpet.evaluation.runner import canned_provider
from worldpet.models import (
    ClaimSource,
    ClaimSupportSnapshot,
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


def _user(index):
    return User.objects.create_user(
        email=f"user{index}@example.com", password="x" * 12, email_verified_at=timezone.now()
    )


def _concept(key, term, category=None):
    concept = Concept.objects.create(canonical_key=key, category=category)
    ConceptAlias.objects.create(
        concept=concept,
        language="es",
        term=term,
        normalized_term=normalized_term(term),
    )
    return concept


def _add_support(claim, users, times, texts=None):
    for index, (user, when) in enumerate(zip(users, times)):
        text = (
            texts[index]
            if texts
            else f"enseñanza {index} {claim.object_value or claim.object_concept_id}"
        )
        contribution = Contribution.objects.create(
            submitted_by=user,
            actor_type="user",
            language="es",
            contribution_type="teaching",
            status="accepted",
            original_text=text,
        )
        Contribution.objects.filter(pk=contribution.pk).update(created_at=when)
        ClaimSource.objects.create(claim=claim, contribution=contribution, modality="asserted")


def _claim(
    subject,
    relation,
    *,
    obj=None,
    value=None,
    status="accepted",
    qualifiers=None,
    polarity="affirm",
    claim_type="fact",
):
    return KnowledgeClaim.objects.create(
        subject_concept=subject,
        relation=relation,
        object_concept=obj,
        object_value=value,
        value_language="es" if value is not None else None,
        claim_type=claim_type,
        status=status,
        qualifiers=qualifiers or {},
        polarity=polarity,
    )


def test_sky_consensus_promotes_majority_and_tendency_is_shown(pet):
    sky = _concept("sky", "cielo")
    blue = _concept("blue", "azul")
    green = _concept("green", "verde")
    red = _concept("red", "rojo")
    now = timezone.now()
    users = [_user(i) for i in range(12)]
    blue_claim = _claim(sky, "has_property", obj=blue, status="disputed")
    _add_support(
        blue_claim,
        users,
        [now - timedelta(days=(i % 10)) for i in range(12)],
    )
    green_claim = _claim(sky, "has_property", obj=green, status="disputed")
    _add_support(green_claim, [_user(100)], [now])
    red_claim = _claim(
        sky, "has_property", obj=red, status="accepted", qualifiers={"momento": "atardecer"}
    )
    _add_support(red_claim, [_user(101)], [now])

    changed = consensus.consolidate_group(sky.id, "has_property", "fact", {})
    blue_claim.refresh_from_db()
    green_claim.refresh_from_db()
    assert blue_claim.status == "accepted"
    assert green_claim.status == "disputed"
    assert any(claim.id == blue_claim.id for claim in changed)

    answer = retrieval.answer_question("¿De qué color es el cielo?", language="es", provider=None)
    assert answer.status is retrieval.KnowledgeStatus.DISPUTED
    assert "mayoría" in answer.pet_text
    assert "azul" in answer.pet_text
    assert "verde" in answer.pet_text


def test_coordinated_burst_does_not_promote_and_blue_wins(pet):
    sky = _concept("sky", "cielo")
    blue = _concept("blue", "azul")
    green = _concept("green", "verde")
    now = timezone.now()
    blue_claim = _claim(sky, "has_property", obj=blue, status="disputed")
    _add_support(
        blue_claim,
        [_user(i) for i in range(12)],
        [now - timedelta(days=(i % 10)) for i in range(12)],
    )
    green_claim = _claim(sky, "has_property", obj=green, status="disputed")
    burst_users = [_user(200 + i) for i in range(20)]
    _add_support(
        green_claim,
        burst_users,
        [now - timedelta(minutes=i) for i in range(20)],
        texts=["el cielo es verde"] * 20,
    )
    support = consensus.support_for_claims([blue_claim, green_claim])
    assert support[green_claim.id].clean_users == 0
    assert support[green_claim.id].cluster_users == 20

    consensus.consolidate_group(sky.id, "has_property", "fact", {})
    blue_claim.refresh_from_db()
    green_claim.refresh_from_db()
    assert blue_claim.status == "accepted"
    assert green_claim.status == "disputed"


def test_same_user_counts_by_latest_stance_only(pet):
    sky = _concept("sky", "cielo")
    blue = _concept("blue", "azul")
    green = _concept("green", "verde")
    now = timezone.now()
    user = _user(1)
    blue_claim = _claim(sky, "has_property", obj=blue, status="disputed")
    green_claim = _claim(sky, "has_property", obj=green, status="disputed")
    _add_support(blue_claim, [user], [now - timedelta(days=10)])
    _add_support(green_claim, [user], [now - timedelta(days=1)])
    support = consensus.support_for_claims([blue_claim, green_claim])
    assert support[blue_claim.id].clean_users == 0
    assert support[green_claim.id].clean_users == 1


@override_settings(CONSENSUS_CORE_DEGREE=2, CONSENSUS_CORE_EXTRA_USERS=5)
def test_core_concept_requires_extra_support(pet):
    animal = _concept("animal", "animal")
    dog = _concept("dog", "perro")
    cat = _concept("cat", "gato")
    bird = _concept("bird", "pájaro")
    for index, concept in enumerate((dog, cat, bird)):
        c = _claim(concept, "instance_of", obj=animal, status="disputed")
        _add_support(c, [_user(300 + index)], [timezone.now()])
    # Grado del concepto animal ya >= 2 (tres instance_of entrantes).
    candidate = _claim(
        animal, "has_property", obj=_concept("mammal", "mamífero"), status="disputed"
    )
    now = timezone.now()
    _add_support(
        candidate,
        [_user(10 + i) for i in range(10)],
        [now - timedelta(days=(i % 10)) for i in range(10)],
    )
    consensus.consolidate_group(animal.id, "has_property", "fact", {})
    candidate.refresh_from_db()
    assert candidate.status == "disputed"


def test_preferences_never_enter_consensus(pet):
    pizza = _concept("pizza", "pizza")
    best = _concept("best", "mejor")
    now = timezone.now()
    pref = _claim(pizza, "has_property", obj=best, status="accepted", claim_type="preference")
    _add_support(
        pref,
        [_user(i) for i in range(20)],
        [now - timedelta(days=(i % 10)) for i in range(20)],
    )
    support = consensus.support_for_claims([pref])
    assert support == {}
    assert consensus.consolidate_group(pizza.id, "has_property", "preference", {}) == []


def test_multivalued_affirm_vs_deny_same_object_competes(pet):
    dog = _concept("dog", "perro")
    fly = _concept("fly", "volar")
    now = timezone.now()
    affirm = _claim(dog, "can", obj=fly, status="disputed", polarity="affirm")
    deny = _claim(dog, "can", obj=fly, status="disputed", polarity="deny")
    _add_support(
        deny,
        [_user(i) for i in range(10)],
        [now - timedelta(days=(i % 10)) for i in range(10)],
    )
    _add_support(affirm, [_user(50)], [now])
    consensus.consolidate_group(dog.id, "can", "fact", {})
    deny.refresh_from_db()
    affirm.refresh_from_db()
    assert deny.status == "accepted"
    assert affirm.status == "disputed"


def test_claim_evidence_must_be_literal_quote(pet):
    payload = {
        "scope": "global",
        "language": "es",
        "concepts": [
            {"ref": "octopus", "concept": "octopus", "aliases": {"es": "pulpo"}},
            {"ref": "heart", "concept": "heart", "aliases": {"es": "corazón"}},
        ],
        "claims": [
            {
                "subject_ref": "octopus",
                "relation": "has_part",
                "object_ref": "heart",
                "claim_type": "fact",
                "evidence": "frase inventada que no está",
            }
        ],
        "confidence_hint": 0.9,
    }
    rejected = learning.teach_pet(
        "Los pulpos tienen tres corazones", language="es", provider=canned_provider([payload])
    )
    assert rejected.outcome is learning.TeachOutcome.PENDING_REVIEW
    assert rejected.reason == "evidence_mismatch"

    good_payload = dict(payload)
    good_payload["claims"] = [
        dict(payload["claims"][0], evidence="Los pulpos tienen tres corazones")
    ]
    accepted = learning.teach_pet(
        "Los pulpos tienen tres corazones", language="es", provider=canned_provider([good_payload])
    )
    assert accepted.outcome is learning.TeachOutcome.ACCEPTED


def test_unknown_context_cannot_promote_by_consensus(pet):
    sky = _concept("sky", "cielo")
    green = _concept("green", "verde")
    now = timezone.now()
    claim = _claim(
        sky,
        "has_property",
        obj=green,
        status="disputed",
        qualifiers={"clave inventada": "lo que sea"},
    )
    _add_support(
        claim,
        [_user(i) for i in range(15)],
        [now - timedelta(days=(i % 10)) for i in range(15)],
    )
    consensus.consolidate_group(sky.id, "has_property", "fact", {"clave inventada": "lo que sea"})
    claim.refresh_from_db()
    assert claim.status == "disputed"


def test_howto_question_recovers_second_hop_solution_knowledge(pet):
    tomato = _concept("tomato-plant", "tomatera")
    greenhouse = _concept("greenhouse", "invernadero")
    cold = _concept("cold", "frío")
    plant = _concept("plant", "planta")
    _claim(tomato, "instance_of", obj=plant)
    _claim(tomato, "located_in", obj=greenhouse)
    _claim(greenhouse, "related_to", obj=cold, qualifiers={"action": "protect"})

    result = retrieval.retrieve_knowledge("¿Cómo protejo mis tomateras?", language="es")
    assert result.status is retrieval.KnowledgeStatus.KNOWN
    assert any(
        item.claim is not None
        and item.claim.subject_concept_id == greenhouse.id
        and item.claim.object_concept_id == cold.id
        for item in result.claims
    )


def test_reliability_weight_is_bounded_and_rewards_accepted_history(pet):
    now = timezone.now()
    sky = _concept("sky", "cielo")
    blue = _concept("blue", "azul")
    good_user = _user(500)
    new_user = _user(501)
    # Historial de good_user: un claim aceptado previo.
    other = _concept("other", "otra")
    other_claim = _claim(other, "has_property", value="x", status="accepted")
    _add_support(other_claim, [good_user], [now - timedelta(days=20)])
    blue_claim = _claim(sky, "has_property", obj=blue, status="disputed")
    _add_support(blue_claim, [good_user, new_user], [now - timedelta(days=2), now])
    support = consensus.support_for_claims([blue_claim])[blue_claim.id]
    assert support.clean_users == 2
    # good_user: 1 aceptado + 1 disputado (0.65); new_user: 0.3; total ≈ 0.95.
    assert support.weighted_clean_users == pytest.approx(0.95, abs=0.05)
    assert support.weighted_clean_users > support.clean_users * 0.3


def test_support_snapshots_command_creates_rows(pet):
    from django.core.management import call_command

    sky = _concept("sky", "cielo")
    blue = _concept("blue", "azul")
    green = _concept("green", "verde")
    now = timezone.now()
    blue_claim = _claim(sky, "has_property", obj=blue, status="disputed")
    _add_support(
        blue_claim,
        [_user(i) for i in range(12)],
        [now - timedelta(days=(i % 10)) for i in range(12)],
    )
    green_claim = _claim(sky, "has_property", obj=green, status="disputed")
    _add_support(green_claim, [_user(600)], [now])
    call_command("refresh_support_snapshots", stdout=open("/dev/null", "w"))
    blue_snap = ClaimSupportSnapshot.objects.get(claim=blue_claim)
    green_snap = ClaimSupportSnapshot.objects.get(claim=green_claim)
    assert blue_snap.clean_users == 12
    assert green_snap.clean_users == 1
    assert blue_snap.share > 0.9


def test_explicit_change_closes_old_value_and_keeps_history(pet):
    president = _concept("president", "presidente")
    old = _claim(president, "has_property", value="A", status="accepted")
    same_user = _user(1)
    _add_support(old, [same_user], [timezone.now() - timedelta(days=30)])
    payload = {
        "scope": "global",
        "language": "es",
        "concepts": [{"ref": "president", "concept": "president", "aliases": {"es": "presidente"}}],
        "claims": [
            {
                "subject_ref": "president",
                "relation": "has_property",
                "object_value": "B",
                "value_language": "es",
                "claim_type": "fact",
            }
        ],
        "confidence_hint": 0.9,
    }
    result = learning.teach_pet(
        "Ahora el presidente es B",
        language="es",
        provider=canned_provider([payload]),
        submitted_by=same_user,
    )
    assert result.outcome is learning.TeachOutcome.ACCEPTED
    old.refresh_from_db()
    assert old.valid_to is not None
    active = KnowledgeClaim.objects.filter(
        subject_concept=president, relation="has_property", valid_to__isnull=True
    )
    assert active.count() == 1
    assert active.first().object_value == "B"

    answer = retrieval.answer_question("¿Quién es el presidente?", language="es", provider=None)
    assert answer.status is retrieval.KnowledgeStatus.KNOWN
    assert "B" in answer.pet_text
    assert "A" not in answer.pet_text


def test_other_account_cannot_supersede_global_fact_with_change_cue(pet):
    president = _concept("president", "presidente")
    old = _claim(president, "has_property", value="A", status="accepted")
    original = _user(1)
    _add_support(old, [original], [timezone.now() - timedelta(days=30)])
    payload = {
        "scope": "global",
        "language": "es",
        "concepts": [{"ref": "president", "concept": "president", "aliases": {"es": "presidente"}}],
        "claims": [
            {
                "subject_ref": "president",
                "relation": "has_property",
                "object_value": "B",
                "value_language": "es",
                "claim_type": "fact",
            }
        ],
        "confidence_hint": 0.9,
    }
    result = learning.teach_pet(
        "Ahora el presidente es B",
        language="es",
        provider=canned_provider([payload]),
        submitted_by=_user(2),
    )
    assert result.outcome is learning.TeachOutcome.DISPUTED
    old.refresh_from_db()
    assert old.valid_to is None
    active = KnowledgeClaim.objects.filter(
        subject_concept=president, relation="has_property", valid_to__isnull=True
    )
    assert active.count() == 2


def test_evidence_present_but_unrelated_is_rejected(pet):
    payload = {
        "scope": "global",
        "language": "es",
        "concepts": [
            {"ref": "octopus", "concept": "octopus", "aliases": {"es": "pulpo"}},
            {"ref": "heart", "concept": "heart", "aliases": {"es": "corazón"}},
        ],
        "claims": [
            {
                "subject_ref": "octopus",
                "relation": "has_part",
                "object_value": "corazón",
                "value_language": "es",
                "claim_type": "fact",
                "evidence": "Los pulpos viven en el mar",
            }
        ],
        "confidence_hint": 0.9,
    }
    result = learning.teach_pet(
        "Los pulpos tienen tres corazones",
        language="es",
        provider=canned_provider([payload]),
    )
    assert result.outcome is learning.TeachOutcome.PENDING_REVIEW
    assert result.reason == "evidence_mismatch"


def test_coverage_gaps_detects_numbers_and_negation():
    from worldpet.ai import ClaimProposal
    from worldpet.learning import coverage_gaps

    positive = [
        ClaimProposal(relation="has_part", object_value="corazón", evidence="tiene corazón")
    ]
    gaps = coverage_gaps("Los pulpos tienen 3 corazones y no viven en tierra", positive)
    assert "number:3" in gaps
    assert "negation" in gaps

    covered = [
        ClaimProposal(relation="has_part", object_value="3", evidence="tienen 3 corazones"),
        ClaimProposal(
            relation="lives_in",
            object_value="tierra",
            evidence="no viven en tierra",
            polarity="deny",
        ),
    ]
    assert coverage_gaps("Los pulpos tienen 3 corazones y no viven en tierra", covered) == []
