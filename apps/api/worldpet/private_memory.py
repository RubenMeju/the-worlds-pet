"""Memoria privada por usuario (S2a, PROJECT_SPEC §7.6/§12).

Servicio Python puro (sin HTTP) para los hechos episódicos de una cuenta:
- catálogo cerrado de `fact_type` (`USER_MEMORY_FACT_TYPES`); lo que no
  encaja no se destila a memoria privada v1;
- validación/normalización de la propuesta del proveedor y reglas de ámbito
  del backend (`is_personal_text`);
- persistencia con supersesión (`valid_to`) y un único hecho vigente por
  `(owner, entity_key, fact_type)`;
- selección de hechos relevantes para el contexto del proveedor y respuesta
  privada determinista (sin IA) cuando la pregunta va de un hecho del dueño.

Nunca lee filas de otra cuenta: todas las consultas parten de `owner`.
"""

import re
import unicodedata
from dataclasses import dataclass

from django.db import transaction
from django.utils import timezone

from .models import USER_MEMORY_FACT_TYPES, UserMemory
from .textnorm import canonicalize_language_tag, normalized_term, preserve_original, term_matches

# Primera persona / posesivos / nombre propio personal (ES/EN). Regla del
# backend: lo personal va a memoria privada; lo universal sigue el pipeline
# colectivo. Es una restricción, no una sugerencia del modelo.
_PRIVATE_TEXT_RE = re.compile(
    r"\b(?:mi|mis|me\s+llamo|me\s+gusta|me\s+gustan|soy|tengo|"
    r"my|mine|my\s+name|i\s+am|i'm|i\s+like|i\s+love|i\s+have)\b",
    re.IGNORECASE,
)

_PET_WORDS = ("perro", "perra", "gato", "gata", "mascota", "dog", "cat", "pet")
_NAME_WORDS = (
    "me llamo",
    "como me llamo",
    "cómo me llamo",
    "my name",
    "how am i called",
)
_BREED_WORDS = ("raza", "breed")
_PET_NAME_WORDS = ("se llama", "llamado", "llamada", "is called", "name is", "named")
_LIKE_WORDS = ("me gusta", "me gustan", "i like", "i love")


def _fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.casefold())
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def is_personal_text(text: str) -> bool:
    """True si el texto habla de la propia persona (posesivo/primera persona)."""
    if not text:
        return False
    return bool(_PRIVATE_TEXT_RE.search(text))


@dataclass(frozen=True)
class ValidatedFact:
    fact_type: str
    entity_key: str
    value_text: str
    value_language: str | None
    confidence: float = 0.8


def validate_fact(raw, default_language: str | None) -> ValidatedFact | None:
    """Valida UN hecho propuesto contra el catálogo cerrado; inválido ⇒ None."""
    fact_type = str(getattr(raw, "fact_type", "") or "").strip()
    if fact_type not in USER_MEMORY_FACT_TYPES:
        return None
    value = preserve_original(str(getattr(raw, "value", "") or ""))
    if not value or len(value) > 200:
        return None
    raw_language = getattr(raw, "language", None) or default_language
    try:
        language = canonicalize_language_tag(raw_language)
    except ValueError:
        try:
            language = canonicalize_language_tag(default_language)
        except ValueError:
            language = None
    # Entidades v1: una sola mascota por cuenta (`pet`), el usuario (`user`) y
    # cada gusto como entidad propia (`like:<tema>`). "Mi perro se llama Toby"
    # y "Toby es un galgo" comparten entidad `pet` y se cruzan por valor.
    if fact_type == "user.name":
        entity_key = "user"
    elif fact_type in ("user.pet.name", "user.pet.breed"):
        entity_key = "pet"
    else:  # user.like
        slug = re.sub(r"\s+", "-", normalized_term(value))[:100]
        if not slug or slug == "-":
            return None
        entity_key = f"like:{slug}"
    return ValidatedFact(
        fact_type=fact_type,
        entity_key=entity_key,
        value_text=value,
        value_language=language,
    )


def validate_facts(raw_facts, default_language: str | None = None) -> list[ValidatedFact]:
    """Valida la lista propuesta, descartando tipos/valores inválidos y duplicados."""
    out: list[ValidatedFact] = []
    seen: set[tuple[str, str]] = set()
    for raw in raw_facts or []:
        if getattr(raw, "modality", "asserted") in {"hypothetical", "question"}:
            continue
        fact = validate_fact(raw, default_language)
        if fact is None:
            continue
        key = (fact.entity_key, fact.fact_type)
        if key in seen:
            continue
        seen.add(key)
        out.append(fact)
    return out


def apply_facts(
    owner,
    facts: list[ValidatedFact],
    *,
    contribution=None,
    source_message=None,
) -> list:
    """Persiste hechos privados con supersesión; devuelve ids vigentes tocados.

    Un hecho del mismo `(owner, entity_key, fact_type)` con el mismo valor
    normalizado no crea versión nueva (idempotente). Si el valor cambia, la
    fila vigente recibe `valid_to=now` y se crea la nueva.
    """
    now = timezone.now()
    ids: list = []
    with transaction.atomic():
        for fact in facts:
            current = (
                UserMemory.objects.select_for_update()
                .filter(
                    owner=owner,
                    entity_key=fact.entity_key,
                    fact_type=fact.fact_type,
                    valid_to__isnull=True,
                )
                .first()
            )
            if current is not None and normalized_term(current.value_text) == normalized_term(
                fact.value_text
            ):
                if contribution is not None and current.source_contribution_id is None:
                    current.source_contribution = contribution
                    current.save(update_fields=["source_contribution", "updated_at"])
                ids.append(current.id)
                continue
            if current is not None:
                current.valid_to = now
                current.save(update_fields=["valid_to", "updated_at"])
            row = UserMemory.objects.create(
                owner=owner,
                entity_key=fact.entity_key,
                fact_type=fact.fact_type,
                value_text=fact.value_text,
                value_language=fact.value_language,
                confidence=fact.confidence,
                source_contribution=contribution,
                source_message=source_message,
                valid_from=now,
            )
            ids.append(row.id)
    return ids


