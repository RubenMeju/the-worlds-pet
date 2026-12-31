"""Usuario personalizado por email (Sprint 1 de la Fase 3 multiusuario).

Se introduce **antes** de la primera FK a usuario en el proyecto (no existe
ningún usuario en `auth_user`): cambiar `AUTH_USER_MODEL` ahora solo añade
una tabla, sin migración de datos. Ver `config/settings.py`.
"""

import uuid

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import PermissionsMixin
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Lower
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .managers import UserManager

# Locales de interfaz inicialmente soportados (Sprint 1). Ampliar esta lista
# es la puerta de entrada de cada oleada i18n; el validador de abajo hace que
# un `ui_language` no soportado no pueda guardarse en un usuario.
SUPPORTED_UI_LANGUAGES = ("es", "en")

# Preferencia de iniciativa de Meli por cuenta (S3, PROJECT_SPEC §8.1/§9).
# No cambia la personalidad global de la mascota.
INITIATIVE_LEVELS = ("discreet", "balanced", "chatty")


def validate_supported_ui_language(value):
    if value and value not in SUPPORTED_UI_LANGUAGES:
        raise ValidationError(
            "Idioma de interfaz no soportado.",
            code="unsupported_ui_language",
        )


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(_("email address"), unique=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    email_verified_at = models.DateTimeField(null=True, blank=True)
    # None = el usuario aún no ha elegido/guardado idioma de interfaz.
    ui_language = models.CharField(
        max_length=35,
        null=True,
        blank=True,
        validators=[validate_supported_ui_language],
    )
    # Preferencia opcional de idioma de contenido (enseñar/preguntar);
    # independiente del idioma de interfaz. None = sin preferencia guardada.
    preferred_content_language = models.CharField(max_length=35, null=True, blank=True)
    initiative_level = models.CharField(max_length=16, default="balanced")
    # Voz de salida (TTS) por cuenta: apagada por defecto (spec §10.2).
    voice_output_enabled = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        db_table = "accounts_user"
        constraints = [
            # Unicidad insensible a mayúsculas/minúsculas garantizada por
            # PostgreSQL aunque se cree un usuario saltando el manager.
            models.UniqueConstraint(Lower("email"), name="accounts_user_email_lower_unique"),
            models.CheckConstraint(
                condition=Q(initiative_level__in=list(INITIATIVE_LEVELS)),
                name="accounts_user_initiative_level_valid",
            ),
        ]

    def get_full_name(self):
        return ""

    def get_short_name(self):
        return ""

    def __str__(self):
        return self.email


class EmailToken(models.Model):
    """Token de verificación/recuperación: solo se guarda su SHA-256.

    El secreto en claro existe únicamente en el enlace del email y en la
    variable local del servicio que lo emite. Un token se marca usado en la
    misma transacción que la acción protegida (ver `email_tokens.consume`),
    lo que lo hace de un solo uso ante concurrencia.
    """

    class Purpose(models.TextChoices):
        VERIFY = "verify", "Verify"
        RESET = "reset", "Reset"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="email_tokens",
    )
    purpose = models.CharField(max_length=16, choices=Purpose.choices)
    token_hash = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "accounts_email_token"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(purpose__in=["verify", "reset"]),
                name="accounts_email_token_purpose_valid",
            ),
            models.CheckConstraint(
                condition=Q(expires_at__gt=F("created_at")),
                name="accounts_email_token_expiry_after_creation",
            ),
        ]
        indexes = [
            models.Index(
                fields=["user", "purpose", "-created_at"],
                name="acct_email_token_user_idx",
            ),
            models.Index(fields=["expires_at"], name="acct_email_token_exp_idx"),
        ]

    def __str__(self):
        return f"{self.purpose} token for user {self.user_id}"
