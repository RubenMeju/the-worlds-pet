"""Sprint 5: el cielo de la memoria colectiva (GET /api/constellation).

Cada concepto accepted es una estrella pública y anónima: sin cuentas, sin
datos personales (AUD-09) y con el término en el idioma del visitante.
"""

from datetime import timedelta

import pytest
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from worldpet.models import Concept, ConceptAlias

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clear_cache():
    """El cuerpo se cachea 5 min: los tests deben empezar y terminar limpios."""
    cache.clear()
    yield
    cache.clear()


def seed_sky(count=3):
    """`count` conceptos accepted escalonados en el tiempo + uno propuesto
    (que NO debe encender estrella). Devuelve los accepted, viejo → nuevo."""
    now = timezone.now()
    accepted = []
    for i in range(count):
        concept = Concept.objects.create(
            canonical_key=f"concept-{i}",
            description=f"Concepto {i}",
            description_language="en",
            validation_status="accepted",
            confidence=round(min(1.0, 0.4 + i * 0.2), 2),
        )
        ConceptAlias.objects.create(
            concept=concept,
            language="es",
            term=f"concepto-{i}",
            normalized_term=f"concepto-{i}",
            origin="taught",
        )
        # created_at es auto_now_add: se escalona a mano para un orden firme.
        Concept.objects.filter(pk=concept.pk).update(created_at=now - timedelta(hours=count - i))
        accepted.append(concept)
    Concept.objects.create(canonical_key="pendiente", validation_status="proposed")
    return accepted


def test_constelacion_anonima_solo_conceptos_aceptados():
    seed_sky(3)
    response = APIClient().get("/api/constellation")
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 3
    assert len(body["stars"]) == 3
    terms = {star["term"] for star in body["stars"]}
    assert "pendiente" not in terms
    for star in body["stars"]:
        assert star["id"]
        assert 0 <= star["confidence"] <= 1
        assert star["created_at"]


def test_constelacion_resuelve_termino_en_el_idioma_del_visitante():
    seed_sky(1)
    client = APIClient()
    es = client.get("/api/constellation?lang=es").json()
    assert es["lang"] == "es"
    assert es["stars"][0]["term"] == "concepto-0"
    assert es["stars"][0]["language"] == "es"
    # Sin alias en ese idioma: degradado honesto a la descripción.
    fr = client.get("/api/constellation?lang=fr").json()
    assert fr["stars"][0]["term"] == "Concepto 0"
    assert fr["stars"][0]["language"] == "en"


def test_constelacion_nuevas_primero_y_limite_acotado():
    seed_sky(5)
    client = APIClient()
    body = client.get("/api/constellation?lang=es&limit=2").json()
    assert body["limit"] == 2
    assert len(body["stars"]) == 2
    assert body["count"] == 5
    # Las enseñanzas más recientes encienden primero.
    assert body["stars"][0]["term"] == "concepto-4"
    # El límite se acota al máximo del cielo (300).
    clamped = client.get("/api/constellation?limit=9999").json()
    assert clamped["limit"] == 300


def test_constelacion_cachea_el_cuerpo_cinco_minutos():
    seed_sky(1)
    client = APIClient()
    first = client.get("/api/constellation?lang=es").json()
    # Cambios posteriores no se ven durante la ventana de caché…
    Concept.objects.create(canonical_key="extra", validation_status="accepted")
    second = client.get("/api/constellation?lang=es").json()
    assert second == first
    # …y sí en cuanto la caché se limpia.
    cache.clear()
    third = client.get("/api/constellation?lang=es").json()
    assert third["count"] == 2


def test_constelacion_sin_datos_personales():
    seed_sky(2)
    body = APIClient().get("/api/constellation").json()
    raw = str(body)
    assert "submitted_by" not in raw
    assert "contribution" not in raw
    assert "email" not in raw
    for star in body["stars"]:
        assert set(star.keys()) == {
            "id",
            "term",
            "description",
            "language",
            "confidence",
            "created_at",
        }
