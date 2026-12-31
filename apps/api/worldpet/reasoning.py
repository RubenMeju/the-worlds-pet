"""Razonador determinista de Fase 2: taxonomía, herencia y excepciones.

Las conclusiones se calculan al vuelo (no se persisten como claims) a partir
de premisas afirmadas, no retractadas y con cuantificador conocido. Reglas v1:

- R1: `subclass_of` transitiva, sin ciclos y con profundidad máxima 3.
- R2: `instance_of` hereda propiedades y pertenencia a superclases.
- R3: una excepción más específica manda sobre una regla general.

Prohibido: inferir desde `reported`, `disputed`, `retracted` o `is_a` legado;
transitar `causes`, `uses`, `has_part` o `related_to`; superar 3 saltos.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from .epistemic import INFERENCE_MAX_DEPTH, Quantifier
from .knowledge_semantics import (
    INHERITABLE_RELATIONS,
    InferenceRuleId,
)
from .models import Concept, KnowledgeClaim
from .relations import object_semantic_key, qualifiers_semantic_key

_TAXONOMY_RELATIONS = frozenset({"instance_of", "subclass_of"})
_INHERITABLE_QUANTIFIERS = frozenset({Quantifier.UNIVERSAL, Quantifier.TYPICAL})
_QUANTIFIER_RANK = {
    Quantifier.UNIVERSAL: 4,
    Quantifier.TYPICAL: 3,
    Quantifier.EXISTENTIAL: 2,
    Quantifier.INSTANCE: 2,
    Quantifier.UNKNOWN: 0,
}


@dataclass(frozen=True)
class DerivedFact:
    subject_concept_id: UUID
    relation: str
    object_concept_id: UUID | None
    object_value: object | None
    polarity: str
    quantifier: str
    qualifiers: dict
    rule_id: str
    premises: tuple[KnowledgeClaim, ...]
    confidence: float


@dataclass(frozen=True)
class ReasoningConflict:
    subject_concept_id: UUID
    relation: str
    reason: str
    premises: tuple[KnowledgeClaim, ...]


@dataclass(frozen=True)
class ReasoningResult:
    derived: tuple[DerivedFact, ...] = ()
    conflicts: tuple[ReasoningConflict, ...] = ()


def _inference_premise_query():
    return (
        KnowledgeClaim.objects.filter(
            status="accepted",
            modality="asserted",
            epistemic_status__in=["told", "supported"],
        )
        .exclude(quantifier="unknown")
        .select_related("subject_concept", "object_concept")
    )


def _taxonomy_edges(concept_ids: set[UUID]) -> list[KnowledgeClaim]:
    if not concept_ids:
        return []
    return list(
        _inference_premise_query().filter(
            subject_concept_id__in=concept_ids,
            relation__in=_TAXONOMY_RELATIONS,
            object_concept_id__isnull=False,
        )
    )


def _property_claims(concept_ids: set[UUID]) -> list[KnowledgeClaim]:
    if not concept_ids:
        return []
    return list(
        _inference_premise_query().filter(
            subject_concept_id__in=concept_ids,
            relation__in=INHERITABLE_RELATIONS,
        )
    )


def _min_confidence(claims: list[KnowledgeClaim] | tuple[KnowledgeClaim, ...]) -> float:
    return min((float(claim.confidence) for claim in claims), default=0.0)


def _weaker_quantifier(first: str, second: str) -> str:
    first_q = Quantifier(first) if first in Quantifier._value2member_map_ else Quantifier.UNKNOWN
    second_q = (
        Quantifier(second) if second in Quantifier._value2member_map_ else Quantifier.UNKNOWN
    )
    return (
        first
        if _QUANTIFIER_RANK[first_q] <= _QUANTIFIER_RANK[second_q]
        else second
    )


def _same_object(claim_or_relation: tuple[str, UUID | None, object], claim: KnowledgeClaim) -> bool:
    relation, object_concept_id, object_value = claim_or_relation
    return object_semantic_key(relation, object_concept_id, object_value) == object_semantic_key(
        claim.relation, claim.object_concept_id, claim.object_value
    )


def _claim_object_semantic(claim: KnowledgeClaim) -> tuple:
    return (
        claim.relation,
        object_semantic_key(claim.relation, claim.object_concept_id, claim.object_value),
    )


def _specificity_order(path_ids: list[UUID]) -> dict[UUID, int]:
    """Map concept id -> distancia desde el sujeto (0 = el propio sujeto)."""
    order: dict[UUID, int] = {}
    for index, concept_id in enumerate(path_ids):
        if concept_id not in order:
            order[concept_id] = index
    return order


def _inherit_for_target(
    target_id: UUID,
    taxonomy_claims: list[KnowledgeClaim],
    property_claims_by_subject: dict[UUID, list[KnowledgeClaim]],
    max_depth: int,
) -> tuple[list[DerivedFact], list[ReasoningConflict]]:
    # Caminos de pertenencia: target -instance_of/subclass_of-> clase ...
    outgoing: dict[UUID, list[KnowledgeClaim]] = {}
    for claim in taxonomy_claims:
        outgoing.setdefault(claim.subject_concept_id, []).append(claim)

    # BFS de ancestros con un camino representativo por clase (el más corto).
    paths: dict[UUID, tuple[KnowledgeClaim, ...]] = {}
    depth_by_concept: dict[UUID, int] = {target_id: 0}
    frontier: list[tuple[UUID, tuple[KnowledgeClaim, ...]]] = [(target_id, ())]
    while frontier:
        current_id, path = frontier.pop(0)
        depth = len(path)
        if depth >= max_depth:
            continue
        for edge in outgoing.get(current_id, ()):
            parent_id = edge.object_concept_id
            if parent_id is None:
                continue
            # Evitar ciclos: un ancestro ya visitado o volver al target.
            if parent_id == target_id or parent_id in depth_by_concept:
                continue
            new_path = (*path, edge)
            depth_by_concept[parent_id] = depth + 1
            paths[parent_id] = new_path
            frontier.append((parent_id, new_path))

    derived: list[DerivedFact] = []
    conflicts: list[ReasoningConflict] = []

    # R2: pertenencia a superclases (instance_of transitivo por subclass_of).
    # Solo se emite para caminos en los que el primer salto es instance_of.
    for ancestor_id, path in paths.items():
        if len(path) < 2 or path[0].relation != "instance_of":
            continue
        if any(edge.relation != "subclass_of" for edge in path[1:]):
            continue
        derived.append(
            DerivedFact(
                subject_concept_id=target_id,
                relation="instance_of",
                object_concept_id=ancestor_id,
                object_value=None,
                polarity="affirm",
                quantifier="instance",
                qualifiers={},
                rule_id=InferenceRuleId.INSTANCE_INHERITANCE.value,
                premises=path,
                confidence=_min_confidence(path),
            )
        )

    # R1: transitividad de subclass_of (solo caminos de subclases).
    for ancestor_id, path in paths.items():
        if len(path) < 2:
            continue
        if path[0].relation != "subclass_of" or any(
            edge.relation != "subclass_of" for edge in path
        ):
            continue
        quantifier = path[0].quantifier
        for edge in path[1:]:
            quantifier = _weaker_quantifier(quantifier, edge.quantifier)
        derived.append(
            DerivedFact(
                subject_concept_id=target_id,
                relation="subclass_of",
                object_concept_id=ancestor_id,
                object_value=None,
                polarity="affirm",
                quantifier=quantifier,
                qualifiers={},
                rule_id=InferenceRuleId.CLASS_TRANSITIVITY.value,
                premises=path,
                confidence=_min_confidence(path),
            )
        )

    # R3: propiedades heredadas con excepciones más específicas.
    property_by_subject = property_claims_by_subject
    # Reunir candidatos por (relation, qualifiers).
    raw_candidates: dict[tuple, list[tuple[int, KnowledgeClaim, tuple[KnowledgeClaim, ...]]]] = {}
    for ancestor_id, path in paths.items():
        for claim in property_by_subject.get(ancestor_id, ()):
            if claim.quantifier not in _INHERITABLE_QUANTIFIERS:
                continue
            key = (claim.relation, qualifiers_semantic_key(claim.qualifiers))
            raw_candidates.setdefault(key, []).append((len(path), claim, path))

    # Claims explícitos en sujeto/ancestros con su profundidad de especificidad.
    explicit_by_key: dict[tuple, list[tuple[int, KnowledgeClaim]]] = {}
    for concept_id in [target_id, *depth_by_concept]:
        for claim in property_by_subject.get(concept_id, ()):
            key = (claim.relation, qualifiers_semantic_key(claim.qualifiers))
            explicit_by_key.setdefault(key, []).append(
                (depth_by_concept.get(concept_id, 0), claim)
            )

    functional_relations = {
        "has_property",
        "lives_in",
        "located_in",
        "made_of",
    }
    normalized: list[DerivedFact] = list(derived)

    for (relation, _qkey), candidates in raw_candidates.items():
        explicit = explicit_by_key.get((relation, _qkey), [])
        filtered: list[tuple[int, KnowledgeClaim, tuple[KnowledgeClaim, ...]]] = []
        for depth, claim, path in candidates:
            candidate_obj = (claim.relation, claim.object_concept_id, claim.object_value)
            blocked = False
            for blocker_depth, blocker in explicit:
                if blocker_depth >= depth:
                    continue
                same_obj = _same_object(candidate_obj, blocker)
                if same_obj and blocker.polarity == claim.polarity:
                    blocked = True  # ya existe un claim más específico idéntico
                    break
                if same_obj and blocker.polarity != claim.polarity:
                    blocked = True  # excepción más específica
                    break
            if not blocked:
                filtered.append((depth, claim, path))
        if not filtered:
            continue

        # Agrupar por objeto semántico + polaridad, conservando la profundidad mínima.
        grouped: dict[tuple, tuple[int, KnowledgeClaim, tuple[KnowledgeClaim, ...]]] = {}
        for depth, claim, path in filtered:
            key = (
                claim.polarity,
                object_semantic_key(claim.relation, claim.object_concept_id, claim.object_value),
            )
            existing = grouped.get(key)
            if existing is None or depth < existing[0]:
                grouped[key] = (depth, claim, path)
        if not grouped:
            continue

        # Misma propiedad con polaridad opuesta: gana la más específica; empate = conflicto.
        by_object: dict[tuple, list[tuple[int, str, KnowledgeClaim, tuple[KnowledgeClaim, ...]]]] = {}
        for (polarity, obj_key), (depth, claim, path) in grouped.items():
            by_object.setdefault(obj_key, []).append((depth, polarity, claim, path))
        winners: list[tuple[int, KnowledgeClaim, tuple[KnowledgeClaim, ...]]] = []
        for obj_key, entries in by_object.items():
            entries.sort(key=lambda entry: entry[0])
            best_depth = entries[0][0]
            closest = [entry for entry in entries if entry[0] == best_depth]
            if len(closest) > 1:
                conflicts.append(
                    ReasoningConflict(
                        subject_concept_id=target_id,
                        relation=relation,
                        reason="multiple_inheritance_conflict",
                        premises=tuple(entry[2] for entry in closest),
                    )
                )
                continue
            _depth, _polarity, claim, path = closest[0]
            winners.append((best_depth, claim, path))

        if relation in functional_relations and winners:
            min_depth = min(entry[0] for entry in winners)
            closest = [entry for entry in winners if entry[0] == min_depth]
            distinct_objects = {
                object_semantic_key(entry[1].relation, entry[1].object_concept_id, entry[1].object_value)
                for entry in closest
            }
            if len(distinct_objects) > 1:
                conflicts.append(
                    ReasoningConflict(
                        subject_concept_id=target_id,
                        relation=relation,
                        reason="multiple_inheritance_conflict",
                        premises=tuple(entry[1] for entry in closest),
                    )
                )
                continue
            winners = closest

        for _depth, claim, path in winners:
            normalized.append(
                DerivedFact(
                    subject_concept_id=target_id,
                    relation=claim.relation,
                    object_concept_id=claim.object_concept_id,
                    object_value=claim.object_value,
                    polarity=claim.polarity,
                    quantifier=claim.quantifier,
                    qualifiers=dict(claim.qualifiers or {}),
                    rule_id=InferenceRuleId.INSTANCE_INHERITANCE.value,
                    premises=(*path, claim),
                    confidence=_min_confidence((*path, claim)),
                )
            )

    return normalized, conflicts


def infer_for_concepts(
    concept_ids,
    *,
    max_depth: int = INFERENCE_MAX_DEPTH,
) -> ReasoningResult:
    """Calcula hechos derivados y conflictos de herencia para los conceptos dados."""
    ids = {cid for cid in concept_ids if cid is not None}
    if not ids:
        return ReasoningResult()
    # Cargar taxonomía y propiedades de la vecindad explorada (BFS acotado).
    seen_ids: set[UUID] = set(ids)
    frontier = set(ids)
    all_taxonomy: dict[UUID, KnowledgeClaim] = {}
    for _ in range(max_depth):
        edges = _taxonomy_edges(frontier)
        new_frontier: set[UUID] = set()
        for edge in edges:
            all_taxonomy[edge.id] = edge
            parent_id = edge.object_concept_id
            if parent_id is not None and parent_id not in seen_ids:
                seen_ids.add(parent_id)
                new_frontier.add(parent_id)
        frontier = new_frontier
        if not frontier:
            break
    # Añadir los sujetos de taxonomía de la vecindad por si hay más aristas.
    taxonomy_claims = list(all_taxonomy.values())
    property_claims = _property_claims(seen_ids)
    property_by_subject: dict[UUID, list[KnowledgeClaim]] = {}
    for claim in property_claims:
        property_by_subject.setdefault(claim.subject_concept_id, []).append(claim)

    derived: list[DerivedFact] = []
    conflicts: list[ReasoningConflict] = []
    seen_facts: set[tuple] = set()
    for concept_id in ids:
        facts, conflicts_for_concept = _inherit_for_target(
            concept_id, taxonomy_claims, property_by_subject, max_depth
        )
        for fact in facts:
            key = (
                fact.subject_concept_id,
                fact.relation,
                fact.object_concept_id,
                object_semantic_key(fact.relation, fact.object_concept_id, fact.object_value),
                fact.polarity,
                qualifiers_semantic_key(fact.qualifiers),
            )
            if key in seen_facts:
                continue
            seen_facts.add(key)
            derived.append(fact)
        conflicts.extend(conflicts_for_concept)
    return ReasoningResult(derived=tuple(derived), conflicts=tuple(conflicts))


def would_create_taxonomy_cycle(subject_concept_id: UUID, superclass_id: UUID) -> bool:
    """True si añadir subject subclass_of superclass cierra un ciclo."""
    if subject_concept_id == superclass_id:
        return True
    visited: set[UUID] = set()
    frontier = {superclass_id}
    while frontier and len(visited) < 256:
        if subject_concept_id in frontier:
            return True
        visited |= frontier
        claims = _inference_premise_query().filter(
            subject_concept_id__in=frontier,
            relation="subclass_of",
            object_concept_id__isnull=False,
        )
        next_frontier = {
            claim.object_concept_id
            for claim in claims
            if claim.object_concept_id is not None and claim.object_concept_id not in visited
        }
        frontier = next_frontier
    return False


def concept_ids_for_terms(terms: list[str]) -> set[UUID]:
    """Helper de depuración/tests: ids de Concept por canonical_key dado."""
    return set(Concept.objects.filter(canonical_key__in=terms).values_list("id", flat=True))