def current_memories(owner):
    """QuerySet de hechos vigentes del dueño (nunca de otra cuenta)."""
    return UserMemory.objects.filter(owner=owner, valid_to__isnull=True).order_by("created_at")


def _contains(question_norm: str, term: str, language: str | None) -> bool:
    normalized = normalized_term(term)
    if not normalized:
        return False
    return term_matches(normalized, question_norm, language)


def _fact_score(
    fact: UserMemory,
    question_norm: str,
    question_fold: str,
    pet_name: str | None,
) -> int:
    """Puntuación de relevancia de un hecho para la pregunta (0 = no aplica)."""
    score = 0
    mentions_value = _contains(question_norm, fact.value_text, fact.value_language)
    if fact.fact_type == "user.name":
        if mentions_value:
            score += 2
        if any(word in question_fold for word in _NAME_WORDS):
            score += 4
        return score
    if fact.fact_type == "user.pet.name":
        if mentions_value:
            score += 3
        has_pet_word = any(word in question_fold for word in _PET_WORDS)
        has_name_word = any(word in question_fold for word in _PET_NAME_WORDS) or (
            "name" in question_fold or "llam" in question_fold
        )
        if has_pet_word and has_name_word:
            score += 4
        return score
    if fact.fact_type == "user.pet.breed":
        if mentions_value:
            score += 2
        if pet_name and _contains(question_norm, pet_name, fact.value_language):
            score += 3
        if any(word in question_fold for word in _BREED_WORDS):
            score += 4
        return score
    if fact.fact_type == "user.like":
        if mentions_value:
            score += 3
        if any(word in question_fold for word in _LIKE_WORDS):
            score += 2
        return score
    return score


def _scored_facts(user, question: str) -> list[tuple[int, UserMemory]]:
    if user is None or not getattr(user, "is_authenticated", False):
        return []
    facts = list(current_memories(user))
    if not facts:
        return []
    question_norm = normalized_term(question or "")
    question_fold = _fold(question or "")
    pet_name = next(
        (fact.value_text for fact in facts if fact.fact_type == "user.pet.name"),
        None,
    )
    scored: list[tuple[int, UserMemory]] = []
    for fact in facts:
        score = _fact_score(fact, question_norm, question_fold, pet_name)
        if score > 0:
            scored.append((score, fact))
    return scored


def context_facts(user, question: str) -> list[UserMemory]:
    """Hechos privados relevantes para el contexto del proveedor.

    `user.name` va siempre (para que Meli pueda saludar por su nombre); el
    resto solo si la pregunta los menciona o el asunto tratado es suyo.
    """
    if user is None or not getattr(user, "is_authenticated", False):
        return []
    facts = list(current_memories(user))
    if not facts:
        return []
    scored = _scored_facts(user, question)
    by_id = {fact.id: fact for _score, fact in scored}
    out: list[UserMemory] = []
    for fact in facts:
        if fact.fact_type == "user.name":
            out.append(fact)
        elif fact.id in by_id:
            out.append(fact)
    return out[:5]


def matching_facts(user, question: str) -> list[UserMemory]:
    """Hechos privados que responden directamente a la pregunta (sin nombre por defecto)."""
    scored = _scored_facts(user, question)
    scored.sort(key=lambda item: (-item[0], item[1].created_at))
    return [fact for _score, fact in scored]


def describe_fact(fact: UserMemory) -> str:
    """Línea corta para el contexto del proveedor (sección separada y etiquetada)."""
    return f"{fact.fact_type}: {fact.value_text}"


def render_answer(facts: list[UserMemory], language: str | None, owner=None) -> str:
    """Respuesta determinista (sin IA) para una pregunta sobre un hecho privado."""
    if not facts:
        return ""
    fact = facts[0]
    primary = (language or fact.value_language or "es").split("-")[0]
    is_es = primary == "es"
    value = fact.value_text
    if fact.fact_type == "user.name":
        return f"Te llamas {value}." if is_es else f"Your name is {value}."
    if fact.fact_type == "user.pet.name":
        return f"Tu mascota se llama {value}." if is_es else f"Your pet's name is {value}."
    if fact.fact_type == "user.pet.breed":
        pet_name = None
        if owner is not None:
            pet = (
                current_memories(owner).filter(entity_key="pet", fact_type="user.pet.name").first()
            )
            pet_name = pet.value_text if pet is not None else None
        entity = pet_name or ("tu mascota" if is_es else "your pet")
        if is_es:
            return f"Me contaste que {entity} es: {value}."
        return f"You told me {entity} is: {value}."
    if fact.fact_type == "user.like":
        return f"Te gusta {value}." if is_es else f"You like {value}."
    return value
