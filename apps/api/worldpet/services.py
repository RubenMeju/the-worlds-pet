"""
Servicios de dominio (PROJECT_SPEC.md §6.1).

Python puro sin dependencia de HTTP: las vistas DRF traducen y estos servicios
deciden. La mascota se lee y se crea siempre por su identidad fija PET_ID.
"""

from django.db import transaction
from django.utils import timezone

from .models import PET_ID, Personality, Pet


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
                "name": "Mascota",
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
