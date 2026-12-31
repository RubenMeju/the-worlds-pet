"""Retirada de aportaciones por cuenta (v0.7, anti-trolls/abuso).

Un staff puede retirar todo lo que aportó una cuenta. Las aportaciones se
marcan `withdrawn` (no se borran: se conserva trazabilidad interna) y los
claims afectados se recalculan con las fuentes activas restantes:
- si quedan fuentes activas -> se recalcula confianza/estado;
- si no queda ninguna -> el claim pasa a `rejected`/`retracted`.
"""

from __future__ import annotations

from django.db import transaction

from . import consolidation
from .models import ClaimSource, Contribution, KnowledgeClaim


def _recompute_claims(claim_ids: set) -> tuple[int, int, int]:
    """Recalcula claims; devuelve (afectados, retirados, actualizados)."""
    affected = 0
    retracted = 0
    updated = 0
    for claim in KnowledgeClaim.objects.filter(id__in=claim_ids):
        affected += 1
        before = (claim.status, claim.epistemic_status, claim.confidence)
        consolidation.recompute_claim_standing(claim)
        claim.refresh_from_db()
        after = (claim.status, claim.epistemic_status, claim.confidence)
        if claim.epistemic_status == "retracted":
            if before[1] != "retracted" or before[0] != "rejected":
                retracted += 1
        elif before != after:
            updated += 1
    return affected, retracted, updated


def withdraw_contributions(contributions) -> dict:
    """Retira las aportaciones dadas y recalcula sus claims en transacción."""
    items = [c for c in contributions if c.status != "withdrawn"]
    if not items:
        return {
            "contributions_withdrawn": 0,
            "claims_affected": 0,
            "claims_retracted": 0,
            "claims_recalculated": 0,
        }
    contribution_ids = [c.id for c in items]
    claim_ids = set(
        ClaimSource.objects.filter(contribution_id__in=contribution_ids).values_list(
            "claim_id", flat=True
        )
    )
    with transaction.atomic():
        Contribution.objects.filter(id__in=contribution_ids).exclude(status="withdrawn").update(
            status="withdrawn"
        )
        affected, retracted, updated = _recompute_claims(claim_ids)
    return {
        "contributions_withdrawn": len(items),
        "claims_affected": affected,
        "claims_retracted": retracted,
        "claims_recalculated": updated,
    }


def withdraw_account_contributions(user) -> dict:
    """Retira todas las aportaciones de una cuenta (solo staff, §14/P-09)."""
    contributions = list(Contribution.objects.filter(submitted_by=user).exclude(status="withdrawn"))
    return withdraw_contributions(contributions)
