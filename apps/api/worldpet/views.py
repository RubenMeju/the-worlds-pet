"""
Vistas DRF finas (PROJECT_SPEC.md §6.1): traducen HTTP <-> servicios.
Sin lógica de negocio compleja aquí.
"""

from django.conf import settings
from django.db import connection
from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from . import learning, retrieval, services
from .ai import AIProviderError, create_ai_provider
from .models import Personality
from .serializers import (
    AskRequestSerializer,
    AskResponseSerializer,
    HealthSerializer,
    PetNotSeededSerializer,
    PetStateSerializer,
    TeachRequestSerializer,
    TeachResponseSerializer,
    TeachUnavailableSerializer,
)


def _database_ok() -> bool:
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        return True
    except Exception:
        return False


@extend_schema(
    operation_id="teachPet",
    tags=["pet"],
    request=TeachRequestSerializer,
    responses={
        200: TeachResponseSerializer,
        503: TeachUnavailableSerializer,
    },
)
@api_view(["POST"])
@permission_classes([AllowAny])
def teach_view(request):
    """Enseñar algo a la mascota.

    Escribe memoria colectiva solo a través del servicio `learning`
    (validación → moderación previa → extracción IA validada → resolución
    → escritura atómica). Si el proveedor falla, 503 honesto y ninguna
    escritura. Sin cuentas: `session_ref` opaca solo para idempotencia.
    """
    if services.get_pet() is None:
        return Response({"error": "pet_not_seeded"}, status=503)

    serializer = TeachRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    try:
        provider = create_ai_provider()
    except AIProviderError:
        provider = None

    language = data.get("language") or "es"
    try:
        result = learning.teach_pet(
            data["text"],
            language=language,
            provider=provider,
            session_ref=data.get("session_ref") or None,
        )
    except AIProviderError:
        pet_text = (
            "Ahora mismo no puedo pensar con claridad. Inténtalo de nuevo en un rato."
            if language.startswith("es")
            else "I can't think clearly right now. Please try again in a little while."
        )
        return Response({"error": "ai_unavailable", "pet_text": pet_text}, status=503)

    body = TeachResponseSerializer(
        {
            "outcome": result.outcome.value,
            "pet_text": result.pet_text,
            "language": result.language,
            "concept_term": result.concept_term,
            "learned_from_language": result.learned_from_language,
            "reason": result.reason,
        }
    ).data
    return Response(body)


@extend_schema(
    operation_id="askPet",
    tags=["pet"],
    request=AskRequestSerializer,
    responses={
        200: AskResponseSerializer,
        400: AskRequestSerializer,
        503: PetNotSeededSerializer,
    },
)
@api_view(["POST"])
@permission_classes([AllowAny])
def ask_view(request):
    """Preguntar a la mascota.

    Solo lee la memoria: no guarda la pregunta ni crea conocimiento.
    UNKNOWN/DISPUTED/AMBIGUOUS nunca llaman al proveedor; KNOWN redacta
    ceñido a los claims recuperados, con plantilla conservadora ante
    cualquier fallo del proveedor. Sin throttling todavía (ver roadmap,
    limitación antes de exposición pública).
    """
    if services.get_pet() is None:
        return Response({"error": "pet_not_seeded"}, status=503)

    serializer = AskRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    try:
        provider = create_ai_provider()
    except AIProviderError:
        provider = None

    answer = retrieval.answer_question(
        data["question"], language=data.get("language"), provider=provider
    )
    body = AskResponseSerializer(
        {
            "status": answer.status.value,
            "pet_text": answer.pet_text,
            "language": answer.language,
            "ai_used": answer.ai_used,
            "concept_term": answer.concept_term,
            "learned_from_language": answer.learned_from_language,
            "ambiguous_term": answer.ambiguous_term,
            "candidate_count": answer.candidate_count,
        }
    ).data
    return Response(body)


@extend_schema(
    operation_id="health",
    tags=["system"],
    responses={200: HealthSerializer, 503: HealthSerializer},
)
@api_view(["GET"])
@permission_classes([AllowAny])
def health_view(request):
    database_ok = _database_ok()
    body = HealthSerializer(
        {
            "status": "ok",
            "database": "ok" if database_ok else "error",
            "ai_provider": getattr(settings, "AI_PROVIDER", "mock"),
        }
    ).data
    return Response(body, status=200 if database_ok else 503)


@extend_schema(
    operation_id="getPet",
    tags=["pet"],
    responses={200: PetStateSerializer, 503: PetNotSeededSerializer},
)
@api_view(["GET"])
@permission_classes([AllowAny])
def pet_view(request):
    pet = services.get_pet()
    if pet is None:
        return Response({"error": "pet_not_seeded"}, status=503)

    try:
        personality = pet.personality
    except Personality.DoesNotExist:
        return Response({"error": "pet_not_seeded"}, status=503)

    body = PetStateSerializer(
        {
            "name": pet.name,
            "birth_date": pet.birth_date,
            "current_mood": pet.current_mood,
            "energy": pet.energy,
            "personality": {
                "curiosity": personality.curiosity,
                "sociability": personality.sociability,
                "humor": personality.humor,
                "courage": personality.courage,
                "affection": personality.affection,
                "patience": personality.patience,
                "version": personality.version,
            },
        }
    ).data
    return Response(body)
