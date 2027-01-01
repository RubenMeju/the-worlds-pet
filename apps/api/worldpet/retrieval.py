"""
Recuperación de memoria y respuesta a preguntas (Fase 2, Sprint 2).

Principio rector: **el backend decide qué sabe la mascota**. El proveedor
de IA solo redacta cuando el servicio ya ha recuperado claims aceptados
suficientes; nunca rellena una ausencia de memoria (spec §3/§7/§8).

Flujo:
1. Resolver términos de la pregunta contra alias (búsqueda exacta
   normalizada; sin IA en esta fase).
2. Desambiguar por contexto (otros alias de la pregunta); si no basta →
   AMBIGUOUS: no se mezclan conceptos ni se elige arbitrariamente.
3. Recuperar claims aceptados/disputados del concepto (acotado) con sus
   fuentes (procedencia interna; jamás se expone a personas).
4. Clasificar en backend: KNOWN | DISPUTED | UNKNOWN | AMBIGUOUS.
5. Solo en KNOWN se llama al proveedor (`generate_pet_response`) vía
   `ai_usage.invoke_and_record`, con refs opacas c1..cn; la respuesta se
   valida (refs ⊆ permitidas) y ante cualquier fallo se responde con una
   plantilla conservadora construida desde el claim almacenado.

Limitaciones conocidas (ver docs/architecture/collective-memory.md):
- Sin alias en el idioma de la pregunta para el concepto → UNKNOWN
  (la propuesta de concepto por IA llega con la enseñanza, Fase D).
- La clasificación de contradicción se acota a la relación que pide la
  pregunta cuando esta es reconocible (p. ej. cantidades con «cuántos»);
  en preguntas generales considera los claims recuperados del concepto
  (máx. `MAX_RETRIEVED_CLAIMS`). Las relaciones multivalor (`has_part`,
  `can`, `uses`…) no se contradicen por tener objetos distintos.
- La validación de la redacción es estructural (refs permitidas), no una
  verificación semántica perfecta del texto generado.
"""

import re
import unicodedata
from dataclasses import dataclass, field
from enum import StrEnum

from django.db.models import Case, IntegerField, Prefetch, Q, Value, When

from . import consensus, private_memory, reasoning, services, working_memory
from . import personality as personality_service
from .ai import (
    AIProviderError,
    GeneratePetResponseInput,
    MemoryClaim,
    MemoryContext,
    PersonalitySummary,
    PetResponse,
    PetStateInput,
)
from .ai_usage import invoke_and_record
from .epistemic import confidence_band
from .knowledge_semantics import is_multi_valued_relation
from .models import ClaimSource, Concept, ConceptAlias, KnowledgeClaim
from .moderation import ModerationDecision, moderate_output, pre_moderate, response_text
from .relations import object_semantic_key, qualifiers_semantic_key
from .textnorm import (
    alias_variants,
    canonicalize_language_tag,
    normalized_term,
    pluralize_last_token,
    singularize_last_token,
    strip_discourse_leads,
    synonym_group,
)

# Cotas de claims recuperados por respuesta (provisional, Fase C/S2d).
# 12 (no 5): una enumeración enseñada («motor, volante, acelerador y
# freno» + ruedas…) no debe quedar truncada por el tope; el orden prioriza
# la relación preguntada, así que la cuota sigue acotando el contexto.
MAX_RETRIEVED_CLAIMS = 12
MAX_MULTI_CONCEPT_CLAIMS = 12

_UNKNOWN_TEMPLATES = {
    "es": "No sé todavía. ¿Me lo cuentas?",
    "en": "I don't know yet. Will you tell me?",
}
_DISPUTED_TEMPLATES = {
    "es": (
        "He oído versiones contradictorias sobre eso, "
        "así que todavía no te puedo dar una respuesta segura."
    ),
    "en": ("I've heard contradictory things about that, so I can't give you a safe answer yet."),
}
_AMBIGUOUS_TEMPLATES = {
    "es": "Eso puede referirse a varias cosas. ¿A cuál te refieres?",
    "en": "That could mean several things. Which one do you mean?",
}
_FALLBACK_TEMPLATES = {
    "es": "{object_text}",
    "en": "{object_text}",
}
_REJECTED_TEMPLATES = {
    "es": "No puedo responder a eso. Prueba a preguntarlo de otra forma.",
    "en": "I can't answer that. Try asking in another way.",
}


class KnowledgeStatus(StrEnum):
    KNOWN = "known"
    DISPUTED = "disputed"
    UNKNOWN = "unknown"
    AMBIGUOUS = "ambiguous"
    REJECTED = "rejected"


@dataclass
class RetrievedClaim:
    ref: str  # opaca interna (c1, c2…): nunca se expone al usuario
    claim: KnowledgeClaim | None = None
    object_text: str = ""
    source_languages: tuple[str, ...] = ()
    subject_text: str = ""
    # Fase 2: hecho derivado por el razonador (sin fila en knowledge_claims).
    derived: reasoning.DerivedFact | None = None


@dataclass
class RetrievalResult:
    status: KnowledgeStatus
    language: str  # idioma de respuesta resuelto (BCP 47)
    concept: Concept | None = None
    claims: list[RetrievedClaim] = field(default_factory=list)
    ambiguous_term: str | None = None
    candidate_count: int = 0
    concepts: list[Concept] = field(default_factory=list)
    candidate_concepts: list[Concept] = field(default_factory=list)
    reverse: bool = False
    # Memoria privada del usuario de la petición: contexto para personalizar
    # (incluye su nombre) y hechos que responden directamente a la pregunta.
    private_facts: list = field(default_factory=list)
    private_matches: list = field(default_factory=list)
    # Partes de una pregunta compuesta sin conocimiento recuperable.
    unanswered_parts: list[str] = field(default_factory=list)
    reasoning_conflicts: list = field(default_factory=list)
    used_referents: bool = False


@dataclass
class AnswerResult:
    status: KnowledgeStatus
    pet_text: str
    language: str
    ai_used: bool = False
    concept_term: str | None = None
    learned_from_language: str | None = None
    ambiguous_term: str | None = None
    candidate_count: int = 0
    resolved_concepts: list = field(default_factory=list)
    candidate_concepts: list = field(default_factory=list)
    unanswered_parts: list[str] = field(default_factory=list)
    used_referents: bool = False


# --- Resolución de conceptos por alias ----------------------------------------


@dataclass
class _Candidate:
    concept: Concept
    matched_terms: set[str] = field(default_factory=set)
    matched_languages: set[str] = field(default_factory=set)


def _fold_plain(text: str) -> str:
    """Minúsculas y sin diacríticos: solo para comparar, nunca para guardar."""
    decomposed = unicodedata.normalize("NFD", (text or "").casefold())
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def _alias_in_question(
    term: str, language: str, folded_tokens: set[str], folded_question: str, *, fold: bool
) -> bool:
    for variant in alias_variants(term, language):
        if fold:
            candidate = _fold_plain(variant)
            if candidate in folded_tokens or (" " in candidate and candidate in folded_question):
                return True
            if any(ord(c) > 0x2E80 for c in candidate) and candidate in folded_question:
                return True
        else:
            if variant in folded_tokens:
                return True
    return False


def _question_synonym_map(folded_tokens: set[str]) -> dict[str, int]:
    mapping: dict[str, int] = {}
    for token in folded_tokens:
        candidates = [token]
        for lang in ("es", "en"):
            candidates.append(singularize_last_token(token, lang))
        for candidate in candidates:
            group = synonym_group(candidate)
            if group is None:
                continue
            group_id, terms = group
            for term in terms:
                mapping.setdefault(term, group_id)
            break
    return mapping


