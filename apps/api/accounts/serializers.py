from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from worldpet.textnorm import canonicalize_language_tag

from .models import INITIATIVE_LEVELS, SUPPORTED_UI_LANGUAGES


def _validate_preferred_content_language(value):
    """Canoniza un BCP 47 de contenido; vacío/None ⇒ None (sin preferencia)."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    try:
        return canonicalize_language_tag(value)
    except ValueError:
        raise serializers.ValidationError("Idioma de contenido no válido (se espera BCP 47).")


class MeSerializer(serializers.Serializer):
    """Perfil mínimo propio. Nunca expone a otros usuarios."""

    email = serializers.EmailField()
    email_verified_at = serializers.DateTimeField(allow_null=True)
    is_email_verified = serializers.SerializerMethodField()
    ui_language = serializers.CharField(allow_null=True, required=False)
    preferred_content_language = serializers.CharField(allow_null=True, required=False)
    initiative_level = serializers.CharField(required=False)
    voice_output_enabled = serializers.BooleanField(required=False)
    date_joined = serializers.DateTimeField()

    def get_is_email_verified(self, obj) -> bool:
        return obj.email_verified_at is not None


class DetailSerializer(serializers.Serializer):
    detail = serializers.CharField()


class CsrfTokenSerializer(serializers.Serializer):
    csrf_token = serializers.CharField()


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    # Las contraseñas no se recortan: espacios extremos pueden ser reales.
    password = serializers.CharField(trim_whitespace=False)
    ui_language = serializers.ChoiceField(
        choices=SUPPORTED_UI_LANGUAGES, required=False, allow_null=True
    )
    preferred_content_language = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, max_length=35
    )

    def validate_preferred_content_language(self, value):
        return _validate_preferred_content_language(value)

    def validate(self, attrs):
        user = get_user_model()(email=attrs.get("email", ""))
        try:
            validate_password(attrs["password"], user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})
        return attrs


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(trim_whitespace=False)


class MeUpdateSerializer(serializers.Serializer):
    ui_language = serializers.ChoiceField(
        choices=SUPPORTED_UI_LANGUAGES, required=False, allow_null=True
    )
    preferred_content_language = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, max_length=35
    )
    initiative_level = serializers.ChoiceField(choices=INITIATIVE_LEVELS, required=False)
    voice_output_enabled = serializers.BooleanField(required=False)

    def validate_preferred_content_language(self, value):
        return _validate_preferred_content_language(value)


class EmailOnlySerializer(serializers.Serializer):
    email = serializers.EmailField()


class TokenSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=512)


class ResetConfirmSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=512)
    new_password = serializers.CharField(trim_whitespace=False)


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(trim_whitespace=False)
    new_password = serializers.CharField(trim_whitespace=False)


class DeleteAccountSerializer(serializers.Serializer):
    password = serializers.CharField(trim_whitespace=False)
