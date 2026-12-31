"""
Servicio de enseñanza (Sprint 3, PROJECT_SPEC.md §8).

La IA propone una `KnowledgeProposal` validada; este servicio decide:
resuelve la identidad de conceptos (asigna/reutiliza ids y canonical_key,
nunca el modelo), deduplica, detecta contradicciones y persiste TODO en
una sola transacción PostgreSQL — aportación con su texto íntegro,
conceptos, alias, claims, fuentes y recuerdo. Si algo falla a mitad, no
queda ninguna enseñanza parcialmente almacenada.

Confianza (provisional, P-07, configurable en settings):
- claim nuevo aceptado: `TEACH_INITIAL_CONFIDENCE` (defecto 0.55);
  aceptado ≠ verdad: la respuesta lo expresa con cautela en Fase D/E.
- duplicado desde otra sesión: +0.05 (tope 0.95) — una confirmación
  independiente refuerza algo; repetir lo mismo desde la misma sesión no
  suma (reintento idempotente: ni siquiera llega a la IA).
- la `confidence_hint` del modelo solo sirve para derivar a revisión si
  es baja (`TEACH_MIN_CONFIDENCE_HINT`); nunca acepta por sí sola.
"""

import inspect
import re
from dataclasses import dataclass
from enum import StrEnum

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from . import private_memory, services
from .ai import ClaimProposal, ConceptProposal, ConceptRef, KnowledgeProposal
from .ai_usage import invoke_and_record
from .models import (
    Concept,
    ConceptAlias,
    Contribution,
    KnowledgeClaim,
    Memory,
    MemoryConcept,
)
from .moderation import ModerationDecision, pre_moderate
from .relations import (
    canonicalize_relation,
    object_semantic_key,
    parse_quantity,
    qualifiers_semantic_key,
)
from .textnorm import (
    alias_variants,
    canonicalize_language_tag,
    english_equivalent,
    normalized_term,
    preserve_original,
    spanish_equivalent,
)

# Reintento idempotente: misma sesión + mismo texto = misma petición.
_DUPLICATE_BUMP = 0.05
_MAX_CONFIDENCE = 0.95


class TeachOutcome(StrEnum):
    ACCEPTED = "accepted"
    DUPLICATE = "duplicate"
    DISPUTED = "disputed"
    PENDING_REVIEW = "pending_review"
    REJECTED = "rejected"


@dataclass
class TeachResult:
    outcome: TeachOutcome
    pet_text: str
    language: str
    concept_term: str | None = None
    learned_from_language: str | None = None
    reason: str | None = None  # código interno corto (jamás detalles sensibles)
    # ID interno de la contribución creada (o de la ya existente en reintento
    # idempotente). Nunca se serializa en respuestas públicas.
    contribution_id: object = None


_TEMPLATES = {
    TeachOutcome.ACCEPTED: {
        "es": "¡He aprendido algo nuevo! Lo guardaré en mi memoria: {term}.",
        "en": "I learned something new! I will keep it in my memory: {term}.",
    },
    TeachOutcome.DUPLICATE: {
        "es": "¡Eso ya estaba en mi memoria! Ahora también tengo esta aportación como referencia.",
        "en": "I already knew that! Now I also have this contribution as a reference.",
    },
    TeachOutcome.DISPUTED: {
        "es": "He guardado lo que me has enseñado, pero contradice algo que ya sabía. Lo dejo marcado como información en disputa, sin elegir una versión.",
        "en": "I saved what you taught me, but it contradicts something I already knew. I am marking it as disputed, without choosing a version.",
    },
    TeachOutcome.PENDING_REVIEW: {
        "es": "He recibido lo que me has enseñado, pero necesito comprobarlo antes de incorporarlo a mi memoria.",
        "en": "I received what you taught me, but I need to check it before adding it to my memory.",
    },
    TeachOutcome.REJECTED: {
        "es": "No puedo incorporar esa información a mi memoria.",
        "en": "I cannot add that information to my memory.",
    },
}


def _pet_text(outcome: TeachOutcome, language: str, term: str | None = None) -> str:
    template = _TEMPLATES[outcome].get(language.split("-")[0], _TEMPLATES[outcome]["es"])
    return template.format(term=term or "")


