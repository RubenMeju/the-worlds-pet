import json

import pytest
from rest_framework.test import APIClient

from worldpet import services

pytestmark = pytest.mark.django_db


@pytest.fixture
def client():
    return APIClient()


def test_health_ok_and_database_up(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok", "ai_provider": "mock"}


def test_pet_returns_seeded_singleton(client):
    services.initialize_pet()

    response = client.get("/api/pet")

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Mascota"
    assert body["current_mood"] == "neutral"
    assert body["energy"] == 100
    assert "birth_date" in body
    assert body["personality"]["curiosity"] == 50
    assert body["personality"]["patience"] == 50


def test_pet_without_seed_returns_503(client):
    response = client.get("/api/pet")
    assert response.status_code == 503
    assert response.json() == {"error": "pet_not_seeded"}


def test_openapi_schema_is_served(client):
    response = client.get("/api/schema/", HTTP_ACCEPT="application/json")
    assert response.status_code == 200
    # El esquema OpenAPI se sirve como application/vnd.oai.openapi; no como JSON genérico.
    assert "paths" in json.loads(response.content)