def _collect_candidates(
    queryset, normalized_question: str, *, allow_folded: bool = True
) -> dict[int, _Candidate]:
    found: dict[int, _Candidate] = {}
    folded_question = _fold_plain(normalized_question)
    folded_tokens = set(folded_question.split())
    exact_tokens = set(normalized_question.split())
    synonym_map = _question_synonym_map(folded_tokens) if allow_folded else {}
    for alias in queryset:
        exact = _alias_in_question(
            alias.normalized_term, alias.language, exact_tokens, normalized_question, fold=False
        )
        folded = allow_folded and _alias_in_question(
            alias.normalized_term, alias.language, folded_tokens, folded_question, fold=True
        )
        synonym_key = None
        if allow_folded and not exact and not folded and synonym_map:
            for variant in alias_variants(alias.normalized_term, alias.language):
                folded_variant = _fold_plain(variant)
                if folded_variant in synonym_map:
                    synonym_key = f"~syn:{synonym_map[folded_variant]}"
                    break
        if not exact and not folded and synonym_key is None:
            continue
        candidate = found.setdefault(alias.concept_id, _Candidate(concept=alias.concept))
        if exact:
            candidate.matched_terms.add(alias.normalized_term)
        elif folded:
            # Clave compartida por variantes solo distinguidas por tilde: si
            # dos conceptos colisionan, _resolve_candidates los ve como ambiguos.
            candidate.matched_terms.add("~" + _fold_plain(alias.normalized_term))
        else:
            candidate.matched_terms.add(synonym_key)
        candidate.matched_languages.add(alias.language)
    return found


def _find_candidates(normalized_question: str, language: str | None) -> list[_Candidate]:
    base = ConceptAlias.objects.select_related("concept")
    if language:
        found = _collect_candidates(base.filter(language=language), normalized_question)
        if not found:
            found = _collect_candidates(base, normalized_question)
    else:
        found = _collect_candidates(base, normalized_question)

    # Sprint 6: la canonical_key (clave inglesa por convención del prompt)
    # también identifica al concepto si aparece como token en la pregunta
    # (unigramas o bigramas unidos con "_"). No crea alias ni fusiona: solo
    # añade el mismo candidato; la ambigüedad entre conceptos se conserva.
    tokens = normalized_question.split()
    variants = (
        set(tokens)
        | {f"{first}_{second}" for first, second in zip(tokens, tokens[1:])}
        | {f"{first}-{second}" for first, second in zip(tokens, tokens[1:])}
    )
    if variants:
        for concept in Concept.objects.filter(canonical_key__in=variants):
            candidate = found.setdefault(concept.id, _Candidate(concept=concept))
            candidate.matched_terms.add(concept.canonical_key)
    return list(found.values())


def _resolve_candidates(
    candidates: list[_Candidate],
) -> tuple[list[Concept], str | None, int]:
    """Devuelve (conceptos mencionados, término ambiguo si aplica, nº candidatos).

    Si todos los candidatos comparten el mismo término sin pistas únicas
    (p. ej. «bank»), es ambiguo. Si la pregunta menciona varios conceptos
    distintos con términos propios («avión y pájaro»), se recuperan todos
    para poder compararlos; un candidato con más pistas únicas gana como
    desambiguación contextual.
    """
    if not candidates:
        return [], None, 0
    if len(candidates) == 1:
        return [candidates[0].concept], None, 1

    term_owners: dict[str, int] = {}
    for candidate in candidates:
        for term in candidate.matched_terms:
            term_owners[term] = term_owners.get(term, 0) + 1
    shared_terms = {t for t, owners in term_owners.items() if owners > 1}
    weighted = []
    for candidate in candidates:
        unique_terms = candidate.matched_terms - shared_terms
        weighted.append((len(unique_terms), candidate))
    max_score = max(score for score, _ in weighted)
    ambiguous_term = sorted(shared_terms)[0] if shared_terms else None
    if max_score == 0:
        return [], ambiguous_term, len(candidates)
    winners = [candidate for score, candidate in weighted if score == max_score]
    if len(winners) == 1:
        return [winners[0].concept], None, len(candidates)
    return [candidate.concept for candidate in winners], None, len(candidates)


def _resolve_candidate(
    candidates: list[_Candidate],
) -> tuple[Concept | None, str | None, int]:
    """Compatibilidad: primer concepto resuelto o ambigüedad."""
    concepts, ambiguous_term, count = _resolve_candidates(candidates)
    if concepts and count == 1:
        return concepts[0], None, count
    if concepts and count > 1:
        # Varios conceptos mencionados explícitamente: el primero es el
        # principal para consumidores antiguos; el flujo nuevo usa concepts.
        return concepts[0], None, count
    return None, ambiguous_term, count


# --- Recuperación de claims y clasificación ------------------------------------


def _object_key(claim: KnowledgeClaim) -> str:
    if claim.object_concept_id is not None:
        return f"concept:{claim.object_concept_id}"
    value = claim.object_value
    text = value if isinstance(value, str) else repr(value)
    return f"value:{normalized_term(text)}"


def _object_texts(claims: list[KnowledgeClaim], language: str) -> dict[int, str]:
    """Texto visible del objeto de cada claim (alias en el idioma o literal)."""
    texts: dict[int, str] = {}
    object_concept_ids = {c.object_concept_id for c in claims if c.object_concept_id is not None}
    alias_by_concept: dict[int, str] = {}
    if object_concept_ids:
        aliases = ConceptAlias.objects.filter(concept_id__in=object_concept_ids).order_by(
            "concept_id", "language", "created_at"
        )
        fallback: dict[int, str] = {}
        for alias in aliases:
            fallback.setdefault(alias.concept_id, alias.term)
            if alias.language == language:
                alias_by_concept[alias.concept_id] = alias.term
        for concept_id in object_concept_ids:
            alias_by_concept.setdefault(concept_id, fallback.get(concept_id, ""))
    for claim in claims:
        if claim.object_concept_id is not None:
            term = alias_by_concept.get(claim.object_concept_id, "")
            if not term and claim.object_concept is not None:
                term = claim.object_concept.canonical_key.replace("-", " ")
            texts[claim.id] = term
        else:
            value = claim.object_value
            texts[claim.id] = value if isinstance(value, str) else str(value)
    return texts


def _claim_source_prefetch():
    return Prefetch(
        "sources",
        queryset=ClaimSource.objects.select_related("contribution").order_by("created_at"),
    )


def _preferred_ordering(preferred_relations: set[str] | None) -> list:
    """Orden BD: primero la relación preguntada, luego confianza/antigüedad."""
    base = ["-confidence", "created_at"]
    if not preferred_relations:
        return base
    condition = Q()
    for relation in preferred_relations:
        condition |= Q(relation=relation)
        if relation == "has_quantity":
            condition |= Q(relation__startswith="has_quantity")
    return [
        Case(When(condition, then=Value(0)), default=Value(1), output_field=IntegerField()),
        *base,
    ]


def _load_claims_for_concept(
    concept: Concept, limit: int = MAX_RETRIEVED_CLAIMS, preferred_relations: set[str] | None = None
):
    return list(
        KnowledgeClaim.objects.filter(
            subject_concept=concept, status__in=["accepted", "disputed"], valid_to__isnull=True
        )
        .select_related("subject_concept", "object_concept")
        .prefetch_related(_claim_source_prefetch())
        .exclude(modality="reported")
        .order_by(*_preferred_ordering(preferred_relations))[:limit]
    )


def _load_incoming_claims(
    concept: Concept,
    limit: int = MAX_MULTI_CONCEPT_CLAIMS,
    preferred_relations: set[str] | None = None,
    statuses: tuple[str, ...] = ("accepted", "disputed"),
):
    return list(
        KnowledgeClaim.objects.filter(
            object_concept=concept,
            status__in=list(statuses),
            valid_to__isnull=True,
        )
        .select_related("subject_concept", "object_concept")
        .prefetch_related(_claim_source_prefetch())
        .exclude(modality="reported")
        .order_by(*_preferred_ordering(preferred_relations))[:limit]
    )


def _dedupe_claim_variants(claims: list[KnowledgeClaim]) -> list[KnowledgeClaim]:
    """Colapsa duplicados semánticos de una enumeración inversa.

    Dos enseñanzas pueden guardar el mismo hecho con `qualifiers` distintos
    («puede volar en el aire» / «puede volar»); para listar sujetos basta
    una fila por (sujeto, relación, objeto, polaridad).
    """
    seen: set[tuple] = set()
    out: list[KnowledgeClaim] = []
    for claim in claims:
        key = (
            claim.subject_concept_id,
            claim.relation,
            claim.object_concept_id,
            _object_key(claim),
            claim.polarity,
        )
        if key in seen:
            continue
        seen.add(key)
        out.append(claim)
    return out