_PRIVATE_TEMPLATES = {
    "es": "¡Me acuerdo! Lo guardaré en mi memoria privada: {value}.",
    "en": "Got it! I'll keep it in my private memory: {value}.",
}


def _private_pet_text(language: str, value: str | None) -> str:
    template = _PRIVATE_TEMPLATES.get(language.split("-")[0], _PRIVATE_TEMPLATES["es"])
    return template.format(value=value or "")


_VERIFICATION_TEMPLATES = {
    "es": (
        "Para enseñarme cosas del mundo necesito que verifiques tu correo. "
        "Puedes contarme cosas tuyas mientras tanto."
    ),
    "en": (
        "To teach me things about the world I need you to verify your email. "
        "You can tell me things about yourself in the meantime."
    ),
}


def _verification_pet_text(language: str) -> str:
    return _VERIFICATION_TEMPLATES.get(language.split("-")[0], _VERIFICATION_TEMPLATES["es"])


def _slug(label: str) -> str:
    folded = normalized_term(label)
    slug = re.sub(r"[^0-9a-z]+", "-", folded).strip("-")
    return slug


def _fuse_proposal_claims(claims: list[ClaimProposal], language: str | None) -> list[ClaimProposal]:
    """Fusiona representaciones equivalentes DENTRO de una misma propuesta.

    Caso real (Sprint 5): una extracción emite `has -> heart` y
    `has_heart_count -> 3` para el mismo hecho. Ambas canonicalizan a
    `has_quantity_heart`, pero como la primera usa objeto-concepto y la
    segunda cantidad, el backend las disputaba entre sí. Regla segura:
    en un grupo `has_quantity_*` con cantidades presentes, las claims de
    solo-atributo (objeto = concepto-atributo, sin cantidad) quedan
    absorbidas por las cuantitativas; cantidades duplicadas iguales se
    reducen a una. Cantidades incompatibles se conservan todas (la
    contradicción la decide el paso siguiente, no la fusión). Grupos no
    cuantitativos y atributos/contextos distintos no se tocan. La
    procedencia es la misma aportación: no se pierde ninguna fuente
    porque aún no existe fila alguna al fusionar.
    """
    indexed = list(enumerate(claims))
    groups: dict[tuple, list[tuple[int, ClaimProposal]]] = {}
    for index, claim in indexed:
        relation = canonicalize_relation(
            claim.relation,
            object_concept=claim.object_concept or claim.object_ref,
            object_value=claim.object_value,
            language=language,
        )
        group_key = (
            relation,
            claim.polarity,
            qualifiers_semantic_key(claim.qualifiers),
            claim.subject_ref or "",
            claim.object_ref or "",
        )
        groups.setdefault(group_key, []).append((index, claim))

    keep: set[int] = set()
    for (relation, *_rest), items in groups.items():
        if not relation.startswith("has_quantity"):
            keep.update(index for index, _ in items)
            continue
        quantities = [
            (i, c)
            for i, c in items
            if c.object_concept is None and parse_quantity(c.object_value) is not None
        ]
        if quantities:
            seen_quantities: set[float] = set()
            for index, claim in items:
                if claim.object_concept is not None:
                    continue  # absorbida por la(s) cuantitativa(s) del grupo
                parsed = parse_quantity(claim.object_value)
                if parsed is not None:
                    if float(parsed[0]) in seen_quantities:
                        continue
                    seen_quantities.add(float(parsed[0]))
                keep.add(index)
        else:
            seen_concepts: set[str] = set()
            for index, claim in items:
                if claim.object_concept is not None:
                    key = normalized_term(claim.object_concept)
                    if key in seen_concepts:
                        continue
                    seen_concepts.add(key)
                keep.add(index)
    return [claim for index, claim in indexed if index in keep]


def _object_key(claim: KnowledgeClaim) -> tuple:
    return object_semantic_key(claim.relation, claim.object_concept_id, claim.object_value)


def _proposal_object_key(
    claim_proposal: ClaimProposal, resolved_object_id, canonical_relation: str
) -> tuple:
    return object_semantic_key(canonical_relation, resolved_object_id, claim_proposal.object_value)


