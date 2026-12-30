"""Curiosidad equilibrada de Meli (S3, PROJECT_SPEC §8.1).

Detección determinista de huecos, plantillas localizadas y una sola pregunta
pendiente por conversación. La IA no redacta la pregunta en v1 (degradado
seguro): todo sale de plantillas del backend y no añade llamadas. La
respuesta de la persona se procesa primero contra el hueco; si es tema nuevo
el hueco caduca en silencio.
"""

from __future__ import annotations

import re
import types
from dataclasses import dataclass
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from . import private_memory
from .models import (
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


def expire_stale(conversation, now=None) -> int:
    current = now or timezone.now()
    return PendingQuestion.objects.filter(
        conversation=conversation,
        status=PendingQuestion.Status.PENDING,
        expires_at__lte=current,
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
    today_count = PendingQuestion.objects.filter(owner=user, asked_at__date=current.date()).count()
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
        if not term or term_is_known(term, requested):
            return None
        return _plan_unknown_term(
            user,
            conversation,
            term,
            lang,
            original_question=content,
            follow_up_question=None,
            now=now,
        )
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
    if outcome.related_term is None:
        return None
    return plan_unknown_term_after_answer(user, conversation, outcome.related_term, language)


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
) -> str | None:
    """Resuelve/caduca la pendiente y crea la nueva dentro de `_persist_pair`.

    Devuelve la pregunta de seguimiento que debe guardarse en el mensaje del
    asistente (o None). Se ejecuta siempre dentro de la transacción del par.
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
        PendingQuestion.objects.filter(
            pk=pending_resolution.get("id"),
            conversation=conversation,
            status=PendingQuestion.Status.PENDING,
        ).update(**updates)
    # Cualquier pendiente viva restante es un tema nuevo: caduca en silencio.
    PendingQuestion.objects.filter(
        conversation=conversation, status=PendingQuestion.Status.PENDING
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
