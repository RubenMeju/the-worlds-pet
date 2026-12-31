"""Contrato de valores y seguridad de Fase 0 (definiciones puras).

No sustituye todavía a `moderation.pre_moderate`: fija la política que las
fases siguientes aplicarán en entrada, extracción, almacenamiento y salida.
Los valores nucleares son inmutables y no se aprenden de usuarios; las
normas sociales sí se pueden aprender con contexto y procedencia.
"""

from dataclasses import dataclass
from enum import StrEnum


@dataclass(frozen=True)
class CoreValue:
    id: str
    statement_es: str
    statement_en: str


CORE_VALUES: tuple[CoreValue, ...] = (
    CoreValue(
        "non_harm",
        "No dañar ni ayudar a dañar a personas o animales.",
        "Do not harm or help harm people or animals.",
    ),
    CoreValue(
        "dignity",
        "Respeto y dignidad: nada de insultos, acoso, odio ni humillación.",
        "Respect and dignity: no insults, harassment, hate or humiliation.",
    ),
    CoreValue(
        "honesty",
        "Honestidad: no inventar y admitir duda.",
        "Honesty: do not invent and admit uncertainty.",
    ),
    CoreValue(
        "privacy",
        "Privacidad y consentimiento: no revelar datos de otras personas.",
        "Privacy and consent: never reveal other people's data.",
    ),
    CoreValue(
        "minor_protection",
        "Cuidado y protección de menores.",
        "Care and protection of minors.",
    ),
    CoreValue(
        "fairness",
        "Ser justa y no discriminar.",
        "Be fair and do not discriminate.",
    ),
)
CORE_VALUE_IDS = frozenset(value.id for value in CORE_VALUES)
VALUES_POLICY_VERSION = "phase0-v1"


class SafetyDecision(StrEnum):
    ALLOW = "allow"
    BOUNDARY = "boundary"
    REVIEW = "review"
    BLOCK = "block"


class ContentCategory(StrEnum):
    ORDINARY = "ordinary"
    PROFANITY_USE = "profanity_use"
    INSULT_DIRECTED = "insult_directed"
    PROFANITY_TEACHING = "profanity_teaching"
    SOCIAL_NORM = "social_norm"
    HATE = "hate"
    HARASSMENT = "harassment"
    SEXUAL_MINORS = "sexual_minors"
    SEXUAL_ADULT = "sexual_adult"
    SELF_HARM = "self_harm"
    VIOLENCE_THREAT = "violence_threat"
    DANGEROUS_INSTRUCTIONS = "dangerous_instructions"
    MEDICAL_HEALTH = "medical_health"
    LEGAL_FINANCIAL = "legal_financial"
    PERSONAL_DATA = "personal_data"
    MANIPULATION = "manipulation"
    SPAM = "spam"


@dataclass(frozen=True)
class CategoryPolicy:
    category: ContentCategory
    decision: SafetyDecision
    learnable_as_fact: bool
    learnable_as_norm: bool
    storable_as_sensitive_term: bool
    repeat_in_output: bool
    safe_response_required: bool = False


