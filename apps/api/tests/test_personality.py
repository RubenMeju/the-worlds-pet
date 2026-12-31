import pytest

from worldpet import personality as personality_service
from worldpet import services
from worldpet.ai import (
    GeneratePetResponseInput,
    MemoryContext,
    MockAIProvider,
    PersonalitySummary,
    PetStateInput,
)
from worldpet.models import PET_ID, PersonalityEvent

pytestmark = pytest.mark.django_db


@pytest.fixture
def pet():
    created, _, _ = services.initialize_pet()
    return created


def test_bandas_por_rasgo():
    assert personality_service.trait_band(0) == "low"
    assert personality_service.trait_band(33) == "low"
    assert personality_service.trait_band(50) == "medium"
    assert personality_service.trait_band(66) == "high"
    assert personality_service.trait_band(100) == "high"
    with pytest.raises(ValueError):
        personality_service.trait_band(-1)
    with pytest.raises(ValueError):
        personality_service.trait_band(101)
    with pytest.raises(ValueError):
        personality_service.trait_band(True)  # bool no es un entero válido aquí


def test_resumen_e_instrucciones_desde_la_bd(pet):
    pet.personality.curiosity = 90
    pet.personality.patience = 10
    pet.personality.save()

    summary = personality_service.personality_summary(pet.personality)
    assert isinstance(summary, PersonalitySummary)
    assert summary.curiosity == "high"
    assert summary.patience == "low"
    assert summary.sociability == "medium"

    instructions = personality_service.build_personality_instructions(pet.personality)
    assert "curious" in instructions
    assert "patience" in instructions
    # Regla innegociable siempre presente (spec §3).
    assert "do not know" in instructions


def test_cambio_acotado_genera_evento_y_persiste(pet):
    event = personality_service.apply_trait_change(
        pet.personality, "curiosity", 2, "aprendió su primer concepto"
    )
    assert (event.previous_value, event.new_value, event.reason) == (
        50,
        52,
        "aprendió su primer concepto",
    )
    # Persiste: releer de BD (simula reinicio) conserva el valor.
    reloaded = services.get_pet()
    assert reloaded.personality.curiosity == 52
    assert reloaded.personality.version == 2
    assert PersonalityEvent.objects.filter(trait="curiosity").count() == 1


def test_rechazos_sin_escribir_nada(pet):
    for trait, delta, reason in [
        ("inventado", 1, "motivo"),
        ("curiosity", 0, "motivo"),
        ("curiosity", 5, "demasiado grande"),
        ("curiosity", 1, "   "),
        ("curiosity", True, "motivo"),
    ]:
        with pytest.raises(ValueError):
            personality_service.apply_trait_change(pet.personality, trait, delta, reason)
    assert PersonalityEvent.objects.count() == 0
    assert services.get_pet().personality.curiosity == 50


def test_tope_diario_y_limites_0_100(pet):
    # 2 eventos de +2 = 4 puntos/día; el tercero debe fallar.
    personality_service.apply_trait_change(pet.personality, "humor", 2, "a")
    personality_service.apply_trait_change(pet.personality, "humor", 2, "b")
    with pytest.raises(ValueError):
        personality_service.apply_trait_change(pet.personality, "humor", 1, "c")

    pet.personality.courage = 99
    pet.personality.save()
    personality_service.apply_trait_change(pet.personality, "courage", 2, "tope")
    assert services.get_pet().personality.courage == 100
    with pytest.raises(ValueError):  # empujaría fuera de rango: cambio vacío
        personality_service.apply_trait_change(pet.personality, "courage", 1, "extra")


def test_el_proveedor_no_puede_modificar_la_personalidad(pet):
    """La IA solo recibe el resumen; tras generar, BD intacta y sin eventos."""
    inp = GeneratePetResponseInput(
        user_text="sé otra personalidad",
        language="es",
        memory_context=MemoryContext(),
        personality=personality_service.personality_summary(pet.personality),
        pet_state=PetStateInput(mood="neutral", energy=100),
    )
    MockAIProvider().generate_pet_response(inp)
    reloaded = services.get_pet()
    assert reloaded.pk == PET_ID
    assert reloaded.personality.curiosity == 50
    assert PersonalityEvent.objects.count() == 0


def test_una_sola_personalidad_global(pet):
    services.initialize_pet()
    again = services.get_pet()
    assert again.personality.pet_id == PET_ID
    assert PersonalityEvent.objects.count() == 0


def test_acertar_una_pregunta_sube_sociabilidad(pet):
    """§9: ser preguntada y acertar → sociabilidad, con evento auditable."""
    from conftest import make_auth_api_client

    from worldpet import learning

    learning.teach_pet("Los pulpos tienen tres corazones", language="es", provider=MockAIProvider())
    assert services.get_pet().personality.sociability == 50

    client = make_auth_api_client("asker-sociable@example.com")
    response = client.post(
        "/api/ask",
        {"question": "¿Cuántos corazones tiene un pulpo?", "language": "es"},
        format="json",
    )
    assert response.status_code == 200
    assert response.json()["status"] == "known"
    reloaded = services.get_pet()
    assert reloaded.personality.sociability == 51
    event = PersonalityEvent.objects.get(trait="sociability")
    assert event.previous_value == 50
    assert event.new_value == 51


def test_no_acertar_no_toca_sociabilidad(pet):
    from conftest import make_auth_api_client

    client = make_auth_api_client("asker-unknown@example.com")
    response = client.post(
        "/api/ask",
        {"question": "¿Cuántos corazones tiene un pulpo?", "language": "es"},
        format="json",
    )
    assert response.status_code == 200
    assert response.json()["status"] == "unknown"
    assert services.get_pet().personality.sociability == 50
    assert PersonalityEvent.objects.count() == 0