def _find_concept_candidates(concept: str, aliases: dict[str, str]) -> dict[int, Concept]:
    """Candidatos por canonical_key exacto o alias normalizado (con variantes)."""
    candidates: dict[int, Concept] = {}
    slug = _slug(concept)
    if slug:
        existing = Concept.objects.filter(canonical_key=slug).first()
        if existing is not None:
            candidates[existing.id] = existing
    alias_pairs: set[tuple[str, str]] = set()
    for raw_language, term in aliases.items():
        try:
            language = canonicalize_language_tag(raw_language)
        except ValueError:
            continue
        if not language or not term:
            continue
        normalized = normalized_term(term)
        for variant in alias_variants(normalized, language):
            alias_pairs.add((language, variant))
    for language, term in alias_pairs:
        for alias in ConceptAlias.objects.filter(
            language=language, normalized_term=term
        ).select_related("concept"):
            candidates[alias.concept_id] = alias.concept
    return candidates


def _resolve_concept_proposal(
    item: ConceptProposal, candidate_map: dict[str, Concept]
) -> Concept | None | object:
    """Concepto existente, None si es nuevo, o AMBIGUOUS.

    Si el proveedor devolvió un `candidate_id` que el backend le pasó y sigue
    siendo válido, se reutiliza ese concepto (enlace asistido). Si no, se
    resuelve por canonical_key/alias como siempre.
    """
    if item.candidate_id and item.candidate_id in candidate_map:
        return candidate_map[item.candidate_id]
    candidates = _find_concept_candidates(item.concept, item.aliases)
    if not candidates:
        return None
    if len(candidates) == 1:
        return next(iter(candidates.values()))
    slug = _slug(item.concept)
    for concept in candidates.values():
        if concept.canonical_key == slug:
            return concept
    return AMBIGUOUS


class _Ambiguous:
    pass


AMBIGUOUS = _Ambiguous()


def _ensure_aliases(
    concept: Concept,
    aliases: dict[str, str],
    proposal_language: str,
    contribution,
) -> None:
    valid: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for raw_language, term in aliases.items():
        try:
            language = canonicalize_language_tag(raw_language)
        except ValueError:
            continue  # alias inválido del modelo: se descarta, no rompe la enseñanza
        if not language or not term or len(term) > 200:
            continue
        key = (language, normalized_term(term))
        if key in seen:
            continue
        seen.add(key)
        origin = "taught" if language == proposal_language else "ai_proposed"
        ConceptAlias.objects.get_or_create(
            concept=concept,
            language=language,
            normalized_term=normalized_term(term),
            defaults={
                "term": preserve_original(term),
                "origin": origin,
                "confidence": 0.7 if origin == "taught" else 0.5,
                "source_contribution": contribution,
            },
        )
        valid.append((language, term))

    # Sprint 6: expansión segura ES<->EN solo vía lexicón controlado del
    # backend (nunca traducción morfológica inventada). Si el término no
    # está en el lexicón, no se crea alias alguno en el otro idioma.
    for language, term in valid:
        normalized = normalized_term(term)
        primary = language.split("-")[0]
        if primary == "es":
            equivalent, target_language = english_equivalent(normalized), "en"
        elif primary == "en":
            equivalent, target_language = spanish_equivalent(normalized), "es"
        else:
            continue
        if not equivalent:
            continue
        ConceptAlias.objects.get_or_create(
            concept=concept,
            language=target_language,
            normalized_term=normalized_term(equivalent),
            defaults={
                "term": equivalent,
                "origin": "ai_proposed",
                "confidence": 0.7,
                "source_contribution": contribution,
            },
        )


