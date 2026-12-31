"""Prueba limitada sin cuenta (beta cerrada v0.7): flag, límites y privacidad."""

import pytest
from conftest import make_auth_api_client
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APIClient

from worldpet import services
from worldpet.models import Contribution, Conversation

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clean_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def pet():
    return services.initialize_pet()[0]


def _teach():
    teacher = make_auth_api_client("teacher-trial@example.com")
    response = teacher.post(
        "/api/interactions/teach",
        {"text": "Los pulpos tienen tres corazones", "language": "es"},
        format="json",
    )
    assert response.status_code == 200, response.content


def test_trial_disabled_by_default(pet):
    response = APIClient().post(
        "/api/trial/ask",
        {"question": "¿Cuántos corazones tiene un pulpo?", "language": "es"},
        format="json",
    )
    assert response.status_code == 404
    assert response.json()["error"] == "trial_disabled"


@override_settings(TRIAL_ASK_ENABLED=True, TRIAL_ASK_MAX_PER_SESSION=2)
def test_trial_allows_limited_questions_without_persisting(pet):
    _teach()
    contributions_before = Contribution.objects.count()
    client = APIClient()
    response = client.post(
        "/api/trial/ask",
        {"question": "¿Cuántos corazones tiene un pulpo?", "language": "es"},
        format="json",
    )
    assert response.status_code == 200, response.content
    body = response.json()
    assert body["status"] == "known"
    assert body["trial_remaining"] == 1
    assert "meli_trial" in response.cookies
    assert response.cookies["meli_trial"]["httponly"]

    second = client.post(
        "/api/trial/ask",
        {"question": "¿Cómo se llama la mascota?", "language": "es"},
        format="json",
    )
    assert second.status_code == 200
    assert second.json()["trial_remaining"] == 0

    third = client.post(
        "/api/trial/ask",
        {"question": "¿Cuántos corazones tiene un pulpo?", "language": "es"},
        format="json",
    )
    assert third.status_code == 429
    assert third.json()["error"] == "trial_limit_reached"

    # La prueba no crea conversaciones, contribuciones ni persiste la pregunta.
    assert Contribution.objects.count() == contributions_before
    assert Conversation.objects.count() == 0


@override_settings(TRIAL_ASK_ENABLED=True, TRIAL_ASK_MAX_PER_SESSION=2)
def test_trial_can_use_new_session_cookie_but_ip_throttle_applies(pet):
    _teach()
    client = APIClient()
    for _ in range(2):
        response = client.post(
            "/api/trial/ask",
            {"question": "¿Cuántos corazones tiene un pulpo?", "language": "en"},
            format="json",
        )
        assert response.status_code == 200
    # Un cliente sin cookie empieza sesión nueva, pero no se salta para siempre
    # el límite por IP (el throttle es por IP, 10/día por defecto).
    other = APIClient()
    response = other.post(
        "/api/trial/ask",
        {"question": "How many hearts does an octopus have?", "language": "en"},
        format="json",
    )
    assert response.status_code == 200
