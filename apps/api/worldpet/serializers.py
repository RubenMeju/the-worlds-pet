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
    trial_ask_enabled = serializers.BooleanField(required=False)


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
    # S3: pregunta de curiosidad (máx. 1) asociada a la respuesta de Meli.
    follow_up_question = serializers.CharField(allow_null=True, required=False)
    created_at = serializers.DateTimeField()


class UserMemorySerializer(serializers.Serializer):
    """Recuerdo privado vigente del propio usuario (S2a, §7.6)."""

    id = serializers.UUIDField()
    entity_key = serializers.CharField()
    fact_type = serializers.CharField()
    value_text = serializers.CharField()
    value_language = serializers.CharField(allow_null=True, required=False)
    confidence = serializers.FloatField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class SendMessageRequestSerializer(serializers.Serializer):
    # S2b: `kind` es opcional y solo se conserva por compatibilidad con
    # clientes viejos; el composer único NO lo envía y el backend clasifica la
    # intención (conversation_flow.detect_intent).
    kind = serializers.ChoiceField(choices=["ask", "teach"], required=False)
    content = serializers.CharField(trim_whitespace=True)
    language = serializers.CharField(max_length=35)
    idempotency_key = serializers.CharField(max_length=128)

    def validate_language(self, value):
        return _canonical_required_language(value)

    def validate(self, attrs):
        content = attrs.get("content", "")
        if not content.strip():
            raise serializers.ValidationError({"content": "El contenido no puede estar vacío."})
        # El máximo único del composer es TEACH_TEXT_MAX_LENGTH; el límite
        # corto de pregunta solo se aplica en la ruta legada explícita ask.
        if attrs.get("kind") == "ask":
            limit = int(getattr(settings, "ASK_QUESTION_MAX_LENGTH", 500))
        else:
            limit = int(getattr(settings, "TEACH_TEXT_MAX_LENGTH", 1000))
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
    # S2b: intención resuelta por el backend (greeting|emotion|question|teach).
    intent = serializers.CharField(required=False)


class AskResponseSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=["known", "disputed", "unknown", "ambiguous", "rejected"]
    )
    pet_text = serializers.CharField()
    language = serializers.CharField()
    ai_used = serializers.BooleanField()
    concept_term = serializers.CharField(allow_null=True)
    learned_from_language = serializers.CharField(allow_null=True, required=False)
    ambiguous_term = serializers.CharField(allow_null=True, required=False)
    candidate_count = serializers.IntegerField(required=False)


class TrialAskResponseSerializer(AskResponseSerializer):
    trial_remaining = serializers.IntegerField()


class CareRequestSerializer(serializers.Serializer):
    language = serializers.CharField(required=False, allow_blank=True, max_length=35)

    def validate_language(self, value):
        if not value:
            return "es"
        try:
            return canonicalize_language_tag(value) or "es"
        except ValueError:
            raise serializers.ValidationError("Idioma no válido (se espera BCP 47).")


class CareResponseSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=["feed", "pet", "play"])
    pet = PetStateSerializer()


class PetHistoryEntrySerializer(serializers.Serializer):
    id = serializers.UUIDField()
    kind = serializers.CharField()
    description = serializers.CharField()
    language = serializers.CharField()
    importance = serializers.IntegerField()
    event_date = serializers.DateTimeField()
    created_at = serializers.DateTimeField()


class ConceptAliasOutSerializer(serializers.Serializer):
    language = serializers.CharField()
    term = serializers.CharField()


class ConceptOutSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    canonical_key = serializers.CharField()
    category = serializers.CharField(allow_null=True, required=False)
    description = serializers.CharField(allow_null=True, required=False)
    description_language = serializers.CharField(allow_null=True, required=False)
    validation_status = serializers.CharField()
    confidence = serializers.FloatField()
    aliases = serializers.SerializerMethodField()
    created_at = serializers.DateTimeField()

    def get_aliases(self, obj) -> list[dict[str, str]]:
        return [
            {"language": alias.language, "term": alias.term}
            for alias in obj.aliases.all().order_by("language", "created_at")
        ]


class ConceptListSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    limit = serializers.IntegerField()
    offset = serializers.IntegerField()
    results = ConceptOutSerializer(many=True)


class ConstellationStarSerializer(serializers.Serializer):
    """Una estrella del cielo colectivo: concepto accepted resuelto al
    idioma del visitante (Sprint 5). Sin datos personales, solo luz."""

    id = serializers.UUIDField()
    term = serializers.CharField()
    description = serializers.CharField(allow_null=True, required=False)
    language = serializers.CharField(allow_null=True, required=False)
    confidence = serializers.FloatField()
    created_at = serializers.DateTimeField()


class ConstellationSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    limit = serializers.IntegerField()
    lang = serializers.CharField(allow_null=True, required=False)
    stars = ConstellationStarSerializer(many=True)


# --- Revisión staff (saneamiento): cola pending_review y retirada ----------


class PendingReviewSerializer(serializers.Serializer):
    """Aportación en cola de revisión. Solo visible para staff: incluye el
    texto original conservado y la procedencia interna (nunca pública)."""

    id = serializers.UUIDField()
    language = serializers.CharField()
    contribution_type = serializers.CharField()
    status = serializers.CharField()
    original_text = serializers.CharField(allow_null=True, required=False)
    submitted_by = serializers.UUIDField(source="submitted_by_id", allow_null=True, required=False)
    created_at = serializers.DateTimeField()


class PendingReviewListSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    limit = serializers.IntegerField()
    offset = serializers.IntegerField()
    results = PendingReviewSerializer(many=True)


class ReviewActionResponseSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    status = serializers.CharField()
    outcome = serializers.CharField(allow_null=True, required=False)
    concept_term = serializers.CharField(allow_null=True, required=False)


class AccountContributionsWithdrawResponseSerializer(serializers.Serializer):
    contributions_withdrawn = serializers.IntegerField()
    claims_affected = serializers.IntegerField()
    claims_retracted = serializers.IntegerField()
    claims_recalculated = serializers.IntegerField()


class NotFoundDetailSerializer(serializers.Serializer):
    detail = serializers.CharField()


class StaffErrorSerializer(serializers.Serializer):
    error = serializers.CharField()


class VoiceTranscribeRequestSerializer(serializers.Serializer):
    """Multipart de voz: el audio viaja en memoria y no se persiste."""

    audio = serializers.FileField()
    language = serializers.CharField(required=False, allow_blank=True, max_length=35)

    def validate_language(self, value: str) -> str:
        try:
            canonical = canonicalize_language_tag(value) or "es"
        except ValueError:
            raise serializers.ValidationError("Idioma no válido (se espera BCP 47).")
        if canonical.split("-")[0] not in ("es", "en"):
            raise serializers.ValidationError("La voz solo está instalada para es/en.")
        return canonical


class VoiceTranscribeResponseSerializer(serializers.Serializer):
    text = serializers.CharField()
    language = serializers.CharField()


class VoiceSynthesizeRequestSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=500, trim_whitespace=True, allow_blank=False)
    language = serializers.CharField(required=False, allow_blank=True, max_length=35)
    # Laboratorio de voz (provisional, solo desarrollo): el sidecar solo lo
    # acepta si VOICE_LAB_ENABLED=true; en producción responde no soportado.
    preset = serializers.RegexField(r"^[A-Za-z0-9_-]+$", required=False, max_length=64)

    def validate_language(self, value: str) -> str:
        try:
            canonical = canonicalize_language_tag(value) or "es"
        except ValueError:
            raise serializers.ValidationError("Idioma no válido (se espera BCP 47).")
        if canonical.split("-")[0] not in ("es", "en"):
            raise serializers.ValidationError("La voz solo está instalada para es/en.")
        return canonical


class VoiceErrorSerializer(serializers.Serializer):
    error = serializers.CharField()


class ClaimWithdrawResponseSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    status = serializers.CharField()
    relation = serializers.CharField()
    claim_type = serializers.CharField()