def _resolve_object_concept(
    label: str, proposal_language: str, alias_languages: list[str]
) -> int | None | object:
    """Id del concepto objeto si existe (por clave/alias); None si se creará.

    Si el término resuelve a más de un concepto (homónimo/ambiguo) devuelve
    ``AMBIGUOUS``: nunca se elige un concepto arbitrario con ``.first()``
    (S2a; spec §7/§8).
    """
    slug = _slug(label)
    if slug:
        existing = Concept.objects.filter(canonical_key=slug).first()
        if existing is not None:
            return existing.id
    candidate_ids: set = set()
    normalized = normalized_term(label)
    for language in [proposal_language, *alias_languages]:
        try:
            canonical = canonicalize_language_tag(language)
        except ValueError:
            continue
        if not canonical:
            continue
        for variant in alias_variants(normalized, canonical):
            for alias in ConceptAlias.objects.filter(language=canonical, normalized_term=variant):
                candidate_ids.add(alias.concept_id)
    if len(candidate_ids) == 1:
        return next(iter(candidate_ids))
    if len(candidate_ids) > 1:
        return AMBIGUOUS
    return None


def _candidate_concepts_for_text(text: str, language: str | None, limit: int = 8) -> list[Concept]:
    """Conceptos existentes que el texto menciona (pista para el extractor)."""
    from . import retrieval

    normalized = normalized_term(text)
    candidates = retrieval._find_candidates(normalized, language)
    ordered = sorted(
        candidates,
        key=lambda candidate: (-len(candidate.matched_terms), candidate.concept.canonical_key),
    )
    return [candidate.concept for candidate in ordered[:limit]]


def _call_extract_knowledge(provider, text: str, language: str, candidates: list[ConceptRef]):
    method = provider.extract_knowledge
    try:
        params = inspect.signature(method).parameters
    except (TypeError, ValueError):
        params = {}
    if "candidates" in params:
        return method(text=text, language=language, candidates=candidates)
    return method(text=text, language=language)


def _claim_conflict_key(claim: KnowledgeClaim | ClaimProposal) -> tuple:
    return (
        claim.relation,
        claim.claim_type,
        claim.polarity,
        qualifiers_semantic_key(claim.qualifiers),
    )


def _create_object_concept(label: str, contribution) -> Concept:
    slug = _slug(label) or "concept"
    concept, _created = Concept.objects.get_or_create(
        canonical_key=slug,
        defaults={"validation_status": "accepted", "confidence": 0.5},
    )
    return concept


def _already_taught(text, language, submitted_by=None, session_ref=None):
    """Contribución previa idéntica de la misma identidad, o None.

    Con cuenta (Sprint 5) la identidad es `submitted_by`; el `session_ref`
    legado solo aplica a llamadas internas sin cuenta. Ojo: esto es
    idempotencia de *reintento del mismo envío*, no deduplicación de claims.
    """
    filters = {
        "contribution_type": "teaching",
        "language": language,
        "original_text": preserve_original(text),
    }
    if submitted_by is not None:
        filters["submitted_by"] = submitted_by
    elif session_ref:
        filters["session_ref"] = session_ref
    else:
        return None
    return Contribution.objects.filter(**filters).order_by("created_at").first()


