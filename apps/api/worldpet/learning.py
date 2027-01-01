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
import logging
import re
import unicodedata
from dataclasses import dataclass
from enum import StrEnum

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from . import consensus, private_memory, services
from .ai import ClaimProposal, ConceptProposal, ConceptRef, KnowledgeProposal
from .ai_usage import invoke_and_record
from .consolidation import recompute_claim_standing
from .knowledge_semantics import values_conflict
from .models import (
    Concept,
    ConceptAlias,
    Contribution,
    KnowledgeClaim,
    Memory,
    MemoryConcept,
)
from .moderation import (
    ModerationDecision,
    ModerationResult,
    moderate_output,
    pre_moderate,
    response_text,
)
from .reasoning import would_create_taxonomy_cycle
from .relations import (
    canonicalize_relation,
    object_semantic_key,
    parse_quantity,
    qualifiers_semantic_key,
)
from .safety_policy import ContentCategory, policy_for
from .textnorm import (
    alias_variants,
    canonicalize_language_tag,
    english_equivalent,
    normalized_term,
    preserve_original,
    spanish_equivalent,
)

logger = logging.getLogger(__name__)

# Marcas explícitas de cambio/vigencia: el valor anterior se cierra como
# histórico en vez de disputar eternamente. Conservador y solo ES/EN.
_CHANGE_CUES_RE = re.compile(
    r"\b(?:ahora|actualmente|hoy en dia|ya no|desde hoy|desde ahora|"
    r"now|currently|no longer|as of today)\b",
    re.IGNORECASE | re.UNICODE,
)


