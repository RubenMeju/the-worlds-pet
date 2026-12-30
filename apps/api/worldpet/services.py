"""
Servicios de dominio (PROJECT_SPEC.md §6.1).

Python puro sin dependencia de HTTP: las vistas DRF traducen y estos servicios
deciden. La mascota se lee y se crea siempre por su identidad fija PET_ID.
Incluye el estado vital calculado al leer (S4: energía/mood con decaimiento
temporal desde la última acción de cuidado, sin cron ni Celery).
"""

from dataclasses import dataclass
from datetime import datetime

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import PET_ID, Contribution, Personality, Pet

CARE_ACTIONS = ("feed", "pet", "play")
CARE_ENERGY_GAIN = {"feed": 15, "pet": 5, "play": 10}
CARE_REASONS = {
    "feed": "recibió comida",
    "pet": "recibió cariño",
    "play": "jugó con la comunidad",
}


def get_pet() -> Pet | None:
    """Devuelve la única mascota (id fijo) o None si aún no se ha inicializado."""
    try:
        return Pet.objects.get(pk=PET_ID)
    except Pet.DoesNotExist:
        return None


def initialize_pet() -> tuple[Pet, bool, bool]:
    """
    Inicialización transaccional e idempotente de la mascota singleton.

    - Crea la mascota (id fijo) y su personalidad solo si no existen.
    - No sobrescribe estado, energía ni rasgos ya existentes.
    - Repara el caso «mascota sin personalidad» creando solo la personalidad.
    - Segura ante ejecuciones concurrentes: el PK fijo y la OneToOne en BD
      garantizan una única fila; `get_or_create` resuelve la carrera.

    Returns:
        (pet, pet_created, personality_created)
    """
    with transaction.atomic():
        pet, pet_created = Pet.objects.get_or_create(
            pk=PET_ID,
            defaults={
                "name": "Meli",
                "birth_date": timezone.now(),
                "current_mood": "neutral",
                "energy": 100,
            },
        )
        _personality, personality_created = Personality.objects.get_or_create(
            pet=pet,
            defaults={
                "curiosity": 50,
                "sociability": 50,
                "humor": 50,
                "courage": 50,
                "affection": 50,
                "patience": 50,
                "version": 1,
            },
        )
    return pet, pet_created, personality_created


@dataclass
class ComputedPetState:
    """Estado visible de Meli calculado al leer (no se persiste el decaimiento)."""

    pet: Pet
    energy: int
    mood: str
    last_care: Contribution | None
    last_care_kind: str | None

    def as_dict(self) -> dict:
        personality = self.pet.personality
        return {
            "id": self.pet.id,
            "name": self.pet.name,
            "birth_date": self.pet.birth_date,
            "current_mood": self.mood,
            "energy": self.energy,
            "personality": {
                "curiosity": personality.curiosity,
                "sociability": personality.sociability,
                "humor": personality.humor,
                "courage": personality.courage,
                "affection": personality.affection,
                "patience": personality.patience,
                "version": personality.version,
            },
        }


def _care_kind(contribution: Contribution | None) -> str | None:
    if contribution is None:
        return None
    ref = contribution.session_ref or ""
    if ref.startswith("care:"):
        kind = ref.split(":", 1)[1]
        return kind if kind in CARE_ACTIONS else None
    return None


def compute_pet_state(
    pet: Pet | None = None, now: datetime | None = None
) -> ComputedPetState | None:
    """Calcula energía/mood con decaimiento desde la última acción de cuidado.

    No escribe en BD: el valor persistido en `pet.energy`/`current_mood` es la
    base tras el último cuidado; el paso del tiempo se aplica aquí al leer.
    """
    pet = pet or get_pet()
    if pet is None:
        return None
    current = now or timezone.now()
    last_care = (
        Contribution.objects.filter(contribution_type="care", status="accepted")
        .order_by("-created_at")
        .first()
    )
    reference = last_care.created_at if last_care is not None else pet.updated_at
    elapsed_hours = max(0.0, (current - reference).total_seconds() / 3600.0)
    decay_per_hour = float(getattr(settings, "CARE_ENERGY_DECAY_PER_HOUR", 3.0))
    energy = max(0, min(100, int(round(pet.energy - elapsed_hours * decay_per_hour))))
    sleep_after = float(getattr(settings, "CARE_SLEEP_AFTER_HOURS", 8.0))
    happy_minutes = int(getattr(settings, "CARE_HAPPY_MINUTES", 45))
    last_kind = _care_kind(last_care)
    if energy <= 20 or elapsed_hours >= sleep_after:
        mood = "sleepy"
    elif last_care is not None and last_kind is not None and elapsed_hours * 60 <= happy_minutes:
        mood = "happy"
    elif pet.current_mood in ("sleepy", "happy"):
        # El «happy» persistido de un cuidado caduca con la ventana; el sueño
        # se recalcula arriba por energía/inactividad.
        mood = "neutral"
    else:
        mood = pet.current_mood
    return ComputedPetState(
        pet=pet,
        energy=energy,
        mood=mood,
        last_care=last_care,
        last_care_kind=last_kind,
    )


def apply_care(
    action: str,
    *,
    user=None,
    language: str = "es",
    now: datetime | None = None,
) -> tuple[Contribution, ComputedPetState]:
    """Registra un cuidado (sin IA), ajusta energía/mood y afectividad con topes."""
    if action not in CARE_ACTIONS:
        raise ValueError(f"Acción de cuidado desconocida: {action!r}")
    current_now = now or timezone.now()
    with transaction.atomic():
        pet = Pet.objects.select_for_update().get(pk=PET_ID)
        state_before = compute_pet_state(pet, current_now)
        assert state_before is not None
        new_energy = min(100, state_before.energy + CARE_ENERGY_GAIN[action])
        contribution = Contribution.objects.create(
            actor_type="user" if user is not None else "visitor",
            submitted_by=user,
            session_ref=f"care:{action}",
            language=language or "es",
            contribution_type="care",
            status="accepted",
            original_text=None,
        )
        pet.energy = new_energy
        pet.current_mood = "happy"
        pet.save(update_fields=["energy", "current_mood", "updated_at"])
    # La afectividad sube con topes y eventos auditables; si se alcanza el tope
    # diario, el cuidado sigue siendo válido (no se bloquea).
    from . import personality as personality_service

    try:
        personality_service.apply_trait_change(
            pet.personality,
            "affection",
            1,
            CARE_REASONS[action],
        )
    except ValueError:
        pass
    state_after = compute_pet_state(pet, current_now)
    assert state_after is not None
    return contribution, state_after