def _taxonomy_descendant_ids(root_id, max_depth: int = 3) -> set:
    """Ids de conceptos que son instancia/subclase (transitivo) de `root_id`."""
    descendants = {root_id}
    frontier = {root_id}
    for _depth in range(max_depth):
        children = set(
            KnowledgeClaim.objects.filter(
                object_concept_id__in=frontier,
                relation__in=["instance_of", "subclass_of"],
                status="accepted",
                modality="asserted",
                polarity="affirm",
                valid_to__isnull=True,
            )
            .exclude(modality="reported")
            .values_list("subject_concept_id", flat=True)
        )
        children -= descendants
        if not children:
            break
        descendants |= children
        frontier = children
    return descendants


def _is_action_concept(concept: Concept) -> bool:
    return (concept.category or "").strip().casefold() in {"action", "verb", "property"}


def _claim_matches_preferred(claim: KnowledgeClaim, preferred: set[str]) -> bool:
    if claim.relation in preferred:
        return True
    return "has_quantity" in preferred and claim.relation.startswith("has_quantity")


def _claims_status(
    claims: list[KnowledgeClaim], preferred_relations: set[str] | None = None
) -> KnowledgeStatus:
    """KNOWN/DISPUTED acotado a la relación preguntada si es reconocible.

    Si la pregunta pide una relación concreta («¿cuántas ruedas…?» →
    cantidades) y hay claims de esa relación, la disputa se juzga solo
    sobre ellos: una disputa ajena no bloquea lo que sí se sabe. Sin
    claims de la relación pedida (o en preguntas generales) se juzga el
    conjunto recuperado. En relaciones multivalor, objetos distintos
    coexisten; solo el mismo objeto afirmado y negado contradice.
    """
    scoped = claims
    if preferred_relations:
        relevant = [c for c in claims if _claim_matches_preferred(c, preferred_relations)]
        if relevant:
            scoped = relevant
    groups: dict[tuple, set[tuple]] = {}
    for claim in scoped:
        key = (
            claim.subject_concept_id,
            claim.relation,
            claim.claim_type,
            qualifiers_semantic_key(claim.qualifiers),
        )
        groups.setdefault(key, set()).add((claim.polarity, _object_key(claim)))
    has_contradiction = False
    for (_subject, relation, _type, _qualifiers), values in groups.items():
        if is_multi_valued_relation(relation):
            polarities_by_object: dict[str, set[str]] = {}
            for polarity, object_key in values:
                polarities_by_object.setdefault(object_key, set()).add(polarity)
            if any(len(polarities) > 1 for polarities in polarities_by_object.values()):
                has_contradiction = True
                break
        elif len(values) > 1:
            has_contradiction = True
            break
    has_accepted = any(c.status == "accepted" for c in scoped)
    if has_contradiction or not has_accepted:
        return KnowledgeStatus.DISPUTED
    return KnowledgeStatus.KNOWN


def _build_retrieved(claims: list[KnowledgeClaim], language: str) -> list[RetrievedClaim]:
    object_texts = _object_texts(claims, language)
    return [
        RetrievedClaim(
            ref=f"c{i + 1}",
            claim=claim,
            object_text=object_texts[claim.id],
            source_languages=tuple(source.contribution.language for source in claim.sources.all()),
            subject_text=_concept_term(claim.subject_concept, language) or "",
        )
        for i, claim in enumerate(claims)
    ]


def _concept_terms_for_ids(concept_ids, language: str) -> dict:
    ids = {cid for cid in concept_ids if cid is not None}
    if not ids:
        return {}
    concepts = Concept.objects.in_bulk(list(ids))
    return {
        cid: _concept_term(concept, language) or concept.canonical_key.replace("-", " ")
        for cid, concept in concepts.items()
    }


def _build_derived_retrieved(
    derived_facts: list[reasoning.DerivedFact],
    language: str,
    start_index: int,
    concept_terms: dict,
) -> list[RetrievedClaim]:
    items: list[RetrievedClaim] = []
    for offset, fact in enumerate(derived_facts):
        if fact.object_concept_id is not None:
            object_text = concept_terms.get(fact.object_concept_id, "")
        else:
            object_text = str(fact.object_value)
        subject_text = concept_terms.get(fact.subject_concept_id, "")
        items.append(
            RetrievedClaim(
                ref=f"c{start_index + offset + 1}",
                claim=None,
                derived=fact,
                object_text=object_text,
                subject_text=subject_text,
            )
        )
    return items


def _dedupe_derived_against_direct(
    derived_facts: list[reasoning.DerivedFact],
    direct_claims: list[KnowledgeClaim],
) -> list[reasoning.DerivedFact]:
    direct_keys = set()
    for claim in direct_claims:
        direct_keys.add(
            (
                claim.subject_concept_id,
                claim.relation,
                claim.polarity,
                object_semantic_key(claim.relation, claim.object_concept_id, claim.object_value),
            )
        )
    out = []
    for fact in derived_facts:
        key = (
            fact.subject_concept_id,
            fact.relation,
            fact.polarity,
            object_semantic_key(fact.relation, fact.object_concept_id, fact.object_value),
        )
        if key in direct_keys:
            continue
        out.append(fact)
    return out


# --- Comprensión determinista de la pregunta -----------------------------------

_DEFINITION_RE = re.compile(
    r"\b(?:que|what)\s+(?:es|son|significa|significan|is|are|does|means?)\b"
)
_SUBJECT_QUESTION_RE = re.compile(r"^(?:quien|quienes|que|cual|cuales|who|what|which)\b")
_MODAL_RE = re.compile(r"\b(?:puede|pueden|podria|podrian|pueda|puedan|can|could)\b")
_COMPOUND_SPLIT_RE = re.compile(
    r"\s*(?:,\s*)?(?:\bpero\b|\baunque\b|\ben\s+cambio\b|"
    r"\bmientras(?:\s+que)?\b|\by\s+tambi[eé]n\b|\bbut\b|\bwhereas\b|"
    r"\bwhile\b|\band\s+also\b)\s*",
    re.IGNORECASE,
)


def _clean_question(question: str) -> str:
    folded = _fold_plain(normalized_term(question or ""))
    cleaned = folded.replace("¿", " ").replace("¡", " ").replace("?", " ").replace("!", " ")
    # Misma abreviatura de chat que en conversation_flow («q pueda» → «que pueda»).
    cleaned = re.sub(r"\bq\b", "que", cleaned)
    return " ".join(cleaned.split()).strip(" .,;:")


def _is_definition_question(clean_question: str) -> bool:
    return bool(_DEFINITION_RE.search(clean_question))


def _should_reverse_for_concept(concept: Concept, clean_question: str) -> bool:
    """True si la pregunta pide los sujetos de una acción/propiedad.

    «¿Quién puede volar?» / «¿Qué puede volar?» preguntan por los sujetos
    de `volar`, aunque `volar` ya tenga una definición propia. «¿Qué es
    volar?» sigue siendo una definición y no invierte la consulta.

    Formas conversacionales equivalentes también invierten: muletilla
    delante («entonces…», «y quién…»), «q» → «que» ya expandido en
    `_clean_question` y «sabes/conoces qué…» con interrogativo medial.
    """
    if _is_definition_question(clean_question):
        return False
    candidate = strip_discourse_leads(clean_question)
    category = (concept.category or "").strip().casefold()
    is_action = category in {"action", "verb", "property"}
    if _SUBJECT_QUESTION_RE.match(candidate):
        first = candidate.split(" ", 1)[0]
        if first in {"quien", "quienes", "who"}:
            return True
        return is_action or bool(_MODAL_RE.search(candidate))
    # «¿Sabes qué animales pueden volar?» / «¿Conoces quién puede…?».
    # Solo invierte para el concepto acción/propiedad: en una verificación
    # dirigida («¿sabes que un avión puede volar?») el sujeto concreto debe
    # seguir resolviéndose por sus claims salientes.
    if (
        is_action
        and _MODAL_RE.search(candidate)
        and re.search(r"\b(?:que|quien|quienes|cual|cuales|what|who|which)\b", candidate)
    ):
        return True
    return False