def _fold_for_match(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", (text or "").casefold())
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return " ".join(stripped.replace("_", " ").split())


def _evidence_valid(evidence: str | None, text: str) -> bool:
    """La evidencia opcional debe ser cita literal del texto original."""
    if not evidence or not str(evidence).strip():
        # Compatibilidad con proveedores/fixtures antiguos: sin evidencia no
        # se descarta; el prompt nuevo la exige y el log de cobertura lo mide.
        return True
    folded_evidence = _fold_for_match(str(evidence))
    if len(folded_evidence) < 3:
        return False
    return folded_evidence in _fold_for_match(text)


def _claim_evidence_supported(claim: ClaimProposal, text: str) -> bool:
    """La cita existe y, si el objeto es literal, lo menciona de verdad.

    Filtro barato de evidencia claramente ajena (cita real de otra frase);
    no sustituye la evaluación humana de que el claim esté implicado.
    """
    if not _evidence_valid(claim.evidence, text):
        return False
    if not claim.evidence:
        return True
    evidence_folded = _fold_for_match(str(claim.evidence))
    object_value = claim.object_value
    if isinstance(object_value, str) and len(object_value.strip()) >= 3:
        tokens = [
            token
            for token in _fold_for_match(object_value).split()
            if len(token) > 2 and not token.isdigit()
        ]
        if tokens and not any(token in evidence_folded for token in tokens):
            return False
    return True


_COVERAGE_NEGATION_RE = re.compile(
    r"\b(?:no|nunca|jamas|never|not|cannot|can't|doesn't|isn't|aren't)\b",
    re.IGNORECASE,
)


def coverage_gaps(text: str, claims: list[ClaimProposal]) -> list[str]:
    """Chequeos deterministas de alta precisión de hechos posibles sin cubrir.

    Devuelve etiquetas cortas (sin texto del usuario): cifras del mensaje que
    no aparecen en ningún claim/evidencia, y negación explícita sin ningún
    claim negado. No es recall semántico; solo detecta omisiones evidentes.
    """
    gaps: list[str] = []
    folded_text = _fold_for_match(text)
    evidence_blob = " ".join(
        [_fold_for_match(str(claim.evidence or "")) for claim in claims]
        + [
            _fold_for_match(str(claim.object_value))
            for claim in claims
            if claim.object_value is not None
        ]
    )
    for number in re.findall(r"\d+", folded_text):
        if number not in evidence_blob:
            gaps.append(f"number:{number}")
    if _COVERAGE_NEGATION_RE.search(folded_text) and not any(
        (claim.polarity or "affirm") == "deny" for claim in claims
    ):
        gaps.append("negation")
    return gaps


def _can_supersede(conflicts: list[KnowledgeClaim], submitted_by) -> bool:
    """Solo la misma cuenta puede cerrar sus propios claims con «ahora…».

    Un cambio global de una cuenta distinta (o sin cuenta) no sobrescribe
    un hecho aceptado: entra como disputa normal y decide el consenso.
    """
    if submitted_by is None or not getattr(submitted_by, "is_authenticated", False):
        return False
    for claim in conflicts:
        sources = list(claim.sources.select_related("contribution").all())
        if not sources:
            return False
        for source in sources:
            contribution = source.contribution
            if contribution is None:
                continue
            if contribution.status in {"withdrawn", "rejected"}:
                continue
            if contribution.submitted_by_id != submitted_by.id:
                return False
    return True


# Reintento idempotente: misma sesión + mismo texto = misma petición.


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
    # Fase 3: conceptos tocados por la enseñanza para la memoria de trabajo
    # privada de la conversación (no se serializa).
    concept_ids: tuple = ()
    # Puerta de definición (solo si el llamante pide diferir): términos
    # sin definición mencionados como sujeto, cuyos claims no se guardaron
    # aún, y la aportación diferida que conserva su texto original.
    deferred_terms: tuple = ()
    deferred_contribution_id: object = None
    # Frase «necesito saber qué es X»: la añade la conversación solo si la
    # pregunta de definición quedó realmente registrada como pendiente.
    deferral_sentence: str = ""
    # Homónimos al enseñar: término ambiguo, candidatos y aportación
    # diferida a la espera de aclaración (mismo patrón que la definición).
    ambiguous_terms: tuple = ()
    ambiguous_candidates: tuple = ()
    ambiguous_contribution_id: object = None


_TEMPLATES = {
    TeachOutcome.ACCEPTED: {
        "es": "¡Ah, gracias! He aprendido algo nuevo sobre {term}.",
        "en": "Oh, thanks! I learned something new about {term}.",
    },
    TeachOutcome.DUPLICATE: {
        "es": "¡Ah, sí! Eso ya lo sabía. Gracias por contármelo igualmente.",
        "en": "Oh yes, I already knew that. Thanks for telling me anyway.",
    },
    TeachOutcome.DISPUTED: {
        "es": (
            "Gracias por contármelo. Eso choca con otra cosa que creía saber, "
            "así que lo dejo en duda por ahora."
        ),
        "en": (
            "Thanks for telling me. That clashes with something else I thought I knew, "
            "so I'll leave it as uncertain for now."
        ),
    },
    TeachOutcome.PENDING_REVIEW: {
        "es": "Gracias. Déjame comprobarlo un poco antes de darlo por bueno.",
        "en": "Thanks. Let me check that a little before taking it as true.",
    },
    TeachOutcome.REJECTED: {
        "es": "Eso no puedo tomarlo como algo que sepa.",
        "en": "I can't take that as something I know.",
    },
}


def _pet_text(outcome: TeachOutcome, language: str, term: str | None = None) -> str:
    template = _TEMPLATES[outcome].get(language.split("-")[0], _TEMPLATES[outcome]["es"])
    text = template.format(term=term or "")
    if outcome is TeachOutcome.ACCEPTED and not term:
        return (
            "Oh, thanks! I learned something new."
            if language.split("-")[0] == "en"
            else "¡Ah, gracias! He aprendido algo nuevo."
        )
    return text


_PRIVATE_TEMPLATES = {
    "es": "¡Ya está! Ahora sé que {value}. Esa charla es privada, entre tú y yo.",
    "en": "Got it! Now I know: {value}. That's private, just between us.",
}

# La reacción del extractor es solo texto de conversación: jamás debe hablar
# de memoria/almacenamiento ni colarse si es demasiado larga.
_REPLY_META_RE = re.compile(
    r"\b(?:memor\w*|almacen\w*|registr\w*|guard\w*|base de datos|"
    r"referencia\w*|claim\w*|memory|stored|store|records?|database|reference|remember)\b",
    re.IGNORECASE,
)


def _validated_reply(reply: str | None, language: str | None = None) -> str | None:
    if not isinstance(reply, str):
        return None
    cleaned = " ".join(reply.split()).strip()
    if not cleaned or len(cleaned) > 280:
        return None
    if _REPLY_META_RE.search(cleaned):
        return None
    if moderate_output(cleaned, language).decision is not ModerationDecision.ACCEPT:
        return None
    return cleaned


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
    slug = _slug(item.concept)
    if len(candidates) == 1:
        only = next(iter(candidates.values()))
        if slug and only.canonical_key == slug:
            return only
        # Un único candidato por alias no prueba el mismo sentido: si la
        # clave propuesta no es la suya ni uno de sus alias, es un concepto
        # nuevo (homónimo: «banco» asiento no debe fusionar en el banco
        # financiero solo porque el alias «banco» ya existía).
        if slug:
            alias_slugs = {alias.normalized_term.replace(" ", "-") for alias in only.aliases.all()}
            if slug in alias_slugs:
                return only
        return None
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
    # Una aportación diferida por definición no es una enseñanza ya
    # aceptada: reenseñar el mismo texto debe reprocesarse, no duplicarse.
    return (
        Contribution.objects.filter(**filters)
        .exclude(
            status__in=[
                "deferred_definition",
                "deferred_ambiguous",
                "superseded",
                "expired",
            ]
        )
        .order_by("created_at")
        .first()
    )


# Relaciones que cuentan como definición de un concepto: dice qué clase
# de cosa es. Un alias suelto (concepto creado como objeto de otro claim)
# no define nada por sí solo.
DEFINITION_RELATIONS = frozenset({"instance_of", "subclass_of", "is_a"})


def _concept_is_defined(concept: Concept | None) -> bool:
    """True si el concepto ya tiene una definición aceptada en memoria."""
    if concept is None:
        return False
    if (concept.description or "").strip():
        return True
    return KnowledgeClaim.objects.filter(
        subject_concept=concept,
        relation__in=list(DEFINITION_RELATIONS),
        status="accepted",
        polarity="affirm",
    ).exists()


def _term_for_ref(item, resolved, proposal_language: str) -> str:
    """Término visible para preguntar por un concepto sin definir."""
    term = item.aliases.get(proposal_language) or next(iter(item.aliases.values()), None)
    if term:
        return preserve_original(term)
    if isinstance(resolved, Concept):
        alias = resolved.aliases.filter(language=proposal_language).order_by("created_at").first()
        if alias is not None:
            return alias.term
    return preserve_original(item.concept.replace("-", " ").replace("_", " "))


def teach_pet(
    text: str,
    language: str | None = None,
    provider=None,
    session_ref: str | None = None,
    submitted_by=None,
    force_reprocess: bool = False,
    defer_undefined: bool = False,
    defer_gate=None,
) -> TeachResult:
    """Procesa una enseñanza completa. Lanza AIProviderError si la IA falla
    (sin persistir nada); el endpoint lo traduce a 503 honesto.

    `force_reprocess` (solo revisión staff de `pending_review`): salta la
    idempotencia de reintento —la aportación pendiente ya existe como fila—
    y reprocesa desde el texto original; la deduplicación de claims del
    pipeline sigue aplicando con normalidad.

    `defer_undefined` (composer conversacional): los claims relacionales
    o de acción cuyo sujeto es un concepto sin definición —ni previa ni
    en este mismo mensaje— no se persisten todavía; se guardan como
    aportación `deferred_definition` y el resultado lleva
    `deferred_terms` para que la conversación pregunte su definición
    antes de almacenarlos. Los claims intrínsecos (taxonomía, partes,
    cantidades, propiedades) describen al sujeto y sí se guardan, igual
    que todo claim sobre conceptos definidos del mismo mensaje.

    `defer_gate(kind, terms)` (opcional, solo con `defer_undefined`): el
    llamante confirma que podrá registrar la pregunta pendiente antes de
    diferir. Si devuelve False, no se difiere nada y se persiste como en
    la ruta histórica, evitando aportaciones diferidas huérfanas.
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

    moderation = pre_moderate(text, declared_language)
    if moderation.decision is ModerationDecision.REJECT:
        # No se persiste el texto rechazado ni se llama a la IA.
        return TeachResult(
            TeachOutcome.REJECTED,
            response_text(moderation, declared_language, context="teach"),
            declared_language,
            reason=moderation.reason_code,
        )
    if moderation.decision is ModerationDecision.BOUNDARY:
        # Límite sereno: no se aprende ni se conserva el texto.
        return TeachResult(
            TeachOutcome.REJECTED,
            response_text(moderation, declared_language, context="teach"),
            declared_language,
            reason=moderation.reason_code,
        )
    if moderation.decision is ModerationDecision.REVIEW:
        # Tema sensible: no se consolida; queda en la cola de revisión humana.
        with transaction.atomic():
            pending_contribution = Contribution.objects.create(
                actor_type=actor_type,
                submitted_by=submitted_by,
                session_ref=session_ref,
                language=declared_language,
                contribution_type="teaching",
                status="pending_review",
                original_text=preserve_original(text),
            )
        return TeachResult(
            TeachOutcome.PENDING_REVIEW,
            response_text(moderation, declared_language, context="teach"),
            declared_language,
            reason=moderation.reason_code,
            contribution_id=pending_contribution.id,
        )
    if moderation.decision is ModerationDecision.ACCEPT and moderation.category is not None:
        policy = policy_for(moderation.category)
        if not policy.learnable_as_fact and not policy.learnable_as_norm:
            if moderation.category is ContentCategory.PROFANITY_USE:
                pet_text = (
                    "Vaya, suena a que ha sido un día duro. ¿Quieres contarme qué ha pasado?"
                    if declared_language.split("-")[0] == "es"
                    else "Sounds like a rough day. Want to tell me what happened?"
                )
                return TeachResult(
                    TeachOutcome.REJECTED,
                    pet_text,
                    declared_language,
                    reason="profanity_use",
                )
            boundary = ModerationResult(
                ModerationDecision.BOUNDARY, moderation.reason_code, moderation.category
            )
            return TeachResult(
                TeachOutcome.REJECTED,
                response_text(boundary, declared_language, context="teach"),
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
        raw_facts = list(proposal.private_facts or [])
        persistable_facts = [
            fact
            for fact in raw_facts
            if getattr(fact, "modality", "asserted") in {"asserted", "reported"}
        ]
        if raw_facts and not persistable_facts:
            return TeachResult(
                TeachOutcome.REJECTED,
                (
                    "Eso es una hipótesis o una pregunta, no algo que pueda dar por sabido."
                    if proposal_language.split("-")[0] == "es"
                    else "That is a hypothesis or a question, not something I can take as known."
                ),
                proposal_language,
                reason="non_asserted_modality",
            )
        facts = private_memory.validate_facts(persistable_facts, default_language=proposal_language)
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
            _validated_reply(proposal.reply, proposal_language)
            or _private_pet_text(proposal_language, primary_value),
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
    ambiguous_refs: set[str] = set()
    for item in concept_proposals:
        resolved_concept = _resolve_concept_proposal(item, candidate_map)
        if resolved_concept is AMBIGUOUS:
            # Partición multi-concepto: este ref queda bloqueado, pero el
            # resto de la enseñanza puede guardarse (abajo se decide si
            # queda algo persistible o si todo era este único concepto).
            ambiguous_refs.add(item.ref)
        resolutions[item.ref] = resolved_concept

    fused_claims = _fuse_proposal_claims(proposal.all_claims, proposal_language)
    persistable_claims = [
        claim
        for claim in fused_claims
        if (claim.modality or "asserted") in {"asserted", "reported"}
    ]
    if fused_claims and not persistable_claims:
        return TeachResult(
            TeachOutcome.REJECTED,
            (
                "Eso es una hipótesis o una pregunta, no algo que pueda dar por sabido."
                if proposal_language.split("-")[0] == "es"
                else "That is a hypothesis or a question, not something I can take as known."
            ),
            proposal_language,
            reason="non_asserted_modality",
        )
    fused_claims = persistable_claims
    # Fase 5: cada claim con evidencia debe citar literalmente el texto.
    valid_evidence_claims = [
        claim for claim in fused_claims if _claim_evidence_supported(claim, text)
    ]
    if fused_claims and not valid_evidence_claims:
        with transaction.atomic():
            mismatch_contribution = Contribution.objects.create(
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
            reason="evidence_mismatch",
            contribution_id=mismatch_contribution.id,
        )
    fused_claims = valid_evidence_claims
    evidence_texts = [claim.evidence for claim in fused_claims if claim.evidence]
    if evidence_texts:
        source_tokens = {token for token in _fold_for_match(text).split() if len(token) > 3}
        covered_tokens = {
            token for token in _fold_for_match(" ".join(evidence_texts)).split() if len(token) > 3
        }
        coverage = (
            (len(source_tokens & covered_tokens) / len(source_tokens)) if source_tokens else 1.0
        )
        logger.info("teach_coverage ratio=%.2f", coverage)
    gaps = coverage_gaps(text, fused_claims)
    if gaps:
        logger.info("teach_coverage_gaps %s", ",".join(gaps))
    # Observabilidad sin texto del usuario: qué relaciones canónicas
    # propone el extractor (para medir cobertura/canonicalización).
    logger.info(
        "teach_proposal language=%s concepts=%d claims=%d relations=%s",
        proposal_language,
        len(proposal.all_concepts),
        len(fused_claims),
        ",".join(
            sorted(
                {
                    canonicalize_relation(
                        claim.relation,
                        object_concept=claim.object_concept or claim.object_ref,
                        object_value=claim.object_value,
                        language=proposal_language,
                    )
                    for claim in fused_claims
                }
            )
        ),
    )
    # Partición: índices de claims bloqueados (referencia inválida, objeto
    # ambiguo, ciclo taxonómico o concepto ambiguo). Solo vetan toda la
    # enseñanza si no queda ningún claim persistible (comportamiento
    # histórico para el caso de un único concepto).
    blocked_indexes: set[int] = set()
    invalid_indexes: set[int] = set()
    for index, claim_proposal in enumerate(fused_claims):
        for ref in (claim_proposal.subject_ref, claim_proposal.object_ref):
            if ref is not None and ref not in resolutions:
                invalid_indexes.add(index)
    blocked_indexes |= invalid_indexes

    alias_languages: list[str] = [proposal_language, *proposal.aliases.keys()]
    for item in concept_proposals:
        alias_languages.extend(item.aliases.keys())
    object_resolutions: dict[str, int | None] = {}
    ambiguous_object_labels: set[str] = set()
    for claim_proposal in fused_claims:
        label = claim_proposal.object_concept
        if label is None or label in object_resolutions or label in ambiguous_object_labels:
            continue
        resolved_object = _resolve_object_concept(label, proposal_language, alias_languages)
        if resolved_object is AMBIGUOUS:
            ambiguous_object_labels.add(label)
            continue
        object_resolutions[label] = resolved_object
    ambiguous_object_indexes = {
        index
        for index, claim_proposal in enumerate(fused_claims)
        if claim_proposal.object_concept in ambiguous_object_labels
    }
    blocked_indexes |= ambiguous_object_indexes

    # Validación taxonómica Fase 2: un subclass_of no puede cerrar un ciclo.
    # Partición: el claim cíclico se bloquea; si era el único, más abajo se
    # reproduce el rechazo histórico completo.
    concept_by_ref = {item.ref: item for item in concept_proposals}
    cycle_indexes: set[int] = set()
    for claim_index, claim_proposal in enumerate(fused_claims):
        relation_check = canonicalize_relation(
            claim_proposal.relation,
            object_concept=claim_proposal.object_concept or claim_proposal.object_ref,
            object_value=claim_proposal.object_value,
            language=proposal_language,
        )
        if relation_check != "subclass_of":
            continue
        subject_ref_check = claim_proposal.subject_ref or main_ref
        subject_resolved = resolutions.get(subject_ref_check)
        object_id = None
        object_new_slug = None
        if claim_proposal.object_ref is not None:
            object_resolved = resolutions.get(claim_proposal.object_ref)
            if isinstance(object_resolved, Concept):
                object_id = object_resolved.id
            else:
                obj_item = concept_by_ref.get(claim_proposal.object_ref)
                object_new_slug = _slug(obj_item.concept) if obj_item is not None else None
        elif claim_proposal.object_concept is not None:
            resolved_oid = object_resolutions.get(claim_proposal.object_concept)
            if resolved_oid is not None:
                object_id = resolved_oid
            else:
                object_new_slug = _slug(claim_proposal.object_concept)
        if isinstance(subject_resolved, Concept) and object_id is not None:
            if would_create_taxonomy_cycle(subject_resolved.id, object_id):
                cycle_indexes.add(claim_index)
        elif not isinstance(subject_resolved, Concept) and object_id is None:
            subject_item = concept_by_ref.get(subject_ref_check)
            subject_new_slug = _slug(subject_item.concept) if subject_item is not None else None
            if subject_new_slug and object_new_slug and subject_new_slug == object_new_slug:
                cycle_indexes.add(claim_index)
    blocked_indexes |= cycle_indexes
    blocked_indexes |= {
        index
        for index, claim_proposal in enumerate(fused_claims)
        if claim_proposal.subject_ref in ambiguous_refs
        or (claim_proposal.subject_ref or main_ref) in ambiguous_refs
        or claim_proposal.object_ref in ambiguous_refs
    }

    # --- Partición multi-concepto y puerta de definición -------------------
    # Bloqueados: refs ambiguas/inválidas, objetos ambiguos y ciclos.
    ambiguous_indexes = {
        index
        for index, claim_proposal in enumerate(fused_claims)
        if claim_proposal.subject_ref in ambiguous_refs
        or (claim_proposal.subject_ref or main_ref) in ambiguous_refs
        or claim_proposal.object_ref in ambiguous_refs
    }
    deferred_indexes: set[int] = set()
    deferred_terms_list: list[str] = []
    ambiguous_terms_list: list[str] = []
    ambiguous_candidates_list: list[dict] = []
    if defer_undefined:
        defined_refs: set[str] = set()
        for item in concept_proposals:
            resolved_item = resolutions.get(item.ref)
            if isinstance(resolved_item, Concept) and _concept_is_defined(resolved_item):
                defined_refs.add(item.ref)
        for index, claim_proposal in enumerate(fused_claims):
            if index in blocked_indexes:
                continue
            relation_check = canonicalize_relation(
                claim_proposal.relation,
                object_concept=claim_proposal.object_concept or claim_proposal.object_ref,
                object_value=claim_proposal.object_value,
                language=proposal_language,
            )
            if relation_check in DEFINITION_RELATIONS:
                # El propio mensaje define a este sujeto (p. ej. «una
                # cometa es un juguete…»): se guarda junto al resto.
                defined_refs.add(claim_proposal.subject_ref or main_ref)
        deferred_refs_ordered: list[str] = []
        for index, claim_proposal in enumerate(fused_claims):
            if index in blocked_indexes:
                continue
            subject_ref = claim_proposal.subject_ref or main_ref
            if subject_ref in defined_refs:
                continue
            relation_check = canonicalize_relation(
                claim_proposal.relation,
                object_concept=claim_proposal.object_concept or claim_proposal.object_ref,
                object_value=claim_proposal.object_value,
                language=proposal_language,
            )
            # Claims intrínsecos o descriptivos literales (taxonomía,
            # partes/cantidades, propiedades, «vive en el mar», «come
            # peces») describen al propio sujeto: son la vía normal de
            # presentar un concepto nuevo (spec §8: «los pulpos tienen
            # tres corazones») y se guardan. La puerta difiere los claims
            # relacionales/de acción con objeto conceptual sobre un
            # término sin definir («la cometa puede volar» sin saber qué
            # es una cometa), que sí presuponen conocerlo.
            gated_relation = relation_check in {
                "can",
                "uses",
                "related_to",
                "lives_in",
                "located_in",
                "made_of",
                "causes",
            }
            has_concept_object = (
                claim_proposal.object_ref is not None or claim_proposal.object_concept is not None
            )
            if not gated_relation or (
                relation_check not in {"can", "uses"} and not has_concept_object
            ):
                continue
            deferred_indexes.add(index)
            if subject_ref not in deferred_refs_ordered:
                deferred_refs_ordered.append(subject_ref)
        if main_ref in deferred_refs_ordered:
            deferred_refs_ordered.remove(main_ref)
            deferred_refs_ordered.insert(0, main_ref)
        deferred_terms_list = [
            _term_for_ref(concept_by_ref[ref], resolutions.get(ref), proposal_language)
            for ref in deferred_refs_ordered
            if ref in concept_by_ref
        ]
        if (
            deferred_indexes
            and defer_gate is not None
            and not defer_gate("definition", tuple(deferred_terms_list))
        ):
            # No habría pregunta pendiente donde colgar lo diferido: se
            # persiste todo como en la ruta sin puerta de definición.
            deferred_indexes = set()
            deferred_refs_ordered = []
            deferred_terms_list = []
        # Homónimos al enseñar: si hay claims bloqueados por ambigüedad y
        # ningún término indefinido a la vez (una sola pregunta por turno,
        # manda la definición), se difieren para aclarar el sentido.
        ambiguous_all_indexes = ambiguous_indexes | ambiguous_object_indexes
        if ambiguous_all_indexes and not deferred_indexes:
            for item in concept_proposals:
                if item.ref in ambiguous_refs:
                    term = _term_for_ref(item, resolutions.get(item.ref), proposal_language)
                    if term not in ambiguous_terms_list:
                        ambiguous_terms_list.append(term)
            seen_labels: set[str] = set()
            for claim_proposal in fused_claims:
                label = claim_proposal.object_concept
                if label in ambiguous_object_labels and label not in seen_labels:
                    seen_labels.add(label)
                    term = preserve_original(label)
                    if term not in ambiguous_terms_list:
                        ambiguous_terms_list.append(term)
            if (
                ambiguous_terms_list
                and defer_gate is not None
                and not defer_gate("ambiguous", tuple(ambiguous_terms_list))
            ):
                ambiguous_terms_list = []
            if ambiguous_terms_list:
                first_term = ambiguous_terms_list[0]
                candidate_concepts: list[Concept] = []
                for item in concept_proposals:
                    if (
                        _term_for_ref(item, resolutions.get(item.ref), proposal_language)
                        == first_term
                    ):
                        candidate_concepts = list(
                            _find_concept_candidates(item.concept, item.aliases).values()
                        )
                        break
                if not candidate_concepts:
                    label = next(iter(seen_labels), None)
                    if label is not None:
                        by_id: dict = {}
                        for language in [proposal_language, *alias_languages]:
                            canonical = canonicalize_language_tag(language)
                            if not canonical:
                                continue
                            for variant in alias_variants(normalized_term(label), canonical):
                                for alias in ConceptAlias.objects.filter(
                                    language=canonical, normalized_term=variant
                                ).select_related("concept"):
                                    by_id[alias.concept.id] = alias.concept
                        candidate_concepts = list(by_id.values())
                for concept in candidate_concepts:
                    terms = list(
                        ConceptAlias.objects.filter(concept=concept)
                        .order_by("created_at")
                        .values_list("term", flat=True)[:5]
                    )
                    ambiguous_candidates_list.append(
                        {
                            "concept_id": str(concept.id),
                            "canonical_key": concept.canonical_key,
                            "terms": terms,
                        }
                    )

    remaining_claims = [
        claim_proposal
        for index, claim_proposal in enumerate(fused_claims)
        if index not in blocked_indexes and index not in deferred_indexes
    ]

    if not remaining_claims:
        # Sin nada persistible se reproducen los resultados históricos de
        # un único concepto bloqueado.
        if cycle_indexes and blocked_indexes == cycle_indexes and not deferred_indexes:
            return TeachResult(
                TeachOutcome.REJECTED,
                (
                    "Eso crearía un círculo en cómo se relacionan los conceptos; no lo voy a aprender así."
                    if proposal_language.split("-")[0] == "es"
                    else "That would create a loop in how the concepts relate; I won't learn it that way."
                ),
                proposal_language,
                reason="taxonomy_cycle",
            )
        if deferred_indexes:
            with transaction.atomic():
                deferred_contribution = Contribution.objects.create(
                    actor_type=actor_type,
                    submitted_by=submitted_by,
                    session_ref=session_ref,
                    language=proposal_language,
                    contribution_type="teaching",
                    status="deferred_definition",
                    original_text=preserve_original(text),
                )
            first_term = deferred_terms_list[0] if deferred_terms_list else ""
            pet_text = (
                f"Entendido, gracias. Pero antes de guardar eso necesito saber qué es «{first_term}». ¿Me lo cuentas?"
                if proposal_language.split("-")[0] == "es"
                else f"Got it, thanks. But before I save that, I need to know what “{first_term}” is. Will you tell me?"
            )
            return TeachResult(
                TeachOutcome.PENDING_REVIEW,
                pet_text,
                proposal_language,
                reason="undefined_concept",
                contribution_id=deferred_contribution.id,
                deferred_terms=tuple(deferred_terms_list),
                deferred_contribution_id=deferred_contribution.id,
            )
        if ambiguous_terms_list:
            with transaction.atomic():
                ambiguous_contribution = Contribution.objects.create(
                    actor_type=actor_type,
                    submitted_by=submitted_by,
                    session_ref=session_ref,
                    language=proposal_language,
                    contribution_type="teaching",
                    status="deferred_ambiguous",
                    original_text=preserve_original(text),
                )
            first_term = ambiguous_terms_list[0]
            labels = [
                candidate["canonical_key"].replace("_", " ").replace("-", " ")
                for candidate in ambiguous_candidates_list
            ]
            options = " o ".join(labels) if labels else ""
            pet_text = (
                f"Antes de guardar eso, ¿a qué te refieres con «{first_term}»? ¿A {options}?"
                if proposal_language.split("-")[0] == "es"
                else f"Before I save that, what do you mean by “{first_term}”? The {options}?"
            )
            return TeachResult(
                TeachOutcome.PENDING_REVIEW,
                pet_text,
                proposal_language,
                reason="ambiguous_concept",
                contribution_id=ambiguous_contribution.id,
                ambiguous_terms=tuple(ambiguous_terms_list),
                ambiguous_candidates=tuple(ambiguous_candidates_list),
                ambiguous_contribution_id=ambiguous_contribution.id,
            )
        if ambiguous_indexes:
            empty_reason = "ambiguous_concept"
        elif invalid_indexes:
            empty_reason = "invalid_reference"
        elif ambiguous_object_indexes:
            empty_reason = "ambiguous_object_concept"
        elif cycle_indexes:
            empty_reason = "taxonomy_cycle"
        else:
            empty_reason = "no_persistable_claims"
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
            reason=empty_reason,
            contribution_id=pending_contribution.id,
        )

    # Bloqueos parciales no cubiertos por una diferida que conserve el texto
    # completo (refs inválidas, ciclos, ambigüedad sin diferir): se deja una
    # aportación en revisión staff para no descartar la parte no guardada.
    partial_review_needed = bool(
        remaining_claims
        and blocked_indexes
        and not deferred_terms_list
        and not ambiguous_terms_list
    )
    fused_claims = remaining_claims
    active_refs: set[str] = set()
    for claim_proposal in fused_claims:
        active_refs.add(claim_proposal.subject_ref or main_ref)
        if claim_proposal.object_ref is not None:
            active_refs.add(claim_proposal.object_ref)
    active_concept_proposals = [item for item in concept_proposals if item.ref in active_refs]
    deferred_contribution_id = None
    ambiguous_contribution_id = None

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
        for item in active_concept_proposals:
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
        touched_groups: set[tuple] = set()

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
            modality = claim_proposal.modality or "asserted"
            quantifier = claim_proposal.quantifier or "typical"
            existing_query = KnowledgeClaim.objects.filter(
                subject_concept=subject_concept,
                relation=relation,
                claim_type=claim_proposal.claim_type,
                status__in=["accepted", "disputed"],
                valid_to__isnull=True,
            )
            existing_claims = list(existing_query.select_related("object_concept"))
            same_context = [
                claim
                for claim in existing_claims
                if qualifiers_semantic_key(claim.qualifiers) == qualifiers_key
            ]
            matching = [
                claim
                for claim in same_context
                if _object_key(claim) == new_key and claim.polarity == polarity
            ]
            if modality == "asserted":
                # Preferir un claim propio; si solo existe una cita equivalente,
                # se reutiliza y se promueve a asserted.
                duplicate = next(
                    (claim for claim in matching if claim.modality == "asserted"),
                    matching[0] if matching else None,
                )
            else:
                duplicate = matching[0] if matching else None

            if duplicate is not None:
                any_duplicate = True
                if modality == "reported":
                    # Una cita no corrobora ni eleva confianza de un hecho propio.
                    if duplicate.modality == "reported":
                        _source, created_source = duplicate.sources.get_or_create(
                            contribution=contribution,
                            defaults={"modality": "reported"},
                        )
                        if created_source:
                            duplicate.source_count = duplicate.sources.count()
                            duplicate.save(update_fields=["source_count", "updated_at"])
                    continue
                _source, created_source = duplicate.sources.get_or_create(
                    contribution=contribution,
                    defaults={"modality": modality},
                )
                if created_source:
                    if duplicate.modality == "reported":
                        # Lo que era una cita pasa a creencia propia al ser afirmado.
                        duplicate.modality = "asserted"
                        duplicate.epistemic_status = "told"
                    standing = recompute_claim_standing(duplicate, save=False)
                    duplicate.confidence = standing.confidence
                    duplicate.epistemic_status = standing.epistemic_status
                    duplicate.source_count = duplicate.sources.count()
                    duplicate.save(
                        update_fields=[
                            "modality",
                            "epistemic_status",
                            "confidence",
                            "source_count",
                            "updated_at",
                        ]
                    )
                touched_groups.add(
                    (
                        subject_concept.id,
                        relation,
                        claim_proposal.claim_type,
                        qualifiers_semantic_key(qualifiers_data),
                    )
                )
                continue

            conflicts = []
            if modality == "asserted":
                # Solo una creencia propia (no una cita) puede entrar en disputa.
                # En relaciones multivalor (has_part, can, uses…) objetos
                # distintos coexisten; solo el mismo objeto con polaridad
                # opuesta contradice (knowledge_semantics.values_conflict).
                conflicts = [
                    claim
                    for claim in same_context
                    if claim.modality == "asserted"
                    and values_conflict(
                        relation,
                        existing_object_key=_object_key(claim),
                        existing_polarity=claim.polarity,
                        new_object_key=new_key,
                        new_polarity=polarity,
                    )
                ]
            claim_status = "accepted"
            epistemic_status = "told"
            claim_confidence = (
                min(initial_confidence, 0.35) if modality == "reported" else initial_confidence
            )
            if (
                conflicts
                and _CHANGE_CUES_RE.search(text or "")
                and _can_supersede(conflicts, submitted_by)
            ):
                # Cambio explícito del propio autor: el valor anterior se
                # cierra como histórico. Un cambio global de otra cuenta NO
                # sobrescribe hecho ajeno: sigue como disputa normal.
                now = timezone.now()
                KnowledgeClaim.objects.filter(id__in=[claim.id for claim in conflicts]).update(
                    valid_to=now
                )
                conflicts = []
            if conflicts:
                claim_status = "disputed"
                epistemic_status = "disputed"
                any_disputed = True
                KnowledgeClaim.objects.filter(
                    id__in=[claim.id for claim in conflicts],
                    status="accepted",
                ).update(status="disputed", epistemic_status="disputed")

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
                epistemic_status=epistemic_status,
                modality=modality,
                quantifier=quantifier,
                confidence=claim_confidence,
                source_count=1,
                qualifiers=qualifiers_data,
                polarity=polarity,
            )
            new_claim.sources.create(contribution=contribution, modality=modality)
            touched_groups.add(
                (
                    subject_concept.id,
                    relation,
                    claim_proposal.claim_type,
                    qualifiers_key,
                )
            )
            if claim_status == "accepted":
                any_new = True
                accepted_subject_refs.add(subject_ref)

        for subject_id, relation_name, claim_type, frame_key in list(touched_groups):
            consensus.consolidate_group(subject_id, relation_name, claim_type, frame_key)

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

        if partial_review_needed:
            Contribution.objects.create(
                actor_type=actor_type,
                submitted_by=submitted_by,
                session_ref=session_ref,
                language=proposal_language,
                contribution_type="teaching",
                status="pending_review",
                original_text=preserve_original(text),
            )

        if deferred_terms_list:
            # El texto íntegro se conserva una sola vez aquí; al llegar la
            # definición se reprocesa combinado sin perder la procedencia.
            deferred_contribution = Contribution.objects.create(
                actor_type=actor_type,
                submitted_by=submitted_by,
                session_ref=session_ref,
                language=proposal_language,
                contribution_type="teaching",
                status="deferred_definition",
                original_text=preserve_original(text),
            )
            deferred_contribution_id = deferred_contribution.id

        if ambiguous_terms_list:
            ambiguous_contribution = Contribution.objects.create(
                actor_type=actor_type,
                submitted_by=submitted_by,
                session_ref=session_ref,
                language=proposal_language,
                contribution_type="teaching",
                status="deferred_ambiguous",
                original_text=preserve_original(text),
            )
            ambiguous_contribution_id = ambiguous_contribution.id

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
        # En una partición el concepto principal puede estar diferido: no
        # se crea su entidad y el término visible sale del resto.
        main_concept = concept_entities.get(main_ref)
        first_entity = next(iter(concept_entities.values()), None)
        source_term = (
            main_item.aliases.get(proposal_language)
            or next(iter(main_item.aliases.values()), None)
            or proposal.aliases.get(proposal_language)
            or next(iter(proposal.aliases.values()), None)
            or (main_concept.canonical_key if main_concept is not None else None)
            or (first_entity.canonical_key if first_entity is not None else main_item.concept)
        )
        concept_term = preserve_original(source_term)

    accepted_text = (
        _validated_reply(proposal.reply, proposal_language)
        if outcome is TeachOutcome.ACCEPTED
        else None
    )
    pet_text = accepted_text or _pet_text(outcome, proposal_language, concept_term)
    deferral_sentence = ""
    if deferred_terms_list:
        # No se añade al texto aquí: la conversación solo la muestra si la
        # pregunta de definición quedó registrada como pendiente.
        first_deferred = deferred_terms_list[0]
        if proposal_language.split("-")[0] == "es":
            deferral_sentence = (
                f"Pero antes de guardar el resto necesito saber qué es «{first_deferred}»."
            )
        else:
            deferral_sentence = (
                f"But before I save the rest, I need to know what “{first_deferred}” is."
            )
    result = TeachResult(
        outcome=outcome,
        pet_text=pet_text,
        language=proposal_language,
        concept_term=concept_term,
        learned_from_language=proposal_language,
        reason=(
            "partial_undefined_concept"
            if deferred_terms_list
            else ("partial_ambiguous_concept" if ambiguous_terms_list else None)
        ),
        contribution_id=contribution.id,
        concept_ids=tuple(dict.fromkeys(c.id for c in concept_entities.values())),
        deferred_terms=tuple(deferred_terms_list),
        deferred_contribution_id=deferred_contribution_id,
        deferral_sentence=deferral_sentence,
        ambiguous_terms=tuple(ambiguous_terms_list),
        ambiguous_candidates=tuple(ambiguous_candidates_list),
        ambiguous_contribution_id=ambiguous_contribution_id,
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
