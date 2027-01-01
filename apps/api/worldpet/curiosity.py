"""Curiosidad equilibrada de Meli (S3, PROJECT_SPEC §8.1).

Detección determinista de huecos, plantillas localizadas y una sola pregunta
pendiente por conversación. La IA no redacta la pregunta en v1 (degradado
seguro): todo sale de plantillas del backend y no añade llamadas. La
respuesta de la persona se procesa primero contra el hueco; si es tema nuevo
el hueco caduca en silencio.
"""

from __future__ import annotations

import hashlib
import re
import types
import unicodedata
from dataclasses import dataclass
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from . import private_memory
from .models import (
    ClaimSource,
    Concept,
    ConceptAlias,
    Contribution,
    KnowledgeClaim,
    Message,
    PendingQuestion,
    UserMemory,
)
from .relations import canonicalize_relation, parse_quantity
from .textnorm import (
    alias_variants,
    canonicalize_language_tag,
    normalized_term,
    preserve_original,
)

GAP_MISSING_QUANTITY = "missing_quantity_or_object"
GAP_UNKNOWN_TERM = "unknown_term"
GAP_AMBIGUOUS = "ambiguous_term"
GAP_MISSING_ALIAS = "missing_alias_language"
GAP_MISSING_PRIVATE_FACT = "missing_private_fact"
# Fase 4: huecos cognitivos.
GAP_CONTRADICTION = "contradiction"
GAP_MISSING_RELATION = "missing_relation"
GAP_LOW_CONFIDENCE = "low_confidence"
GAP_UNANSWERED_QUESTION = "unanswered_user_question"

_DISMISSAL_RE = re.compile(
    r"^(?:no|no\s+se|no\s+s[eé]|pasa|paso|d[eé]jalo|olv[ií]dalo|no\s+importa|"
    r"nada|cancela|cancelar|skip|next|never\s+mind|i\s+don'?t\s+know|dunno|"
    r"no\s+idea|cancel)[!.,\s]*$",
    re.IGNORECASE,
)
_PLURAL_POSSESSION_RE = re.compile(
    r"\b(?:tiene|tienen|has|have)\s+(?:[^\W\d_]+\s+)?([^\W\d_]+(?:es|s))\b",
    re.IGNORECASE,
)
_UNKNOWN_ES_RE = re.compile(
    r"^\s*¿?\s*qu[eé]\s+(?:es|significa)\s+(?:un|una|el|la|los|las)?\s*(.+?)\s*\??\s*$",
    re.IGNORECASE,
)
_UNKNOWN_EN_RE = re.compile(
    r"^\s*what(?:'s|\s+is)\s+(?:a|an|the)?\s*(.+?)\s*\??\s*$",
    re.IGNORECASE,
)
_PRIVATE_ANSWER_PREFIX_RE = re.compile(
    r"^(?:es\s+un(?:a)?|es|is\s+an?|it'?s\s+an?|it\s+is\s+an?|raza|breed)\s+",
    re.IGNORECASE,
)
_ALIAS_ANSWER_PREFIX_RE = re.compile(
    r"^(?:se\s+dice|en\s+\S+\s+se\s+dice|it'?s|it\s+is|is)\s+",
    re.IGNORECASE,
)

_LANGUAGE_LABELS = {
    "es": ("español", "Spanish"),
    "en": ("inglés", "English"),
}


@dataclass(frozen=True)
class InitiativeLimits:
    cooldown: int
    daily_limit: int


@dataclass
class PendingAnswerOutcome:
    handled: bool
    pet_text: str
    language: str
    outcome: str = "accepted"
    intent: str = "teach"
    pending_status: str = "answered"
    follow_up_question: str | None = None
    contribution_id: object = None
    concept_term: str | None = None
    learned_from_language: str | None = None
    related_term: str | None = None
    # Puerta de definición: si al responder quedan términos por definir,
    # la conversación encadena la siguiente pregunta de la cola.
    deferred_terms: tuple = ()
    deferred_contribution_id: object = None
    deferral_sentence: str = ""
    ambiguous_terms: tuple = ()
    ambiguous_candidates: tuple = ()
    ambiguous_contribution_id: object = None
    ambiguous_question: str = ""


def _canonical(language: str | None) -> str:
    try:
        return canonicalize_language_tag(language) or "es"
    except ValueError:
        return "es"


def _primary(language: str | None) -> str:
    return _canonical(language).split("-")[0]


def _is_es(language: str | None) -> bool:
    return _primary(language) == "es"


def _language_label(code: str, response_language: str | None) -> str:
    es_label, en_label = _LANGUAGE_LABELS.get(_primary(code), (code, code))
    return es_label if _is_es(response_language) else en_label