def _is_category_enumeration(concept: Concept, clean_question: str) -> bool:
    """True si pregunta por los miembros conocidos de una categoría.

    «¿Qué vehículos conoces?», «dime qué más vehículos conoces»,
    «¿Cuáles son los animales?» — a diferencia de la inversa de acción,
    aquí los sujetos son los `instance_of`/`subclass_of` entrantes del
    concepto categoría. Solo se llama para conceptos ya resueltos (su
    término aparece en la pregunta). «¿Qué es un vehículo?» es definición
    y queda fuera.
    """
    if _is_definition_question(clean_question):
        return False
    candidate = strip_discourse_leads(clean_question)
    tokens = candidate.split()
    if not tokens:
        return False
    has_interrogative = any(
        token.strip(",.;:") in {"que", "quien", "quienes", "cual", "cuales", "what", "who", "which"}
        for token in tokens
    )
    if not has_interrogative:
        return False
    knowledge_verbs = {
        "conoces",
        "conoce",
        "conocemos",
        "sabes",
        "sabe",
        "sabemos",
        "tienes",
        "tienen",
        "dime",
        "cuentame",
        "cuenta",
        "lista",
        "enumera",
        "know",
        "knows",
        "tell",
    }
    if any(token.strip(",.;:") in knowledge_verbs for token in tokens):
        return True
    # «¿Cuáles son los vehículos?» sin verbo de conocimiento.
    return bool(_SUBJECT_QUESTION_RE.match(candidate)) and any(
        token.strip(",.;:") in {"son", "estan", "hay"} for token in tokens
    )


def _split_question_parts(question: str) -> list[str]:
    """Divide preguntas con contraste («… pero …», «… y también …»).

    No parte comparaciones simples del tipo «¿En qué se parecen un avión y
    un pájaro?»: solo conectores de contraste/segunda parte explícita.
    """
    raw = (question or "").strip()
    if not raw:
        return []
    parts = [part.strip(" ,;:") for part in _COMPOUND_SPLIT_RE.split(raw) if part.strip(" ,;:")]
    return parts if len(parts) > 1 else [raw]


_FOLLOWUP_START_RE = re.compile(r"^(?:y|e|and|pero|but|entonces|so|tambien|tambien|also)\b")
_FOLLOWUP_ANAPHORA_RE = re.compile(
    r"\b(?:eso|esto|ese|esa|esos|esas|aquel|aquella|aquello|"
    r"it|that|this|those|these|they|them|their|him|her)\b"
)
_FOLLOWUP_PLURAL_RE = re.compile(
    r"\b(?:ellos|ellas|ambos|ambas|los\s+dos|las\s+dos|both|they|those)\b"
)
_FOLLOWUP_OTHER_RE = re.compile(r"\b(?:el\s+otro|la\s+otra|the\s+other|the\s+other\s+one)\b")


def _looks_like_followup(clean_question: str) -> bool:
    if not clean_question:
        return False
    if _FOLLOWUP_START_RE.search(clean_question):
        return True
    return bool(_FOLLOWUP_ANAPHORA_RE.search(clean_question))


def _referent_concepts(working_memory_state, clean_question: str) -> list[Concept]:
    ids = working_memory.active_concept_ids(working_memory_state)
    if not ids:
        return []
    from uuid import UUID

    parsed_ids: list[UUID] = []
    for raw in ids:
        try:
            parsed_ids.append(UUID(str(raw)))
        except (ValueError, TypeError):
            continue
    concepts_by_id = Concept.objects.in_bulk(parsed_ids)
    ordered = [concepts_by_id[cid] for cid in parsed_ids if cid in concepts_by_id]
    if not ordered:
        return []
    if _FOLLOWUP_OTHER_RE.search(clean_question) and len(ordered) > 1:
        return [ordered[1]]
    if _FOLLOWUP_PLURAL_RE.search(clean_question):
        return ordered[:3]
    return [ordered[0]]


