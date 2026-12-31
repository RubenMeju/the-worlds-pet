"""Contrato semántico de Fase 0: relaciones y reglas de inferencia seguras."""

from enum import StrEnum


class RelationFamily(StrEnum):
    TAXONOMY_INSTANCE = "instance_of"
    TAXONOMY_CLASS = "subclass_of"
    DESCRIPTIVE = "descriptive"
    STRUCTURAL = "structural"


class InferenceRuleId(StrEnum):
    CLASS_TRANSITIVITY = "R1_class_transitivity"
    INSTANCE_INHERITANCE = "R2_instance_inheritance"
    EXCEPTION_OVERRIDE = "R3_exception_override"


# Predicados canónicos existentes + separación taxonómica de Fase 2.
CANONICAL_RELATIONS = frozenset(
    {
        "instance_of",
        "subclass_of",
        "is_a",  # legado: se conserva como afirmación directa, no infiere
        "can",
        "has_part",
        "uses",
        "lives_in",
        "located_in",
        "made_of",
        "causes",
        "has_property",
        "related_to",
    }
)
# Relaciones que pueden usarse como premisa en el razonador de Fase 2.
INFERENCE_RELATIONS = frozenset({"instance_of", "subclass_of", "can", "has_part"})
# Solo la jerarquía de clases es transitiva; nunca causas, usos ni partes.
TRANSITIVE_RELATIONS = frozenset({"subclass_of"})
LEGACY_AMBIGUOUS_RELATIONS = frozenset({"is_a"})
# Familias de las que se puede heredar propiedad con excepciones más específicas.
INHERITABLE_RELATIONS = frozenset(
    {"can", "has_part", "lives_in", "located_in", "made_of", "has_property"}
)
INFERENCE_RULES = {
    InferenceRuleId.CLASS_TRANSITIVITY: (
        "subclass_of es transitiva, sin ciclos y con profundidad limitada"
    ),
    InferenceRuleId.INSTANCE_INHERITANCE: (
        "un instance_of hereda propiedades de sus clases con cuantificador no desconocido"
    ),
    InferenceRuleId.EXCEPTION_OVERRIDE: (
        "una excepción más específica manda sobre la regla general; no es disputa"
    ),
}


def is_legacy_ambiguous_relation(relation: str) -> bool:
    return relation in LEGACY_AMBIGUOUS_RELATIONS


def is_inferable_relation(relation: str) -> bool:
    return relation in INFERENCE_RELATIONS


def is_transitive_relation(relation: str) -> bool:
    return relation in TRANSITIVE_RELATIONS


def relation_family(relation: str) -> RelationFamily | None:
    if relation == "instance_of":
        return RelationFamily.TAXONOMY_INSTANCE
    if relation == "subclass_of":
        return RelationFamily.TAXONOMY_CLASS
    if relation in INHERITABLE_RELATIONS:
        return RelationFamily.DESCRIPTIVE
    if relation in {"has_part", "uses"}:
        return RelationFamily.STRUCTURAL
    return None
