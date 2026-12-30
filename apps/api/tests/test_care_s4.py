"""S4: vida/cuidado sin IA, estado con decaimiento, diario y conceptos."""

from datetime import timedelta

import pytest
from conftest import make_auth_api_client
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from worldpet import services
from worldpet.models import (
    AiInvocation,
    Concept,
    ConceptAlias,
    Contribution,
    Memory,
    PersonalityEvent,
)

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def pet():
    return services.initialize_pet()[0]


def care(api, action, key="c1"):
    return api.post(f"/api/care/{action}", {"language": "es"}, format="json")


def test_care_requires_account_and_valid_action(pet):
    anon = APIClient()
    assert care(anon, "feed").status_code == 403
    api = make_auth_api_client("care@example.com")
    assert care(api, "invalid").status_code == 404
    assert Contribution.objects.filter(contribution_type="care").count() == 0


def test_care_updates_energy_mood_and_affection_without_ai(pet):
    api = make_auth_api_client("care@example.com")
    initial = api.get("/api/pet").json()
    assert initial["energy"] == 100
    assert initial["current_mood"] == "neutral"
    assert initial["personality"]["affection"] == 50

    fed = care(api, "feed")
    assert fed.status_code == 200, fed.content
    body = fed.json()
    assert body["action"] == "feed"
    assert body["pet"]["energy"] == 100
    assert body["pet"]["current_mood"] == "happy"
    assert body["pet"]["personality"]["affection"] == 51
    assert Contribution.objects.filter(
        contribution_type="care", session_ref="care:feed", original_text__isnull=True
    ).exists()
    assert PersonalityEvent.objects.filter(trait="affection").count() == 1
    assert AiInvocation.objects.count() == 0

    played = care(api, "play")
    assert played.status_code == 200
    assert played.json()["pet"]["current_mood"] == "happy"
    assert played.json()["pet"]["personality"]["affection"] == 52

    # Persistencia al recargar (GET /api/pet).
    reloaded = api.get("/api/pet").json()
    assert reloaded["current_mood"] == "happy"
    assert reloaded["personality"]["affection"] == 52


@override_settings(CARE_ENERGY_DECAY_PER_HOUR=3.0, CARE_SLEEP_AFTER_HOURS=8.0)
def test_state_decays_with_time_and_becomes_sleepy(pet):
    api = make_auth_api_client("decay@example.com")
    fed = care(api, "feed")
    assert fed.status_code == 200
    contribution = Contribution.objects.filter(contribution_type="care").latest("created_at")
    Contribution.objects.filter(pk=contribution.pk).update(
        created_at=timezone.now() - timedelta(hours=10)
    )

    state = api.get("/api/pet").json()
    # 100 - 10 h * 3/h = 70; 10 h >= 8 h de inactividad → sleepy.
    assert state["energy"] == 70
    assert state["current_mood"] == "sleepy"


@override_settings(CARE_HAPPY_MINUTES=45)
def test_recent_care_keeps_happy_until_window(pet):
    services.apply_care("pet")
    state = services.compute_pet_state()
    assert state is not None
    assert state.mood == "happy"
    future = timezone.now() + timedelta(minutes=60)
    state_later = services.compute_pet_state(now=future)
    assert state_later is not None
    assert state_later.mood != "happy"


def test_care_ignores_daily_trait_cap_but_action_succeeds(pet):
    # El tope diario de afectividad es 4 puntos; tras 6 cuidados el 5º/6º no
    # suman al rasgo pero el cuidado responde 200.
    api = make_auth_api_client("cap@example.com")
    for _ in range(6):
        response = care(api, "pet")
        assert response.status_code == 200, response.content
    pet.personality.refresh_from_db()
    assert pet.personality.affection == 54
    assert Contribution.objects.filter(contribution_type="care").count() == 6


def test_pet_history_and_concepts_are_public_and_paginated(pet):
    contribution = Contribution.objects.create(
        language="es", contribution_type="teaching", original_text="texto", status="accepted"
    )
    Memory.objects.create(
        kind="learning",
        description="learning:octopus",
        language="es",
        importance=1,
        event_date=timezone.now(),
    )
    concept = Concept.objects.create(
        canonical_key="octopus",
        category="animal",
        description="animal marino",
        description_language="es",
        validation_status="accepted",
        confidence=0.6,
    )
    ConceptAlias.objects.create(
        concept=concept,
        language="es",
        term="pulpo",
        normalized_term="pulpo",
        origin="taught",
        source_contribution=contribution,
    )
    Concept.objects.create(
        canonical_key="rejected-one", validation_status="rejected", confidence=0.1
    )

    client = APIClient()
    history = client.get("/api/pet/history?limit=10&offset=0")
    assert history.status_code == 200
    rows = history.json()
    assert len(rows) == 1
    assert rows[0]["kind"] == "learning"
    assert rows[0]["description"] == "learning:octopus"
    assert "id" in rows[0] and "event_date" in rows[0]

    concepts = client.get("/api/concepts?limit=1&offset=0")
    assert concepts.status_code == 200
    body = concepts.json()
    assert body["count"] == 1
    assert body["limit"] == 1
    assert body["offset"] == 0
    row = body["results"][0]
    assert row["canonical_key"] == "octopus"
    assert row["aliases"] == [{"language": "es", "term": "pulpo"}]
    assert "rejected-one" not in [item["canonical_key"] for item in body["results"]]
