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
- La clasificación de contradicción considera los claims recuperados del
  concepto (máx. `MAX_RETRIEVED_CLAIMS`), sin inferir la relación exacta
  de la pregunta.
- La validación de la redacción es estructural (refs permitidas), no una
  verificación semántica perfecta del texto generado.
"""

from dataclasses import dataclass, field
from enum import StrEnum

from django.db.models import Prefetch

from . import personality as personality_service
from . import services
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
from .models import ClaimSource, Concept, ConceptAlias, KnowledgeClaim
from .textnorm import canonicalize_language_tag, normalized_term, term_matches

# Cota de claims recuperados por respuesta (provisional, Fase C).
MAX_RETRIEVED_CLAIMS = 5

_UNKNOWN_TEMPLATES = {
    "es": "No sé qué es eso todavía. ¿Me lo enseñas?",
    "en": "I don't know that yet. Will you teach me?",
}
_DISPUTED_TEMPLATES = {
    "es": (
        "Tengo información contradictoria sobre esto en mi memoria, "
        "así que todavía no puedo darte una respuesta segura."
    ),
    "en": (
        "My memory has contradictory information about this, "
        "so I can't give you a safe answer yet."
    ),
}
_AMBIGUOUS_TEMPLATES = {
    "es": (
        "Eso puede significar varias cosas para mí. "
        "¿Podrías decirme a qué te refieres exactamente?"
    ),
    "en": (
        "That can mean several things for me. Could you tell me exactly what you mean?"
    ),
}
_FALLBACK_TEMPLATES = {
    "es": "Lo que recuerdo es: {object_text}",
    "en": "What I remember is: {object_text}",
}


class KnowledgeStatus(StrEnum):
    KNOWN = "known"
    DISPUTED = "disputed"
    UNKNOWN = "unknown"
    AMBIGUOUS = "ambiguous"


@dataclass
class RetrievedClaim:
    ref: str  # opaca interna (c1, c2…): nunca se expone al usuario
    claim: KnowledgeClaim
    object_text: str
    source_languages: tuple[str, ...] = ()


@dataclass
class RetrievalResult:
    status: KnowledgeStatus
    language: str  # idioma de respuesta resuelto (BCP 47)
    concept: Concept | None = None
    claims: list[RetrievedClaim] = field(default_factory=list)
    ambiguous_term: str | None = None
    candidate_count: int = 0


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


# --- Resolución de conceptos por alias ----------------------------------------


@dataclass
class _Candidate:
    concept: Concept
    matched_terms: set[str] = field(default_factory=set)
    matched_languages: set[str] = field(default_factory=set)


def _find_candidates(
    normalized_question: str, language: str | None
) -> list[_Candidate]:
    def collect(queryset) -> dict[int, _Candidate]:
        found: dict[int, _Candidate] = {}
        for alias in queryset:
            if term_matches(alias.normalized_term, normalized_question, alias.language):
                candidate = found.setdefault(
                    alias.concept_id, _Candidate(concept=alias.concept)
                )
                candidate.matched_terms.add(alias.normalized_term)
                candidate.matched_languages.add(alias.language)
        return found

    base = ConceptAlias.objects.select_related("concept")
    if language:
        found = collect(base.filter(language=language))
        if not found:
            found = collect(base)
    else:
        found = collect(base)

    # Sprint 6: la canonical_key (clave inglesa por convención del prompt)
    # también identifica al concepto si aparece como token en la pregunta
    # (unigramas o bigramas unidos con "_"). No crea alias ni fusiona: solo
    # añade el mismo candidato; la ambigüedad entre conceptos se conserva.
    tokens = normalized_question.split()
    variants = set(tokens) | {
        f"{first}_{second}" for first, second in zip(tokens, tokens[1:])
    }
    if variants:
        for concept in Concept.objects.filter(canonical_key__in=variants):
            candidate = found.setdefault(concept.id, _Candidate(concept=concept))
            candidate.matched_terms.add(concept.canonical_key)
    return list(found.values())


def _resolve_candidate(
    candidates: list[_Candidate],
) -> tuple[Concept | None, str | None, int]:
    """Devuelve (concepto, término ambiguo si aplica, nº candidatos).

    Desambiguación por contexto: los términos compartidos entre candidatos
    no puntúan; solo los alias únicos presentes en la pregunta cuentan.
    """
    if not candidates:
        return None, None, 0
    if len(candidates) == 1:
        return candidates[0].concept, None, 1

    term_owners: dict[str, int] = {}
    for candidate in candidates:
        for term in candidate.matched_terms:
            term_owners[term] = term_owners.get(term, 0) + 1
    shared_terms = {t for t, owners in term_owners.items() if owners > 1}

    best: _Candidate | None = None
    best_score = 0
    tied = False
    for candidate in candidates:
        unique_terms = candidate.matched_terms - shared_terms
        score = len(unique_terms)
        if score > best_score:
            best, best_score, tied = candidate, score, False
        elif score == best_score and score > 0:
            tied = True
    ambiguous_term = sorted(shared_terms)[0] if shared_terms else None
    if best is not None and best_score > 0 and not tied:
        return best.concept, None, len(candidates)
    return None, ambiguous_term, len(candidates)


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
    object_concept_ids = {
        c.object_concept_id for c in claims if c.object_concept_id is not None
    }
    alias_by_concept: dict[int, str] = {}
    if object_concept_ids:
        aliases = ConceptAlias.objects.filter(
            concept_id__in=object_concept_ids
        ).order_by("concept_id", "language", "created_at")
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


def retrieve_knowledge(question: str, language: str | None = None) -> RetrievalResult:
    """Resuelve la pregunta contra la memoria persistida y la clasifica."""
    requested = canonicalize_language_tag(language)
    normalized_question = normalized_term(question)
    candidates = _find_candidates(normalized_question, requested)
    concept, ambiguous_term, candidate_count = _resolve_candidate(candidates)

    matched_languages = {
        lang for candidate in candidates for lang in candidate.matched_languages
    }
    response_language = (
        requested
        or (matched_languages.pop() if len(matched_languages) == 1 else None)
        or "es"
    )

    if candidate_count > 1 and concept is None:
        return RetrievalResult(
            status=KnowledgeStatus.AMBIGUOUS,
            language=response_language,
            ambiguous_term=ambiguous_term,
            candidate_count=candidate_count,
        )
    if concept is None:
        return RetrievalResult(
            status=KnowledgeStatus.UNKNOWN, language=response_language
        )

    claims = list(
        KnowledgeClaim.objects.filter(
            subject_concept=concept, status__in=["accepted", "disputed"]
        )
        .select_related("object_concept")
        .prefetch_related(
            Prefetch(
                "sources",
                queryset=ClaimSource.objects.select_related("contribution").order_by(
                    "created_at"
                ),
            )
        )
        .order_by("-confidence", "created_at")[:MAX_RETRIEVED_CLAIMS]
    )
    if not claims:
        return RetrievalResult(
            status=KnowledgeStatus.UNKNOWN,
            language=response_language,
            concept=concept,
        )

    groups: dict[tuple[str, str], set[str]] = {}
    for claim in claims:
        groups.setdefault((claim.relation, claim.claim_type), set()).add(
            _object_key(claim)
        )
    has_contradiction = any(len(values) > 1 for values in groups.values())
    has_accepted = any(c.status == "accepted" for c in claims)
    if has_contradiction or not has_accepted:
        status = KnowledgeStatus.DISPUTED
    else:
        status = KnowledgeStatus.KNOWN

    object_texts = _object_texts(claims, response_language)
    retrieved = [
        RetrievedClaim(
            ref=f"c{i + 1}",
            claim=claim,
            object_text=object_texts[claim.id],
            source_languages=tuple(
                source.contribution.language for source in claim.sources.all()
            ),
        )
        for i, claim in enumerate(claims)
    ]
    return RetrievalResult(
        status=status,
        language=response_language,
        concept=concept,
        claims=retrieved,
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
    any_alias = (
        ConceptAlias.objects.filter(concept=concept).order_by("created_at").first()
    )
    if any_alias is not None:
        return any_alias.term
    return concept.canonical_key.replace("-", " ")


def answer_question(
    question: str, language: str | None = None, provider=None
) -> AnswerResult:
    """Responde una pregunta usando solo memoria recuperada (o admitiendo)."""
    retrieval = retrieve_knowledge(question, language)
    language = retrieval.language
    base = AnswerResult(
        status=retrieval.status,
        pet_text="",
        language=language,
        concept_term=_concept_term(retrieval.concept, language),
        ambiguous_term=retrieval.ambiguous_term,
        candidate_count=retrieval.candidate_count,
    )

    if retrieval.status is KnowledgeStatus.UNKNOWN:
        base.pet_text = _template(_UNKNOWN_TEMPLATES, language)
        return base
    if retrieval.status is KnowledgeStatus.AMBIGUOUS:
        base.pet_text = _template(_AMBIGUOUS_TEMPLATES, language)
        return base
    if retrieval.status is KnowledgeStatus.DISPUTED:
        # Sin IA: ninguna conclusión inventada sobre información en disputa.
        base.pet_text = _template(_DISPUTED_TEMPLATES, language)
        return base

    # KNOWN: a partir de aquí sí puede redactar el proveedor, ceñido a refs.
    first = retrieval.claims[0]
    base.learned_from_language = (
        first.source_languages[0] if first.source_languages else None
    )
    fallback_text = _template(_FALLBACK_TEMPLATES, language).format(
        object_text=first.object_text
    )
    if provider is None:
        base.pet_text = fallback_text
        return base

    pet = services.get_pet()
    if pet is not None:
        summary = personality_service.personality_summary(pet.personality)
        instructions = personality_service.build_personality_instructions(
            pet.personality
        )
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
            claims=[
                MemoryClaim(
                    relation=c.claim.relation,
                    object_text=c.object_text,
                    status=c.claim.status,  # accepted|disputed ya filtrado en BD
                )
                for c in retrieval.claims
            ],
            learned_from_language=base.learned_from_language,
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

    base.pet_text = response.text
    base.ai_used = True
    return base