def retrieve_knowledge(
    question: str,
    language: str | None = None,
    user=None,
    working_memory_state=None,
) -> RetrievalResult:
    """Resuelve la pregunta contra la memoria persistida y la clasifica.

    S2d: una pregunta puede mencionar varios conceptos (comparación) o
    consultar un concepto usado como objeto de claims (consulta inversa,
    p. ej. «¿qué puede volar?»). El backend decide y acota el contexto.
    """
    requested = canonicalize_language_tag(language)
    normalized_question = normalized_term(question)
    clean_question = _clean_question(question)
    candidates = _find_candidates(normalized_question, requested)
    resolved_concepts, ambiguous_term, candidate_count = _resolve_candidates(candidates)
    private_context = private_memory.context_facts(user, question)
    private_matching = private_memory.matching_facts(user, question)

    matched_languages = {lang for candidate in candidates for lang in candidate.matched_languages}
    response_language = (
        requested or (matched_languages.pop() if len(matched_languages) == 1 else None) or "es"
    )
    used_referents = False
    if (
        not resolved_concepts
        and candidate_count == 0
        and working_memory_state is not None
        and _looks_like_followup(clean_question)
    ):
        referents = _referent_concepts(working_memory_state, clean_question)
        if referents:
            resolved_concepts = referents
            used_referents = True

    if not resolved_concepts and candidate_count > 1:
        return RetrievalResult(
            status=KnowledgeStatus.AMBIGUOUS,
            language=response_language,
            ambiguous_term=ambiguous_term,
            candidate_count=candidate_count,
            candidate_concepts=[candidate.concept for candidate in candidates],
            private_facts=private_context,
            private_matches=private_matching,
        )
    if not resolved_concepts:
        return RetrievalResult(
            status=KnowledgeStatus.UNKNOWN,
            language=response_language,
            private_facts=private_context,
            private_matches=private_matching,
        )

    preferred_relations = _preferred_relations_for_question(question)
    claims_by_concept: dict[int, list[KnowledgeClaim]] = {}
    selected_reverse = False
    # ¿La pregunta enumera sujetos de una acción/propiedad? Se decide por
    # concepto acción (p. ej. fly) aunque la pregunta resuelva también una
    # categoría («qué animales pueden volar» → animal + fly): entonces los
    # claims entrantes de la categoría (taxonomía) sirven de filtro.
    reverse_action_ids = set()
    for concept in resolved_concepts:
        if not _should_reverse_for_concept(concept, clean_question):
            continue
        if _is_action_concept(concept):
            reverse_action_ids.add(concept.id)
            continue
        # Sin categoría explícita, ser objeto de un claim aceptado de la
        # relación preguntada (can → fly) también marca el concepto acción.
        preferred = preferred_relations or {"can"}
        if KnowledgeClaim.objects.filter(
            object_concept=concept,
            relation__in=list(preferred),
            status="accepted",
            polarity="affirm",
        ).exists():
            reverse_action_ids.add(concept.id)
    generic_reverse = any(
        _should_reverse_for_concept(concept, clean_question) for concept in resolved_concepts
    )
    taxonomy_ids = {
        concept.id
        for concept in resolved_concepts
        if _is_category_enumeration(concept, clean_question)
    }
    for concept in resolved_concepts:
        outgoing = _load_claims_for_concept(concept, preferred_relations=preferred_relations)
        if concept.id in taxonomy_ids and concept.id not in reverse_action_ids:
            # Enumeración de miembros (transitiva): entrantes de taxonomía
            # aceptados de la categoría y de sus descendientes, junto a la
            # definición saliente. «¿Qué seres vivos conoces?» incluye
            # planta y, por la cadena, tomatera.
            descendant_ids = _taxonomy_descendant_ids(concept.id)
            incoming = list(
                KnowledgeClaim.objects.filter(
                    subject_concept_id__in=descendant_ids,
                    object_concept_id__in=descendant_ids,
                    relation__in=["instance_of", "subclass_of", "is_a"],
                    status="accepted",
                    modality="asserted",
                    polarity="affirm",
                )
                .select_related("subject_concept", "object_concept")
                .prefetch_related(_claim_source_prefetch())
                .order_by(*_preferred_ordering(preferred_relations))[:MAX_MULTI_CONCEPT_CLAIMS]
            )
            if incoming:
                claims_by_concept[concept.id] = _dedupe_claim_variants([*incoming, *outgoing])
                selected_reverse = True
                continue
        prefer_incoming = concept.id in reverse_action_ids or (
            len(resolved_concepts) == 1 and generic_reverse
        )
        if prefer_incoming:
            # Solo aceptados: un sujeto disputado (p. ej. caballo) no debe
            # convertir en «disputed» una enumeración que sí se conoce.
            incoming = _load_incoming_claims(
                concept,
                preferred_relations=preferred_relations,
                statuses=("accepted",),
            )
            if incoming:
                # Contrato histórico de la inversa: solo claims entrantes
                # (los sujetos). La definición saliente del concepto acción
                # no se mezcla en la enumeración.
                claims_by_concept[concept.id] = _dedupe_claim_variants(incoming)
                selected_reverse = True
                continue
        if outgoing:
            claims_by_concept[concept.id] = outgoing
            continue
        incoming = _load_incoming_claims(concept, preferred_relations=preferred_relations)
        if incoming:
            claims_by_concept[concept.id] = incoming
            selected_reverse = True

    # Filtro determinista categoría + acción: «qué animales pueden volar»
    # se responde con sujetos afirmados de la acción que además pertenecen
    # a la categoría (pájaro sí; avión no es animal y pingüino tiene el
    # claim negado). La taxonomía entrante de la categoría queda como
    # contexto, pero la enumeración de la acción queda filtrada.
    if selected_reverse and reverse_action_ids and len(resolved_concepts) > 1:
        category_ids = [
            concept.id for concept in resolved_concepts if concept.id not in reverse_action_ids
        ]
        allowed_subject_ids: set = set()
        for category_id in category_ids:
            allowed_subject_ids |= _taxonomy_descendant_ids(category_id)
        if allowed_subject_ids:
            for action_id in reverse_action_ids:
                action_claims = claims_by_concept.get(action_id)
                if not action_claims:
                    continue
                incoming_affirm = [
                    claim
                    for claim in action_claims
                    if claim.object_concept_id == action_id
                    and claim.polarity == "affirm"
                    and claim.status == "accepted"
                    and claim.subject_concept_id in allowed_subject_ids
                ]
                definition_claims = [
                    claim for claim in action_claims if claim.object_concept_id != action_id
                ]
                claims_by_concept[action_id] = [*incoming_affirm, *definition_claims]

    if not claims_by_concept:
        return RetrievalResult(
            status=KnowledgeStatus.UNKNOWN,
            language=response_language,
            concept=resolved_concepts[0],
            concepts=resolved_concepts,
            private_facts=private_context,
            private_matches=private_matching,
        )

    active_concepts = [concept for concept in resolved_concepts if concept.id in claims_by_concept]
    active_ids = {concept.id for concept in active_concepts}
    unanswered_parts: list[str] = []
    parts = _split_question_parts(question)
    if len(parts) > 1:
        for part in parts:
            part_concepts, _part_ambiguous, _part_count = _resolve_candidates(
                _find_candidates(normalized_term(part), requested)
            )
            if not any(concept.id in active_ids for concept in part_concepts):
                cleaned_part = " ".join(part.strip(" ¿?¡!.,;:").split())
                if cleaned_part:
                    unanswered_parts.append(cleaned_part)

    if len(active_concepts) == 1:
        concept = active_concepts[0]
        claims = claims_by_concept[concept.id]
    else:
        # Intercalado por concepto: concatenar dejaba al último concepto
        # sin ningún claim cuando el primero llenaba el tope (comparación
        # coche/moto/bicicleta perdía a la bicicleta entera).
        claims = []
        seen_ids: set[int] = set()
        per_concept = [claims_by_concept[concept.id] for concept in active_concepts]
        round_index = 0
        while len(claims) < MAX_MULTI_CONCEPT_CLAIMS:
            progressed = False
            for concept_claims in per_concept:
                if round_index < len(concept_claims):
                    progressed = True
                    claim = concept_claims[round_index]
                    if claim.id not in seen_ids:
                        seen_ids.add(claim.id)
                        claims.append(claim)
                        if len(claims) >= MAX_MULTI_CONCEPT_CLAIMS:
                            break
            if not progressed:
                break
            round_index += 1

    # Preguntas de solución («¿cómo protejo…?»): sumar un salto más de
    # conocimiento relacionado (tomatera→invernadero→protege del frío).
    if _is_solution_question(question):
        seen_claim_ids = {claim.id for claim in claims}
        claims = [
            *claims,
            *_second_hop_claims(
                claims,
                seen_claim_ids,
                limit=max(0, MAX_MULTI_CONCEPT_CLAIMS - len(claims)),
            ),
        ]

    # Fase 2: razonador determinista (herencia, excepciones, multi-salto).
    reasoning_result = reasoning.infer_for_concepts([concept.id for concept in resolved_concepts])
    derived_facts = _dedupe_derived_against_direct(list(reasoning_result.derived), claims)
    # Prioridad a los hechos directos; los derivados se añaden acotados.
    remaining = max(0, MAX_MULTI_CONCEPT_CLAIMS - len(claims))
    derived_facts = derived_facts[:remaining]
    direct_retrieved = _build_retrieved(claims, response_language)
    concept_terms = _concept_terms_for_ids(
        {fact.subject_concept_id for fact in derived_facts}
        | {fact.object_concept_id for fact in derived_facts if fact.object_concept_id is not None},
        response_language,
    )
    derived_retrieved = _build_derived_retrieved(
        derived_facts, response_language, len(direct_retrieved), concept_terms
    )
    retrieved = [*direct_retrieved, *derived_retrieved]

    if reasoning_result.conflicts and not derived_facts:
        status = KnowledgeStatus.DISPUTED
    elif claims:
        status = _claims_status(claims, preferred_relations=preferred_relations)
    elif derived_facts:
        status = KnowledgeStatus.KNOWN
    else:
        status = KnowledgeStatus.KNOWN

    return RetrievalResult(
        status=status,
        language=response_language,
        concept=active_concepts[0],
        concepts=active_concepts,
        claims=retrieved,
        reverse=selected_reverse,
        private_facts=private_context,
        private_matches=private_matching,
        unanswered_parts=unanswered_parts,
        reasoning_conflicts=list(reasoning_result.conflicts),
        used_referents=used_referents,
    )


# --- Respuesta al usuario --------------------------------------------------------


def _template(table: dict[str, str], language: str) -> str:
    return table.get(language.split("-")[0], table["es"])


def _concept_term(concept: Concept | None, language: str) -> str | None:
    if concept is None:
        return None
    alias = (
        ConceptAlias.objects.filter(concept=concept, language=language)
        .order_by("created_at")
        .first()
    )
    if alias is not None:
        return alias.term
    any_alias = ConceptAlias.objects.filter(concept=concept).order_by("created_at").first()
    if any_alias is not None:
        return any_alias.term
    return concept.canonical_key.replace("-", " ")


_RELATION_ES = {
    "is_a": "es",
    "instance_of": "es",
    "subclass_of": "es",
    "can": "puede",
    "uses": "usa",
    "has": "tiene",
    "has_part": "tiene",
    "lives_in": "vive en",
    "located_in": "está en",
    "made_of": "está hecho de",
    "causes": "provoca",
    "has_property": "es",
    "related_to": "se relaciona con",
}
_RELATION_EN = {
    "is_a": "is",
    "instance_of": "is",
    "subclass_of": "is",
    "can": "can",
    "uses": "uses",
    "has": "has",
    "has_part": "has",
    "lives_in": "lives in",
    "located_in": "is in",
    "made_of": "is made of",
    "causes": "causes",
    "has_property": "is",
    "related_to": "is related to",
}
_DENY_EN = {
    "is_a": "is not",
    "instance_of": "is not",
    "subclass_of": "is not",
    "can": "cannot",
    "uses": "does not use",
    "has": "does not have",
    "has_part": "does not have",
    "lives_in": "does not live in",
    "located_in": "is not in",
    "made_of": "is not made of",
    "causes": "does not cause",
    "has_property": "is not",
    "related_to": "is not related to",
}
_QUANTITY_ATTR_ES = {
    "heart": "corazones",
    "eye": "ojos",
    "leg": "patas",
    "arm": "brazos",
    "wing": "alas",
    "head": "cabezas",
    "tooth": "dientes",
    "egg": "huevos",
    "wheel": "ruedas",
    "rueda": "ruedas",
}
_QUANTITY_ATTR_EN = {
    "heart": "hearts",
    "eye": "eyes",
    "leg": "legs",
    "arm": "arms",
    "wing": "wings",
    "head": "heads",
    "tooth": "teeth",
    "egg": "eggs",
    "wheel": "wheels",
    "rueda": "wheels",
}
_ES_DETERMINERS = (
    "el ",
    "la ",
    "los ",
    "las ",
    "un ",
    "una ",
    "unos ",
    "unas ",
    "este ",
    "esta ",
    "estos ",
    "estas ",
    "ese ",
    "esa ",
    "esos ",
    "esas ",
    "mi ",
    "mis ",
    "su ",
    "sus ",
    "al ",
    "del ",
)
_EN_DETERMINERS = ("the ", "a ", "an ", "this ", "that ", "these ", "those ", "my ", "its ")
_ES_EL_AGUA = {"agua", "aguas", "aula", "aulas", "arma", "armas", "hambre", "hambres"}
_ES_FEMININE = {
    "ave",
    "aves",
    "flor",
    "flores",
    "nube",
    "nubes",
    "calle",
    "calles",
    "ciudad",
    "ciudades",
}


