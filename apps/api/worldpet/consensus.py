"""Consenso social por contexto (P-07/P-15, valores provisionales).

El backend decide creencia a partir de apoyo real, nunca por votos simples:
- Cada cuenta aporta su POSTURA VIGENTE (última fuente afirmada en el grupo):
  una persona que cambia de opinión no suma a los dos lados.
- Solo cuentan cuentas registradas (las anónimas/sesión no son apoyo de
  consenso colectivo); `reported` no es apoyo propio.
- Los clústeres coordinados (varias cuentas en ventana corta con texto casi
  idéntico, o solo por ventana si no hay texto) no son apoyos independientes.
- La promoción a `accepted` exige umbrales de usuarios limpios, cuota,
  ventana temporal y días distintos; conceptos centrales exigen más.
- Histéresis: un valor aceptado solo se revierte si otro cumple umbrales de
  revocación superiores. La minoría no se borra: queda `disputed`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .knowledge_semantics import is_multi_valued_relation
from .models import ClaimSource, KnowledgeClaim
from .relations import (
    is_catalogued_context,
    object_semantic_key,
    qualifiers_semantic_key,
)

INACTIVE_CONTRIBUTION_STATUSES = frozenset({"withdrawn", "rejected"})


@dataclass(frozen=True)
class ClaimSupport:
    claim_id: object
    users: int
    clean_users: int
    cluster_users: int
    distinct_days: int
    span_days: float
    total_users: int
    total_clean_users: int
    share: float
    weighted_clean_users: float = 0.0

    @property
    def clean_share(self) -> float:
        return self.share


@dataclass
class _UserStance:
    user_id: int
    claim_id: object
    at: object
    text: str


def _setting_number(name: str, default: float) -> float:
    return float(getattr(settings, name, default))


def _setting_int(name: str, default: int) -> int:
    return int(getattr(settings, name, default))


def _norm_tokens(text: str) -> set[str]:
    return {token for token in (text or "").lower().split() if len(token) > 2}


def _text_similarity(first: str, second: str) -> float:
    a, b = _norm_tokens(first), _norm_tokens(second)
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _coordinated_cluster_users(entries: list[_UserStance], now) -> set[int]:
    """Usuarios de un clúster coordinado dentro de la ventana de ráfaga.

    Entradas = posturas vigentes de un claim. Un clúster exige al menos
    `CONSENSUS_BURST_MIN_USERS` cuentas distintas en la ventana; si hay texto
    de aportación, además similitud casi idéntica (copia). Sin texto
    disponible (fixtures sintéticas) basta la ventana, conservador.
    """
    if len(entries) < 2:
        return set()
    window = timedelta(minutes=_setting_int("CONSENSUS_BURST_WINDOW_MINUTES", 30))
    min_users = _setting_int("CONSENSUS_BURST_MIN_USERS", 3)
    similarity = _setting_number("CONSENSUS_CLUSTER_TEXT_SIMILARITY", 0.85)
    ordered = sorted(entries, key=lambda e: e.at)
    clustered: set[int] = set()
    for index, start in enumerate(ordered):
        in_window = [e for e in ordered[index:] if e.at - start.at <= window]
        if len(in_window) < min_users:
            continue
        has_text = all(e.text.strip() for e in in_window)
        if has_text:
            similar = all(
                _text_similarity(in_window[0].text, other.text) >= similarity
                for other in in_window[1:]
            )
            if not similar:
                continue
        clustered.update(e.user_id for e in in_window)
    return clustered


def _vigente_stances(claims: list[KnowledgeClaim]) -> dict[object, list[_UserStance]]:
    """Última postura afirmada de cada cuenta en el conjunto de claims."""
    latest_by_user: dict[int, _UserStance] = {}
    claim_ids = {claim.id for claim in claims}
    sources = (
        ClaimSource.objects.filter(claim_id__in=claim_ids)
        .select_related("contribution")
        .order_by("created_at")
    )
    for source in sources:
        contribution = source.contribution
        if contribution is None or contribution.submitted_by_id is None:
            continue
        if contribution.status in INACTIVE_CONTRIBUTION_STATUSES:
            continue
        if source.modality != "asserted":
            continue
        user_id = contribution.submitted_by_id
        current = _UserStance(
            user_id=user_id,
            claim_id=source.claim_id,
            at=contribution.created_at,
            text=contribution.original_text or "",
        )
        previous = latest_by_user.get(user_id)
        if previous is None or current.at >= previous.at:
            latest_by_user[user_id] = current
    stances: dict[object, list[_UserStance]] = {claim.id: [] for claim in claims}
    for stance in latest_by_user.values():
        stances.setdefault(stance.claim_id, []).append(stance)
    return stances


def _reliability_weights(user_ids: set[int]) -> dict[int, float]:
    """Peso opaco y acotado por cuenta según su historial de aportaciones.

    Sin historial = peso mínimo (cuenta nueva). Se mueve entre
    RELIABILITY_MIN_WEIGHT y RELIABILITY_MAX_WEIGHT según la proporción de
    claims propios aceptados frente a disputados. Nunca es condición
    suficiente ni necesaria; matiza orden y informes.
    """
    min_weight = _setting_number("RELIABILITY_MIN_WEIGHT", 0.3)
    max_weight = _setting_number("RELIABILITY_MAX_WEIGHT", 1.0)
    if max_weight < min_weight:
        max_weight = min_weight
    weights = {user_id: min_weight for user_id in user_ids}
    if not user_ids:
        return weights
    rows = (
        ClaimSource.objects.filter(
            contribution__submitted_by_id__in=user_ids,
            contribution__status__in=["accepted", "disputed"],
            modality="asserted",
        )
        .values_list("contribution__submitted_by_id", "claim_id", "claim__status")
        .distinct()
    )
    accepted: dict[int, set] = {}
    total: dict[int, set] = {}
    for user_id, claim_id, claim_status in rows:
        total.setdefault(user_id, set()).add(claim_id)
        if claim_status == "accepted":
            accepted.setdefault(user_id, set()).add(claim_id)
    for user_id, claim_ids in total.items():
        if not claim_ids:
            continue
        ratio = len(accepted.get(user_id, set())) / len(claim_ids)
        weights[user_id] = min_weight + (max_weight - min_weight) * ratio
    return weights


def support_for_claims(claims: list[KnowledgeClaim], *, now=None) -> dict[object, ClaimSupport]:
    """Apoyo por claim dentro de un grupo de competencia."""
    current = now or timezone.now()
    claims = [claim for claim in claims if claim.claim_type == "fact"]
    if not claims:
        return {}
    stances = _vigente_stances(claims)
    all_users = {stance.user_id for entries in stances.values() for stance in entries}
    weights = _reliability_weights(all_users)
    clean_users_by_claim: dict[object, int] = {}
    weighted_by_claim: dict[object, float] = {}
    cluster_by_claim: dict[object, int] = {}
    days_by_claim: dict[object, int] = {}
    span_by_claim: dict[object, float] = {}
    for claim in claims:
        entries = stances.get(claim.id, [])
        clusters = _coordinated_cluster_users(entries, current)
        cluster_by_claim[claim.id] = len(clusters)
        clean = [entry for entry in entries if entry.user_id not in clusters]
        clean_users_by_claim[claim.id] = len(clean)
        weighted_by_claim[claim.id] = sum(weights.get(entry.user_id, 0.0) for entry in clean)
        days = {entry.at.date() for entry in entries}
        days_by_claim[claim.id] = len(days)
        if entries:
            span = (max(entry.at for entry in entries) - min(entry.at for entry in entries)).days
            span_by_claim[claim.id] = float(span)
        else:
            span_by_claim[claim.id] = 0.0
    total_clean = sum(clean_users_by_claim.values())
    result: dict[object, ClaimSupport] = {}
    for claim in claims:
        clean = clean_users_by_claim.get(claim.id, 0)
        result[claim.id] = ClaimSupport(
            claim_id=claim.id,
            users=len(stances.get(claim.id, [])),
            clean_users=clean,
            cluster_users=cluster_by_claim.get(claim.id, 0),
            distinct_days=days_by_claim.get(claim.id, 0),
            span_days=span_by_claim.get(claim.id, 0.0),
            total_users=len(all_users),
            total_clean_users=total_clean,
            share=(clean / total_clean) if total_clean else 0.0,
            weighted_clean_users=round(weighted_by_claim.get(claim.id, 0.0), 4),
        )
    return result


def _conflict_groups(claims: list[KnowledgeClaim]) -> list[list[KnowledgeClaim]]:
    """Divide claims activos del mismo marco en grupos que compiten."""
    facts = [
        claim
        for claim in claims
        if claim.claim_type == "fact" and claim.modality == "asserted" and claim.valid_to is None
    ]
    if not facts:
        return []
    if not is_multi_valued_relation(facts[0].relation):
        return [facts]
    by_object: dict[tuple, list[KnowledgeClaim]] = {}
    for claim in facts:
        key = object_semantic_key(claim.relation, claim.object_concept_id, claim.object_value)
        by_object.setdefault(key, []).append(claim)
    return [group for group in by_object.values() if len(group) > 1]


def _concept_degree(concept_id) -> int:
    return (
        KnowledgeClaim.objects.filter(valid_to__isnull=True)
        .filter(subject_concept_id=concept_id)
        .count()
        + KnowledgeClaim.objects.filter(valid_to__isnull=True, object_concept_id=concept_id).count()
    )


def _meets_promotion(
    support: ClaimSupport,
    *,
    core: bool,
    overturn: bool = False,
) -> bool:
    min_users = _setting_int("CONSENSUS_MIN_USERS", 10)
    min_share = _setting_number("CONSENSUS_MIN_SHARE", 0.8)
    min_span = _setting_int("CONSENSUS_MIN_SPAN_DAYS", 5)
    min_days = _setting_int("CONSENSUS_MIN_DISTINCT_DAYS", 3)
    if core:
        min_users += _setting_int("CONSENSUS_CORE_EXTRA_USERS", 10)
        min_share = max(min_share, _setting_number("CONSENSUS_OVERTURN_SHARE", 0.9))
    if overturn:
        min_users = max(min_users, _setting_int("CONSENSUS_OVERTURN_MIN_USERS", 30))
        min_share = max(min_share, _setting_number("CONSENSUS_OVERTURN_SHARE", 0.9))
    return (
        support.clean_users >= min_users
        and support.share >= min_share
        and support.span_days >= min_span
        and support.distinct_days >= min_days
    )


def evaluate_claim_group(claims: list[KnowledgeClaim], *, now=None) -> list[KnowledgeClaim]:
    """Evalúa un grupo que compite y promueve/revierte según consenso."""
    claims = [claim for claim in claims if claim.valid_to is None]
    if len(claims) < 2:
        return []
    if not all(is_catalogued_context(claim.qualifiers) for claim in claims):
        # Contexto inventado: no puede promoverse por consenso.
        return []
    support = support_for_claims(claims, now=now)
    core = _concept_degree(claims[0].subject_concept_id) >= _setting_int(
        "CONSENSUS_CORE_DEGREE", 20
    )
    accepted = [claim for claim in claims if claim.status == "accepted"]
    challengers = [claim for claim in claims if claim.status != "accepted"]
    changed: list[KnowledgeClaim] = []
    if accepted:
        best_challenger = max(
            challengers,
            key=lambda c: (
                support[c.id].clean_users,
                support[c.id].weighted_clean_users,
                support[c.id].share,
                -c.created_at.timestamp(),
            ),
            default=None,
        )
        if best_challenger is None:
            return []
        if _meets_promotion(support[best_challenger.id], core=core, overturn=True):
            with transaction.atomic():
                for claim in accepted:
                    claim.status = "disputed"
                    claim.epistemic_status = "disputed"
                    claim.save(update_fields=["status", "epistemic_status", "updated_at"])
                    changed.append(claim)
                best_challenger.status = "accepted"
                best_challenger.epistemic_status = "supported"
                best_challenger.confidence = min(0.95, max(best_challenger.confidence, 0.75))
                best_challenger.save(
                    update_fields=["status", "epistemic_status", "confidence", "updated_at"]
                )
                changed.append(best_challenger)
        return changed
    winner = max(
        claims,
        key=lambda c: (
            support[c.id].clean_users,
            support[c.id].weighted_clean_users,
            support[c.id].share,
            -c.created_at.timestamp(),
        ),
    )
    if not _meets_promotion(support[winner.id], core=core):
        return []
    with transaction.atomic():
        winner.status = "accepted"
        winner.epistemic_status = "supported"
        winner.confidence = min(0.95, max(winner.confidence, 0.75))
        winner.save(update_fields=["status", "epistemic_status", "confidence", "updated_at"])
        changed.append(winner)
    return changed


def consolidate_group(subject_concept_id, relation: str, claim_type: str, qualifiers) -> list:
    """Evalúa los grupos de un sujeto+relación+tipo+marco.

    `qualifiers` puede ser el dict original o ya su clave semántica (tuple).
    """
    frame_key = qualifiers if isinstance(qualifiers, tuple) else qualifiers_semantic_key(qualifiers)
    claims = list(
        KnowledgeClaim.objects.filter(
            subject_concept_id=subject_concept_id,
            relation=relation,
            claim_type=claim_type,
            valid_to__isnull=True,
            status__in=["accepted", "disputed"],
        ).select_related("subject_concept", "object_concept")
    )
    scoped = [claim for claim in claims if qualifiers_semantic_key(claim.qualifiers) == frame_key]
    changed: list = []
    for group in _conflict_groups(scoped):
        changed.extend(evaluate_claim_group(group))
    return changed


def refresh_support_snapshots(*, now=None) -> int:
    """Recalcula `ClaimSupportSnapshot` para todos los grupos activos."""
    from .models import ClaimSupportSnapshot

    current = now or timezone.now()
    seen: set[tuple] = set()
    updated = 0
    for claim in (
        KnowledgeClaim.objects.filter(
            valid_to__isnull=True,
            status__in=["accepted", "disputed"],
            claim_type="fact",
        )
        .only("subject_concept_id", "relation", "claim_type", "qualifiers")
        .order_by("created_at")
    ):
        key = (
            claim.subject_concept_id,
            claim.relation,
            claim.claim_type,
            qualifiers_semantic_key(claim.qualifiers),
        )
        if key in seen:
            continue
        seen.add(key)
        claims = list(
            KnowledgeClaim.objects.filter(
                subject_concept_id=claim.subject_concept_id,
                relation=claim.relation,
                claim_type=claim.claim_type,
                valid_to__isnull=True,
                status__in=["accepted", "disputed"],
                modality="asserted",
            ).select_related("subject_concept", "object_concept")
        )
        scoped = [item for item in claims if qualifiers_semantic_key(item.qualifiers) == key[3]]
        for group in _conflict_groups(scoped):
            support = support_for_claims(group, now=current)
            for item in group:
                stats = support.get(item.id)
                if stats is None:
                    continue
                ClaimSupportSnapshot.objects.update_or_create(
                    claim=item,
                    defaults={
                        "clean_users": stats.clean_users,
                        "weighted_clean_users": stats.weighted_clean_users,
                        "cluster_users": stats.cluster_users,
                        "share": stats.share,
                        "distinct_days": stats.distinct_days,
                        "span_days": stats.span_days,
                    },
                )
                updated += 1
    return updated


def consolidate_all(*, now=None) -> list:
    """Reevalúa todos los grupos activos (comando sin cron)."""
    changed: list = []
    seen: set[tuple] = set()
    for claim in (
        KnowledgeClaim.objects.filter(
            valid_to__isnull=True, status__in=["accepted", "disputed"], claim_type="fact"
        )
        .only("subject_concept_id", "relation", "claim_type", "qualifiers")
        .order_by("created_at")
    ):
        key = (
            claim.subject_concept_id,
            claim.relation,
            claim.claim_type,
            qualifiers_semantic_key(claim.qualifiers),
        )
        if key in seen:
            continue
        seen.add(key)
        changed.extend(
            consolidate_group(
                claim.subject_concept_id, claim.relation, claim.claim_type, claim.qualifiers
            )
        )
    return changed


def tendency_for_claims(
    claims: list[KnowledgeClaim], *, now=None
) -> tuple[KnowledgeClaim | None, dict, list[tuple[KnowledgeClaim, ClaimSupport]]]:
    """Devuelve (líder si hay tendencia clara, apoyos, ordenados) para texto."""
    support = support_for_claims(claims, now=now)
    ordered = sorted(
        claims,
        key=lambda c: (
            support.get(c.id, ClaimSupport(None, 0, 0, 0, 0, 0.0, 0, 0, 0.0)).clean_users,
            support.get(c.id, ClaimSupport(None, 0, 0, 0, 0, 0.0, 0, 0, 0.0)).share,
        ),
        reverse=True,
    )
    leader = None
    if ordered:
        top = support.get(ordered[0].id)
        if top is not None and top.clean_users > 0 and top.share >= 0.5:
            leader = ordered[0]
    return leader, support, [(claim, support[claim.id]) for claim in ordered if claim.id in support]