def limits_for(user) -> InitiativeLimits:
    base_cooldown = int(getattr(settings, "CURIOSITY_COOLDOWN_EXCHANGES", 3))
    base_daily = int(getattr(settings, "CURIOSITY_DAILY_LIMIT", 8))
    level = getattr(user, "initiative_level", "balanced") or "balanced"
    if level == "discreet":
        return InitiativeLimits(max(1, base_cooldown * 2), max(1, base_daily // 3))
    if level == "chatty":
        return InitiativeLimits(max(1, base_cooldown // 2), base_daily * 2)
    return InitiativeLimits(base_cooldown, base_daily)


def ttl_minutes() -> int:
    return int(getattr(settings, "CURIOSITY_TTL_MINUTES", 120))


def _concept_term(concept: Concept | None, language: str) -> str:
    if concept is None:
        return ""
    primary = _primary(language)
    alias = (
        ConceptAlias.objects.filter(concept=concept, language__startswith=primary)
        .order_by("created_at")
        .first()
    )
    if alias is not None:
        return alias.term
    any_alias = ConceptAlias.objects.filter(concept=concept).order_by("created_at").first()
    if any_alias is not None:
        return any_alias.term
    return concept.canonical_key.replace("-", " ").replace("_", " ")


_DEFERRED_CONTRIBUTION_STATUSES = ("deferred_definition", "deferred_ambiguous")


def _expire_deferred_for_pending(rows) -> None:
    """Cierra contribuciones diferidas asociadas a pendientes que mueren."""
    ids = {
        str((row.context or {}).get("deferred_contribution_id"))
        for row in rows
        if (row.context or {}).get("deferred_contribution_id")
    }
    if ids:
        Contribution.objects.filter(
            pk__in=ids, status__in=list(_DEFERRED_CONTRIBUTION_STATUSES)
        ).update(status="expired")


def expire_stale(conversation, now=None) -> int:
    current = now or timezone.now()
    stale = list(
        PendingQuestion.objects.filter(
            conversation=conversation,
            status=PendingQuestion.Status.PENDING,
            expires_at__lte=current,
        )
    )
    if not stale:
        return 0
    _expire_deferred_for_pending(stale)
    return PendingQuestion.objects.filter(
        pk__in=[row.pk for row in stale],
        status=PendingQuestion.Status.PENDING,
    ).update(
        status=PendingQuestion.Status.EXPIRED,
        resolved_at=current,
        updated_at=current,
    )


def get_active_pending(conversation, now=None) -> PendingQuestion | None:
    current = now or timezone.now()
    expire_stale(conversation, current)
    return (
        PendingQuestion.objects.filter(
            conversation=conversation,
            status=PendingQuestion.Status.PENDING,
        )
        .order_by("-asked_at")
        .first()
    )


def is_dismissal(text: str) -> bool:
    return bool(_DISMISSAL_RE.match((text or "").strip()))


def _dedupe_exists(conversation, dedupe_key: str | None) -> bool:
    if not dedupe_key:
        return False
    return PendingQuestion.objects.filter(
        conversation=conversation, context__dedupe_key=dedupe_key
    ).exists()


def _allowed(
    user,
    conversation,
    dedupe_key: str | None,
    *,
    now=None,
    allow_during_cooldown: bool = False,
    allow_during_active: bool = False,
    bypass_daily_limit: bool = False,
) -> bool:
    if user is None or not getattr(user, "is_authenticated", False):
        return False
    current = now or timezone.now()
    expire_stale(conversation, current)
    limits = limits_for(user)
    if (
        not allow_during_active
        and PendingQuestion.objects.filter(
            conversation=conversation, status=PendingQuestion.Status.PENDING
        ).exists()
    ):
        return False
    if _dedupe_exists(conversation, dedupe_key):
        return False
    # Las preguntas de definición necesarias para poder almacenar no
    # compiten con el tope diario de curiosidad proactiva.
    if not bypass_daily_limit:
        today_count = PendingQuestion.objects.filter(
            owner=user, asked_at__date=current.date()
        ).count()
        if today_count >= limits.daily_limit:
            return False
    last = PendingQuestion.objects.filter(conversation=conversation).order_by("-asked_at").first()
    if last is not None and not allow_during_cooldown:
        # Cuenta el turno actual como un intercambio desde la última pregunta.
        exchanges = (
            Message.objects.filter(
                conversation=conversation,
                role=Message.Role.USER,
                created_at__gt=last.asked_at,
            ).count()
            + 1
        )
        if exchanges < limits.cooldown:
            return False
    return True


def _make_plan(
    *,
    gap_type: str,
    language: str,
    question_text: str,
    follow_up_question: str | None,
    context: dict,
    relation: str | None = None,
    attribute: str | None = None,
    subject_concept_id=None,
) -> dict:
    return {
        "gap_type": gap_type,
        "language": _canonical(language),
        "question_text": question_text,
        "follow_up_question": follow_up_question,
        "context": context,
        "relation": relation,
        "attribute": attribute,
        "subject_concept_id": str(subject_concept_id) if subject_concept_id else None,
    }


def _term_variants(term: str, language: str | None) -> set[str]:
    normalized = normalized_term(term)
    variants = {normalized}
    variants |= alias_variants(normalized, "es")
    variants |= alias_variants(normalized, "en")
    variants |= alias_variants(normalized, _primary(language))
    return {value for value in variants if value}


def term_is_known(term: str, language: str | None = None) -> bool:
    normalized = normalized_term(term)
    if not normalized:
        return True
    variants = _term_variants(term, language)
    if ConceptAlias.objects.filter(normalized_term__in=variants).exists():
        return True
    for slug in variants:
        if Concept.objects.filter(canonical_key=slug.replace(" ", "_")).exists():
            return True
        if Concept.objects.filter(canonical_key=slug.replace(" ", "-")).exists():
            return True
    return False


def _concept_has_definition(concept: Concept | None) -> bool:
    """Definición operativa (misma que `learning._concept_is_defined`).

    Un concepto con claims intrínsecos guardados (propiedades/partes) pero
    sin taxonomía aceptada ni descripción sigue «sin definir»: Meli puede
    preguntar qué es en el turno siguiente.
    """
    if concept is None:
        return True
    if (concept.description or "").strip():
        return True
    return KnowledgeClaim.objects.filter(
        subject_concept=concept,
        relation__in=["instance_of", "subclass_of", "is_a"],
        status="accepted",
        polarity="affirm",
    ).exists()


def _extract_unknown_term(text: str, language: str | None) -> str | None:
    raw = (text or "").strip()
    if not raw:
        return None
    pattern = _UNKNOWN_EN_RE if _primary(language) == "en" else _UNKNOWN_ES_RE
    match = pattern.match(raw)
    if match is None and _primary(language) == "en":
        match = _UNKNOWN_ES_RE.match(raw)
    if match is None and _primary(language) == "es":
        match = _UNKNOWN_EN_RE.match(raw)
    if match is None:
        return None
    term = match.group(1).strip().strip("¿?¡!.,;:\"'«»“”").strip()
    if not term or len(term) > 80:
        return None
    if normalized_term(term) in {"eso", "esto", "que", "this", "that", "it"}:
        return None
    return preserve_original(term)


def _unknown_question(term: str, language: str) -> str:
    if _is_es(language):
        return f"¿Me enseñas qué es «{term}»?"
    return f"Will you teach me what “{term}” is?"


def _plan_unknown_term(
    user,
    conversation,
    term: str,
    language: str,
    *,
    original_question: str | None = None,
    follow_up_question: str | None = None,
    allow_during_cooldown: bool = False,
    allow_during_active: bool = False,
    bypass_daily_limit: bool = False,
    now=None,
) -> dict | None:
    dedupe_key = f"unknown_term:{normalized_term(term)}"
    if not _allowed(
        user,
        conversation,
        dedupe_key,
        now=now,
        allow_during_cooldown=allow_during_cooldown,
        allow_during_active=allow_during_active,
        bypass_daily_limit=bypass_daily_limit,
    ):
        return None
    context = {"dedupe_key": dedupe_key, "term": term}
    if original_question:
        context["original_question"] = original_question
    question = _unknown_question(term, language)
    return _make_plan(
        gap_type=GAP_UNKNOWN_TERM,
        language=language,
        question_text=question,
        follow_up_question=follow_up_question,
        context=context,
    )


def can_plan_definition_question(
    user,
    conversation,
    terms,
    *,
    allow_during_cooldown: bool = False,
    allow_during_active: bool = False,
    now=None,
) -> bool:
    """¿Se podría registrar ahora la pregunta de definición de `terms`?

    Comprueba las mismas condiciones que `plan_definition_question` sin
    crear nada, para que `learning` no difiera claims que luego no podrían
    tener pregunta pendiente (usuario anónimo, cooldown o dedupe).
    """
    pending_terms = [str(term) for term in (terms or ()) if str(term).strip()]
    if not pending_terms:
        return False
    dedupe_key = f"unknown_term:{normalized_term(pending_terms[0])}"
    return _allowed(
        user,
        conversation,
        dedupe_key,
        now=now,
        allow_during_cooldown=allow_during_cooldown,
        allow_during_active=allow_during_active,
        bypass_daily_limit=True,
    )


def can_plan_ambiguous_question(
    user,
    conversation,
    terms,
    *,
    allow_during_cooldown: bool = False,
    allow_during_active: bool = False,
    now=None,
) -> bool:
    """¿Se podría registrar ahora la aclaración de sentido de `terms`?"""
    pending_terms = [str(term) for term in (terms or ()) if str(term).strip()]
    if not pending_terms:
        return False
    dedupe_key = f"ambiguous:{normalized_term(pending_terms[0])}"
    return _allowed(
        user,
        conversation,
        dedupe_key,
        now=now,
        allow_during_cooldown=allow_during_cooldown,
        allow_during_active=allow_during_active,
        bypass_daily_limit=True,
    )


def plan_definition_question(
    user,
    conversation,
    terms,
    language: str | None,
    *,
    deferred_contribution_id=None,
    allow_during_cooldown: bool = False,
    allow_during_active: bool = False,
    now=None,
) -> dict | None:
    """Pregunta de definición antes de almacenar (puerta de `learning`).

    Un solo término por turno; el resto queda en la cola del contexto.
    La pregunta visible va en el texto principal de la enseñanza (como
    en el flujo `unknown_term` tras una pregunta), por eso
    `follow_up_question=None`: no se duplica en la burbuja siguiente.
    """
    pending_terms = [str(term) for term in (terms or ()) if str(term).strip()]
    if not pending_terms:
        return None
    lang = _canonical(language)
    plan = _plan_unknown_term(
        user,
        conversation,
        pending_terms[0],
        lang,
        follow_up_question=None,
        allow_during_cooldown=allow_during_cooldown,
        allow_during_active=allow_during_active,
        bypass_daily_limit=True,
        now=now,
    )
    if plan is None:
        return None
    context = plan.setdefault("context", {})
    if deferred_contribution_id is not None:
        context["deferred_contribution_id"] = str(deferred_contribution_id)
    context["queue_terms"] = pending_terms[1:]
    return plan


def _ambiguous_question(term: str, candidates, language: str) -> str:
    labels = [
        str(candidate.get("canonical_key") or "").replace("_", " ").replace("-", " ")
        for candidate in (candidates or ())
        if candidate.get("canonical_key")
    ]
    options = " o ".join(labels) if labels else "…"
    if _is_es(language):
        return f"¿A qué te refieres con «{term}»? ¿A {options}?"
    return f"What do you mean by “{term}”? The {options}?"


def plan_teaching_ambiguous(
    user,
    conversation,
    terms,
    candidates,
    language: str | None,
    *,
    deferred_contribution_id=None,
    follow_up_question: str | None = None,
    allow_during_cooldown: bool = False,
    allow_during_active: bool = False,
    now=None,
) -> dict | None:
    """Aclaración de sentido al enseñar un homónimo (espejo de definición)."""
    pending_terms = [str(term) for term in (terms or ()) if str(term).strip()]
    if not pending_terms or not candidates:
        return None
    lang = _canonical(language)
    term = pending_terms[0]
    dedupe_key = f"ambiguous:{normalized_term(term)}"
    if not _allowed(
        user,
        conversation,
        dedupe_key,
        now=now,
        allow_during_cooldown=allow_during_cooldown,
        allow_during_active=allow_during_active,
        bypass_daily_limit=True,
    ):
        return None
    context = {
        "dedupe_key": dedupe_key,
        "term": term,
        "candidates": [dict(candidate) for candidate in candidates],
        "queue_terms": pending_terms[1:],
    }
    if deferred_contribution_id is not None:
        context["deferred_contribution_id"] = str(deferred_contribution_id)
    return _make_plan(
        gap_type=GAP_AMBIGUOUS,
        language=lang,
        question_text=_ambiguous_question(term, candidates, lang),
        follow_up_question=follow_up_question,
        context=context,
    )


def plan_unknown_term_after_answer(
    user, conversation, term: str, language: str | None
) -> dict | None:
    """Pregunta encadenada tras aceptar un hecho privado (p. ej. «galgo»)."""
    if not term or term_is_known(term, language):
        return None
    lang = _canonical(language)
    question = _unknown_question(term, lang)
    return _plan_unknown_term(
        user,
        conversation,
        term,
        lang,
        follow_up_question=question,
        allow_during_cooldown=True,
        allow_during_active=True,
    )


def _claim_value_text(claim: KnowledgeClaim, language: str) -> str:
    if claim.object_concept_id is not None and claim.object_concept is not None:
        return _concept_term(claim.object_concept, language)
    value = claim.object_value
    if value is None:
        return ""
    return value if isinstance(value, str) else str(value)


def _plan_contradiction(
    user, conversation, claim: KnowledgeClaim, language: str, *, now=None
) -> dict | None:
    subject = claim.subject_concept
    subject_term = _concept_term(subject, language)
    if not subject_term:
        return None
    candidates = list(
        KnowledgeClaim.objects.filter(
            subject_concept=subject,
            relation=claim.relation,
            claim_type=claim.claim_type,
            status="disputed",
        )
        .select_related("subject_concept", "object_concept")
        .order_by("created_at")
    )
    if len(candidates) < 2:
        return None
    options = []
    for item in candidates:
        value_text = _claim_value_text(item, language)
        if not value_text:
            continue
        options.append(
            {
                "claim_id": str(item.id),
                "polarity": item.polarity,
                "value_text": value_text,
                "term": value_text,
            }
        )
    if len(options) < 2:
        return None
    dedupe_key = f"contradiction:{subject.id}:{claim.relation}"
    if not _allowed(user, conversation, dedupe_key, now=now):
        return None
    if _is_es(language):
        question = f"Sobre {subject_term} he oído versiones distintas. ¿Cuál es la buena según tú?"
    else:
        question = (
            f"I've heard different versions about {subject_term}. "
            "Which one is right according to you?"
        )
    return _make_plan(
        gap_type=GAP_CONTRADICTION,
        language=language,
        question_text=question,
        follow_up_question=question,
        context={
            "dedupe_key": dedupe_key,
            "subject_concept_id": str(subject.id),
            "subject_term": subject_term,
            "relation": claim.relation,
            "options": options,
        },
        relation=claim.relation,
        subject_concept_id=subject.id,
    )


def _plan_missing_relation(
    user, conversation, claim: KnowledgeClaim, language: str, *, now=None
) -> dict | None:
    subject = claim.subject_concept
    part = claim.object_concept
    if part is None or claim.relation != "has_part":
        return None
    subject_term = _concept_term(subject, language)
    part_term = _concept_term(part, language)
    if not subject_term or not part_term:
        return None
    if KnowledgeClaim.objects.filter(
        subject_concept=subject,
        relation="uses",
        status__in=["accepted", "disputed"],
    ).exists():
        return None
    dedupe_key = f"missing_relation:{subject.id}:{part.id}:uses"
    if not _allowed(user, conversation, dedupe_key, now=now):
        return None
    question = (
        f"¿Para qué usa {subject_term} {part_term}?"
        if _is_es(language)
        else f"What does {subject_term} use {part_term} for?"
    )
    return _make_plan(
        gap_type=GAP_MISSING_RELATION,
        language=language,
        question_text=question,
        follow_up_question=question,
        context={
            "dedupe_key": dedupe_key,
            "subject_concept_id": str(subject.id),
            "subject_term": subject_term,
            "part_concept_id": str(part.id),
            "part_term": part_term,
        },
        relation="uses",
        subject_concept_id=subject.id,
    )


def _plan_low_confidence(
    user, conversation, claim: KnowledgeClaim, language: str, *, now=None
) -> dict | None:
    if claim.object_concept_id is not None and claim.object_concept is None:
        return None
    subject_term = _concept_term(claim.subject_concept, language)
    if not subject_term:
        return None
    dedupe_key = f"confidence:{claim.id}"
    if not _allowed(user, conversation, dedupe_key, now=now):
        return None
    question = (
        f"¿Me confirmas eso sobre {subject_term}?"
        if _is_es(language)
        else f"Can you confirm that about {subject_term}?"
    )
    return _make_plan(
        gap_type=GAP_LOW_CONFIDENCE,
        language=language,
        question_text=question,
        follow_up_question=question,
        context={
            "dedupe_key": dedupe_key,
            "claim_id": str(claim.id),
            "subject_term": subject_term,
            "value_text": _claim_value_text(claim, language),
            "relation": claim.relation,
        },
        relation=claim.relation,
        subject_concept_id=claim.subject_concept_id,
    )


def _plan_unanswered_question(
    user,
    conversation,
    answer,
    content: str,
    language: str,
    *,
    now=None,
) -> dict | None:
    normalized_question = normalized_term(content or "")
    if not normalized_question:
        return None
    question_hash = hashlib.sha256(normalized_question.encode("utf-8")).hexdigest()[:16]
    concepts = list(getattr(answer, "resolved_concepts", []) or [])
    concept = concepts[0] if concepts else None
    concept_id = str(concept.id) if concept is not None else None
    term = getattr(answer, "concept_term", None) or (
        _concept_term(concept, language) if concept is not None else None
    )
    dedupe_key = f"unanswered:{concept_id or question_hash}"
    if not _allowed(user, conversation, dedupe_key, now=now):
        return None
    question_text = (
        "No sé todavía. ¿Me lo cuentas?"
        if _is_es(language)
        else "I don't know yet. Will you tell me?"
    )
    return _make_plan(
        gap_type=GAP_UNANSWERED_QUESTION,
        language=language,
        question_text=question_text,
        follow_up_question=None,
        context={
            "dedupe_key": dedupe_key,
            "concept_id": concept_id,
            "term": term,
        },
        subject_concept_id=concept.id if concept is not None else None,
    )


def _quantity_question(attribute: str | None, language: str) -> str:
    label = (attribute or "").strip()
    if _is_es(language):
        return f"¿Cuántos {label}?" if label else "¿Cuántos?"
    return f"How many {label}?" if label else "How many?"


def _quantity_plan_from_claim(
    user,
    conversation,
    claim: KnowledgeClaim,
    text: str,
    language: str,
    *,
    allow_during_cooldown: bool = False,
    allow_during_active: bool = False,
    now=None,
) -> dict | None:
    subject_term = _concept_term(claim.subject_concept, language)
    target_relation = None
    attribute = None
    if claim.relation.startswith("has_quantity_"):
        if parse_quantity(claim.object_value) is not None:
            return None
        target_relation = claim.relation
        if isinstance(claim.object_value, str) and claim.object_value.strip():
            attribute = claim.object_value.strip()
        else:
            attribute = claim.relation.removeprefix("has_quantity_").replace("_", " ")
    elif (
        claim.relation == "has_part"
        and claim.object_concept_id is not None
        and not (claim.qualifiers or {}).get("quantity")
    ):
        match = _PLURAL_POSSESSION_RE.search(text or "")
        if match is None:
            return None
        attribute = match.group(1)
        attr_label = (
            _concept_term(claim.object_concept, language) or claim.object_concept.canonical_key
        )
        target_relation = canonicalize_relation(
            "has",
            object_concept=claim.object_concept.canonical_key or attr_label,
            language=language,
        )
        if not target_relation.startswith("has_quantity_"):
            return None
    else:
        return None

    dedupe_key = f"quantity:{claim.subject_concept_id}:{target_relation}"
    if not _allowed(
        user,
        conversation,
        dedupe_key,
        now=now,
        allow_during_cooldown=allow_during_cooldown,
        allow_during_active=allow_during_active,
    ):
        return None
    question = _quantity_question(attribute, language)
    context = {
        "dedupe_key": dedupe_key,
        "claim_id": str(claim.id),
        "target_relation": target_relation,
        "subject_concept_id": str(claim.subject_concept_id),
        "subject_term": subject_term,
        "attribute": attribute or "",
    }
    return _make_plan(
        gap_type=GAP_MISSING_QUANTITY,
        language=language,
        question_text=question,
        follow_up_question=question,
        context=context,
        relation=target_relation,
        attribute=attribute,
        subject_concept_id=claim.subject_concept_id,
    )


def plan_after_teaching(
    user,
    conversation,
    result,
    text: str,
    language: str | None,
    *,
    now=None,
) -> dict | None:
    """Detecta un hueco claro tras una enseñanza aceptada."""
    if result is None or getattr(result.outcome, "value", None) != "accepted":
        return None
    if user is None or not getattr(user, "is_authenticated", False):
        return None
    if result.contribution_id is None:
        return None
    lang = _canonical(language)
    facts = list(
        UserMemory.objects.filter(
            owner=user,
            source_contribution_id=result.contribution_id,
            valid_to__isnull=True,
        )
    )
    current = private_memory.current_memories(user)
    pet_name_fact = next((fact for fact in facts if fact.fact_type == "user.pet.name"), None)
    pet_name_row = (
        pet_name_fact or current.filter(entity_key="pet", fact_type="user.pet.name").first()
    )
    pet_name = pet_name_row.value_text if pet_name_row is not None else None
    has_breed = current.filter(entity_key="pet", fact_type="user.pet.breed").exists()
    if pet_name and not has_breed:
        dedupe_key = f"missing_private_fact:pet.breed:{normalized_term(pet_name)}"
        if _allowed(user, conversation, dedupe_key, now=now):
            question = (
                f"What breed is {pet_name}?" if not _is_es(lang) else f"¿Qué raza es {pet_name}?"
            )
            return _make_plan(
                gap_type=GAP_MISSING_PRIVATE_FACT,
                language=lang,
                question_text=question,
                follow_up_question=question,
                context={
                    "dedupe_key": dedupe_key,
                    "target_fact_type": "user.pet.breed",
                    "entity_key": "pet",
                    "pet_name": pet_name,
                },
            )

    breed_fact = next((fact for fact in facts if fact.fact_type == "user.pet.breed"), None)
    if breed_fact is not None and not term_is_known(breed_fact.value_text, lang):
        plan = _plan_unknown_term(
            user,
            conversation,
            breed_fact.value_text,
            lang,
            follow_up_question=_unknown_question(breed_fact.value_text, lang),
            now=now,
        )
        if plan is not None:
            return plan

    claims = list(
        KnowledgeClaim.objects.filter(
            sources__contribution_id=result.contribution_id,
            status__in=["accepted", "disputed"],
        )
        .distinct()
        .select_related("subject_concept", "object_concept")
        .order_by("created_at")
    )
    for claim in claims:
        plan = _quantity_plan_from_claim(user, conversation, claim, text, lang, now=now)
        if plan is not None:
            return plan
    for claim in claims:
        if claim.status != "accepted":
            continue
        plan = _plan_missing_relation(user, conversation, claim, lang, now=now)
        if plan is not None:
            return plan
    low_confidence_max = float(getattr(settings, "CURIOSITY_LOW_CONFIDENCE_MAX", 0.45))
    for claim in claims:
        if claim.status != "accepted":
            continue
        if float(claim.confidence) < low_confidence_max:
            plan = _plan_low_confidence(user, conversation, claim, lang, now=now)
            if plan is not None:
                return plan
    # Último recurso: lo intrínseco se guardó, pero el sujeto sigue sin
    # definición («El galgo es rápido» → «¿Me enseñas qué es «galgo»?»).
    for claim in claims:
        if claim.status != "accepted":
            continue
        subject = claim.subject_concept
        if _concept_has_definition(subject):
            continue
        subject_term = _concept_term(subject, lang)
        if not subject_term:
            continue
        plan = _plan_unknown_term(
            user,
            conversation,
            subject_term,
            lang,
            follow_up_question=_unknown_question(subject_term, lang),
            now=now,
        )
        if plan is not None:
            return plan
    return None


def plan_after_question(
    user,
    conversation,
    answer,
    content: str,
    language: str | None,
    *,
    now=None,
) -> dict | None:
    """Detecta un hueco tras una respuesta de recuperación."""
    if user is None or not getattr(user, "is_authenticated", False):
        return None
    if answer is None or getattr(answer.status, "value", None) == "rejected":
        return None
    status = getattr(answer.status, "value", None)
    lang = _canonical(answer.language or language)
    requested = _canonical(language)
    if status == "ambiguous":
        term = answer.ambiguous_term or _extract_unknown_term(content, requested)
        candidates = list(getattr(answer, "candidate_concepts", []) or [])
        if not term or not candidates:
            return None
        dedupe_key = f"ambiguous:{normalized_term(term)}"
        if not _allowed(user, conversation, dedupe_key, now=now):
            return None
        candidates_data = []
        for concept in candidates:
            terms = list(
                ConceptAlias.objects.filter(concept=concept)
                .order_by("created_at")
                .values_list("term", flat=True)[:5]
            )
            candidates_data.append(
                {
                    "concept_id": str(concept.id),
                    "canonical_key": concept.canonical_key,
                    "terms": terms,
                }
            )
        question = (
            f"¿A qué te refieres con «{term}»?"
            if _is_es(lang)
            else f"What do you mean by “{term}”?"
        )
        return _make_plan(
            gap_type=GAP_AMBIGUOUS,
            language=lang,
            question_text=question,
            follow_up_question=None,
            context={
                "dedupe_key": dedupe_key,
                "term": term,
                "original_question": content,
                "candidates": candidates_data,
            },
        )
    if status == "unknown":
        term = _extract_unknown_term(content, requested)
        if term and not term_is_known(term, requested):
            return _plan_unknown_term(
                user,
                conversation,
                term,
                lang,
                original_question=content,
                follow_up_question=None,
                now=now,
            )
        return _plan_unanswered_question(user, conversation, answer, content, lang, now=now)
    if status == "known":
        concepts = list(getattr(answer, "resolved_concepts", []) or [])
        requested_primary = _primary(requested)
        for concept in concepts:
            languages = {
                (lang_code or "").split("-")[0]
                for lang_code in ConceptAlias.objects.filter(concept=concept).values_list(
                    "language", flat=True
                )
            }
            if not languages or requested_primary in languages:
                continue
            term = answer.concept_term or _concept_term(concept, lang)
            if not term:
                continue
            dedupe_key = f"alias:{concept.id}:{requested_primary}"
            if not _allowed(user, conversation, dedupe_key, now=now):
                continue
            label = _language_label(requested, lang)
            question = (
                f"¿Cómo se dice «{term}» en {label}?"
                if _is_es(lang)
                else f"How do you say “{term}” in {label}?"
            )
            return _make_plan(
                gap_type=GAP_MISSING_ALIAS,
                language=lang,
                question_text=question,
                follow_up_question=question,
                context={
                    "dedupe_key": dedupe_key,
                    "concept_id": str(concept.id),
                    "term": term,
                    "target_language": requested_primary,
                },
                subject_concept_id=concept.id,
            )
    return None


def dismissal_outcome(language: str | None) -> PendingAnswerOutcome:
    lang = _canonical(language)
    return PendingAnswerOutcome(
        handled=True,
        pet_text="De acuerdo." if _is_es(lang) else "All right.",
        language=lang,
        outcome="social",
        intent="social",
        pending_status="dismissed",
    )


def answer_quantity(
    pending: PendingQuestion, content: str, language: str | None
) -> PendingAnswerOutcome | None:
    parsed = parse_quantity((content or "").strip())
    if parsed is None:
        return None
    quantity, _rest = parsed
    context = pending.context or {}
    claim = KnowledgeClaim.objects.filter(pk=context.get("claim_id")).first()
    if claim is None:
        return None
    target_relation = context.get("target_relation") or claim.relation
    if not target_relation.startswith("has_quantity_"):
        return None
    qualifiers = dict(claim.qualifiers or {})
    qualifiers.pop("quantity", None)
    claim.relation = target_relation
    claim.object_concept = None
    claim.object_value = quantity
    claim.value_language = _canonical(language)
    claim.qualifiers = qualifiers
    claim.save(
        update_fields=[
            "relation",
            "object_concept",
            "object_value",
            "value_language",
            "qualifiers",
            "updated_at",
        ]
    )
    if isinstance(quantity, float) and quantity.is_integer():
        quantity_text = str(int(quantity))
    else:
        quantity_text = str(quantity)
    lang = _canonical(language)
    subject = context.get("subject_term") or "Meli"
    attribute = context.get("attribute") or ""
    if _is_es(lang):
        noun = f" {attribute}" if attribute else ""
        pet_text = f"¡Gracias! Ahora sé que {subject} tiene {quantity_text}{noun}."
    else:
        noun = f" {attribute}" if attribute else ""
        pet_text = f"Thanks! Now I know that {subject} has {quantity_text}{noun}."
    return PendingAnswerOutcome(
        handled=True,
        pet_text=pet_text,
        language=lang,
        outcome="accepted",
        intent="teach",
        pending_status="answered",
    )


def answer_private_fact(
    pending: PendingQuestion, user, content: str, language: str | None
) -> PendingAnswerOutcome | None:
    if user is None or not getattr(user, "is_authenticated", False):
        return None
    raw = (content or "").strip()
    if "?" in raw or "¿" in raw:
        return None
    value = _PRIVATE_ANSWER_PREFIX_RE.sub("", raw).strip().strip("\"'“”«».,;:¡! ")
    if not value or len(value) > 200:
        return None
    context = pending.context or {}
    fact_type = context.get("target_fact_type") or "user.pet.breed"
    raw_fact = types.SimpleNamespace(
        fact_type=fact_type,
        entity=context.get("entity_key"),
        value=value,
        language=_canonical(language),
    )
    fact = private_memory.validate_fact(raw_fact, _canonical(language))
    if fact is None:
        return None
    lang = _canonical(language)
    with transaction.atomic():
        contribution = Contribution.objects.create(
            actor_type="user",
            submitted_by=user,
            language=lang,
            contribution_type="teaching",
            status="accepted",
            original_text=preserve_original(content),
        )
        private_memory.apply_facts(user, [fact], contribution=contribution)
    pet_name = (
        context.get("pet_name") or "tu mascota"
        if _is_es(lang)
        else (context.get("pet_name") or "your pet")
    )
    if _is_es(lang):
        pet_text = f"¡Gracias! Ahora sé que {pet_name} es {fact.value_text}."
    else:
        pet_text = f"Thanks! Now I know {pet_name} is {fact.value_text}."
    return PendingAnswerOutcome(
        handled=True,
        pet_text=pet_text,
        language=lang,
        outcome="accepted",
        intent="teach",
        pending_status="answered",
        contribution_id=contribution.id,
        concept_term=fact.value_text,
        learned_from_language=lang,
        related_term=fact.value_text if fact_type == "user.pet.breed" else None,
    )


def answer_alias(
    pending: PendingQuestion, content: str, language: str | None
) -> PendingAnswerOutcome | None:
    raw = (content or "").strip()
    if "?" in raw or "¿" in raw:
        return None
    value = _ALIAS_ANSWER_PREFIX_RE.sub("", raw).strip().strip("\"'“”«».,;:¡! ")
    if not value or len(value) > 200:
        return None
    context = pending.context or {}
    concept = Concept.objects.filter(pk=context.get("concept_id")).first()
    if concept is None:
        return None
    target_language = _canonical(context.get("target_language") or _primary(pending.language))
    ConceptAlias.objects.get_or_create(
        concept=concept,
        language=target_language,
        normalized_term=normalized_term(value),
        defaults={
            "term": preserve_original(value),
            "origin": "taught",
            "confidence": 0.7,
        },
    )
    lang = _canonical(language)
    term = context.get("term") or concept.canonical_key
    label = _language_label(target_language, lang)
    if _is_es(lang):
        pet_text = f"¡Gracias! Ahora sé que «{term}» en {label} se dice «{value}»."
    else:
        pet_text = f"Thanks! Now I know that “{term}” in {label} is “{value}”."
    return PendingAnswerOutcome(
        handled=True,
        pet_text=pet_text,
        language=lang,
        outcome="accepted",
        intent="teach",
        pending_status="answered",
        concept_term=value,
        learned_from_language=lang,
    )


def _unavailable_outcome(language: str | None) -> PendingAnswerOutcome:
    """Turno no procesado por error del proveedor: la pendiente se conserva."""
    from .conversation_flow import unavailable_text

    lang = _canonical(language)
    return PendingAnswerOutcome(
        handled=True,
        pet_text=unavailable_text(lang),
        language=lang,
        outcome="unavailable",
        intent="teach",
        pending_status="pending",
    )


def _defer_gate_for_answer(pending: PendingQuestion, user):
    """Gate de diferido para reprocesar: la conversación encadenará la
    siguiente pregunta con cooldown/activa exentos, igual que al enseñar."""

    def gate(kind: str, terms) -> bool:
        conversation = pending.conversation
        if kind == "ambiguous":
            return can_plan_ambiguous_question(
                user,
                conversation,
                terms,
                allow_during_cooldown=True,
                allow_during_active=True,
            )
        return can_plan_definition_question(
            user,
            conversation,
            terms,
            allow_during_cooldown=True,
            allow_during_active=True,
        )

    return gate


def _close_deferred_after_result(deferred: Contribution, result, resolved_status: str) -> None:
    """Estado final de la contribución diferida que se acaba de reprocesar."""
    new_ids = {
        str(value)
        for value in (
            getattr(result, "deferred_contribution_id", None),
            getattr(result, "ambiguous_contribution_id", None),
        )
        if value
    }
    if new_ids - {str(deferred.pk)}:
        status = "superseded"
    elif result.outcome.value in {"accepted", "duplicate", "disputed"}:
        status = resolved_status
    else:
        status = "expired"
    Contribution.objects.filter(
        pk=deferred.pk, status__in=list(_DEFERRED_CONTRIBUTION_STATUSES)
    ).update(status=status)


def _outcome_from_teach_result(result, language: str | None) -> PendingAnswerOutcome:
    ambiguous_terms = tuple(getattr(result, "ambiguous_terms", ()) or ())
    ambiguous_candidates = tuple(getattr(result, "ambiguous_candidates", ()) or ())
    lang = _canonical(language or result.language)
    return PendingAnswerOutcome(
        handled=True,
        pet_text=result.pet_text,
        language=result.language,
        outcome=result.outcome.value,
        intent="teach",
        pending_status="answered",
        contribution_id=result.contribution_id,
        concept_term=result.concept_term,
        learned_from_language=result.learned_from_language,
        deferred_terms=tuple(getattr(result, "deferred_terms", ()) or ()),
        deferred_contribution_id=getattr(result, "deferred_contribution_id", None),
        deferral_sentence=getattr(result, "deferral_sentence", "") or "",
        ambiguous_terms=ambiguous_terms,
        ambiguous_candidates=ambiguous_candidates,
        ambiguous_contribution_id=getattr(result, "ambiguous_contribution_id", None),
        ambiguous_question=(
            _ambiguous_question(ambiguous_terms[0], ambiguous_candidates, lang)
            if ambiguous_terms
            else ""
        ),
    )


def _answer_deferred_teaching(
    pending: PendingQuestion,
    content: str,
    language: str | None,
    provider,
    user,
    *,
    expected_status: str,
    resolved_status: str,
    reject_questions: bool,
) -> PendingAnswerOutcome | None:
    raw = (content or "").strip()
    if not raw:
        return None
    if reject_questions and ("?" in raw or "¿" in raw):
        return None
    context = pending.context or {}
    deferred_id = context.get("deferred_contribution_id")
    if not deferred_id:
        return None
    deferred = Contribution.objects.filter(pk=deferred_id, status=expected_status).first()
    if deferred is None or not (deferred.original_text or "").strip():
        return None
    original = deferred.original_text.strip()
    separator = "" if original.endswith((".", "!", "?")) else "."
    combined = f"{original}{separator} {raw}"
    from . import learning
    from .ai import AIProviderError

    try:
        result = learning.teach_pet(
            combined,
            language=_canonical(language or pending.language),
            provider=provider,
            submitted_by=user
            if user is not None and getattr(user, "is_authenticated", False)
            else None,
            defer_undefined=True,
            defer_gate=_defer_gate_for_answer(pending, user),
        )
    except AIProviderError:
        # No se cae a enseñar solo la definición (segunda extracción en el
        # mismo turno): se informa y la pendiente queda viva para reintentar.
        return _unavailable_outcome(language or pending.language)
    if result.outcome.value == "rejected":
        Contribution.objects.filter(
            pk=deferred.pk, status__in=list(_DEFERRED_CONTRIBUTION_STATUSES)
        ).update(status="expired")
        return None
    _close_deferred_after_result(deferred, result, resolved_status)
    return _outcome_from_teach_result(result, language or pending.language)


def answer_deferred_definition(
    pending: PendingQuestion,
    content: str,
    language: str | None,
    provider=None,
    user=None,
) -> PendingAnswerOutcome | None:
    """Respuesta a «¿qué es X?» cuando hay una enseñanza diferida por X.

    Se reprocesa la definición junto con el texto diferido en una sola
    extracción de este turno, para guardar definición y claims aplazados
    como una única enseñanza multi-concepto.
    """
    return _answer_deferred_teaching(
        pending,
        content,
        language,
        provider,
        user,
        expected_status="deferred_definition",
        resolved_status="resolved_definition",
        reject_questions=True,
    )


def answer_teaching_ambiguous(
    pending: PendingQuestion,
    content: str,
    language: str | None,
    provider=None,
    user=None,
) -> PendingAnswerOutcome | None:
    """Aclaración de sentido: reprocesa lo diferido junto a la aclaración."""
    return _answer_deferred_teaching(
        pending,
        content,
        language,
        provider,
        user,
        expected_status="deferred_ambiguous",
        resolved_status="resolved_ambiguous",
        reject_questions=False,
    )


def answer_ambiguous(
    pending: PendingQuestion,
    content: str,
    language: str | None,
    provider=None,
    user=None,
) -> PendingAnswerOutcome | None:
    context = pending.context or {}
    candidates = context.get("candidates") or []
    normalized_content = normalized_term(content or "")
    if not candidates or not normalized_content:
        return None
    chosen = None
    best_score = 0
    for candidate in candidates:
        terms = list(candidate.get("terms") or [])
        key = candidate.get("canonical_key") or ""
        terms.extend([key.replace("-", " "), key.replace("_", " "), key])
        for term in terms:
            normalized = normalized_term(str(term))
            if normalized and normalized in normalized_content and len(normalized) > best_score:
                chosen = candidate
                best_score = len(normalized)
    if chosen is None:
        return None
    original_question = context.get("original_question") or (content or "")
    from . import retrieval

    answer = retrieval.answer_question(
        f"{original_question} {chosen['canonical_key']}",
        language=pending.language or language,
        provider=provider,
        user=user,
    )
    return PendingAnswerOutcome(
        handled=True,
        pet_text=answer.pet_text,
        language=answer.language,
        outcome=answer.status.value,
        intent="question",
        pending_status="answered",
        concept_term=answer.concept_term,
        learned_from_language=answer.learned_from_language,
    )


def plan_after_pending_private(
    user, conversation, outcome: PendingAnswerOutcome, language: str | None
) -> dict | None:
    """Fase 4: responder una pregunta de Meli no encadena otra inmediatamente."""
    return None


def plan_after_dispute(
    user,
    conversation,
    result,
    language: str | None,
    *,
    now=None,
) -> dict | None:
    if result is None or getattr(result.outcome, "value", None) != "disputed":
        return None
    if user is None or not getattr(user, "is_authenticated", False):
        return None
    contribution_id = getattr(result, "contribution_id", None)
    if contribution_id is None:
        return None
    lang = _canonical(language)
    claims = list(
        KnowledgeClaim.objects.filter(
            sources__contribution_id=contribution_id,
            status="disputed",
        )
        .select_related("subject_concept", "object_concept")
        .distinct()
        .order_by("created_at")
    )
    for claim in claims:
        plan = _plan_contradiction(user, conversation, claim, lang, now=now)
        if plan is not None:
            return plan
    return None


_AFFIRMATIVE_RE = re.compile(
    r"^(?:s[ií]|claro|correcto|verdad|es\s+verdad|confirmo|exacto|por\s+supuesto|"
    r"yes|yeah|right|correct|sure|of\s+course|true)[!.,\s]*$",
    re.IGNORECASE,
)
_ORDINALS = {
    "primera": 0,
    "primero": 0,
    "first": 0,
    "1": 0,
    "1ª": 0,
    "1a": 0,
    "segunda": 1,
    "segundo": 1,
    "second": 1,
    "2": 1,
    "2ª": 1,
    "2a": 1,
    "tercera": 2,
    "tercero": 2,
    "third": 2,
    "3": 2,
    "3ª": 2,
    "3a": 2,
}


def _match_fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", (text or "").casefold())
    return " ".join("".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn").split())


def answer_contradiction(
    pending: PendingQuestion,
    content: str,
    language: str | None,
    provider=None,
    user=None,
) -> PendingAnswerOutcome | None:
    context = pending.context or {}
    options = list(context.get("options") or [])
    if len(options) < 2:
        return None
    raw = _match_fold(content or "")
    if not raw:
        return None
    chosen_index = None
    ordinal_tokens = raw.split()
    if len(ordinal_tokens) <= 4:
        for token in ordinal_tokens:
            if token in _ORDINALS:
                chosen_index = _ORDINALS[token]
                break
    chosen = None
    if chosen_index is not None and 0 <= chosen_index < len(options):
        chosen = options[chosen_index]
    if chosen is None:
        matches: list[tuple[int, dict]] = []
        for option in options:
            value_text = _match_fold(str(option.get("value_text") or ""))
            if not value_text:
                continue
            if value_text in raw or raw in value_text:
                matches.append((len(value_text), option))
            else:
                value_tokens = value_text.split()
                if value_tokens and all(token in raw for token in value_tokens):
                    matches.append((len(value_text), option))
        if matches:
            matches.sort(key=lambda item: item[0], reverse=True)
            if len(matches) == 1 or matches[0][0] > matches[1][0]:
                chosen = matches[0][1]
    if chosen is None:
        return None
    lang = _canonical(language or pending.language)
    subject_term = context.get("subject_term") or ""
    with transaction.atomic():
        chosen_claim = (
            KnowledgeClaim.objects.select_for_update().filter(pk=chosen.get("claim_id")).first()
        )
        if chosen_claim is None:
            return None
        contribution = Contribution.objects.create(
            actor_type="user"
            if user is not None and getattr(user, "is_authenticated", False)
            else "visitor",
            submitted_by=user
            if user is not None and getattr(user, "is_authenticated", False)
            else None,
            language=lang,
            contribution_type="teaching",
            status="accepted",
            original_text=preserve_original(content),
        )
        chosen_claim.sources.get_or_create(
            contribution=contribution, defaults={"modality": "asserted"}
        )
        chosen_claim.source_count = chosen_claim.sources.count()
        chosen_claim.save(update_fields=["source_count", "updated_at"])
        # La respuesta de una persona es evidencia a favor de su opción,
        # no un veredicto que retracte a las demás (plan de consenso): solo
        # la regla de consenso (o staff) cambia estados.
        from . import consensus

        consensus.consolidate_group(
            chosen_claim.subject_concept_id,
            chosen_claim.relation,
            chosen_claim.claim_type,
            chosen_claim.qualifiers,
        )
        chosen_claim.refresh_from_db()
        supported_now = chosen_claim.status == "accepted"
    if _is_es(lang):
        pet_text = (
            "¡Gracias! Lo tengo en cuenta y lo apunto como apoyo para esa versión."
            if not supported_now
            else "¡Gracias! Con el apoyo que tengo, me quedo con esa versión."
        )
        if subject_term:
            pet_text = f"¡Gracias! Lo apunto como apoyo sobre {subject_term}."
    else:
        pet_text = (
            "Thanks! I'll note that as support for that version."
            if not supported_now
            else "Thanks! With the support I have, I'll go with that version."
        )
        if subject_term:
            pet_text = f"Thanks! I'll note that as support about {subject_term}."
    return PendingAnswerOutcome(
        handled=True,
        pet_text=pet_text,
        language=lang,
        outcome="accepted",
        intent="teach",
        pending_status="answered",
        contribution_id=contribution.id,
        concept_term=subject_term or None,
        learned_from_language=lang,
    )


def answer_missing_relation(
    pending: PendingQuestion,
    content: str,
    language: str | None,
    provider=None,
    user=None,
) -> PendingAnswerOutcome | None:
    raw = (content or "").strip()
    if not raw or "?" in raw or "¿" in raw:
        return None
    context = pending.context or {}
    subject_term = context.get("subject_term")
    part_term = context.get("part_term")
    if not subject_term or not part_term:
        return None
    lang = _canonical(language or pending.language)
    answer = raw.strip(" .!¡?¿")
    answer = re.sub(r"^(?:para|to)\s+", "", answer, flags=re.IGNORECASE)
    if _is_es(lang):
        sentence = f"{subject_term} usa {part_term} para {answer}."
    else:
        sentence = f"{subject_term} uses {part_term} to {answer}."
    from . import learning
    from .ai import AIProviderError

    try:
        result = learning.teach_pet(
            sentence,
            language=lang,
            provider=provider,
            submitted_by=user
            if user is not None and getattr(user, "is_authenticated", False)
            else None,
        )
    except AIProviderError:
        return None
    if result.outcome.value == "rejected":
        return None
    return PendingAnswerOutcome(
        handled=True,
        pet_text=result.pet_text,
        language=result.language,
        outcome=result.outcome.value,
        intent="teach",
        pending_status="answered",
        contribution_id=result.contribution_id,
        concept_term=result.concept_term,
        learned_from_language=result.learned_from_language,
    )


def answer_low_confidence(
    pending: PendingQuestion,
    content: str,
    language: str | None,
    provider=None,
    user=None,
) -> PendingAnswerOutcome | None:
    context = pending.context or {}
    claim_id = context.get("claim_id")
    if not claim_id:
        return None
    raw = " ".join((content or "").split()).strip(" .,;:!¡?")
    if not _AFFIRMATIVE_RE.match(raw):
        return None
    lang = _canonical(language or pending.language)
    with transaction.atomic():
        claim = KnowledgeClaim.objects.select_for_update().filter(pk=claim_id).first()
        if claim is None:
            return None
        contribution = Contribution.objects.create(
            actor_type="user"
            if user is not None and getattr(user, "is_authenticated", False)
            else "visitor",
            submitted_by=user
            if user is not None and getattr(user, "is_authenticated", False)
            else None,
            language=lang,
            contribution_type="teaching",
            status="accepted",
            original_text=preserve_original(content),
        )
        ClaimSource.objects.get_or_create(
            claim=claim, contribution=contribution, defaults={"modality": "asserted"}
        )
        claim.confidence = min(0.95, max(claim.confidence, 0.55) + 0.05)
        claim.source_count = claim.sources.count()
        if claim.epistemic_status == "disputed":
            claim.epistemic_status = "told"
            claim.status = "accepted"
        claim.save(
            update_fields=[
                "status",
                "epistemic_status",
                "confidence",
                "source_count",
                "updated_at",
            ]
        )
    subject_term = context.get("subject_term") or ""
    if _is_es(lang):
        pet_text = "¡Gracias! Lo tomo como confirmado."
        if subject_term:
            pet_text = f"¡Gracias! Lo tomo como confirmado sobre {subject_term}."
    else:
        pet_text = "Thanks! I'll take that as confirmed."
        if subject_term:
            pet_text = f"Thanks! I'll take that as confirmed about {subject_term}."
    return PendingAnswerOutcome(
        handled=True,
        pet_text=pet_text,
        language=lang,
        outcome="accepted",
        intent="teach",
        pending_status="answered",
        contribution_id=contribution.id,
        concept_term=subject_term or None,
        learned_from_language=lang,
    )


def create_pending_row(plan: dict, conversation, owner_id, now=None) -> PendingQuestion | None:
    current = now or timezone.now()
    context = dict(plan.get("context") or {})
    dedupe_key = context.get("dedupe_key")
    if _dedupe_exists(conversation, dedupe_key):
        return None
    expires_at = current + timedelta(minutes=ttl_minutes())
    try:
        with transaction.atomic():
            return PendingQuestion.objects.create(
                conversation=conversation,
                owner_id=owner_id,
                gap_type=plan["gap_type"],
                status=PendingQuestion.Status.PENDING,
                subject_concept_id=plan.get("subject_concept_id"),
                relation=plan.get("relation"),
                attribute=plan.get("attribute"),
                language=plan["language"],
                question_text=plan["question_text"],
                context=context,
                asked_at=current,
                expires_at=expires_at,
            )
    except IntegrityError:
        return None


def persist_pending_state(
    conversation,
    user_message: Message | None,
    pending_resolution: dict | None,
    pending_plan: dict | None,
    *,
    owner_id,
    now=None,
    preserve_active: bool = False,
) -> str | None:
    """Resuelve/caduca la pendiente y crea la nueva dentro de `_persist_pair`.

    Devuelve la pregunta de seguimiento que debe guardarse en el mensaje del
    asistente (o None). Se ejecuta siempre dentro de la transacción del par.

    Con `preserve_active` (turno `unavailable` por error del proveedor) la
    pendiente viva no caduca: queda para el reintento y suma un intento.
    """
    current = now or timezone.now()
    if pending_resolution:
        status = pending_resolution.get("status") or PendingQuestion.Status.EXPIRED
        if status not in {"answered", "dismissed", "expired"}:
            status = PendingQuestion.Status.EXPIRED
        updates = {
            "status": status,
            "resolved_at": current,
            "updated_at": current,
        }
        if status in {"answered", "dismissed"} and user_message is not None:
            updates["answered_by_message"] = user_message
        resolved_rows = list(
            PendingQuestion.objects.filter(
                pk=pending_resolution.get("id"),
                conversation=conversation,
                status=PendingQuestion.Status.PENDING,
            )
        )
        PendingQuestion.objects.filter(
            pk__in=[row.pk for row in resolved_rows],
            conversation=conversation,
            status=PendingQuestion.Status.PENDING,
        ).update(**updates)
        # Red de seguridad: si una pendiente con enseñanza diferida se cierra
        # sin que su respuesta la haya resuelto, la diferida no queda viva.
        _expire_deferred_for_pending(resolved_rows)
    if preserve_active:
        for row in PendingQuestion.objects.filter(
            conversation=conversation, status=PendingQuestion.Status.PENDING
        ):
            row.attempts = (row.attempts or 0) + 1
            row.save(update_fields=["attempts", "updated_at"])
        if pending_plan is None:
            return None
    else:
        # Cualquier pendiente viva restante es un tema nuevo: caduca en silencio.
        remaining_rows = list(
            PendingQuestion.objects.filter(
                conversation=conversation, status=PendingQuestion.Status.PENDING
            )
        )
        _expire_deferred_for_pending(remaining_rows)
        PendingQuestion.objects.filter(
            pk__in=[row.pk for row in remaining_rows],
            status=PendingQuestion.Status.PENDING,
        ).update(
            status=PendingQuestion.Status.EXPIRED,
            resolved_at=current,
            updated_at=current,
        )
    if pending_plan is None:
        return None
    row = create_pending_row(pending_plan, conversation, owner_id, now=current)
    if row is None:
        return None
    return pending_plan.get("follow_up_question")