def _sentence_subject(text: str, fallback: str) -> str:
    return " ".join((text or "").split()) or fallback


def _is_plural_es(term: str) -> bool:
    tokens = term.split()
    if not tokens:
        return False
    last = tokens[-1].casefold()
    return last.endswith("s") and not last.endswith("ss")


def _with_article_es(term: str) -> str:
    cleaned = (term or "").strip()
    if not cleaned:
        return cleaned
    lowered = cleaned.casefold()
    if any(lowered.startswith(det) for det in _ES_DETERMINERS):
        return cleaned
    words = lowered.split()
    last = words[-1] if words else lowered
    plural = _is_plural_es(cleaned)
    if last in _ES_EL_AGUA:
        article = (
            "los "
            if plural and last.endswith("s") and last not in {"agua", "aula", "arma", "hambre"}
            else "el "
        )
        return f"{article}{cleaned}"
    if plural:
        if last.endswith("as"):
            article = "las "
        elif last in _ES_FEMININE or singularize_last_token(last, "es") in _ES_FEMININE:
            article = "las "
        else:
            article = "los "
        return f"{article}{cleaned}"
    if last in _ES_FEMININE or last.endswith("a") or last.endswith("ción") or last.endswith("dad"):
        article = "la "
    else:
        article = "el "
    return f"{article}{cleaned}"


def _with_article_en(term: str) -> str:
    cleaned = (term or "").strip()
    if not cleaned:
        return cleaned
    if any(cleaned.casefold().startswith(det) for det in _EN_DETERMINERS):
        return cleaned
    return f"the {cleaned}"


def _capitalize(sentence: str) -> str:
    if not sentence:
        return sentence
    first = sentence[0]
    if first.isalpha():
        return first.upper() + sentence[1:]
    return sentence


def _verb_phrase(relation: str, language: str) -> str:
    if language.startswith("es"):
        if relation.startswith("has_quantity_"):
            attribute = relation.removeprefix("has_quantity_")
            return (
                f"tiene {{value}} {_QUANTITY_ATTR_ES.get(attribute, attribute.replace('_', ' '))}"
            )
        return _RELATION_ES.get(relation, relation.replace("_", " "))
    if relation.startswith("has_quantity_"):
        attribute = relation.removeprefix("has_quantity_")
        return f"has {{value}} {_QUANTITY_ATTR_EN.get(attribute, attribute.replace('_', ' '))}"
    return _RELATION_EN.get(relation, relation.replace("_", " "))


def _taxonomy_sentence(subject: str, object_text: str, language: str) -> str:
    is_es = language.startswith("es")
    if is_es:
        subject_text = subject if _is_plural_es(subject) else _with_article_es(subject)
        verb = "pertenecen" if _is_plural_es(subject) else "pertenece"
        group = pluralize_last_token(object_text, "es")
        return f"{subject_text} {verb} al grupo de {group}."
    subject_text = _with_article_en(subject)
    verb = "belong" if subject.endswith("s") else "belongs"
    group = pluralize_last_token(object_text, "en")
    return f"{subject_text} {verb} to the group of {group}."


def _claim_sentence(item: RetrievedClaim, language: str) -> str:
    is_es = language.startswith("es")
    subject = _sentence_subject(item.subject_text, "Esto" if is_es else "It")
    if item.derived is not None:
        relation = item.derived.relation
        polarity = item.derived.polarity
        quantifier = item.derived.quantifier
        is_derived = True
    else:
        relation = item.claim.relation
        polarity = item.claim.polarity
        quantifier = item.claim.quantifier
        is_derived = False

    if relation in {"instance_of", "subclass_of"} and polarity == "affirm":
        sentence = _taxonomy_sentence(subject, item.object_text, language)
    else:
        if is_es and subject not in {"Esto"}:
            subject = _with_article_es(subject)
        elif not is_es and subject != "It":
            subject = _with_article_en(subject)
        phrase = _verb_phrase(relation, language)
        if "{value}" in phrase:
            if relation.startswith("has_quantity_"):
                attribute = relation.removeprefix("has_quantity_")
                labels_es = _QUANTITY_ATTR_ES.get(attribute, attribute.replace("_", " "))
                labels_en = _QUANTITY_ATTR_EN.get(attribute, attribute.replace("_", " "))
                already_has_attribute = (
                    labels_es.casefold() in str(item.object_text).casefold()
                    if is_es
                    else labels_en.casefold() in str(item.object_text).casefold()
                )
                if already_has_attribute:
                    phrase = ("tiene " if is_es else "has ") + str(item.object_text)
                else:
                    phrase = phrase.replace("{value}", str(item.object_text))
            else:
                phrase = phrase.replace("{value}", str(item.object_text))
        elif relation in {"lives_in", "located_in", "uses", "has_part", "made_of", "causes"}:
            object_text = (
                _with_article_es(item.object_text) if is_es else _with_article_en(item.object_text)
            )
            phrase = f"{phrase} {object_text}".strip()
        else:
            phrase = f"{phrase} {item.object_text}".strip()
        if polarity == "deny":
            if is_es:
                phrase = f"no {phrase}"
            else:
                if relation.startswith("has_quantity_"):
                    phrase = f"does not {phrase}"
                else:
                    phrase = _DENY_EN.get(relation, f"does not {phrase}")
        sentence = f"{subject} {phrase}."

    sentence = _capitalize(sentence)
    if is_derived and quantifier == "typical":
        sentence = (
            f"Normalmente, {sentence[:1].lower() + sentence[1:]}"
            if is_es
            else f"Usually, {sentence[:1].lower() + sentence[1:]}"
        )
    return sentence


_SOLUTION_QUESTION_RE = re.compile(
    r"\b(?:como|how)\b.*\b(?:protejo|proteger|evito|evitar|hago|hacer|puedo|puede|"
    r"mantengo|cuido|cuido|trato|sirve|consigo|do|can|keep|protect|avoid|make)\b|"
    r"\b(?:que\s+hago\s+para|qué\s+hago\s+para|what\s+should\s+i\s+do\s+to)\b",
    re.IGNORECASE,
)


def _is_solution_question(question: str) -> bool:
    folded = _fold_plain(question or "")
    return bool(_SOLUTION_QUESTION_RE.search(folded))


def _second_hop_claims(
    first_claims: list[KnowledgeClaim],
    seen_ids: set,
    *,
    limit: int,
) -> list[KnowledgeClaim]:
    """Claims de los conceptos mencionados como objeto de los primeros.

    Permite componer soluciones sencillas: tomatera→invernadero→protege del
    frío. Acotado y solo para preguntas de cómo hacer algo.
    """
    if limit <= 0:
        return []
    object_ids = {
        claim.object_concept_id for claim in first_claims if claim.object_concept_id is not None
    }
    if not object_ids:
        return []
    extra = list(
        KnowledgeClaim.objects.filter(
            subject_concept_id__in=object_ids,
            status__in=["accepted", "disputed"],
            valid_to__isnull=True,
        )
        .select_related("subject_concept", "object_concept")
        .prefetch_related(_claim_source_prefetch())
        .order_by(*_preferred_ordering({"uses", "causes", "related_to"}))
    )
    out: list[KnowledgeClaim] = []
    for claim in extra:
        if claim.id in seen_ids:
            continue
        seen_ids.add(claim.id)
        out.append(claim)
        if len(out) >= limit:
            break
    return out


