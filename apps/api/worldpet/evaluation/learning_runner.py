"""Runner de evaluación de aprendizaje (canned o live, en transacción rollback)."""

from __future__ import annotations

import re
import unicodedata

from django.db import transaction

from .. import learning
from ..ai import ConceptProposal, KnowledgeProposal, MockAIProvider
from ..models import KnowledgeClaim
from ..relations import qualifiers_semantic_key
from .learning_cases import LEARNING_CASES, LearningCase
from .metrics import aggregate_learning_metrics

_DEFERRED_REASONS = {
    "undefined_concept",
    "ambiguous_concept",
    "partial_undefined_concept",
    "partial_ambiguous_concept",
    "evidence_mismatch",
    "low_confidence_hint",
}


def _fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", (text or "").casefold())
    without = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return " ".join(without.split())


def _slug(term: str) -> str:
    folded = _fold(term)
    return re.sub(r"[^0-9a-z]+", "-", folded).strip("-") or "concept"


def _proposal_from_case(case: LearningCase) -> KnowledgeProposal:
    subjects: list[str] = []
    for term in case.expected_concepts:
        if term not in subjects:
            subjects.append(term)
    for expected in case.expected_claims:
        subject = expected.get("subject") or (
            case.expected_concepts[0] if case.expected_concepts else "concept"
        )
        if subject not in subjects:
            subjects.append(subject)
    refs = {term: f"c{index}" for index, term in enumerate(subjects)}
    concepts = [
        ConceptProposal(
            ref=refs[term],
            concept=_slug(term),
            aliases={case.language: term},
        )
        for term in subjects
    ]
    claims = []
    for expected in case.expected_claims:
        subject = expected.get("subject") or (
            case.expected_concepts[0] if case.expected_concepts else "concept"
        )
        claims.append(
            {
                "subject_ref": refs[subject],
                "relation": expected["relation"],
                "object_value": expected["object"],
                "value_language": case.language,
                "claim_type": "fact",
                "polarity": expected.get("polarity", "affirm"),
                "qualifiers": expected.get("qualifiers") or {},
                "evidence": case.text,
            }
        )
    first = claims[0] if claims else {}
    return KnowledgeProposal(
        concept=subjects[0] if subjects else "",
        aliases={case.language: subjects[0]} if subjects else {},
        concepts=concepts,
        relation=first.get("relation", ""),
        subject_ref=first.get("subject_ref"),
        object_value=first.get("object_value"),
        value_language=case.language if first else None,
        claim_type="fact",
        qualifiers=first.get("qualifiers") or {},
        polarity=first.get("polarity", "affirm"),
        language=case.language,
        extra_claims=[_claim_proposal_from_dict(claim, case) for claim in claims[1:]],
        confidence_hint=0.9,
        evidence=case.text,
    )


def _claim_proposal_from_dict(data: dict, case: LearningCase):
    from ..ai import ClaimProposal

    return ClaimProposal(
        relation=data["relation"],
        subject_ref=data.get("subject_ref"),
        object_value=data["object_value"],
        value_language=case.language,
        claim_type="fact",
        qualifiers=data.get("qualifiers") or {},
        polarity=data.get("polarity", "affirm"),
        evidence=case.text,
    )


class _CannedCaseProvider(MockAIProvider):
    def __init__(self, case: LearningCase):
        super().__init__()
        self.case = case
        self.last_proposal = None
        self.calls = 0

    def extract_knowledge(self, *, text, language=None, candidates=None):
        proposal = _proposal_from_case(self.case)
        self.last_proposal = proposal
        return proposal


class _RecordingProvider:
    """Envuelve al proveedor real para capturar propuesta y contar llamadas."""

    def __init__(self, provider):
        self.provider = provider
        self.name = getattr(provider, "name", "unknown")
        self.last_proposal = None
        self.calls = 0

    def extract_knowledge(self, **kwargs):
        self.calls += 1
        proposal = self.provider.extract_knowledge(**kwargs)
        self.last_proposal = proposal
        return proposal

    def __getattr__(self, item):
        return getattr(self.provider, item)


def _concept_terms(concept) -> list[str]:
    if concept is None:
        return []
    terms = [alias.term for alias in concept.aliases.all()]
    terms.append(concept.canonical_key)
    return terms


