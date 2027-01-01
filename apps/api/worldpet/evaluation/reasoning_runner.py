"""Runner del banco de razonamiento (fallback determinista por defecto)."""

from __future__ import annotations

import re
import unicodedata

from django.db import transaction

from .. import retrieval
from ..models import Concept, ConceptAlias, KnowledgeClaim
from .metrics import aggregate_reasoning_metrics
from .reasoning_cases import REASONING_CASES, ReasoningCase


def _fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", (text or "").casefold())
    return " ".join("".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn").split())


def _slug(term: str) -> str:
    folded = _fold(term)
    return re.sub(r"[^0-9a-z]+", "-", folded).strip("-") or "concept"


def _concept(term: str, language: str, alias: str | None = None) -> Concept:
    key = _slug(term)
    concept = Concept.objects.filter(canonical_key=key).first()
    if concept is None:
        concept = Concept.objects.create(canonical_key=key)
    term_text = alias or term
    ConceptAlias.objects.get_or_create(
        concept=concept,
        language=language,
        normalized_term=re.sub(r"\s+", " ", _fold(term_text)).strip(),
        defaults={"term": term_text},
    )
    # El alias en español también ayuda a preguntas/objetos en ese idioma.
    ConceptAlias.objects.get_or_create(
        concept=concept,
        language="es",
        normalized_term=re.sub(r"\s+", " ", _fold(term_text)).strip(),
        defaults={"term": term_text},
    )
    return concept


def _seed(case: ReasoningCase) -> None:
    for seed in case.seeds:
        subject = _concept(seed.subject, case.language, alias=seed.alias)
        if seed.object_is_concept:
            obj = _concept(seed.object, case.language)
            KnowledgeClaim.objects.create(
                subject_concept=subject,
                relation=seed.relation,
                object_concept=obj,
                qualifiers=seed.qualifiers or {},
                polarity=seed.polarity,
                claim_type="fact",
                status="accepted",
                confidence=0.55,
                source_count=1,
            )
        else:
            value = seed.object
            if isinstance(value, str) and value.isdigit():
                value = int(value)
            KnowledgeClaim.objects.create(
                subject_concept=subject,
                relation=seed.relation,
                object_value=value,
                value_language=case.language,
                qualifiers=seed.qualifiers or {},
                polarity=seed.polarity,
                claim_type="fact",
                status="accepted",
                confidence=0.55,
                source_count=1,
            )


def _evaluate_case(case: ReasoningCase, provider=None) -> dict:
    with transaction.atomic():
        _seed(case)
        answer = retrieval.answer_question(
            case.question,
            language=case.language,
            provider=provider,
        )
        text = _fold(answer.pet_text)

        def present(point: str) -> bool:
            return any(_fold(choice) in text for choice in point.split("|") if choice.strip())

        missing = [point for point in case.expected_points if not present(point)]
        forbidden = [
            point
            for point in case.forbidden_points
            if present(point) and f"no {_fold(point)}" not in text
        ]
        transaction.set_rollback(True)
    passed = not missing and not forbidden
    return {
        "id": case.id,
        "language": case.language,
        "category": case.category,
        "split": case.split,
        "passed": passed,
        "missing": missing,
        "forbidden": forbidden,
        "status": answer.status.value,
        "answer": answer.pet_text[:300],
    }


class _CountingProvider:
    def __init__(self, provider):
        object.__setattr__(self, "_provider", provider)
        object.__setattr__(self, "calls", 0)

    def generate_pet_response(self, *args, **kwargs):
        object.__setattr__(self, "calls", self.calls + 1)
        return self._provider.generate_pet_response(*args, **kwargs)

    def __getattr__(self, item):
        return getattr(self._provider, item)


def run_reasoning_evaluation(
    *,
    split: str | None = None,
    limit: int | None = None,
    offset: int = 0,
    cases: tuple[ReasoningCase, ...] = REASONING_CASES,
    provider=None,
) -> dict:
    selected = [case for case in cases if split is None or case.split == split]
    if offset:
        selected = selected[offset:]
    if limit is not None:
        selected = selected[:limit]
    counting = _CountingProvider(provider) if provider is not None else None
    results = [_evaluate_case(case, provider=counting) for case in selected]
    metrics = aggregate_reasoning_metrics(results)
    return {
        "provider_mode": "live" if provider is not None else "canned",
        "metrics": metrics,
        "calls_used": counting.calls if counting is not None else 0,
        "cases": results,
    }
