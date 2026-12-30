"""Sprint 2 (Fase 3 multiusuario): registro/login/logout/me/change-password.

Sin verificación por email todavía (Sprint 4): las cuentas nacen no
verificadas. Los tests de CSRF usan `Client(enforce_csrf_checks=True)` para
ejercer el chequeo real también en peticiones anónimas.
"""

import json

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client

User = get_user_model()

pytestmark = pytest.mark.django_db

STRONG = "ClaveSegura123!"


@pytest.fixture(autouse=True)
def _clear_throttle_cache():
    cache.clear()
    yield
    cache.clear()


def csrf_client():
    client = Client(enforce_csrf_checks=True)
    response = client.get("/api/auth/csrf")
    assert response.status_code == 200
    assert "csrftoken" in client.cookies
    return client


def csrf_headers(client):
    return {"HTTP_X_CSRFTOKEN": client.cookies["csrftoken"].value}


def post_json(client, path, payload, **extra):
    return client.post(
        path, data=json.dumps(payload), content_type="application/json", **extra
    )


def register(client, email="nueva@example.com", password=STRONG, **extra):
    payload = {"email": email, "password": password, **extra}
    return post_json(client, "/api/auth/register", payload, **csrf_headers(client))


# --- Registro -----------------------------------------------------------------


def test_register_creates_unverified_user_and_returns_generic_202():
    client = csrf_client()
    response = register(client, "Nueva@Example.com", ui_language="es")
    assert response.status_code == 202
    user = User.objects.get()
    assert user.email == "nueva@example.com"
    assert user.email_verified_at is None
    assert user.ui_language == "es"
    assert user.check_password(STRONG)
    assert user.password != STRONG


def test_register_duplicate_returns_same_202_without_creating_or_leaking():
    client = csrf_client()
    first = register(client, "dup@example.com")
    second = register(client, "DUP@example.com", password="OtraClaveSegura456!")
    assert first.status_code == second.status_code == 202
    assert first.json() == second.json()
    assert User.objects.count() == 1
    # La contraseña original no se sobrescribe.
    assert User.objects.get().check_password(STRONG)


def test_register_rejects_weak_password_and_unsupported_ui_language():
    client = csrf_client()
    weak = register(client, "weak@example.com", password="123")
    assert weak.status_code == 400
    assert not User.objects.filter(email="weak@example.com").exists()

    bad_lang = register(client, "lang@example.com", ui_language="fr")
    assert bad_lang.status_code == 400
    assert not User.objects.filter(email="lang@example.com").exists()


def test_register_requires_csrf_even_anonymous():
    client = Client(enforce_csrf_checks=True)  # sin pasar por /csrf
    response = post_json(
        client,
        "/api/auth/register",
        {"email": "sin-csrf@example.com", "password": STRONG},
    )
    assert response.status_code == 403
    assert not User.objects.exists()


# --- Login / logout -----------------------------------------------------------


def test_login_wrong_credentials_generic_401_and_correct_sets_session():
    User.objects.create_user("login2@example.com", STRONG)
    client = csrf_client()
    wrong = post_json(
        client,
        "/api/auth/login",
        {"email": "login2@example.com", "password": "incorrecta"},
        **csrf_headers(client),
    )
    assert wrong.status_code == 401
    assert wrong.json() == {"detail": "Credenciales no válidas."}
    assert client.get("/api/auth/me").status_code == 403

    ok = post_json(
        client,
        "/api/auth/login",
        {"email": "LOGIN2@example.com", "password": STRONG},
        **csrf_headers(client),
    )
    assert ok.status_code == 200
    assert ok.json()["email"] == "login2@example.com"
    assert client.get("/api/auth/me").status_code == 200


def test_login_enforces_csrf_and_rotates_session_key():
    User.objects.create_user("rota@example.com", STRONG)
    client = csrf_client()
    no_csrf = post_json(
        client,
        "/api/auth/login",
        {"email": "rota@example.com", "password": STRONG},
    )
    assert no_csrf.status_code == 403

    client.session["prelogin"] = "1"
    client.session.save()
    old_key = client.session.session_key
    assert old_key

    ok = post_json(
        client,
        "/api/auth/login",
        {"email": "rota@example.com", "password": STRONG},
        **csrf_headers(client),
    )
    assert ok.status_code == 200
    assert client.session.session_key != old_key  # rotación anti-fijación