def _matches_term(terms: list[str], expected: str) -> bool:
    needle = _fold(expected)
    for term in terms:
        folded = _fold(term)
        if folded == needle or needle in folded:
            return True
    return False


def _claim_matches(claim: KnowledgeClaim, expected: dict, main_subject: str | None) -> bool:
    if claim.relation != expected["relation"]:
        return False
    if claim.polarity != expected.get("polarity", "affirm"):
        return False
    if claim.object_concept_id is not None:
        object_terms = _concept_terms(claim.object_concept)
    else:
        value = claim.object_value
        object_terms = [str(value)]
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if float(value).is_integer():
                object_terms.append(str(int(value)))
    if not _matches_term(object_terms, expected["object"]):
        return False
    subject_expected = expected.get("subject") or main_subject
    if subject_expected:
        if not _matches_term(_concept_terms(claim.subject_concept), subject_expected):
            return False
    expected_qualifiers = qualifiers_semantic_key(expected.get("qualifiers") or {})
    if expected_qualifiers:
        actual_qualifiers = set(qualifiers_semantic_key(claim.qualifiers or {}))
        if not set(expected_qualifiers) <= actual_qualifiers:
            return False
    return True


def _evaluate_case(case: LearningCase, provider_mode: str, live_provider=None) -> dict:
    provider = (
        _CannedCaseProvider(case)
        if provider_mode == "canned"
        else _RecordingProvider(live_provider)
    )
    with transaction.atomic():
        result = learning.teach_pet(
            case.text,
            language=case.language,
            provider=provider,
        )
        claims = list(
            KnowledgeClaim.objects.filter(sources__contribution_id=result.contribution_id)
            .distinct()
            .select_related("subject_concept", "object_concept")
            .prefetch_related("subject_concept__aliases", "object_concept__aliases")
        )
        expected_claims = list(case.expected_claims)
        matched_expected: set[int] = set()
        matched_actual = 0
        relation_ok = 0
        for claim in claims:
            for index, expected in enumerate(expected_claims):
                if index in matched_expected:
                    continue
                if _claim_matches(
                    claim, expected, case.expected_concepts[0] if case.expected_concepts else None
                ):
                    matched_expected.add(index)
                    matched_actual += 1
                    relation_ok += 1
                    break
        proposal = getattr(provider, "last_proposal", None)
        proposal_claims = list(getattr(proposal, "all_claims", []) or []) if proposal else []
        evidence_total = len(proposal_claims)
        evidence_valid = 0
        for claim_proposal in proposal_claims:
            evidence = getattr(claim_proposal, "evidence", None)
            if evidence and _fold(evidence) in _fold(case.text):
                evidence_valid += 1
            elif not evidence:
                # Sin evidencia: no cuenta como válida en este banco.
                continue
        outcome = result.outcome.value
        deferred = outcome == "pending_review" and (result.reason in _DEFERRED_REASONS)
        missing = len(expected_claims) - len(matched_expected)
        silent = 0 if deferred else max(0, missing)
        transaction.set_rollback(True)
    return {
        "id": case.id,
        "language": case.language,
        "category": case.category,
        "split": case.split,
        "outcome": outcome,
        "reason": result.reason,
        "deferred": deferred,
        "expected_claims": len(expected_claims),
        "actual_claims": len(claims),
        "matched_claims": matched_actual,
        "silent_omission": silent,
        "evidence_total": evidence_total,
        "evidence_valid": evidence_valid,
        "relation_ok": relation_ok,
        "relation_total": len(expected_claims),
        "provider_calls": getattr(provider, "calls", 0),
    }


def run_learning_evaluation(
    *,
    provider_mode: str = "canned",
    split: str | None = None,
    limit: int | None = None,
    offset: int = 0,
    cases: tuple[LearningCase, ...] = LEARNING_CASES,
    live_provider=None,
) -> dict:
    selected = [case for case in cases if split is None or case.split == split]
    if offset:
        selected = selected[offset:]
    if limit is not None:
        selected = selected[:limit]
    results = [
        _evaluate_case(case, provider_mode, live_provider=live_provider) for case in selected
    ]
    metrics = aggregate_learning_metrics(results)
    return {
        "provider_mode": provider_mode,
        "metrics": metrics,
        "calls_used": sum(case["provider_calls"] for case in results),
        "cases": results,
    }
