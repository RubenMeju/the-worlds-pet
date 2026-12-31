"""Contrato de curiosidad de Fase 0 (reglas duras, sin efectos)."""

from dataclasses import dataclass
from enum import StrEnum


class GapKind(StrEnum):
    # Huecos S3 existentes.
    MISSING_QUANTITY_OR_OBJECT = "missing_quantity_or_object"
    UNKNOWN_TERM = "unknown_term"
    AMBIGUOUS_TERM = "ambiguous_term"
    MISSING_ALIAS_LANGUAGE = "missing_alias_language"
    MISSING_PRIVATE_FACT = "missing_private_fact"
    # Huecos cognitivos nuevos (fases posteriores).
    CONTRADICTION = "contradiction"
    MISSING_RELATION = "missing_relation"
    LOW_CONFIDENCE = "low_confidence"
    UNANSWERED_USER_QUESTION = "unanswered_user_question"


class GapScope(StrEnum):
    GLOBAL = "global"
    PRIVATE = "private"


@dataclass(frozen=True)
class CuriosityLimits:
    max_pending_per_conversation: int
    max_follow_up_questions_per_message: int
    allow_question_chains: bool
    min_cooldown_exchanges: int
    requires_topic_relevance: bool
    allow_leading_questions: bool
    allows_compound_gap: bool
    respect_dismissal: bool
    separate_global_and_private: bool


CURIOSITY_LIMITS = CuriosityLimits(
    max_pending_per_conversation=1,
    max_follow_up_questions_per_message=1,
    allow_question_chains=False,
    min_cooldown_exchanges=3,
    requires_topic_relevance=True,
    allow_leading_questions=False,
    allows_compound_gap=False,
    respect_dismissal=True,
    separate_global_and_private=True,
)

LEGACY_GAP_KINDS = frozenset(
    {
        GapKind.MISSING_QUANTITY_OR_OBJECT,
        GapKind.UNKNOWN_TERM,
        GapKind.AMBIGUOUS_TERM,
        GapKind.MISSING_ALIAS_LANGUAGE,
        GapKind.MISSING_PRIVATE_FACT,
    }
)
COGNITIVE_GAP_KINDS = frozenset(
    {
        GapKind.CONTRADICTION,
        GapKind.MISSING_RELATION,
        GapKind.LOW_CONFIDENCE,
        GapKind.UNANSWERED_USER_QUESTION,
    }
)
PRIVATE_GAP_KINDS = frozenset(
    {
        GapKind.MISSING_PRIVATE_FACT,
        GapKind.UNANSWERED_USER_QUESTION,
    }
)


def gap_scope(gap: GapKind | str) -> GapScope:
    return (
        GapScope.PRIVATE
        if GapKind(gap) in PRIVATE_GAP_KINDS
        else GapScope.GLOBAL
    )
