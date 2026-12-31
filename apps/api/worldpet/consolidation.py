"""Consolidación de memoria y revisión de creencias (Fase 5).

Recalcula la confianza y el estado epistémico de un claim a partir de sus
fuentes reales: identidades independientes, pesos decrecientes y detección de
ráfagas coordinadas. No decide verdad por votos y no llama a IA.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from django.conf import settings
from django.db import transaction

from .knowledge_semantics import is_multi_valued_relation
from .models import Contribution, KnowledgeClaim
from .relations import object_semantic_key, qualifiers_semantic_key

BURST_WINDOW_MINUTES = 30
BURST_MIN_SOURCES = 3
MAX_CONSOLIDATED_CONFIDENCE = 0.95
CONFIDENCE_STEP = 0.05
MAX_CORROBORATION_BONUS = 0.40
BURST_BONUS_FACTOR = 0.25
REPORTED_CONFIDENCE_CAP = 0.35
# Una aportación retirada/retirada de circulación no cuenta como fuente.
INACTIVE_CONTRIBUTION_STATUSES = frozenset({"withdrawn", "rejected"})


@dataclass(frozen=True)
class ClaimStanding:
    independent_sources: int
    total_sources: int
    suspicious_burst: bool
    confidence: float
    epistemic_status: str


def _source_identity(contribution) -> str:
    if contribution.submitted_by_id is not None:
        return f"user:{contribution.submitted_by_id}"
    if contribution.session_ref:
        return f"session:{contribution.session_ref}"
    return f"anonymous:{contribution.id}"


def _detect_burst(contributions, window_minutes: int, min_sources: int) -> bool:
    if len(contributions) < min_sources:
        return False
    timestamps = sorted(c.created_at for c in contributions if c.created_at is not None)
    if len(timestamps) < min_sources:
        return False
    window = timedelta(minutes=window_minutes)
    for index, start in enumerate(timestamps):
        count = 0
        for timestamp in timestamps[index:]:
            if timestamp - start <= window:
                count += 1
            else:
                break
        if count >= min_sources:
            return True
    return False


def compute_claim_standing(
    claim: KnowledgeClaim,
    *,
    initial_confidence: float | None = None,
    burst_window_minutes: int = BURST_WINDOW_MINUTES,
    burst_min_sources: int = BURST_MIN_SOURCES,
) -> ClaimStanding:
    all_sources = list(claim.sources.select_related("contribution").all())
    sources = [
        source
        for source in all_sources
        if source.contribution is not None
        and source.contribution.status not in INACTIVE_CONTRIBUTION_STATUSES
    ]
    identities: set[str] = set()
    contributions = []
    asserted_sources = [source for source in sources if source.modality == "asserted"]
    for source in asserted_sources:
        contribution = source.contribution
        identities.add(_source_identity(contribution))
        contributions.append(contribution)
    independent = len(identities)
    total = len(sources)
    suspicious = _detect_burst(contributions, burst_window_minutes, burst_min_sources)

    if not sources:
        return ClaimStanding(
            independent_sources=0,
            total_sources=0,
            suspicious_burst=False,
            confidence=float(claim.confidence),
            epistemic_status="retracted",
        )

    if claim.status in {"disputed", "rejected"} or claim.epistemic_status in {
        "disputed",
        "retracted",
    }:
        return ClaimStanding(
            independent_sources=independent,
            total_sources=total,
            suspicious_burst=suspicious,
            confidence=float(claim.confidence),
            epistemic_status=claim.epistemic_status,
        )

    if initial_confidence is None:
        initial_confidence = float(getattr(settings, "TEACH_INITIAL_CONFIDENCE", 0.55))
    base = float(initial_confidence)
    if claim.modality == "reported":
        base = min(base, REPORTED_CONFIDENCE_CAP)
        bonus = 0.0
        status = "told"
    else:
        bonus_sources = max(0, independent - 1)
        factor = BURST_BONUS_FACTOR if suspicious else 1.0
        bonus = min(
            MAX_CORROBORATION_BONUS,
            bonus_sources * CONFIDENCE_STEP * factor,
        )
        status = (
            "supported"
            if independent >= 2 and not suspicious and claim.modality == "asserted"
            else "told"
        )
    confidence = min(MAX_CONSOLIDATED_CONFIDENCE, max(0.0, base + bonus))
    return ClaimStanding(
        independent_sources=independent,
        total_sources=total,
        suspicious_burst=suspicious,
        confidence=round(confidence, 4),
        epistemic_status=status,
    )


def _active_source_count(claim: KnowledgeClaim) -> int:
    return sum(
        1
        for source in claim.sources.select_related("contribution").all()
        if source.contribution is not None
        and source.contribution.status not in INACTIVE_CONTRIBUTION_STATUSES
    )


def _claim_object_key(claim: KnowledgeClaim) -> tuple:
    return object_semantic_key(claim.relation, claim.object_concept_id, claim.object_value)


def find_false_disputes() -> list[KnowledgeClaim]:
    """Claims `disputed` en falso por ser de una relación multivalor.

    Antes de la corrección de `values_conflict`, enseñar varias piezas
    («un coche tiene motor, volante y freno») marcaba todo `disputed`
    por tener objetos distintos. Es reparable si en su grupo (mismo
    sujeto, relación, tipo y contexto) ningún claim afirma y niega el
    mismo objeto: sin polaridades opuestas sobre el mismo objeto, la
    enseñanza nunca fue contradictoria. No borra nada.
    """
    active = list(
        KnowledgeClaim.objects.filter(status__in=["accepted", "disputed"], modality="asserted")
        .select_related("subject_concept", "object_concept")
        .order_by("created_at")
    )
    groups: dict[tuple, list[KnowledgeClaim]] = {}
    for claim in active:
        if not is_multi_valued_relation(claim.relation):
            continue
        key = (
            claim.subject_concept_id,
            claim.relation,
            claim.claim_type,
            qualifiers_semantic_key(claim.qualifiers),
        )
        groups.setdefault(key, []).append(claim)
    repairable: list[KnowledgeClaim] = []
    for claim in active:
        if claim.status != "disputed" or not is_multi_valued_relation(claim.relation):
            continue
        key = (
            claim.subject_concept_id,
            claim.relation,
            claim.claim_type,
            qualifiers_semantic_key(claim.qualifiers),
        )
        object_key = _claim_object_key(claim)
        has_opposite_same_object = any(
            other.id != claim.id
            and other.polarity != claim.polarity
            and _claim_object_key(other) == object_key
            for other in groups.get(key, [])
        )
        if not has_opposite_same_object:
            repairable.append(claim)
    return repairable


def repair_false_disputes(*, save: bool = True) -> list[KnowledgeClaim]:
    """Revierte a `accepted` los disputes falsos multivalor (ver arriba).

    Con `save=False` solo calcula la lista (dry-run del comando). Al
    guardar, recalcula la confianza con `recompute_claim_standing` y, si
    una aportación quedó `disputed` solo por estos claims, la devuelve a
    `accepted` cuando ya no le queda ningún claim disputado.
    """
    repairable = find_false_disputes()
    if not save:
        return repairable
    repaired: list[KnowledgeClaim] = []
    with transaction.atomic():
        for claim in repairable:
            claim.status = "accepted"
            claim.epistemic_status = "told"
            claim.save(update_fields=["status", "epistemic_status", "updated_at"])
            recompute_claim_standing(claim)
            claim.refresh_from_db()
            repaired.append(claim)
        contribution_ids = {
            source.contribution_id for claim in repaired for source in claim.sources.all()
        }
        for contribution_id in contribution_ids:
            contribution = Contribution.objects.filter(
                pk=contribution_id, status="disputed"
            ).first()
            if contribution is None:
                continue
            still_disputed = KnowledgeClaim.objects.filter(
                sources__contribution_id=contribution_id, status="disputed"
            ).exists()
            if not still_disputed:
                contribution.status = "accepted"
                contribution.save(update_fields=["status"])
    return repaired


def recompute_claim_standing(claim: KnowledgeClaim, *, save: bool = True) -> ClaimStanding:
    standing = compute_claim_standing(claim)
    fields = []
    if standing.epistemic_status == "retracted":
        # Sin fuentes activas: el claim queda retirado y deja de responderse.
        if claim.status != "rejected":
            claim.status = "rejected"
            fields.append("status")
        if claim.epistemic_status != "retracted":
            claim.epistemic_status = "retracted"
            fields.append("epistemic_status")
    elif claim.status not in {"disputed", "rejected"} and claim.epistemic_status not in {
        "disputed",
        "retracted",
    }:
        if claim.confidence != standing.confidence:
            claim.confidence = standing.confidence
            fields.append("confidence")
        if claim.epistemic_status != standing.epistemic_status:
            claim.epistemic_status = standing.epistemic_status
            fields.append("epistemic_status")
    source_count = _active_source_count(claim)
    if claim.source_count != source_count:
        claim.source_count = source_count
        fields.append("source_count")
    if save and fields:
        fields.append("updated_at")
        claim.save(update_fields=fields)
    return standing
