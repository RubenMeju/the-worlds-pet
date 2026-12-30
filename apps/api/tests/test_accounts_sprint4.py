"""Sprint 4 (Fase 3): verificación de email y recuperación de contraseña.

Backend de email ``locmem`` en todos los tests: ninguna llamada de red.
"""

import hashlib
import json
import logging
import re
from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import Client
from django.utils import timezone

from accounts import email_tokens
from accounts.models import EmailToken

User = get_user_model()
pytestmark = pytest.mark.django_db
STRONG = "ClaveSegura123!"
NEW_STRONG = "NuevaClaveSegura456!"


@pytest.fixture(autouse=True)
def _clean(state=None):
    cache.clear()
    if hasattr(mail, "outbox"):
        del mail.outbox[:]
    yield
    cache.clear()
    if hasattr(mail, "outbox"):
        del mail.outbox[:]


@pytest.fixture
def locmem(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    return settings


def csrf_client():
    client = Client(enforce_csrf_checks=True)
    assert client.get("/api/auth/csrf").status_code == 200
    return client


def headers(client):
    return {"HTTP_X_CSRFTOKEN": client.cookies["csrftoken"].value}


def post(client, path, payload, **extra):
    return client.post(
        path, data=json.dumps(payload), content_type="application/json", **extra
    )


def register(client, email, password=STRONG, **extra):
    return post(
        client,
        "/api/auth/register",
        {"email": email, "password": password, **extra},
        **headers(client),
    )


def token_from_last_email(index=-1):
    message = mail.outbox[index]
    match = re.search(r"token=([A-Za-z0-9_-]+)", message.body)
    assert match, message.body
    return match.group(1)


def backdate_latest_token(user, purpose, seconds=120):
    token = EmailToken.objects.filter(user=user, purpose=purpose).latest("created_at")
    EmailToken.objects.filter(pk=token.pk).update(
        created_at=timezone.now() - timedelta(seconds=seconds)
    )
    return token


# --- Tokens -------------------------------------------------------------------


def test_register_stores_only_hash_and_sends_spanish_email(locmem):
    client = csrf_client()
    response = register(client, "nueva@example.com", ui_language="es")
    assert response.status_code == 202
    user = User.objects.get(email="nueva@example.com")
    assert user.email_verified_at is None
    assert len(mail.outbox) == 1
    assert "Verifica tu correo" in mail.outbox[0].subject
    raw = token_from_last_email()
    token = EmailToken.objects.get(user=user)
    assert token.token_hash == hashlib.sha256(raw.encode()).hexdigest()
    assert token.token_hash != raw and raw not in token.token_hash
    assert "/verify-email?token=" in mail.outbox[0].body
    assert "RAWTOKEN" not in str(response.content)


def test_verify_confirm_success_single_use_and_no_autologin(locmem):
    client = csrf_client()
    register(client, "verifica@example.com")
    raw = token_from_last_email()
    ok = post(client, "/api/auth/verify/confirm", {"token": raw}, **headers(client))
    assert ok.status_code == 200
    user = User.objects.get(email="verifica@example.com")
    assert user.email_verified_at is not None
    # No inicia sesión automáticamente.
    assert client.get("/api/auth/me").status_code == 403
    again = post(client, "/api/auth/verify/confirm", {"token": raw}, **headers(client))
    assert again.status_code == 400
    assert again.json() == {"detail": "Token no válido o caducado."}


def test_expired_and_cross_purpose_tokens_rejected(locmem):
    user = User.objects.create_user("expira@example.com", STRONG)
    verify_raw = email_tokens.issue(user, EmailToken.Purpose.VERIFY)
    # Envejecer el token respetando el check expires_at > created_at.
    EmailToken.objects.filter(user=user, purpose="verify").update(
        created_at=timezone.now() - timedelta(hours=2),
        expires_at=timezone.now() - timedelta(minutes=1),
    )
    client = csrf_client()
    expired = post(
        client, "/api/auth/verify/confirm", {"token": verify_raw}, **headers(client)
    )
    assert expired.status_code == 400
    user.refresh_from_db()
    assert user.email_verified_at is None

    reset_raw = email_tokens.issue(user, EmailToken.Purpose.RESET)
    crossed = post(
        client, "/api/auth/verify/confirm", {"token": reset_raw}, **headers(client)
    )
    assert crossed.status_code == 400
    crossed2 = post(
        client,
        "/api/auth/password-reset/confirm",
        {"token": verify_raw, "new_password": NEW_STRONG},
        **headers(client),
    )
    assert crossed2.status_code == 400
    user.refresh_from_db()
    assert user.check_password(STRONG)  # nada cambió


def test_reissue_invalidates_previous_token():
    user = User.objects.create_user("reemite@example.com", STRONG)
    first = email_tokens.issue(user, EmailToken.Purpose.VERIFY)
    second = email_tokens.issue(user, EmailToken.Purpose.VERIFY)
    with pytest.raises(email_tokens.InvalidTokenError):
        email_tokens.mark_verified_with_token(first)
    email_tokens.mark_verified_with_token(second)
    user.refresh_from_db()
    assert user.email_verified_at is not None


# --- Registro duplicado / reenvío --------------------------------------------


def test_duplicate_unverified_respects_cooldown_then_resends(locmem):
    client = csrf_client()
    first = register(client, "dup4@example.com", ui_language="en")
    assert len(mail.outbox) == 1
    assert "Verify your email" in mail.outbox[0].subject

    dup = register(client, "DUP4@example.com", password="OtraClaveSegura789!")
    assert dup.status_code == first.status_code == 202
    assert dup.json() == first.json()
    assert len(mail.outbox) == 1  # cooldown: aún no reenvía
    assert User.objects.count() == 1

    user = User.objects.get()
    old_raw = token_from_last_email()
    backdate_latest_token(user, "verify")
    register(client, "dup4@example.com")
    assert len(mail.outbox) == 2
    new_raw = token_from_last_email()
    assert new_raw != old_raw

    stale = post(
        client, "/api/auth/verify/confirm", {"token": old_raw}, **headers(client)
    )
    assert stale.status_code == 400
    fresh = post(
        client, "/api/auth/verify/confirm", {"token": new_raw}, **headers(client)
    )
    assert fresh.status_code == 200
    user.refresh_from_db()
    assert user.check_password(STRONG)  # el duplicado no cambió la contraseña


def test_duplicate_verified_sends_nothing(locmem):
    User.objects.create_user(
        "hecha@example.com", STRONG, email_verified_at=timezone.now()
    )
    client = csrf_client()
    response = register(client, "hecha@example.com")
    assert response.status_code == 202
    assert mail.outbox == []


def test_resend_endpoint_generic_and_cooldown(locmem):
    client = csrf_client()
    register(client, "reenvia@example.com")
    assert len(mail.outbox) == 1
    # Inmediato: cooldown, sin correo nuevo pero mismo 202.
    r1 = post(
        client,
        "/api/auth/verify/resend",
        {"email": "reenvia@example.com"},
        **headers(client),
    )
    assert r1.status_code == 202 and len(mail.outbox) == 1
    # Desconocido: idéntica respuesta visible.
    r2 = post(
        client,
        "/api/auth/verify/resend",
        {"email": "nadie@example.com"},
        **headers(client),
    )
    assert r2.status_code == 202 and r2.json() == r1.json()
    # Tras el cooldown, sí reenvía.
    backdate_latest_token(User.objects.get(), "verify")
    post(
        client,
        "/api/auth/verify/resend",
        {"email": "reenvia@example.com"},
        **headers(client),
    )
    assert len(mail.outbox) == 2


# --- Recuperación -------------------------------------------------------------


def test_reset_flow_weak_keeps_token_and_revokes_only_own_sessions(locmem):
    user = User.objects.create_user("reset@example.com", STRONG)  # sin verificar
    other = User.objects.create_user("otra@example.com", STRONG)
    own1, own2, other_client = csrf_client(), csrf_client(), csrf_client()
    own1.force_login(user)
    own2.force_login(user)
    other_client.force_login(other)

    requested = post(
        own1,
        "/api/auth/password-reset/request",
        {"email": "reset@example.com"},
        **headers(own1),
    )
    assert requested.status_code == 202
    assert len(mail.outbox) == 1
    raw = token_from_last_email()
    assert "/reset-password?token=" in mail.outbox[0].body

    weak = post(
        own1,
        "/api/auth/password-reset/confirm",
        {"token": raw, "new_password": "123"},
        **headers(own1),
    )
    assert weak.status_code == 400
    assert (
        EmailToken.objects.get(token_hash=email_tokens.hash_token(raw)).used_at is None
    )

    done = post(
        own1,
        "/api/auth/password-reset/confirm",
        {"token": raw, "new_password": NEW_STRONG},
        **headers(own1),
    )
    assert done.status_code == 200
    user.refresh_from_db()
    assert user.check_password(NEW_STRONG)
    assert user.email_verified_at is None  # el reset NO verifica

    replay = post(
        own1,
        "/api/auth/password-reset/confirm",
        {"token": raw, "new_password": "OtraClaveSegura000!"},
        **headers(own1),
    )
    assert replay.status_code == 400

    assert own1.get("/api/auth/me").status_code == 403
    assert own2.get("/api/auth/me").status_code == 403
    assert other_client.get("/api/auth/me").status_code == 200


def test_reset_request_unknown_account_generic_and_no_mail(locmem):
    client = csrf_client()
    response = post(
        client,
        "/api/auth/password-reset/request",
        {"email": "fantasma@example.com"},
        **headers(client),
    )
    assert response.status_code == 202
    assert mail.outbox == []


# --- Seguridad ----------------------------------------------------------------


def test_csrf_required_for_anonymous_token_endpoints(locmem):
    client = Client(enforce_csrf_checks=True)  # nunca pide /csrf
    register_response = post(
        client,
        "/api/auth/register",
        {"email": "x@example.com", "password": STRONG},
    )
    assert register_response.status_code == 403
    assert not User.objects.exists()

    good = csrf_client()
    register(good, "csrf4@example.com")
    raw = token_from_last_email()
    denied = post(good, "/api/auth/verify/confirm", {"token": raw})
    assert denied.status_code == 403
    token = EmailToken.objects.get()
    assert token.used_at is None  # el intento sin CSRF no consumió el token


def test_resend_throttle_returns_429(locmem):
    client = csrf_client()
    statuses = []
    for _ in range(7):
        statuses.append(
            post(
                client,
                "/api/auth/verify/resend",
                {"email": "topez@example.com"},
                **headers(client),
            ).status_code
        )
    assert 429 in statuses


def test_send_failure_returns_generic_and_never_logs_token(locmem, monkeypatch, caplog):
    captured = {}

    def failing_send_mail(subject, message, from_email, recipients, **kwargs):
        captured["message"] = message
        raise RuntimeError("fallo SMTP simulado")

    monkeypatch.setattr("accounts.emails.send_mail", failing_send_mail)
    client = csrf_client()
    with caplog.at_level(logging.WARNING, logger="accounts.emails"):
        response = register(client, "fallo@example.com")
    assert response.status_code == 202
    raw = re.search(r"token=([A-Za-z0-9_-]+)", captured["message"]).group(1)
    assert raw not in response.content.decode()
    assert raw not in caplog.text
    assert "fallo SMTP" not in caplog.text  # solo el tipo de excepción
    assert User.objects.get(email="fallo@example.com").email_verified_at is None
