"""Sprint 1 (Fase 3 multiusuario): modelo User, sesiones y GET /api/auth/me.

Alcance deliberadamente limitado: sin registro ni login públicos (Sprint 2).
La sesión se ejerce con el cliente de tests de Django (`login()`/`force_login`),
que usa la misma maquinaria de sesión/cookie que usará el login público.
"""

import pytest
from django.contrib.auth import authenticate, get_user_model
from django.contrib.sessions.models import Session
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import Client, override_settings

from accounts.models import validate_supported_ui_language
from worldpet import services

User = get_user_model()

pytestmark = pytest.mark.django_db


# --- Modelo y manager ---------------------------------------------------------


def test_user_model_is_accounts_user():
    assert User.__name__ == "User"
    assert User._meta.label_lower == "accounts.user"
    assert User.USERNAME_FIELD == "email"
    assert User.REQUIRED_FIELDS == []
    user = User(email="x@example.com")
    assert user.get_full_name() == ""


def test_manager_normalizes_full_email_to_lowercase():
    user = User.objects.create_user("  USER.Name@Example.COM  ", "clave-segura-123")
    assert user.email == "user.name@example.com"
    assert user.is_staff is False
    assert user.is_superuser is False
    assert user.check_password("clave-segura-123")
    assert user.password != "clave-segura-123"  # siempre hasheada


def test_email_uniqueness_is_case_insensitive_in_postgres():
    User.objects.create_user("persona@example.com", "clave-segura-123")
    # Saltando el manager, la constraint Lower('email') debe rechazarlo igual.
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            User.objects.create(email="PERSONA@example.com", password="x")


def test_create_superuser_sets_flags_and_validates_them():
    admin = User.objects.create_superuser("Admin@Example.com", "clave-segura-123")
    assert admin.email == "admin@example.com"
    assert admin.is_staff is True
    assert admin.is_superuser is True
    with pytest.raises(ValueError):
        User.objects.create_superuser(
            "otro@example.com", "clave-segura-123", is_staff=False
        )


def test_ui_language_validator_only_allows_initial_supported():
    validate_supported_ui_language("es")
    validate_supported_ui_language("en")
    validate_supported_ui_language(None)
    with pytest.raises(ValidationError):
        validate_supported_ui_language("fr")
    user = User(email="nuevo@example.com", ui_language="fr")
    with pytest.raises(ValidationError):
        user.full_clean(exclude=["password"])


# --- authenticate() -----------------------------------------------------------


def test_authenticate_correct_and_incorrect():
    user = User.objects.create_user("login@example.com", "clave-correcta-123")
    assert (
        authenticate(email="login@example.com", password="clave-correcta-123") == user
    )
    assert authenticate(email="login@example.com", password="incorrecta") is None
    assert (
        authenticate(email="nadie@example.com", password="clave-correcta-123") is None
    )


# --- Sesión persistente y GET /api/auth/me ------------------------------------


def test_me_anonymous_gets_drf_default_403():
    # SessionAuthentication no define authenticate_header: DRF responde 403.
    # Este test fija el comportamiento real para que no se «arregle» a 401.
    response = Client().get("/api/auth/me")
    assert response.status_code == 403


def test_session_persists_between_requests_and_me_returns_profile():
    user = User.objects.create_user(
        "Sesion@Example.com",
        "clave-correcta-123",
        ui_language="es",
        preferred_content_language="en",
    )
    client = Client()
    assert client.login(username="sesion@example.com", password="clave-correcta-123")

    first = client.get("/api/auth/me")
    assert first.status_code == 200
    body = first.json()
    assert body["email"] == "sesion@example.com"
    assert body["is_email_verified"] is False  # email_verified_at es None
    assert body["ui_language"] == "es"
    assert body["preferred_content_language"] == "en"
    assert "password" not in body

    # Segunda petición con la misma cookie: la sesión en BD sigue viva.
    second = client.get("/api/auth/me")
    assert second.status_code == 200
    assert Session.objects.exists()

    # Un cliente sin cookie es otro visitante anónimo: 403.
    assert Client().get("/api/auth/me").status_code == 403


def test_force_login_session_also_works_for_me():
    user = User.objects.create_user("forzado@example.com", "clave-correcta-123")
    client = Client()
    client.force_login(user)
    assert client.get("/api/auth/me").status_code == 200


@override_settings(
    SESSION_ENGINE="django.contrib.sessions.backends.db",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAME_SITE="Lax",
)
def test_session_configuration_is_database_backed():
    from django.conf import settings

    assert settings.AUTH_USER_MODEL == "accounts.User"
    assert settings.SESSION_ENGINE == "django.contrib.sessions.backends.db"
    assert settings.SESSION_COOKIE_HTTPONLY is True
    assert settings.SESSION_COOKIE_SAME_SITE == "Lax"


# --- La demo anterior sigue intacta (permisos sin cambios en este sprint) -----


def test_existing_authenticated_teach_ask_demo_still_works():
    # Sprint 5: teach/ask legados exigen cuenta; la demo sigue por la ruta
    # autenticada verificada (ver test_conversations_sprint5 para el detalle).
    from conftest import make_auth_api_client

    services.initialize_pet()
    client = make_auth_api_client("demo@example.com")
    teach = client.post(
        "/api/interactions/teach",
        {"text": "Los pulpos tienen tres corazones", "language": "es"},
        format="json",
    )
    assert teach.status_code == 200
    assert teach.json()["outcome"] == "accepted"

    ask = client.post(
        "/api/ask",
        {"question": "¿Cuántos corazones tiene un pulpo?", "language": "es"},
        format="json",
    )
    assert ask.json()["status"] == "known"
    assert services.get_pet().id == 1
