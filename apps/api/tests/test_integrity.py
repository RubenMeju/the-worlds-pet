"""AUD-06/AUD-09: la integridad de memoria/comprobaciones vive en PostgreSQL,
no solo en validaciones Python (regresión del hallazgo de auditoría)."""

import pytest
from django.db import IntegrityError, transaction

from worldpet.models import (
    AiInvocation,
    Concept,
    ConceptAlias,
    Contribution,
    KnowledgeClaim,
)

pytestmark = pytest.mark.django_db


def _must_fail_creating(model, **kwargs):
    with transaction.atomic():
        with pytest.raises(IntegrityError):
            model.objects.create(**kwargs)


def test_confidence_fuera_de_rango_es_rechazada_en_bd():
    _must_fail_creating(Concept, canonical_key="bad-conf", confidence=7.5)
    _must_fail_creating(Concept, canonical_key="bad-conf2", confidence=-0.1)
    Concept.objects.create(canonical_key="ok-conf", confidence=0.0)
    Concept.objects.create(canonical_key="ok-conf2", confidence=1.0)


def test_valores_enumerados_invalidos_son_rechazados_en_bd():
    _must_fail_creating(
        Concept, canonical_key="bad-status", validation_status="inventado"
    )
    concept = Concept.objects.create(canonical_key="c")
    _must_fail_creating(
        ConceptAlias,
        concept=concept,
        language="es",
        term="x",
        normalized_term="x",
        origin="origen-raro",
    )
    _must_fail_creating(
        KnowledgeClaim,
        subject_concept=concept,
        relation="has",
        object_value="tres corazones",
        value_language="es",
        claim_type="inventado",
    )
    _must_fail_creating(
        KnowledgeClaim,
        subject_concept=concept,
        relation="has",
        object_value="tres corazones",
        value_language="es",
        status="propuesto-x",
    )
    valid = KnowledgeClaim.objects.create(
        subject_concept=concept,
        relation="has",
        object_value="tres corazones",
        value_language="es",
        claim_type="fact",
        status="accepted",
        confidence=1.0,
    )
    assert valid.pk is not None


def test_alias_confidence_y_claim_source_count():
    concept = Concept.objects.create(canonical_key="c2")
    _must_fail_creating(
        ConceptAlias,
        concept=concept,
        language="es",
        term="pulpo",
        normalized_term="pulpo",
        confidence=2.0,
    )
    _must_fail_creating(
        KnowledgeClaim,
        subject_concept=concept,
        relation="has",
        object_value="x",
        source_count=-1,
    )


def test_aud09_teaching_exige_texto_original():
    _must_fail_creating(
        Contribution,
        language="es",
        contribution_type="teaching",
        original_text=None,
    )
    _must_fail_creating(
        Contribution,
        language="es",
        contribution_type="teaching",
        original_text="",
    )
    ok = Contribution.objects.create(
        language="es",
        contribution_type="teaching",
        original_text="Los pulpos tienen tres corazones",
    )
    assert ok.original_text.startswith("Los pulpos")
    # Otros tipos (pregunta/cuidado) no exigen texto: no se conservan (§7).
    question = Contribution.objects.create(
        language="es", contribution_type="question", original_text=None
    )
    assert question.original_text is None


def test_ai_invocation_cost_kind_valido_y_coste_no_negativo():
    _must_fail_creating(
        AiInvocation,
        provider="mock",
        operation="extract_knowledge",
        status="ok",
        cost_kind="gratis-ish",
    )
    _must_fail_creating(
        AiInvocation,
        provider="mock",
        operation="extract_knowledge",
        status="ok",
        estimated_cost_usd=-1.0,
    )
    row = AiInvocation.objects.create(
        provider="mock",
        operation="extract_knowledge",
        status="ok",
        cost_kind="unknown",
        estimated_cost_usd=None,
    )
    assert row.cost_kind == "unknown"
