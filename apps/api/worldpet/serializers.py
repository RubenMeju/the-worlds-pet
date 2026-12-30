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
    id = serializers.IntegerField()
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
    # Sin session_ref del cliente (Sprint 5): la identidad viene de la
    # sesión autenticada y la idempotencia es por operación, no por navegador.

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


def _canonical_required_language(value):
    try:
        canonical = canonicalize_language_tag(value)
    except ValueError:
        canonical = None
    if not canonical:
        raise serializers.ValidationError("Idioma no válido (se espera BCP 47).")
    return canonical


class ConversationSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    title = serializers.CharField(allow_null=True, required=False)
    content_language = serializers.CharField(allow_null=True, required=False)
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()
    archived_at = serializers.DateTimeField(allow_null=True, required=False)


class ConversationCreateSerializer(serializers.Serializer):
    title = serializers.CharField(required=False, allow_blank=True, max_length=200)
    content_language = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, max_length=35
    )

    def validate_content_language(self, value):
        if value is None or not str(value).strip():
            return None
        return _canonical_required_language(value)


class ConversationTitleSerializer(serializers.Serializer):
    title = serializers.CharField(allow_blank=True, max_length=200)


class MessageOutSerializer(serializers.Serializer):
    """Mensaje propio visible. Sin FKs internas ni procedencia."""

    id = serializers.UUIDField()
    role = serializers.CharField()
    kind = serializers.CharField()
    content = serializers.CharField()
    language = serializers.CharField()
    outcome = serializers.CharField(allow_null=True, required=False)
    concept_term = serializers.CharField(allow_null=True, required=False)
    learned_from_language = serializers.CharField(allow_null=True, required=False)
    created_at = serializers.DateTimeField()


class SendMessageRequestSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=["ask", "teach"])
    content = serializers.CharField(trim_whitespace=True)
    language = serializers.CharField(max_length=35)
    idempotency_key = serializers.CharField(max_length=128)

    def validate_language(self, value):
        return _canonical_required_language(value)

    def validate(self, attrs):
        content = attrs.get("content", "")
        if not content.strip():
            raise serializers.ValidationError(
                {"content": "El contenido no puede estar vacío."}
            )
        limit = (
            int(getattr(settings, "ASK_QUESTION_MAX_LENGTH", 500))
            if attrs.get("kind") == "ask"
            else int(getattr(settings, "TEACH_TEXT_MAX_LENGTH", 1000))
        )
        if len(content) > limit:
            raise serializers.ValidationError(
                {"content": "El contenido supera la longitud máxima."}
            )
        return attrs


class SendMessageResponseSerializer(serializers.Serializer):
    conversation = ConversationSerializer()
    user_message = MessageOutSerializer(allow_null=True)
    assistant_message = MessageOutSerializer()
    replayed = serializers.BooleanField(required=False)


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