def classify_question(question: str) -> str:
    """Tipo de pregunta determinista (ES/EN), degradado sin IA."""
    folded = _fold_plain(" ".join((question or "").casefold().split()))
    folded = folded.strip("¿?¡!.,;: ")
    if _is_solution_question(question):
        return "howto"
    if re.search(r"\b(?:por\s+que|why)\b", folded):
        return "why"
    if re.search(
        r"\b(?:diferencia|diferencias|se\s+parecen|compare|difference|differences)\b", folded
    ):
        return "comparison"
    if re.search(r"\b(?:cuantos|cuantas|how\s+many)\b", folded):
        return "quantity"
    if re.search(r"\b(?:que|quien|what|who)\s+(?:es|son|is|are)\b", folded):
        return "definition"
    if re.search(
        r"\b(?:que\s+[^?]+\s+(?:conoces|sabes)|what\s+[^?]+\s+do\s+you\s+know|"
        r"cuales\s+son|lista|enumera)\b",
        folded,
    ):
        return "enumeration"
    if re.match(
        r"^(?:puede|pueden|es|son|esta|estan|tiene|tienen|hay|can|is|are|does|do)\b",
        folded,
    ):
        return "yes_no"
    return "factual"


def _preferred_relations_for_question(question: str) -> set[str]:
    # Sin diacríticos: los patrones van sin acentuar («¿Cuántas…?» casa con
    # «cuantas», «¿Dónde…?» con «donde») escriba la persona como escriba.
    folded = _fold_plain(" ".join((question or "").casefold().split()))
    preferred: set[str] = set()
    qtype = classify_question(question)
    if qtype == "why":
        preferred.update({"causes", "uses", "has_part", "related_to", "can"})
    elif qtype == "howto":
        preferred.update({"uses", "causes", "related_to", "has_part"})
    elif qtype == "comparison":
        preferred.update({"can", "has_part", "uses", "has_property", "lives_in", "located_in"})
    if re.search(r"\b(?:puede|pueden|podria|podrian|puedo|can|could)\b", folded):
        preferred.update({"can"})
    if re.search(r"\b(?:vive|viven|vives|habita|habitan|donde|dónde|where|live|lives)\b", folded):
        preferred.update({"lives_in", "located_in"})
    if re.search(r"\b(?:cuantos|cuantas|how\s+many|cantidad)\b", folded):
        preferred.update({"has_quantity"})
    if re.search(
        r"\b(?:que\s+es|qué\s+es|que\s+son|quién\s+es|quien\s+es|what\s+is|what\s+are|que\s+animal)\b",
        folded,
    ):
        preferred.update({"instance_of", "subclass_of", "is_a", "has_property"})
    if re.search(r"\b(?:para\s+que|sirve|sirven|usa|usan|uses|what\s+.*for)\b", folded):
        preferred.update({"uses"})
    if re.search(r"\b(?:come|comen|comer|eats|eat)\b", folded):
        preferred.update({"eat", "eats", "come", "comen"})
    return preferred


def _fallback_relevance(item: RetrievedClaim, preferred: set[str]) -> int:
    if not preferred:
        return 0
    relation = item.derived.relation if item.derived is not None else item.claim.relation
    if relation in preferred:
        return 100
    if "has_quantity" in preferred and relation.startswith("has_quantity_"):
        return 100
    return 0


def _derived_reason(item: RetrievedClaim, language: str) -> str:
    """Explicación breve de la cadena de premisas de un hecho derivado."""
    fact = item.derived
    if fact is None:
        return ""
    is_es = language.split("-")[0] == "es"
    for premise in fact.premises:
        if premise.relation not in {"instance_of", "subclass_of"}:
            continue
        if premise.object_concept_id is None:
            continue
        subject = _concept_term(premise.subject_concept, language)
        obj = _concept_term(premise.object_concept, language)
        if subject and obj:
            return (
                f"Lo sé porque {subject} es {obj}."
                if is_es
                else f"I know it because {subject} is {obj}."
            )
    return ""


def _fallback_text(retrieval: RetrievalResult, language: str, question: str = "") -> str:
    """Frase natural desde los claims cuando no hay redacción del proveedor."""
    is_es = language.split("-")[0] == "es"
    preferred = _preferred_relations_for_question(question)
    indexed = list(enumerate(retrieval.claims))
    if preferred:
        scored = [(-_fallback_relevance(item, preferred), index, item) for index, item in indexed]
        scored.sort(key=lambda triple: (triple[0], triple[1]))
        relevant = [item for score, _idx, item in scored if score < 0]
        ordered = relevant if relevant else [item for _s, _i, item in scored]
    else:
        ordered = [item for _idx, item in indexed]
    # Sin truncar enumeraciones: se listan los claims recuperados (a lo
    # sumo MAX_MULTI_CONCEPT_CLAIMS), no solo los 3 primeros.
    sentence_limit = max(3, min(len(ordered), MAX_MULTI_CONCEPT_CLAIMS))
    sentences: list[str] = []
    for item in ordered:
        sentence = _claim_sentence(item, language)
        reason = _derived_reason(item, language) if item.derived is not None else ""
        if reason:
            sentence = f"{sentence} {reason}".strip()
        if sentence and sentence not in sentences:
            sentences.append(sentence)
        if len(sentences) >= sentence_limit:
            break
    text = " ".join(sentences)
    if retrieval.unanswered_parts:
        text = f"{text} {'Y sobre lo demás todavía no sé.' if is_es else 'And I do not know about the rest yet.'}".strip()
    return text


_DIGITS_RE = re.compile(r"\d+")


def _numeric_tokens(text: str) -> set[str]:
    return set(_DIGITS_RE.findall(text or ""))


def _allowed_numeric_tokens(retrieval: RetrievalResult) -> set[str]:
    """Cifras permitidas en una respuesta: las de los claims recuperados."""
    allowed: set[str] = set()
    for item in retrieval.claims:
        allowed |= _numeric_tokens(item.object_text)
        allowed |= _numeric_tokens(item.subject_text)
        if item.claim is not None and item.claim.object_value is not None:
            allowed |= _numeric_tokens(str(item.claim.object_value))
        if item.derived is not None and item.derived.object_value is not None:
            allowed |= _numeric_tokens(str(item.derived.object_value))
    return allowed


def _recent_context(recent_messages) -> list[str]:
    """Últimos turnos privados acotados; nunca se guardan como memoria."""
    lines: list[str] = []
    for message in list(recent_messages or [])[-4:]:
        if isinstance(message, dict):
            role = message.get("role", "")
            content = message.get("content", "")
        else:
            role, content = message[0], message[1]
        compact = " ".join(str(content or "").split())
        if compact:
            lines.append(f"{role}: {compact[:300]}")
    return lines


_TENDENCY_LEADER_TEMPLATES = {
    "es": "La mayoría de lo que se me ha dicho es que {leader}. También he oído que {others}, aunque con menos apoyo.",
    "en": "Most of what I've been told is that {leader}. I've also heard that {others}, though with less support.",
}
_TENDENCY_SHORT_TEMPLATES = {
    "es": "Lo que más se me ha dicho es que {leader}. También he oído otras versiones con menos apoyo.",
    "en": "What I've heard most is that {leader}. I've also heard other versions with less support.",
}


def _claim_proposition_text(item: RetrievedClaim, language: str) -> str:
    sentence = _claim_sentence(item, language).strip()
    if sentence.endswith("."):
        sentence = sentence[:-1]
    return sentence


def _competing_claim_groups(items: list[RetrievedClaim]) -> list[list[RetrievedClaim]]:
    groups: dict[tuple, list[RetrievedClaim]] = {}
    for item in items:
        claim = item.claim
        if claim is None or claim.claim_type != "fact":
            continue
        if claim.modality != "asserted":
            continue
        bucket: tuple = (
            claim.subject_concept_id,
            claim.relation,
            claim.claim_type,
            qualifiers_semantic_key(claim.qualifiers),
        )
        if is_multi_valued_relation(claim.relation):
            bucket = (*bucket, _object_key(claim))
        groups.setdefault(bucket, []).append(item)
    return [group for group in groups.values() if len({item.claim.id for item in group}) > 1]


