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
from . import private_memory, services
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
from .moderation import ModerationDecision, pre_moderate
from .relations import qualifiers_semantic_key
from .textnorm import canonicalize_language_tag, normalized_term, term_matches

# Cotas de claims recuperados por respuesta (provisional, Fase C/S2d).
MAX_RETRIEVED_CLAIMS = 5
MAX_MULTI_CONCEPT_CLAIMS = 12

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
        "My memory has contradictory information about this, so I can't give you a safe answer yet."
    ),
}
_AMBIGUOUS_TEMPLATES = {
    "es": (
        "Eso puede significar varias cosas para mí. ¿Podrías decirme a qué te refieres exactamente?"
    ),
    "en": ("That can mean several things for me. Could you tell me exactly what you mean?"),
}
_FALLBACK_TEMPLATES = {
    "es": "Lo que recuerdo es: {object_text}",
    "en": "What I remember is: {object_text}",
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
    claim: KnowledgeClaim
    object_text: str
    source_languages: tuple[str, ...] = ()
    subject_text: str = ""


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


# --- Resolución de conceptos por alias ----------------------------------------


@dataclass
class _Candidate:
    concept: Concept
    matched_terms: set[str] = field(default_factory=set)
    matched_languages: set[str] = field(default_factory=set)


def _find_candidates(normalized_question: str, language: str | None) -> list[_Candidate]:
    def collect(queryset) -> dict[int, _Candidate]:
        found: dict[int, _Candidate] = {}
        for alias in queryset:
            if term_matches(alias.normalized_term, normalized_question, alias.language):
                candidate = found.setdefault(alias.concept_id, _Candidate(concept=alias.concept))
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
    variants = set(tokens) | {f"{first}_{second}" for first, second in zip(tokens, tokens[1:])}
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


def _load_claims_for_concept(concept: Concept, limit: int = MAX_RETRIEVED_CLAIMS):
    return list(
        KnowledgeClaim.objects.filter(subject_concept=concept, status__in=["accepted", "disputed"])
        .select_related("subject_concept", "object_concept")
        .prefetch_related(
            Prefetch(
                "sources",
                queryset=ClaimSource.objects.select_related("contribution").order_by("created_at"),
            )
        )
        .order_by("-confidence", "created_at")[:limit]
    )


def _claims_status(claims: list[KnowledgeClaim]) -> KnowledgeStatus:
    groups: dict[tuple, set[tuple]] = {}
    for claim in claims:
        key = (
            claim.subject_concept_id,
            claim.relation,
            claim.claim_type,
            qualifiers_semantic_key(claim.qualifiers),
        )
        groups.setdefault(key, set()).add((claim.polarity, _object_key(claim)))
    has_contradiction = any(len(values) > 1 for values in groups.values())
    has_accepted = any(c.status == "accepted" for c in claims)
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


def retrieve_knowledge(question: str, language: str | None = None, user=None) -> RetrievalResult:
    """Resuelve la pregunta contra la memoria persistida y la clasifica.

    S2d: una pregunta puede mencionar varios conceptos (comparación) o
    consultar un concepto usado como objeto de claims (consulta inversa,
    p. ej. «¿qué puede volar?»). El backend decide y acota el contexto.
    """
    requested = canonicalize_language_tag(language)
    normalized_question = normalized_term(question)
    candidates = _find_candidates(normalized_question, requested)
    resolved_concepts, ambiguous_term, candidate_count = _resolve_candidates(candidates)
    private_context = private_memory.context_facts(user, question)
    private_matching = private_memory.matching_facts(user, question)

    matched_languages = {lang for candidate in candidates for lang in candidate.matched_languages}
    response_language = (
        requested or (matched_languages.pop() if len(matched_languages) == 1 else None) or "es"
    )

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

    claims_by_concept: dict = {}
    for concept in resolved_concepts:
        found = _load_claims_for_concept(concept)
        if found:
            claims_by_concept[concept.id] = found

    if not claims_by_concept:
        # Consulta inversa: «¿qué puede volar?» busca el concepto acción
        # (volar) y recupera los claims que lo tienen como objeto.
        incoming: list[KnowledgeClaim] = []
        anchor = resolved_concepts[0]
        for concept in resolved_concepts:
            found_incoming = list(
                KnowledgeClaim.objects.filter(
                    object_concept=concept, status__in=["accepted", "disputed"]
                )
                .select_related("subject_concept", "object_concept")
                .prefetch_related(
                    Prefetch(
                        "sources",
                        queryset=ClaimSource.objects.select_related("contribution").order_by(
                            "created_at"
                        ),
                    )
                )
                .order_by("-confidence", "created_at")[:MAX_MULTI_CONCEPT_CLAIMS]
            )
            if found_incoming:
                anchor = concept
                incoming.extend(found_incoming)
        if incoming:
            status = _claims_status(incoming)
            retrieved = _build_retrieved(incoming, response_language)
            return RetrievalResult(
                status=status,
                language=response_language,
                concept=anchor,
                concepts=[anchor],
                claims=retrieved,
                reverse=True,
                private_facts=private_context,
                private_matches=private_matching,
            )
        return RetrievalResult(
            status=KnowledgeStatus.UNKNOWN,
            language=response_language,
            concept=resolved_concepts[0],
            concepts=resolved_concepts,
            private_facts=private_context,
            private_matches=private_matching,
        )

    active_concepts = [concept for concept in resolved_concepts if concept.id in claims_by_concept]
    if len(active_concepts) == 1:
        concept = active_concepts[0]
        claims = claims_by_concept[concept.id]
    else:
        claims = []
        for concept in active_concepts:
            claims.extend(claims_by_concept[concept.id])
        claims = claims[:MAX_MULTI_CONCEPT_CLAIMS]

    status = _claims_status(claims)
    retrieved = _build_retrieved(claims, response_language)
    return RetrievalResult(
        status=status,
        language=response_language,
        concept=active_concepts[0],
        concepts=active_concepts,
        claims=retrieved,
        private_facts=private_context,
        private_matches=private_matching,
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


def _fallback_text(retrieval: RetrievalResult, language: str) -> str:
    if retrieval.reverse:
        subjects: list[str] = []
        for item in retrieval.claims:
            if item.subject_text and item.subject_text not in subjects:
                subjects.append(item.subject_text)
        if subjects:
            joined = ", ".join(subjects[:8])
            return (
                f"Lo que recuerdo es: {joined}."
                if language.startswith("es")
                else f"What I remember is: {joined}."
            )
    if len(retrieval.claims) > 1 or len(retrieval.concepts) > 1:
        parts = []
        for item in retrieval.claims[:4]:
            subject = f"{item.subject_text}: " if item.subject_text else ""
            parts.append(f"{subject}{item.claim.relation} {item.object_text}")
        joined = "; ".join(parts)
        return (
            f"Lo que recuerdo es: {joined}."
            if language.startswith("es")
            else f"What I remember is: {joined}."
        )
    first = retrieval.claims[0]
    return _template(_FALLBACK_TEMPLATES, language).format(object_text=first.object_text)


def answer_question(
    question: str, language: str | None = None, provider=None, user=None
) -> AnswerResult:
    """Responde una pregunta usando solo memoria recuperada (o admitiendo)."""
    # S2a: moderación previa también en preguntas (PII/URL/manipulación/spam);
    # lo rechazado no continúa, no llama a la IA y no se conserva en historial.
    moderation = pre_moderate(question)
    if moderation.decision is ModerationDecision.REJECT:
        rejected_language = canonicalize_language_tag(language) or "es"
        return AnswerResult(
            status=KnowledgeStatus.REJECTED,
            pet_text=_template(_REJECTED_TEMPLATES, rejected_language),
            language=rejected_language,
            ai_used=False,
        )

    retrieval = retrieve_knowledge(question, language, user=user)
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
        # Sin IA: ninguna conclusión inventada sobre información en disputa.
        base.pet_text = _template(_DISPUTED_TEMPLATES, language)
        return base

    # KNOWN: a partir de aquí sí puede redactar el proveedor, ceñido a refs.
    first = retrieval.claims[0]
    base.learned_from_language = first.source_languages[0] if first.source_languages else None
    fallback_text = _fallback_text(retrieval, language)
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
                    relation=c.claim.relation,
                    object_text=c.object_text,
                    status=c.claim.status,  # accepted|disputed ya filtrado en BD
                    subject=c.subject_text or _concept_term(c.claim.subject_concept, language),
                    qualifiers=c.claim.qualifiers or {},
                    polarity=c.claim.polarity,
                )
                for c in retrieval.claims
            ],
            learned_from_language=base.learned_from_language,
            private_facts=[private_memory.describe_fact(fact) for fact in retrieval.private_facts],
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
