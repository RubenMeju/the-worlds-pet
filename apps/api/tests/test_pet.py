import pytest
from django.db import IntegrityError, transaction

from worldpet import services
from worldpet.models import PET_ID, Concept, ConceptAlias, Personality, Pet

pytestmark = pytest.mark.django_db


def test_seed_creates_singleton_pet_with_provisional_traits():
    pet, pet_created, personality_created = services.initialize_pet()

    assert pet_created is True
    assert personality_created is True
    assert pet.pk == PET_ID == 1
    assert pet.name == "Mascota"
    assert pet.current_mood == "neutral"
    assert pet.energy == 100
    assert pet.personality.curiosity == 50
    assert pet.personality.version == 1
    assert Pet.objects.count() == 1
    assert Personality.objects.count() == 1


def test_seed_is_idempotent_and_never_overwrites_existing_state():
    services.initialize_pet()
    Pet.objects.filter(pk=PET_ID).update(energy=42)
    Personality.objects.filter(pet_id=PET_ID).update(curiosity=61)

    _pet, pet_created, personality_created = services.initialize_pet()

    assert (pet_created, personality_created) == (False, False)
    assert Pet.objects.count() == 1
    fetched = services.get_pet()
    assert fetched is not None
    assert fetched.energy == 42
    assert fetched.personality.curiosity == 61


def test_seed_repairs_missing_personality_without_touching_pet():
    services.initialize_pet()
    Pet.objects.filter(pk=PET_ID).update(energy=42)
    Personality.objects.filter(pet_id=PET_ID).delete()

    pet, pet_created, personality_created = services.initialize_pet()

    assert pet_created is False
    assert personality_created is True
    assert pet.energy == 42
    assert Personality.objects.get(pet_id=PET_ID).curiosity == 50


def test_database_rejects_any_other_pet_identity():
    services.initialize_pet()
    pet_count = Pet.objects.count()

    with transaction.atomic():
        with pytest.raises(IntegrityError):
            Pet.objects.create(id=PET_ID + 1, name="Otra mascota")

    with transaction.atomic():
        with pytest.raises(IntegrityError):
            Pet.objects.create(id=PET_ID, name="Duplicada")

    assert Pet.objects.count() == pet_count == 1
    assert services.get_pet().pk == PET_ID


@pytest.mark.django_db(transaction=True)
def test_concurrent_seed_creates_a_single_pet():
    from concurrent.futures import ThreadPoolExecutor

    def run_seed():
        from django.db import connection

        try:
            return services.initialize_pet()
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=3) as executor:
        outcomes = list(executor.map(lambda _i: run_seed(), range(3)))

    assert sum(1 for _pet, created, _pers in outcomes if created) <= 1
    assert Pet.objects.count() == 1
    assert Personality.objects.count() == 1


def test_alias_uniqueness_is_per_concept_and_search_is_ambiguous():
    concept_a = Concept.objects.create(canonical_key="bank-river")
    concept_b = Concept.objects.create(canonical_key="bank-money")

    ConceptAlias.objects.create(
        concept=concept_a, language="en", term="bank", normalized_term="bank"
    )
    # El mismo término normalizado puede apuntar a otro concepto (ambigüedad legítima).
    ConceptAlias.objects.create(
        concept=concept_b, language="en", term="bank", normalized_term="bank"
    )
    assert (
        ConceptAlias.objects.filter(language="en", normalized_term="bank").count() == 2
    )

    # Pero el mismo concepto no puede repetir alias normalizado en el mismo idioma.
    with transaction.atomic():
        with pytest.raises(IntegrityError):
            ConceptAlias.objects.create(
                concept=concept_a, language="en", term="bank", normalized_term="bank"
            )