def _disputed_tendency_text(retrieval: RetrievalResult, language: str) -> str:
    is_es = language.split("-")[0] == "es"
    groups = _competing_claim_groups(retrieval.claims)
    for group in groups:
        claims = [item.claim for item in group]
        support = consensus.support_for_claims(claims)
        ordered = sorted(
            support.values(),
            key=lambda item: (item.clean_users, item.share),
            reverse=True,
        )
        if not ordered or ordered[0].clean_users == 0:
            continue
        leader_stats = ordered[0]
        runner_up = ordered[1] if len(ordered) > 1 else None
        if runner_up is not None and (
            leader_stats.clean_users <= runner_up.clean_users
            or leader_stats.share < _TENDENCY_MIN_SHARE
        ):
            continue
        leader_item = next(item for item in group if item.claim.id == leader_stats.claim_id)
        others = [
            item
            for item in group
            if item.claim.id != leader_stats.claim_id and support[item.claim.id].clean_users > 0
        ]
        leader_text = _claim_proposition_text(leader_item, language)
        if len(others) == 1:
            other_text = _claim_proposition_text(others[0], language)
            template = _TENDENCY_LEADER_TEMPLATES["es" if is_es else "en"]
            return template.format(leader=leader_text, others=other_text)
        template = _TENDENCY_SHORT_TEMPLATES["es" if is_es else "en"]
        return template.format(leader=leader_text)
    return _template(_DISPUTED_TEMPLATES, language)


_TENDENCY_MIN_SHARE = 0.5


def answer_question(
    question: str,
    language: str | None = None,
    provider=None,
    user=None,
    recent_messages=None,
    working_memory_state=None,
    greeting_allowed: bool = True,
) -> AnswerResult:
    """Responde una pregunta usando solo memoria recuperada (o admitiendo)."""
    # S2a: moderación previa también en preguntas (PII/URL/manipulación/spam);
    # lo rechazado no continúa, no llama a la IA y no se conserva en historial.
    moderation = pre_moderate(question, language)
    if moderation.decision is not ModerationDecision.ACCEPT:
        rejected_language = canonicalize_language_tag(language) or "es"
        return AnswerResult(
            status=KnowledgeStatus.REJECTED,
            pet_text=response_text(moderation, rejected_language, context="ask"),
            language=rejected_language,
            ai_used=False,
        )

    retrieval = retrieve_knowledge(
        question, language, user=user, working_memory_state=working_memory_state
    )
    language = retrieval.language
    base = AnswerResult(
        status=retrieval.status,
        pet_text="",
        language=language,
        concept_term=_concept_term(retrieval.concept, language),
        ambiguous_term=retrieval.ambiguous_term,
        candidate_count=retrieval.candidate_count,
        resolved_concepts=list(retrieval.concepts),
        candidate_concepts=list(retrieval.candidate_concepts),
        unanswered_parts=list(retrieval.unanswered_parts),
        used_referents=retrieval.used_referents,
    )

    if retrieval.status is KnowledgeStatus.UNKNOWN:
        if retrieval.private_matches:
            # Hecho privado del propio usuario: respuesta determinista sin IA.
            base.status = KnowledgeStatus.KNOWN
            base.pet_text = private_memory.render_answer(
                retrieval.private_matches, language, owner=user
            )
            return base
        base.pet_text = _template(_UNKNOWN_TEMPLATES, language)
        return base
    if retrieval.status is KnowledgeStatus.AMBIGUOUS:
        base.pet_text = _template(_AMBIGUOUS_TEMPLATES, language)
        return base
    if retrieval.status is KnowledgeStatus.DISPUTED:
        # Sin IA: tendencia por apoyo si la hay; si no, abstención neutra.
        base.pet_text = _disputed_tendency_text(retrieval, language)
        return base

    # KNOWN: a partir de aquí sí puede redactar el proveedor, ceñido a refs.
    first = retrieval.claims[0]
    base.learned_from_language = first.source_languages[0] if first.source_languages else None
    fallback_text = _fallback_text(retrieval, language, question=question)
    if provider is None:
        base.pet_text = fallback_text
        return base

    pet = services.get_pet()
    if pet is not None:
        summary = personality_service.personality_summary(pet.personality)
        instructions = personality_service.build_personality_instructions(pet.personality)
        mood, energy = pet.current_mood, float(pet.energy)
    else:
        summary = PersonalitySummary()
        instructions = None
        mood, energy = "neutral", 100.0

    provider_input = GeneratePetResponseInput(
        user_text=question,
        language=language,
        memory_context=MemoryContext(
            concept=_concept_term(retrieval.concept, language),
            concepts=[
                term
                for term in (_concept_term(concept, language) for concept in retrieval.concepts)
                if term
            ],
            claims=[
                MemoryClaim(
                    relation=(c.derived.relation if c.derived is not None else c.claim.relation),
                    object_text=c.object_text,
                    status=(
                        "accepted"
                        if c.derived is not None
                        else c.claim.status  # accepted|disputed ya filtrado en BD
                    ),
                    subject=(
                        c.subject_text
                        if c.derived is not None
                        else c.subject_text or _concept_term(c.claim.subject_concept, language)
                    ),
                    qualifiers=(
                        c.derived.qualifiers
                        if c.derived is not None
                        else (c.claim.qualifiers or {})
                    ),
                    polarity=(c.derived.polarity if c.derived is not None else c.claim.polarity),
                    modality="asserted",
                    quantifier=(
                        c.derived.quantifier if c.derived is not None else c.claim.quantifier
                    ),
                    epistemic_status=(
                        "inferred" if c.derived is not None else c.claim.epistemic_status
                    ),
                    confidence_band=confidence_band(
                        c.derived.confidence if c.derived is not None else c.claim.confidence
                    ).value,
                )
                for c in retrieval.claims
            ],
            learned_from_language=base.learned_from_language,
            private_facts=[private_memory.describe_fact(fact) for fact in retrieval.private_facts],
            unanswered_parts=list(retrieval.unanswered_parts),
            recent_context=_recent_context(recent_messages),
            greeting_allowed=greeting_allowed,
        ),
        personality=summary,
        pet_state=PetStateInput(mood=mood, energy=energy),
        personality_instructions=instructions,
    )
    allowed_refs = {c.ref for c in retrieval.claims}
    try:
        response: PetResponse = invoke_and_record(
            provider,
            operation="generate_pet_response",
            language=language,
            call=lambda: provider.generate_pet_response(provider_input),
        )
    except AIProviderError:
        base.pet_text = fallback_text
        return base

    if not set(response.used_claim_refs) <= allowed_refs or not response.text.strip():
        # Referencias fuera del contexto permitido: respuesta conservadora.
        base.pet_text = fallback_text
        return base

    if not _numeric_tokens(response.text) <= _allowed_numeric_tokens(retrieval):
        # Fidelidad numérica: una cifra que no sale de los claims
        # recuperados (ni de sus objetos/sujetos) no puede pasar; se usa la
        # plantilla determinista, que solo verbaliza esos mismos claims.
        base.pet_text = fallback_text
        return base

    if moderate_output(response.text, language).decision is not ModerationDecision.ACCEPT:
        # Filtro de salida: nunca repetir insultos ni contenido inseguro.
        base.pet_text = (
            "Prefiero no decirlo así."
            if language.split("-")[0] == "es"
            else "I'd rather not put it that way."
        )
        return base

    base.pet_text = response.text
    base.ai_used = True
    return base


def record_successful_answer(answer: AnswerResult) -> None:
    """Sociabilidad +1 al responder bien desde la memoria (spec §9).

    Lo invocan los servicios de conversación (camino unificado y ruta legada
    `ask`) tras persistir la respuesta; la evaluación no lo llama. Con los
    topes diarios de `personality`, alcanzar el tope nunca bloquea la respuesta.
    """
    if answer.status is not KnowledgeStatus.KNOWN:
        return
    pet = services.get_pet()
    if pet is None:
        return
    try:
        personality_service.apply_trait_change(
            pet.personality,
            "sociability",
            1,
            "respondió correctamente una pregunta desde la memoria",
        )
    except ValueError:
        pass
