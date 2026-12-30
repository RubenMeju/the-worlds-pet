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

import re
from dataclasses import dataclass
from enum import StrEnum

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from . import services
from .ai import AIProviderError, ClaimProposal, KnowledgeProposal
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
from .relations import canonicalize_relation, object_semantic_key, parse_quantity
from .textnorm import (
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
    template = _TEMPLATES[outcome].get(
        language.split("-")[0], _TEMPLATES[outcome]["es"]
    )
    return template.format(term=term or "")


def _slug(label: str) -> str:
    folded = normalized_term(label)
    slug = re.sub(r"[^0-9a-z]+", "-", folded).strip("-")
    return slug


def _fuse_proposal_claims(
    claims: list[ClaimProposal], language: str | None
) -> list[ClaimProposal]:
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
    groups: dict[str, list[tuple[int, ClaimProposal]]] = {}
    for index, claim in indexed:
        relation = canonicalize_relation(
            claim.relation,
            object_concept=claim.object_concept,
            object_value=claim.object_value,
            language=language,
        )
        groups.setdefault(relation, []).append((index, claim))

    keep: set[int] = set()
    for relation, items in groups.items():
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
    return object_semantic_key(
        claim.relation, claim.object_concept_id, claim.object_value
    )


def _proposal_object_key(
    claim_proposal: ClaimProposal, resolved_object_id, canonical_relation: str
) -> tuple:
    return object_semantic_key(
        canonical_relation, resolved_object_id, claim_proposal.object_value
    )


def _find_concept_candidates(proposal: KnowledgeProposal) -> dict[int, Concept]:
    """Candidatos por canonical_key exacto o alias exacto normalizado."""
    candidates: dict[int, Concept] = {}
    slug = _slug(proposal.concept)
    if slug:
        existing = Concept.objects.filter(canonical_key=slug).first()
        if existing is not None:
            candidates[existing.id] = existing
    alias_pairs = {
        (lang, normalized_term(term)) for lang, term in proposal.aliases.items()
    }
    for language, term in alias_pairs:
        if not term:
            continue
        for alias in ConceptAlias.objects.filter(
            language=language, normalized_term=term
        ).select_related("concept"):
            candidates[alias.concept_id] = alias.concept
    return candidates


def _resolve_existing_concept(proposal: KnowledgeProposal) -> Concept | None | object:
    """Concepto existente, None si es nuevo, o el centinela AMBIGUOUS."""
    candidates = _find_concept_candidates(proposal)
    if not candidates:
        return None
    if len(candidates) == 1:
        return next(iter(candidates.values()))
    slug = _slug(proposal.concept)
    for concept in candidates.values():
        if concept.canonical_key == slug:
            return concept
    return AMBIGUOUS


class _Ambiguous:
    pass


AMBIGUOUS = _Ambiguous()


def _ensure_aliases(
    concept: Concept, proposal: KnowledgeProposal, contribution
) -> None:
    valid: list[tuple[str, str]] = []
    for raw_language, term in proposal.aliases.items():
        try:
            language = canonicalize_language_tag(raw_language)
        except ValueError:
            continue  # alias inválido del modelo: se descarta, no rompe la enseñanza
        if not language or not term or len(term) > 200:
            continue
        origin = "taught" if language == proposal.language else "ai_proposed"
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


def _resolve_object_concept(label: str, proposal: KnowledgeProposal) -> int | None:
    """Id del concepto objeto si existe (por clave/alias); None si se creará."""
    slug = _slug(label)
    if slug:
        existing = Concept.objects.filter(canonical_key=slug).first()
        if existing is not None:
            return existing.id
    for language in [proposal.language, *proposal.aliases.keys()]:
        try:
            canonical = canonicalize_language_tag(language)
        except ValueError:
            continue
        alias = (
            ConceptAlias.objects.filter(
                language=canonical, normalized_term=normalized_term(label)
            )
            .select_related("concept")
            .first()
        )
        if alias is not None:
            return alias.concept_id
    return None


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
) -> TeachResult:
    """Procesa una enseñanza completa. Lanza AIProviderError si la IA falla
    (sin persistir nada); el endpoint lo traduce a 503 honesto."""
    declared_language = canonicalize_language_tag(language) or "es"
    actor_type = "user" if submitted_by is not None else "visitor"
    if services.get_pet() is None:
        raise RuntimeError("pet_not_seeded")

    # Reintento idempotente de la misma identidad: cero coste, cero filas.
    existing = _already_taught(
        text, declared_language, submitted_by=submitted_by, session_ref=session_ref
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

    proposal: KnowledgeProposal = invoke_and_record(
        provider,
        operation="extract_knowledge",
        language=declared_language,
        call=lambda: provider.extract_knowledge(text=text, language=declared_language),
    )
    proposal_language = (
        canonicalize_language_tag(proposal.language) or declared_language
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

    resolved = _resolve_existing_concept(proposal)
    if resolved is AMBIGUOUS:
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

    initial_confidence = float(getattr(settings, "TEACH_INITIAL_CONFIDENCE", 0.55))
    outcome = TeachOutcome.ACCEPTED
    concept_was_new = resolved is None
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

        if resolved is None:
            slug = _slug(proposal.concept) or normalized_term(proposal.concept)
            concept, _created = Concept.objects.get_or_create(
                canonical_key=slug,
                defaults={
                    "category": proposal.category,
                    "validation_status": "accepted",
                    "confidence": initial_confidence,
                },
            )
        else:
            concept = resolved

        _ensure_aliases(concept, proposal, contribution)

        any_new = False
        any_duplicate = False
        any_disputed = False

        for claim_proposal in _fuse_proposal_claims(
            proposal.all_claims, proposal_language
        ):
            relation = canonicalize_relation(
                claim_proposal.relation,
                object_concept=claim_proposal.object_concept,
                object_value=claim_proposal.object_value,
                language=proposal_language,
            )
            if not relation:
                continue
            object_concept_id = None
            if claim_proposal.object_concept is not None:
                object_concept_id = _resolve_object_concept(
                    claim_proposal.object_concept, proposal
                )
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

            new_key = _proposal_object_key(claim_proposal, object_concept_id, relation)
            existing_claims = list(
                KnowledgeClaim.objects.filter(
                    subject_concept=concept,
                    relation=relation,
                    claim_type=claim_proposal.claim_type,
                    status__in=["accepted", "disputed"],
                ).select_related("object_concept")
            )
            duplicate = next(
                (c for c in existing_claims if _object_key(c) == new_key), None
            )

            if duplicate is not None:
                _source, created_source = duplicate.sources.get_or_create(
                    contribution=contribution
                )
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
                    duplicate.save(
                        update_fields=["confidence", "source_count", "updated_at"]
                    )
                continue

            claim_status = "accepted"
            if existing_claims:
                claim_status = "disputed"
                any_disputed = True
                KnowledgeClaim.objects.filter(
                    subject_concept=concept,
                    relation=relation,
                    claim_type=claim_proposal.claim_type,
                    status="accepted",
                ).update(status="disputed")

            new_claim = KnowledgeClaim.objects.create(
                subject_concept=concept,
                relation=relation,
                object_concept_id=object_concept_id,
                object_value=(
                    None
                    if object_concept_id is not None
                    else claim_proposal.object_value
                ),
                value_language=(
                    canonicalize_language_tag(claim_proposal.value_language)
                    or proposal_language
                )
                if object_concept_id is None
                else None,
                claim_type=claim_proposal.claim_type,
                status=claim_status,
                confidence=initial_confidence,
                source_count=1,
            )
            new_claim.sources.create(contribution=contribution)
            if claim_status == "accepted":
                any_new = True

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

        if concept_was_new and any_new:
            memory = Memory.objects.create(
                kind="learning",
                description=f"learning:{concept.canonical_key}",
                language=proposal_language,
                importance=1,
                event_date=timezone.now(),
            )
            MemoryConcept.objects.create(memory=memory, concept=concept)

        source_term = (
            proposal.aliases.get(proposal_language)
            or next(iter(proposal.aliases.values()), None)
            or concept.canonical_key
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