def test_logout_requires_session_and_csrf_then_me_is_403():
    User.objects.create_user("fuera@example.com", STRONG)
    client = csrf_client()
    assert (
        post_json(
            client,
            "/api/auth/login",
            {"email": "fuera@example.com", "password": STRONG},
            **csrf_headers(client),
        ).status_code
        == 200
    )
    denied = client.post("/api/auth/logout", content_type="application/json")
    assert denied.status_code == 403  # sigue dentro: el CSRF lo impidió
    assert client.get("/api/auth/me").status_code == 200

    out = client.post(
        "/api/auth/logout", content_type="application/json", **csrf_headers(client)
    )
    assert out.status_code == 204
    assert client.get("/api/auth/me").status_code == 403


# --- Perfil (PATCH /me) -------------------------------------------------------


def test_patch_me_updates_languages_and_canonicalizes_content_language():
    user = User.objects.create_user("perfil@example.com", STRONG)
    client = csrf_client()
    client.force_login(user)
    client.get("/api/auth/csrf")  # refresca la cookie CSRF en esta sesión
    response = client.patch(
        "/api/auth/me",
        data=json.dumps({"ui_language": "en", "preferred_content_language": "zh-hans"}),
        content_type="application/json",
        **csrf_headers(client),
    )
    assert response.status_code == 200
    assert response.json()["ui_language"] == "en"
    assert response.json()["preferred_content_language"] == "zh-Hans"
    user.refresh_from_db()
    assert user.ui_language == "en"

    bad = client.patch(
        "/api/auth/me",
        data=json.dumps({"ui_language": "de"}),
        content_type="application/json",
        **csrf_headers(client),
    )
    assert bad.status_code == 400

    bad_content = client.patch(
        "/api/auth/me",
        data=json.dumps({"preferred_content_language": "no es idioma!!"}),
        content_type="application/json",
        **csrf_headers(client),
    )
    assert bad_content.status_code == 400


# --- Cambio de contraseña -----------------------------------------------------


def test_change_password_validates_and_revokes_other_sessions():
    user = User.objects.create_user("cambio@example.com", STRONG)
    first = csrf_client()
    first.force_login(user)
    first.get("/api/auth/csrf")

    second = csrf_client()
    second.force_login(user)
    assert second.get("/api/auth/me").status_code == 200

    wrong = post_json(
        first,
        "/api/auth/change-password",
        {"current_password": "incorrecta", "new_password": "NuevaClaveSegura789!"},
        **csrf_headers(first),
    )
    assert wrong.status_code == 400

    weak = post_json(
        first,
        "/api/auth/change-password",
        {"current_password": STRONG, "new_password": "123"},
        **csrf_headers(first),
    )
    assert weak.status_code == 400

    changed = post_json(
        first,
        "/api/auth/change-password",
        {"current_password": STRONG, "new_password": "NuevaClaveSegura789!"},
        **csrf_headers(first),
    )
    assert changed.status_code == 204

    # La sesión actual sigue viva (hash actualizado); la otra, revocada.
    assert first.get("/api/auth/me").status_code == 200
    assert second.get("/api/auth/me").status_code == 403

    checker = csrf_client()
    old = post_json(
        checker,
        "/api/auth/login",
        {"email": "cambio@example.com", "password": STRONG},
        **csrf_headers(checker),
    )
    assert old.status_code == 401
    new = post_json(
        checker,
        "/api/auth/login",
        {"email": "cambio@example.com", "password": "NuevaClaveSegura789!"},
        **csrf_headers(checker),
    )
    assert new.status_code == 200


def test_change_password_requires_authentication():
    response = post_json(
        csrf_client(),
        "/api/auth/change-password",
        {"current_password": "x", "new_password": "NuevaClaveSegura789!"},
        **csrf_headers(csrf_client()),
    )
    assert response.status_code in (401, 403)


# --- Throttling ---------------------------------------------------------------


def test_login_throttle_returns_429_after_limit():
    User.objects.create_user("fuerza@example.com", STRONG)
    client = csrf_client()
    statuses = []
    for _ in range(12):
        response = post_json(
            client,
            "/api/auth/login",
            {"email": "fuerza@example.com", "password": "incorrecta"},
            **csrf_headers(client),
        )
        statuses.append(response.status_code)
        assert response.status_code in (401, 429)
    assert 429 in statuses
