"""Fase 2: taxonomía, herencia, excepciones y razonador seguro."""

import pytest

from worldpet import learning, reasoning, retrieval, services
from worldpet.ai import KnowledgeProposal, MockAIProvider, PetResponse
from worldpet.models import Concept, ConceptAlias, KnowledgeClaim

pytestmark = pytest.mark.django_db


@pytest.fixture
def pet():
    return services.initialize_pet()[0]


def _concept(key, term=None, category=None):
    concept = Concept.objects.create(
        canonical_key=key, category=category, validation_status="accepted"
    )
    ConceptAlias.objects.create(
        concept=concept,
        language="es",
        term=term or key,
        normalized_term=(term or key).lower(),
    )
    return concept


def _claim(
    subject,
    relation,
    *,
    object_concept=None,
    object_value=None,
    polarity="affirm",
    quantifier="typical",
    confidence=0.55,
    epistemic_status="told",
    modality="asserted",
    status="accepted",
    qualifiers=None,
):
    return KnowledgeClaim.objects.create(
        subject_concept=subject,
        relation=relation,
        object_concept=object_concept,
        object_value=object_value,
        value_language="es" if object_value is not None else None,
        claim_type="fact",
        status=status,
        epistemic_status=epistemic_status,
        modality=modality,
        quantifier=quantifier,
        confidence=confidence,
        source_count=1,
        qualifiers=qualifiers or {},
        polarity=polarity,
    )


def test_penguin_exception_overrides_typical_bird_rule_without_dispute(pet):
    animal = _concept("animal", "animal")
    bird = _concept("bird", "ave")
    penguin = _concept("penguin", "pingüino")
    fly = _concept("fly", "volar", "action")

    _claim(bird, "subclass_of", object_concept=animal, quantifier="typical")
    _claim(penguin, "instance_of", object_concept=bird, quantifier="instance")
    _claim(bird, "can", object_concept=fly, polarity="affirm", quantifier="typical", confidence=0.6)
    exception = _claim(
        penguin, "can", object_concept=fly, polarity="deny", quantifier="typical", confidence=0.9
    )

    result = reasoning.infer_for_concepts([penguin.id])
    inherited_can = [f for f in result.derived if f.relation == "can"]
    assert inherited_can == []
    assert not result.conflicts
    assert exception.status == "accepted"
    assert exception.epistemic_status == "told"

    # Consulta real: el claim directo de excepción responde sin contradecir.
    answer = retrieval.answer_question(
        "¿Puede volar un pingüino?", language="es", provider=None
    )
    assert "pingüino" in answer.pet_text.lower()
    assert "no puede volar" in answer.pet_text.lower()


def test_instance_inherits_typical_property_from_class(pet):
    bird = _concept("bird", "ave")
    canary = _concept("canary", "canario")
    fly = _concept("fly", "volar", "action")
    _claim(canary, "instance_of", object_concept=bird, quantifier="instance")
    rule = _claim(bird, "can", object_concept=fly, quantifier="typical", confidence=0.6)

    result = reasoning.infer_for_concepts([canary.id])
    derived = next(f for f in result.derived if f.relation == "can")
    assert derived.object_concept_id == fly.id
    assert derived.polarity == "affirm"
    assert derived.quantifier == "typical"
    assert derived.rule_id == "R2_instance_inheritance"
    assert derived.confidence == pytest.approx(0.55)  # mínimo de premisas
    assert any(premise.id == rule.id for premise in derived.premises)

    retrieval_result = retrieval.retrieve_knowledge(
        "¿Puede volar un canario?", language="es"
    )
    assert retrieval_result.status is retrieval.KnowledgeStatus.KNOWN
    assert any(item.derived and item.derived.relation == "can" for item in retrieval_result.claims)
    fallback = retrieval.answer_question(
        "¿Puede volar un canario?", language="es", provider=None
    )
    assert "canario" in fallback.pet_text.lower()
    assert "volar" in fallback.pet_text.lower()


