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
# Relaciones multivalor (enumerables): un sujeto puede tener varios objetos
# legítimos a la vez («un coche tiene motor, volante y freno»). Que dos
# claims compartan sujeto+relación con objetos distintos NO es contradicción;
# solo lo es afirmar y negar el mismo objeto en el mismo contexto.
MULTI_VALUED_RELATIONS = frozenset({"can", "has_part", "uses", "causes", "related_to"})
# Relaciones conocidas de un solo valor. Lo que no está aquí ni en
# MULTI_VALUED ni es `has_quantity_*` es una relación desconocida (slug
# libre que el extractor no supo encajar): se trata como multivalor para
# no autodisputar dos objetos distintos («recibe luz» / «recibe agua» se
# acusaban mutuamente y envenenaban preguntas enteras).
SINGLE_VALUED_RELATIONS = frozenset(
    {
        "instance_of",
        "subclass_of",
        "is_a",
        "lives_in",
        "located_in",
        "made_of",
        "has_property",
        # Legado: posesión/cantidad sin canonicalizar («tres corazones» /
        # «dos corazones» deben seguir disputándose).
        "has",
    }
)
# Relaciones de un solo valor al heredar propiedades (razonador Fase 2):
# dos valores distintos heredados de clases distintas sí son conflicto.
FUNCTIONAL_RELATIONS = frozenset({"has_property", "lives_in", "located_in", "made_of"})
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


def is_multi_valued_relation(relation: str) -> bool:
    if relation in MULTI_VALUED_RELATIONS:
        return True
    if relation in SINGLE_VALUED_RELATIONS or relation.startswith("has_quantity"):
        return False
    # Desconocida: conservadora en el sentido de no inventar contradicciones.
    return True


def is_functional_relation(relation: str) -> bool:
    """True si la relación admite un solo objeto por sujeto+contexto.

    Es el criterio por defecto (incluye `has_quantity_*` y relaciones
    legadas/desconocidas): todo lo no declarado multivalor es funcional.
    """
    return not is_multi_valued_relation(relation)


def values_conflict(
    relation: str,
    *,
    existing_object_key: tuple,
    existing_polarity: str,
    new_object_key: tuple,
    new_polarity: str,
) -> bool:
    """¿Entran en contradicción dos valores del mismo sujeto+relación+contexto?"""
    if is_multi_valued_relation(relation):
        return existing_object_key == new_object_key and existing_polarity != new_polarity
    return existing_object_key != new_object_key or existing_polarity != new_polarity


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
