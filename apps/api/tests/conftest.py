import os

import pytest
from django.test import override_settings

os.environ.setdefault("DEBUG", "true")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-secret-no-valida-en-produccion")
os.environ.setdefault("DJANGO_ALLOWED_HOSTS", "testserver,localhost,127.0.0.1")
# Aislamiento (Sprint 4): los tests jamás usan el proveedor real configurado
# en el .env local; siempre el mock determinista. La evaluación real va por
# `manage.py evaluate_ai`, no por pytest. (El ajuste por entorno llega tarde
# porque pytest-django configura settings antes que este conftest; por eso
# el fixture de sesión fuerza el mock sobre settings ya cargados.)
os.environ["AI_PROVIDER"] = "mock"


@pytest.fixture(autouse=True, scope="session")
def _tests_use_mock_provider():
    with override_settings(AI_PROVIDER="mock"):
        yield


def make_auth_api_client(email, *, verified=True):
    """APIClient con sesión real y CSRF válido (Sprint 5: ask/teach exigen cuenta)."""
    from django.contrib.auth import get_user_model
    from django.utils import timezone
    from rest_framework.test import APIClient

    user = get_user_model().objects.create_user(
        email,
        "ClaveSegura123!",
        email_verified_at=timezone.now() if verified else None,
    )
    client = APIClient(enforce_csrf_checks=True)
    client.force_login(user)
    token = client.get("/api/auth/csrf").json()["csrf_token"]
    client.credentials(HTTP_X_CSRFTOKEN=token)
    return client
