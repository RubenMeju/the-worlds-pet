from django.conf import settings
from rest_framework import serializers

from .textnorm import canonicalize_language_tag


class HealthSerializer(serializers.Serializer):
    status = serializers.CharField()
    database = serializers.ChoiceField(choices=["ok", "error"])
    ai_provider = serializers.CharField()


class PersonalitySerializer(serializers.Serializer):
    curiosity = serializers.IntegerField()
    sociability = serializers.IntegerField()
    humor = serializers.IntegerField()
    courage = serializers.IntegerField()
    affection = serializers.IntegerField()
    patience = serializers.IntegerField()
    version = serializers.IntegerField()


class PetStateSerializer(serializers.Serializer):
    name = serializers.CharField()
    birth_date = serializers.DateTimeField()
    current_mood = serializers.CharField()
    energy = serializers.IntegerField()
    personality = PersonalitySerializer()


class PetNotSeededSerializer(serializers.Serializer):
    error = serializers.CharField()


class AskRequestSerializer(serializers.Serializer):
    question = serializers.CharField(
        max_length=int(getattr(settings, "ASK_QUESTION_MAX_LENGTH", 500)),
        trim_whitespace=True,
    )
    language = serializers.CharField(required=False, allow_blank=True, max_length=35)

    def validate_question(self, value: str) -> str:
        if not value.strip():
            raise serializers.ValidationError("La pregunta no puede estar vacía.")
        return value

    def validate_language(self, value: str) -> str | None:
        try:
            return canonicalize_language_tag(value or None)
        except ValueError:
            raise serializers.ValidationError("Idioma no válido (se espera BCP 47).")


class TeachRequestSerializer(serializers.Serializer):
    text = serializers.CharField(
        max_length=int(getattr(settings, "TEACH_TEXT_MAX_LENGTH", 1000)),
        trim_whitespace=True,
    )
    language = serializers.CharField(required=False, allow_blank=True, max_length=35)
    # Referencia opaca de sesión provisional (sin identidad): solo sirve
    # para idempotencia de reintentos del mismo envío. Nunca es una cuenta.
    session_ref = serializers.CharField(required=False, allow_blank=True, max_length=64)

    def validate_text(self, value: str) -> str:
        if not value.strip():
            raise serializers.ValidationError("El texto no puede estar vacío.")
        return value

    def validate_language(self, value: str) -> str | None:
        try:
            return canonicalize_language_tag(value or None)
        except ValueError:
            raise serializers.ValidationError("Idioma no válido (se espera BCP 47).")


class TeachResponseSerializer(serializers.Serializer):
    outcome = serializers.ChoiceField(
        choices=["accepted", "duplicate", "disputed", "pending_review", "rejected"]
    )
    pet_text = serializers.CharField()
    language = serializers.CharField()
    concept_term = serializers.CharField(allow_null=True, required=False)
    learned_from_language = serializers.CharField(allow_null=True, required=False)
    reason = serializers.CharField(allow_null=True, required=False)


class TeachUnavailableSerializer(serializers.Serializer):
    error = serializers.CharField()
    pet_text = serializers.CharField()


class AskResponseSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=["known", "disputed", "unknown", "ambiguous"]
    )
    pet_text = serializers.CharField()
    language = serializers.CharField()
    ai_used = serializers.BooleanField()
    concept_term = serializers.CharField(allow_null=True)
    learned_from_language = serializers.CharField(allow_null=True, required=False)
    ambiguous_term = serializers.CharField(allow_null=True, required=False)
    candidate_count = serializers.IntegerField(required=False)