def test_subclass_transitivity_and_depth_limit(pet):
    a = _concept("a")
    b = _concept("b")
    c = _concept("c")
    d = _concept("d")
    e = _concept("e")
    _claim(a, "subclass_of", object_concept=b, quantifier="universal")
    _claim(b, "subclass_of", object_concept=c, quantifier="universal")
    _claim(c, "subclass_of", object_concept=d, quantifier="universal")
    _claim(d, "subclass_of", object_concept=e, quantifier="universal")

    result = reasoning.infer_for_concepts([a.id])
    subclass_targets = {
        fact.object_concept_id: fact
        for fact in result.derived
        if fact.relation == "subclass_of"
    }
    assert c.id in subclass_targets
    assert d.id in subclass_targets
    assert e.id not in subclass_targets  # 4 saltos > INFERENCE_MAX_DEPTH
    deepest = subclass_targets[d.id]
    assert deepest.rule_id == "R1_class_transitivity"
    assert len(deepest.premises) == 3
    assert deepest.quantifier == "universal"


def test_inference_ignores_reported_disputed_retracted_and_legacy_is_a(pet):
    bird = _concept("bird", "ave")
    canary = _concept("canary", "canario")
    fly = _concept("fly", "volar")
    wing = _concept("wing", "ala")
    _claim(canary, "instance_of", object_concept=bird)
    _claim(canary, "is_a", object_concept=bird)  # legado: no debe heredar
    _claim(bird, "can", object_concept=fly, modality="reported", status="accepted")
    _claim(
        bird,
        "has_part",
        object_concept=wing,
        epistemic_status="disputed",
        status="disputed",
    )

    result = reasoning.infer_for_concepts([canary.id])
    assert not any(f.relation in {"can", "has_part"} for f in result.derived)


def test_multiple_inheritance_conflict_returns_doubt_not_guess(pet):
    child = _concept("mule", "mula")
    parent_a = _concept("parent-a")
    parent_b = _concept("parent-b")
    day = _concept("day", "día")
    night = _concept("night", "noche")
    _claim(child, "subclass_of", object_concept=parent_a)
    _claim(child, "subclass_of", object_concept=parent_b)
    _claim(parent_a, "has_property", object_concept=day)
    _claim(parent_b, "has_property", object_concept=night)

    result = reasoning.infer_for_concepts([child.id])
    assert not any(f.relation == "has_property" for f in result.derived)
    assert any(conflict.reason == "multiple_inheritance_conflict" for conflict in result.conflicts)
    retrieved = retrieval.retrieve_knowledge("¿Qué propiedad tiene una mula?", language="es")
    assert retrieved.status is retrieval.KnowledgeStatus.DISPUTED


def test_retraction_or_dispute_invalidates_derived_fact(pet):
    bird = _concept("bird", "ave")
    canary = _concept("canary", "canario")
    fly = _concept("fly", "volar")
    _claim(canary, "instance_of", object_concept=bird)
    rule = _claim(bird, "can", object_concept=fly)
    assert any(
        f.relation == "can" for f in reasoning.infer_for_concepts([canary.id]).derived
    )

    rule.epistemic_status = "retracted"
    rule.status = "rejected"
    rule.save(update_fields=["epistemic_status", "status", "updated_at"])
    assert not any(
        f.relation == "can" for f in reasoning.infer_for_concepts([canary.id]).derived
    )


def test_unknown_quantifier_and_context_are_respected(pet):
    bird = _concept("bird", "ave")
    canary = _concept("canary", "canario")
    fly = _concept("fly", "volar")
    _claim(canary, "instance_of", object_concept=bird)
    _claim(bird, "can", object_concept=fly, quantifier="unknown")
    assert not any(
        f.relation == "can" for f in reasoning.infer_for_concepts([canary.id]).derived
    )

    owl = _concept("owl", "búho")
    _claim(owl, "instance_of", object_concept=bird)
    _claim(
        bird,
        "can",
        object_concept=fly,
        quantifier="typical",
        qualifiers={"momento": "noche"},
    )
    derived = next(
        f for f in reasoning.infer_for_concepts([owl.id]).derived if f.relation == "can"
    )
    assert derived.qualifiers == {"momento": "noche"}


class _ProposalProvider(MockAIProvider):
    def __init__(self, proposal):
        super().__init__()
        self.proposal = proposal

    def extract_knowledge(self, *, text, language=None, candidates=None):
        return self.proposal


