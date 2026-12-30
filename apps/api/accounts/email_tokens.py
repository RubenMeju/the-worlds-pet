"""Emisión y consumo de tokens de email (Sprint 4).

Garantías:
- El secreto (32 bytes_urlsafe) solo existe en memoria y en el enlace del
  correo; en BD queda su SHA-256 hex.
- Emitir un token nuevo invalida los anteriores del mismo usuario+propósito.
- Consumir bloquea la fila (`select_for_update`) y marca `used_at` en la
  misma transacción que la acción protegida: dos consumos concurrentes no
  pueden tener éxito.
- Todo fallo (inexistente, usado, caducado, otro propósito) es el mismo
  `InvalidTokenError`: la API no diferencia motivos.
"""

import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import EmailToken
from .sessions import revoke_all_sessions


class InvalidTokenError(Exception):
    """Token no utilizable (motivo no expuesto fuera de este módulo)."""


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _ttl_for(purpose: str) -> timedelta:
    if purpose == EmailToken.Purpose.VERIFY:
        hours = getattr(settings, "EMAIL_VERIFY_TTL_HOURS", 24)
    else:
        hours = getattr(settings, "PASSWORD_RESET_TTL_HOURS", 1)
    return timedelta(hours=hours)


def issue(user, purpose: str) -> str:
    """Emite un token nuevo e invalida los anteriores de su mismo uso."""
    raw = secrets.token_urlsafe(32)  # 32 bytes de entropía, ~43 chars
    now = timezone.now()
    with transaction.atomic():
        EmailToken.objects.filter(
            user=user, purpose=purpose, used_at__isnull=True
        ).update(used_at=now)
        EmailToken.objects.create(
            user=user,
            purpose=purpose,
            token_hash=hash_token(raw),
            expires_at=now + _ttl_for(purpose),
        )
    return raw


def cooldown_active(user, purpose: str) -> bool:
    """True si el último token de este propósito es más reciente que el cooldown."""
    cooldown = getattr(settings, "EMAIL_TOKEN_RESEND_COOLDOWN_SECONDS", 60)
    latest = (
        EmailToken.objects.filter(user=user, purpose=purpose)
        .order_by("-created_at")
        .values_list("created_at", flat=True)
        .first()
    )
    return latest is not None and (timezone.now() - latest).total_seconds() < cooldown


def issue_if_allowed(user, purpose: str):
    """Emite si no hay cooldown activo; devuelve None si toca esperar."""
    if cooldown_active(user, purpose):
        return None
    return issue(user, purpose)


def _locked_valid_token(raw: str, purpose: str):
    """Busca y bloquea la fila; exige validez completa. Llamar dentro de atomic."""
    token = (
        EmailToken.objects.select_for_update()
        .filter(token_hash=hash_token(raw or ""))
        .select_related("user")
        .first()
    )
    now = timezone.now()
    if (
        token is None
        or token.purpose != purpose
        or token.used_at is not None
        or token.expires_at <= now
    ):
        raise InvalidTokenError
    return token, now


def peek_user(raw: str, purpose: str):
    """Usuario de un token válido sin consumirlo (para validar la contraseña
    nueva antes de gastar el token). No bloquea ni marca nada."""
    token = (
        EmailToken.objects.filter(token_hash=hash_token(raw or ""))
        .select_related("user")
        .first()
    )
    if (
        token is None
        or token.purpose != purpose
        or token.used_at is not None
        or token.expires_at <= timezone.now()
    ):
        return None
    return token.user


def mark_verified_with_token(raw: str):
    """Consume encadenadamente: marca usado y `email_verified_at` atómicos."""
    with transaction.atomic():
        token, now = _locked_valid_token(raw, EmailToken.Purpose.VERIFY)
        token.used_at = now
        token.save(update_fields=["used_at"])
        user = token.user
        if user.email_verified_at is None:
            user.email_verified_at = now
            user.save(update_fields=["email_verified_at"])
        return user


def reset_password_with_token(raw: str, new_password: str):
    """Consume el token de reset y cambia la contraseña en una transacción.

    La política de contraseña debe validarse **antes** de llamar (con
    `peek_user`), para que una contraseña débil no gaste el token.
    """
    with transaction.atomic():
        token, now = _locked_valid_token(raw, EmailToken.Purpose.RESET)
        token.used_at = now
        token.save(update_fields=["used_at"])
        user = token.user
        user.set_password(new_password)
        user.save(update_fields=["password"])
        revoke_all_sessions(user)
        return user
