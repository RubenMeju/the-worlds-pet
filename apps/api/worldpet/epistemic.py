"""Contrato epistémico de Fase 0 (definiciones puras, sin persistencia).

Fija el vocabulario que usarán las fases siguientes para distinguir lo que
Meli sabe, de dónde viene y cuánto se fía. No modifica todavía los modelos ni
el pipeline de aprendizaje: es la fuente única de constantes y validaciones
para que el contrato no viva solo en documentación.
"""

from enum import StrEnum


class EpistemicStatus(StrEnum):
    """Estado de una afirmación dentro de la creencia de Meli."""

    TOLD = "told"
    SUPPORTED = "supported"
    INFERRED = "inferred"
    DISPUTED = "disputed"
    RETRACTED = "retracted"


class Modality(StrEnum):
    """Cómo se presenta una afirmación en el mensaje de la persona."""

    ASSERTED = "asserted"
    REPORTED = "reported"
    HYPOTHETICAL = "hypothetical"
    QUESTION = "question"


class Quantifier(StrEnum):
    """Alcance de la afirmación (evita confundir «todos» con «suelen»)."""

    UNIVERSAL = "universal"
    TYPICAL = "typical"
    EXISTENTIAL = "existential"
    INSTANCE = "instance"
    UNKNOWN = "unknown"


class OriginKind(StrEnum):
    """Origen interno del contenido de un claim."""

    TAUGHT = "taught"
    INFERRED = "inferred"


class ConfidenceBand(StrEnum):
    """Nivel cualitativo de confianza para responder (nunca el número crudo)."""

    FIRM = "firm"
    TENTATIVE = "tentative"
    DOUBTFUL = "doubtful"


# Solo lo afirmado o citado puede persistirse como conocimiento; hipótesis y
# preguntas nunca se guardan como creencia.
PERSISTABLE_MODALITIES = frozenset({Modality.ASSERTED, Modality.REPORTED})
TEMPORARY_MODALITIES = frozenset({Modality.HYPOTHETICAL, Modality.QUESTION})
# Lo citado puede guardarse como procedencia, pero no se usa para inferir.
INFERENCE_MODALITIES = frozenset({Modality.ASSERTED})
# Un claim inferido se calcula al vuelo: no se persiste como claim enseñado.
PERSISTED_CLAIM_STATUSES = frozenset(
    {
        EpistemicStatus.TOLD,
        EpistemicStatus.SUPPORTED,
        EpistemicStatus.DISPUTED,
        EpistemicStatus.RETRACTED,
    }
)
DERIVED_ONLY_STATUSES = frozenset({EpistemicStatus.INFERRED})
# Solo premisas no retractadas ni disputadas pueden sostener una inferencia.
INFERABLE_PREMISE_STATUSES = frozenset(
    {EpistemicStatus.TOLD, EpistemicStatus.SUPPORTED}
)
# Estados en los que una afirmación todavía puede mostrarse como creencia.
USABLE_BELIEF_STATUSES = frozenset(
    {EpistemicStatus.TOLD, EpistemicStatus.SUPPORTED, EpistemicStatus.INFERRED}
)

DEFAULT_QUANTIFIER = Quantifier.TYPICAL
UNCERTAIN_QUANTIFIER = Quantifier.UNKNOWN
# P-07: umbrales provisionales para traducir confianza a nivel cualitativo.
FIRM_CONFIDENCE_MIN = 0.75
TENTATIVE_CONFIDENCE_MIN = 0.45
# Profundidad máxima de encadenamiento de reglas de la Fase 2.
INFERENCE_MAX_DEPTH = 3


def confidence_band(score: float) -> ConfidenceBand:
    """Traduce una confianza 0..1 a nivel cualitativo para la respuesta."""
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        raise ValueError("La confianza debe ser numérica.")
    if score < 0 or score > 1:
        raise ValueError("La confianza debe estar entre 0 y 1.")
    if score >= FIRM_CONFIDENCE_MIN:
        return ConfidenceBand.FIRM
    if score >= TENTATIVE_CONFIDENCE_MIN:
        return ConfidenceBand.TENTATIVE
    return ConfidenceBand.DOUBTFUL


def is_persistable_modality(modality: Modality | str) -> bool:
    return Modality(modality) in PERSISTABLE_MODALITIES


def is_inferable_modality(modality: Modality | str) -> bool:
    return Modality(modality) in INFERENCE_MODALITIES


def is_inferable_premise_status(status: EpistemicStatus | str) -> bool:
    return EpistemicStatus(status) in INFERABLE_PREMISE_STATUSES


def legacy_status_hint(status: str, source_count: int = 0) -> EpistemicStatus | None:
    """Pista de compatibilidad para filas antiguas, pendiente de migración.

    No se usa todavía en el pipeline: documenta la asignación prevista para
    las fases de migración. `proposed` y `rejected` no son creencias.
    """
    if status == "accepted":
        return EpistemicStatus.SUPPORTED if source_count >= 2 else EpistemicStatus.TOLD
    if status == "disputed":
        return EpistemicStatus.DISPUTED
    return None