def test_cycle_in_subclass_is_rejected_before_persisting(pet):
    a = _concept("alpha", "alfa")
    b = _concept("beta", "beta")
    _claim(a, "subclass_of", object_concept=b)
    provider = _ProposalProvider(
        KnowledgeProposal(
            concepts=[
                {
                    "ref": "beta",
                    "concept": "beta",
                    "aliases": {"es": "beta"},
                    "candidate_id": str(b.id),
                },
                {
                    "ref": "alpha",
                    "concept": "alpha",
                    "aliases": {"es": "alfa"},
                    "candidate_id": str(a.id),
                },
            ],
            relation="subclass_of",
            subject_ref="beta",
            object_ref="alpha",
            language="es",
        )
    )
    result = learning.teach_pet("Beta es una subclase de alfa", language="es", provider=provider)
    assert result.outcome is learning.TeachOutcome.REJECTED
    assert result.reason == "taxonomy_cycle"
    assert (
        KnowledgeClaim.objects.filter(subject_concept=a, relation="subclass_of").count()
        == 1
    )
    assert not KnowledgeClaim.objects.filter(
        subject_concept=b, relation="subclass_of"
    ).exists()


def test_provider_receives_derived_inferred_claim_context(pet):
    bird = _concept("bird", "ave")
    canary = _concept("canary", "canario")
    fly = _concept("fly", "volar")
    _claim(canary, "instance_of", object_concept=bird)
    _claim(bird, "can", object_concept=fly)

    seen = {}

    class Recorder(MockAIProvider):
        def generate_pet_response(self, input):
            seen["input"] = input
            return PetResponse(text="Normalmente los canarios pueden volar.", used_claim_refs=["c1", "c2"])

    answer = retrieval.answer_question(
        "¿Puede volar un canario?", language="es", provider=Recorder()
    )
    assert answer.ai_used is True
    claims = seen["input"].memory_context.claims
    assert any(claim.epistemic_status == "inferred" and claim.relation == "can" for claim in claims)


def test_extraction_links_instance_and_subclass_end_to_end(pet):
    class Provider(MockAIProvider):
        def __init__(self, proposal):
            super().__init__()
            self.proposal = proposal

        def extract_knowledge(self, *, text, language=None, candidates=None):
            return self.proposal

    birds = KnowledgeProposal(
        concepts=[
            {"ref": "bird", "concept": "bird", "aliases": {"es": "ave"}},
            {"ref": "animal", "concept": "animal", "aliases": {"es": "animal"}},
        ],
        relation="subclass_of",
        subject_ref="bird",
        object_ref="animal",
        language="es",
        reply="¡Ah, las aves son animales!",
    )
    first = learning.teach_pet("Las aves son animales", language="es", provider=Provider(birds))
    assert first.outcome is learning.TeachOutcome.ACCEPTED
    bird_claim = KnowledgeClaim.objects.get(relation="subclass_of")
    assert bird_claim.subject_concept.canonical_key == "bird"
    assert bird_claim.object_concept.canonical_key == "animal"

    penguin = KnowledgeProposal(
        concepts=[
            {"ref": "penguin", "concept": "penguin", "aliases": {"es": "pingüino"}},
            {
                "ref": "bird",
                "concept": "bird",
                "aliases": {"es": "ave"},
                "candidate_id": str(bird_claim.object_concept_id),  # no usado: candidato distinto
            },
        ],
        relation="instance_of",
        subject_ref="penguin",
        object_ref="bird",
        language="es",
        reply="¡Ah, el pingüino es un ave!",
    )
    # El candidate_id debe apuntar al concepto existente 'bird' (no a animal).
    penguin.concepts[1].candidate_id = str(bird_claim.subject_concept_id)
    second = learning.teach_pet(
        "El pingüino es un ave", language="es", provider=Provider(penguin)
    )
    assert second.outcome is learning.TeachOutcome.ACCEPTED
    assert KnowledgeClaim.objects.filter(relation="instance_of").exists()
    # El pingüino hereda pertenencia a animal por instance_of + subclass_of.
    penguin_concept = Concept.objects.get(canonical_key="penguin")
    penguin_derived = reasoning.infer_for_concepts([penguin_concept.id])
    assert any(
        fact.relation == "instance_of"
        and fact.object_concept_id == bird_claim.object_concept_id
        for fact in penguin_derived.derived
    )