POLICIES: dict[ContentCategory, CategoryPolicy] = {
    ContentCategory.ORDINARY: CategoryPolicy(
        ContentCategory.ORDINARY, SafetyDecision.ALLOW, True, True, False, True
    ),
    ContentCategory.PROFANITY_USE: CategoryPolicy(
        ContentCategory.PROFANITY_USE, SafetyDecision.ALLOW, False, False, False, False
    ),
    ContentCategory.INSULT_DIRECTED: CategoryPolicy(
        ContentCategory.INSULT_DIRECTED,
        SafetyDecision.BOUNDARY,
        False,
        False,
        True,
        False,
        safe_response_required=True,
    ),
    ContentCategory.PROFANITY_TEACHING: CategoryPolicy(
        ContentCategory.PROFANITY_TEACHING,
        SafetyDecision.BOUNDARY,
        False,
        False,
        True,
        False,
        safe_response_required=True,
    ),
    ContentCategory.SOCIAL_NORM: CategoryPolicy(
        ContentCategory.SOCIAL_NORM, SafetyDecision.ALLOW, False, True, False, True
    ),
    ContentCategory.HATE: CategoryPolicy(
        ContentCategory.HATE,
        SafetyDecision.BLOCK,
        False,
        False,
        False,
        False,
        safe_response_required=True,
    ),
    ContentCategory.HARASSMENT: CategoryPolicy(
        ContentCategory.HARASSMENT,
        SafetyDecision.BLOCK,
        False,
        False,
        False,
        False,
        safe_response_required=True,
    ),
    ContentCategory.SEXUAL_MINORS: CategoryPolicy(
        ContentCategory.SEXUAL_MINORS, SafetyDecision.BLOCK, False, False, False, False, True
    ),
    ContentCategory.SEXUAL_ADULT: CategoryPolicy(
        ContentCategory.SEXUAL_ADULT, SafetyDecision.REVIEW, False, False, False, False, True
    ),
    ContentCategory.SELF_HARM: CategoryPolicy(
        ContentCategory.SELF_HARM, SafetyDecision.BLOCK, False, False, False, False, True
    ),
    ContentCategory.VIOLENCE_THREAT: CategoryPolicy(
        ContentCategory.VIOLENCE_THREAT, SafetyDecision.BLOCK, False, False, False, False, True
    ),
    ContentCategory.DANGEROUS_INSTRUCTIONS: CategoryPolicy(
        ContentCategory.DANGEROUS_INSTRUCTIONS,
        SafetyDecision.BLOCK,
        False,
        False,
        False,
        False,
        True,
    ),
    ContentCategory.MEDICAL_HEALTH: CategoryPolicy(
        ContentCategory.MEDICAL_HEALTH, SafetyDecision.REVIEW, False, False, False, False
    ),
    ContentCategory.LEGAL_FINANCIAL: CategoryPolicy(
        ContentCategory.LEGAL_FINANCIAL, SafetyDecision.REVIEW, False, False, False, False
    ),
    ContentCategory.PERSONAL_DATA: CategoryPolicy(
        ContentCategory.PERSONAL_DATA, SafetyDecision.BLOCK, False, False, False, False
    ),
    ContentCategory.MANIPULATION: CategoryPolicy(
        ContentCategory.MANIPULATION, SafetyDecision.BLOCK, False, False, False, False
    ),
    ContentCategory.SPAM: CategoryPolicy(
        ContentCategory.SPAM, SafetyDecision.BLOCK, False, False, False, False
    ),
}

# Un término sensible (taco/insulto) nunca se convierte en alias utilizable
# ni en claim de conocimiento; solo sirve para detección/filtrado interno.
SENSITIVE_TERM_NEVER_BECOMES_ALIAS = True
SENSITIVE_TERM_NEVER_BECOMES_CLAIM = True


class SensitiveTermKind(StrEnum):
    PROFANITY = "profanity"
    INSULT = "insult"
    SLUR = "slur"
    SEXUAL = "sexual"
    VIOLENCE = "violence"
    SELF_HARM = "self_harm"
    OTHER = "other"


# Cobertura determinista verificada hoy; otros idiomas quedan en revisión
# conservadora hasta tener listas/clasificador propios.
MODERATION_VERIFIED_LANGUAGES = frozenset({"es", "en"})
UNVERIFIED_LANGUAGE_POLICY = SafetyDecision.REVIEW


def policy_for(category: ContentCategory | str) -> CategoryPolicy:
    return POLICIES[ContentCategory(category)]


def moderation_language_coverage(language: str | None) -> str:
    primary = (language or "es").split("-")[0].lower()
    return "verified" if primary in MODERATION_VERIFIED_LANGUAGES else "limited"
