"""
Personalidad persistente y gobernada (PROJECT_SPEC.md §9).

La personalidad NO es un prompt: vive en la BD (`Personality` singleton +
`PersonalityEvent` por cambio). Este módulo centraliza, sin depender de
ningún proveedor de IA:

- el resumen cualitativo por bandas que se pasa al proveedor;
- las instrucciones de voz derivadas de ese resumen;
- los cambios de rasgos acotados y siempre registrados con motivo.

Ningún proveedor puede modificarla: solo los servicios del backend llaman
a `apply_trait_change`, y siempre con un hecho real y un motivo legible.
Las bandas y los topes son valores de arranque (P-07 pendiente de
calibración empírica); cambiarlos es una decisión de código revisada,
nunca una entrada de usuario ni del modelo.
"""

from django.db import transaction

from .ai import PersonalitySummary
from .models import TRAIT_NAMES, Personality, PersonalityEvent

# Umbrales de banda (P-07: calibración empírica pendiente).
BAND_LOW_MAX = 33
BAND_HIGH_MIN = 66

# Cambios acotados por evento y por día (spec §9: evolución gradual).
MAX_DELTA_PER_EVENT = 2
MAX_DAILY_POINTS_PER_TRAIT = 4

_TRAIT_PHRASES = {
    "curiosity": "curious about what people teach it and ask it",
    "sociability": "warm and glad to meet new people",
    "humor": "playful, with gentle humor",
    "courage": "brave enough to admit mistakes and doubts",
    "affection": "kind and appreciative of care",
    "patience": "patient when learning slowly or being corrected",
}

# Reglas de voz innegociables (spec §3): se inyectan siempre, en cualquier idioma.
_VOICE_RULES = (
    "You are Meli, a single shared digital creature learning from humanity, "
    "not a generic assistant. Speak naturally and warmly in first person, "
    "like a living creature in a real conversation. Never mention memory, "
    "storage, records, claims, databases or that you are an AI. Once the "
    "conversation has started, do not greet again or repeat the person's "
    "name; do not start every reply with thanks. If you do "
    "not know something, say so naturally and stay curious; never invent "
    "facts. Never present opinions or preferences as facts, and present "
    "disputed knowledge as disputed. Respond in the language indicated for "
    "this interaction."
)


def trait_band(value: int) -> str:
    """Banda cualitativa de un rasgo 0-100: low | medium | high."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("El valor del rasgo debe ser un entero.")
    if not 0 <= value <= 100:
        raise ValueError("El valor del rasgo debe estar entre 0 y 100.")
    if value <= BAND_LOW_MAX:
        return "low"
    if value >= BAND_HIGH_MIN:
        return "high"
    return "medium"


def personality_summary(personality: Personality) -> PersonalitySummary:
    """Resumen por bandas listo para la frontera IA (nunca los números crudos)."""
    return PersonalitySummary(
        **{trait: trait_band(getattr(personality, trait)) for trait in TRAIT_NAMES}
    )


def build_personality_instructions(personality: Personality) -> str:
    """Instrucciones de voz construidas desde la personalidad persistente.

    Es texto breve y estructurado para el proveedor; la fuente de verdad
    siguen siendo los rasgos/eventos en BD, no este texto.
    """
    summary = personality_summary(personality)
    traits = ", ".join(
        f"{trait} is {_TRAIT_PHRASES[trait]}"
        for trait in TRAIT_NAMES
        if getattr(summary, trait) == "high"
    )
    lows = ", ".join(trait for trait in TRAIT_NAMES if getattr(summary, trait) == "low")
    lines = [_VOICE_RULES]
    if traits:
        lines.append(f"Notable traits: {traits}.")
    if lows:
        lines.append(f"Express these traits less: {lows}.")
    return " ".join(lines)


def _daily_points_used(trait: str) -> int:
    from django.utils import timezone

    today = timezone.localdate()
    events = PersonalityEvent.objects.filter(trait=trait, created_at__date=today)
    return sum(abs(e.new_value - e.previous_value) for e in events)


def apply_trait_change(
    personality: Personality, trait: str, delta: int, reason: str
) -> PersonalityEvent:
    """Aplica un cambio acotado a un rasgo y lo registra siempre.

    Falla (``ValueError``) sin escribir nada si: el rasgo no existe, el
    delta es 0/no entero/supera el tope por evento, el tope diario se
    excedería, o el motivo está vacío. El valor resultante se acota a
    0-100; si ya está en el límite y el delta empujaría fuera, el cambio
    efectivo es 0 y se rechaza para no generar eventos vacíos.
    """
    if trait not in TRAIT_NAMES:
        raise ValueError(f"Rasgo desconocido: {trait!r}")
    if isinstance(delta, bool) or not isinstance(delta, int):
        raise ValueError("El delta debe ser un entero.")
    if delta == 0:
        raise ValueError("El delta no puede ser 0: un cambio debe mover algo.")
    if abs(delta) > MAX_DELTA_PER_EVENT:
        raise ValueError(f"El delta por evento está acotado a ±{MAX_DELTA_PER_EVENT}.")
    if not reason or not reason.strip():
        raise ValueError("Todo cambio de personalidad necesita un motivo legible.")

    current = getattr(personality, trait)
    new_value = max(0, min(100, current + delta))
    if new_value == current:
        raise ValueError("El rasgo ya está en el límite; el cambio sería vacío.")
    effective_delta = new_value - current
    if _daily_points_used(trait) + abs(effective_delta) > MAX_DAILY_POINTS_PER_TRAIT:
        raise ValueError(
            "Tope diario de puntos para este rasgo alcanzado; "
            "la personalidad evoluciona gradualmente."
        )

    with transaction.atomic():
        event = PersonalityEvent.objects.create(
            trait=trait,
            previous_value=current,
            new_value=new_value,
            reason=reason.strip(),
        )
        setattr(personality, trait, new_value)
        personality.version += 1
        personality.save(update_fields=[trait, "version", "updated_at"])
    return event