def teach_pet(
    text: str,
    language: str | None = None,
    provider=None,
    session_ref: str | None = None,
    submitted_by=None,
    force_reprocess: bool = False,
) -> TeachResult:
    """Procesa una enseñanza completa. Lanza AIProviderError si la IA falla
    (sin persistir nada); el endpoint lo traduce a 503 honesto.

    `force_reprocess` (solo revisión staff de `pending_review`): salta la
    idempotencia de reintento —la aportación pendiente ya existe como fila—
    y reprocesa desde el texto original; la deduplicación de claims del
    pipeline sigue aplicando con normalidad.
    """
    declared_language = canonicalize_language_tag(language) or "es"
    actor_type = "user" if submitted_by is not None else "visitor"
    if services.get_pet() is None:
        raise RuntimeError("pet_not_seeded")

    # Reintento idempotente de la misma identidad: cero coste, cero filas.
    existing = (
        None
        if force_reprocess
        else _already_taught(
            text, declared_language, submitted_by=submitted_by, session_ref=session_ref
        )
    )
    if existing is not None:
        return TeachResult(
            TeachOutcome.DUPLICATE,
            _pet_text(TeachOutcome.DUPLICATE, declared_language),
            declared_language,
            reason="idempotent_retry",
            contribution_id=existing.id,
        )

    moderation = pre_moderate(text)
    if moderation.decision is ModerationDecision.REJECT:
        # No se persiste el texto rechazado ni se llama a la IA.
        return TeachResult(
            TeachOutcome.REJECTED,
            _pet_text(TeachOutcome.REJECTED, declared_language),
            declared_language,
            reason=moderation.reason_code,
        )

    if provider is None:
        from .ai import create_ai_provider

        provider = create_ai_provider()

    candidate_concepts = _candidate_concepts_for_text(text, declared_language)
    candidate_refs = [
        ConceptRef(id=str(concept.id), canonical_key=concept.canonical_key)
        for concept in candidate_concepts
    ]
    candidate_map = {str(concept.id): concept for concept in candidate_concepts}
    proposal: KnowledgeProposal = invoke_and_record(
        provider,
        operation="extract_knowledge",
        language=declared_language,
        call=lambda: _call_extract_knowledge(provider, text, declared_language, candidate_refs),
    )
    proposal_language = canonicalize_language_tag(proposal.language) or declared_language

    # S2a — ámbito privado: reglas del backend mandan sobre la propuesta del
    # modelo. Lo personal (primera persona/posesivo) o una propuesta privada
    # NUNCA entra en la memoria colectiva: va a `user_memories` del dueño o a
    # revisión. Así «Mi perro se llama Toby» no contamina los conceptos.
    personal = private_memory.is_personal_text(text)
    if personal or (proposal.scope == "private" and proposal.private_facts):
        facts = private_memory.validate_facts(
            proposal.private_facts, default_language=proposal_language
        )
        if submitted_by is None:
            return TeachResult(
                TeachOutcome.REJECTED,
                _pet_text(TeachOutcome.REJECTED, proposal_language),
                proposal_language,
                reason="private_requires_account",
            )
        if not facts:
            with transaction.atomic():
                pending_contribution = Contribution.objects.create(
                    actor_type=actor_type,
                    submitted_by=submitted_by,
                    session_ref=session_ref,
                    language=proposal_language,
                    contribution_type="teaching",
                    status="pending_review",
                    original_text=preserve_original(text),
                )
            return TeachResult(
                TeachOutcome.PENDING_REVIEW,
                _pet_text(TeachOutcome.PENDING_REVIEW, proposal_language),
                proposal_language,
                reason="personal_without_private_facts",
                contribution_id=pending_contribution.id,
            )
        with transaction.atomic():
            contribution = Contribution.objects.create(
                actor_type=actor_type,
                submitted_by=submitted_by,
                session_ref=session_ref,
                language=proposal_language,
                contribution_type="teaching",
                status="accepted",
                original_text=preserve_original(text),
            )
            private_memory.apply_facts(submitted_by, facts, contribution=contribution)
        primary_value = facts[0].value_text
        return TeachResult(
            TeachOutcome.ACCEPTED,
            _private_pet_text(proposal_language, primary_value),
            proposal_language,
            concept_term=preserve_original(primary_value),
            learned_from_language=proposal_language,
            reason="private_memory",
            contribution_id=contribution.id,
        )

    # S2b: enseñar a la memoria COLECTIVA exige email verificado (spec §6.1/
    # §14); los hechos privados ya se resolvieron arriba y no lo exigen.
    # Cuentas sin verificar no escriben nada; los llamados internos sin
    # cuenta (tests/fixtures) conservan el comportamiento histórico.
    if submitted_by is not None and getattr(submitted_by, "email_verified_at", None) is None:
        return TeachResult(
            TeachOutcome.REJECTED,
            _verification_pet_text(proposal_language),
            proposal_language,
            reason="verification_required",
        )

    min_hint = float(getattr(settings, "TEACH_MIN_CONFIDENCE_HINT", 0.3))
    if proposal.confidence_hint is not None and proposal.confidence_hint < min_hint:
        with transaction.atomic():
            pending_contribution = Contribution.objects.create(
                actor_type=actor_type,
                submitted_by=submitted_by,
                session_ref=session_ref,
                language=proposal_language,
                contribution_type="teaching",
                status="pending_review",
                original_text=preserve_original(text),
            )
        return TeachResult(
            TeachOutcome.PENDING_REVIEW,
            _pet_text(TeachOutcome.PENDING_REVIEW, proposal_language),
            proposal_language,
            reason="low_confidence_hint",
            contribution_id=pending_contribution.id,
        )

    concept_proposals = proposal.all_concepts
    if not concept_proposals:
        with transaction.atomic():
            pending_contribution = Contribution.objects.create(
                actor_type=actor_type,
                submitted_by=submitted_by,
                session_ref=session_ref,
                language=proposal_language,
                contribution_type="teaching",
                status="pending_review",
                original_text=preserve_original(text),
            )
        return TeachResult(
            TeachOutcome.PENDING_REVIEW,
            _pet_text(TeachOutcome.PENDING_REVIEW, proposal_language),
            proposal_language,
            reason="missing_concept",
            contribution_id=pending_contribution.id,
        )

    main_ref = concept_proposals[0].ref
    resolutions: dict[str, Concept | None | object] = {}
    for item in concept_proposals:
        resolved_concept = _resolve_concept_proposal(item, candidate_map)
        if resolved_concept is AMBIGUOUS:
            with transaction.atomic():
                pending_contribution = Contribution.objects.create(
                    actor_type=actor_type,
                    submitted_by=submitted_by,
                    session_ref=session_ref,
                    language=proposal_language,
                    contribution_type="teaching",
                    status="pending_review",
                    original_text=preserve_original(text),
                )
            return TeachResult(
                TeachOutcome.PENDING_REVIEW,
                _pet_text(TeachOutcome.PENDING_REVIEW, proposal_language),
                proposal_language,
                reason="ambiguous_concept",
                contribution_id=pending_contribution.id,
            )
        resolutions[item.ref] = resolved_concept

    fused_claims = _fuse_proposal_claims(proposal.all_claims, proposal_language)
    for claim_proposal in fused_claims:
        for ref in (claim_proposal.subject_ref, claim_proposal.object_ref):
            if ref is not None and ref not in resolutions:
                with transaction.atomic():
                    pending_contribution = Contribution.objects.create(
                        actor_type=actor_type,
                        submitted_by=submitted_by,
                        session_ref=session_ref,
                        language=proposal_language,
                        contribution_type="teaching",
                        status="pending_review",
                        original_text=preserve_original(text),
                    )
                return TeachResult(
                    TeachOutcome.PENDING_REVIEW,
                    _pet_text(TeachOutcome.PENDING_REVIEW, proposal_language),
                    proposal_language,
                    reason="invalid_reference",
                    contribution_id=pending_contribution.id,
                )

    alias_languages: list[str] = [proposal_language, *proposal.aliases.keys()]
    for item in concept_proposals:
        alias_languages.extend(item.aliases.keys())
    object_resolutions: dict[str, int | None] = {}
    for claim_proposal in fused_claims:
        label = claim_proposal.object_concept
        if label is None or label in object_resolutions:
            continue
        resolved_object = _resolve_object_concept(label, proposal_language, alias_languages)
        if resolved_object is AMBIGUOUS:
            with transaction.atomic():
                pending_contribution = Contribution.objects.create(
                    actor_type=actor_type,
                    submitted_by=submitted_by,
                    session_ref=session_ref,
                    language=proposal_language,
                    contribution_type="teaching",
                    status="pending_review",
                    original_text=preserve_original(text),
                )
            return TeachResult(
                TeachOutcome.PENDING_REVIEW,
                _pet_text(TeachOutcome.PENDING_REVIEW, proposal_language),
                proposal_language,
                reason="ambiguous_object_concept",
                contribution_id=pending_contribution.id,
            )
        object_resolutions[label] = resolved_object

    initial_confidence = float(getattr(settings, "TEACH_INITIAL_CONFIDENCE", 0.55))
    outcome = TeachOutcome.ACCEPTED
    concept_term: str | None = None

    with transaction.atomic():
        contribution = Contribution.objects.create(
            actor_type=actor_type,
            submitted_by=submitted_by,
            session_ref=session_ref,
            language=proposal_language,
            contribution_type="teaching",
            status="pending",
            original_text=preserve_original(text),
        )

        concept_entities: dict[str, Concept] = {}
        newly_created_refs: set[str] = set()
        for item in concept_proposals:
            resolved_concept = resolutions[item.ref]
            if resolved_concept is None:
                slug = _slug(item.concept) or normalized_term(item.concept)
                concept, _created = Concept.objects.get_or_create(
                    canonical_key=slug,
                    defaults={
                        "category": item.category,
                        "validation_status": "accepted",
                        "confidence": initial_confidence,
                    },
                )
                newly_created_refs.add(item.ref)
            else:
                concept = resolved_concept
            concept_entities[item.ref] = concept
            _ensure_aliases(concept, item.aliases, proposal_language, contribution)

        any_new = False
        any_duplicate = False
        any_disputed = False
        accepted_subject_refs: set[str] = set()

        for claim_proposal in fused_claims:
            subject_ref = claim_proposal.subject_ref or main_ref
            subject_concept = concept_entities.get(subject_ref)
            if subject_concept is None:
                continue
            relation = canonicalize_relation(
                claim_proposal.relation,
                object_concept=claim_proposal.object_concept or claim_proposal.object_ref,
                object_value=claim_proposal.object_value,
                language=proposal_language,
            )
            if not relation:
                continue
            object_concept_id = None
            if claim_proposal.object_ref is not None:
                object_entity = concept_entities.get(claim_proposal.object_ref)
                object_concept_id = object_entity.id if object_entity is not None else None
            elif claim_proposal.object_concept is not None:
                object_concept_id = object_resolutions.get(claim_proposal.object_concept)
                if object_concept_id is None:
                    object_concept = _create_object_concept(
                        claim_proposal.object_concept, contribution
                    )
                    object_concept_id = object_concept.id
                    ConceptAlias.objects.get_or_create(
                        concept=object_concept,
                        language=proposal_language,
                        normalized_term=normalized_term(claim_proposal.object_concept),
                        defaults={
                            "term": preserve_original(claim_proposal.object_concept),
                            "origin": "ai_proposed",
                            "confidence": 0.5,
                            "source_contribution": contribution,
                        },
                    )

            qualifiers_data = dict(claim_proposal.qualifiers or {})
            # Robustez S2d: «tiene tres corazones» puede llegar como
            # has_part + quantity=3 + objeto corazón; se normaliza al claim
            # cuantitativo canónico has_quantity_heart con valor 3 para que
            # deduplique con el formato antiguo y responda «cuántos».
            if relation == "has_part" and "quantity" in qualifiers_data:
                quantity_value = qualifiers_data.pop("quantity")
                attr_label = claim_proposal.object_concept
                if attr_label is None and claim_proposal.object_ref is not None:
                    for item in concept_proposals:
                        if item.ref == claim_proposal.object_ref:
                            attr_label = item.concept
                            break
                quantity_relation = canonicalize_relation(
                    "has",
                    object_concept=attr_label,
                    object_value=quantity_value,
                    language=proposal_language,
                )
                if quantity_relation.startswith("has_quantity_"):
                    relation = quantity_relation
                    object_concept_id = None
                    claim_proposal = claim_proposal.model_copy(
                        update={
                            "object_concept": None,
                            "object_ref": None,
                            "object_value": quantity_value,
                            "value_language": proposal_language,
                        }
                    )
            new_key = _proposal_object_key(claim_proposal, object_concept_id, relation)
            qualifiers_key = qualifiers_semantic_key(qualifiers_data)
            polarity = claim_proposal.polarity or "affirm"
            existing_claims = list(
                KnowledgeClaim.objects.filter(
                    subject_concept=subject_concept,
                    relation=relation,
                    claim_type=claim_proposal.claim_type,
                    status__in=["accepted", "disputed"],
                ).select_related("object_concept")
            )
            same_context = [
                claim
                for claim in existing_claims
                if qualifiers_semantic_key(claim.qualifiers) == qualifiers_key
            ]
            duplicate = next(
                (
                    claim
                    for claim in same_context
                    if _object_key(claim) == new_key and claim.polarity == polarity
                ),
                None,
            )

            if duplicate is not None:
                _source, created_source = duplicate.sources.get_or_create(contribution=contribution)
                any_duplicate = True
                if created_source:
                    # Independencia por identidad real: otra cuenta distinta
                    # (o, en legado sin cuenta, otra sesión). La misma cuenta
                    # repitiendo no corrobora su propio claim.
                    other_sources = duplicate.sources.exclude(
                        contribution=contribution
                    ).select_related("contribution")
                    if submitted_by is not None:
                        independent = any(
                            src.contribution.submitted_by_id is not None
                            and src.contribution.submitted_by_id != submitted_by.pk
                            for src in other_sources
                        )
                    elif session_ref:
                        independent = any(
                            src.contribution.session_ref
                            and src.contribution.session_ref != session_ref
                            for src in other_sources
                        )
                    else:
                        independent = other_sources.exists()
                    if independent:
                        duplicate.confidence = min(
                            _MAX_CONFIDENCE, duplicate.confidence + _DUPLICATE_BUMP
                        )
                    duplicate.source_count = duplicate.sources.count()
                    duplicate.save(update_fields=["confidence", "source_count", "updated_at"])
                continue

            conflicts = [
                claim
                for claim in same_context
                if _object_key(claim) != new_key or claim.polarity != polarity
            ]
            claim_status = "accepted"
            if conflicts:
                claim_status = "disputed"
                any_disputed = True
                KnowledgeClaim.objects.filter(
                    id__in=[claim.id for claim in conflicts],
                    status="accepted",
                ).update(status="disputed")

            new_claim = KnowledgeClaim.objects.create(
                subject_concept=subject_concept,
                relation=relation,
                object_concept_id=object_concept_id,
                object_value=(
                    None if object_concept_id is not None else claim_proposal.object_value
                ),
                value_language=(
                    canonicalize_language_tag(claim_proposal.value_language) or proposal_language
                )
                if object_concept_id is None
                else None,
                claim_type=claim_proposal.claim_type,
                status=claim_status,
                confidence=initial_confidence,
                source_count=1,
                qualifiers=qualifiers_data,
                polarity=polarity,
            )
            new_claim.sources.create(contribution=contribution)
            if claim_status == "accepted":
                any_new = True
                accepted_subject_refs.add(subject_ref)

        if any_new:
            outcome = TeachOutcome.ACCEPTED
            contribution.status = "accepted"
        elif any_disputed:
            outcome = TeachOutcome.DISPUTED
            contribution.status = "disputed"
        elif any_duplicate:
            outcome = TeachOutcome.DUPLICATE
            contribution.status = "accepted"
        else:
            outcome = TeachOutcome.PENDING_REVIEW
            contribution.status = "pending_review"
        contribution.save(update_fields=["status"])

        for item in concept_proposals:
            if item.ref in newly_created_refs and item.ref in accepted_subject_refs:
                concept = concept_entities[item.ref]
                memory = Memory.objects.create(
                    kind="learning",
                    description=f"learning:{concept.canonical_key}",
                    language=proposal_language,
                    importance=1,
                    event_date=timezone.now(),
                )
                MemoryConcept.objects.create(memory=memory, concept=concept)

        main_item = concept_proposals[0]
        main_concept = concept_entities[main_ref]
        source_term = (
            main_item.aliases.get(proposal_language)
            or next(iter(main_item.aliases.values()), None)
            or proposal.aliases.get(proposal_language)
            or next(iter(proposal.aliases.values()), None)
            or main_concept.canonical_key
        )
        concept_term = preserve_original(source_term)

    result = TeachResult(
        outcome=outcome,
        pet_text=_pet_text(outcome, proposal_language, concept_term),
        language=proposal_language,
        concept_term=concept_term,
        learned_from_language=proposal_language,
        contribution_id=contribution.id,
    )

    # Personalidad: solo tras persistir, con tope diario ya aplicado por el
    # servicio; si el tope se alcanzó, la enseñanza sigue siendo válida.
    if outcome is TeachOutcome.ACCEPTED:
        from . import personality as personality_service

        pet = services.get_pet()
        if pet is not None:
            try:
                personality_service.apply_trait_change(
                    pet.personality,
                    "curiosity",
                    1,
                    "aprendió algo nuevo de una enseñanza",
                )
            except ValueError:
                pass
    return result
