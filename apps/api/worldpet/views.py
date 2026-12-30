"""
Vistas DRF finas (PROJECT_SPEC.md §6.1): traducen HTTP <-> servicios.
Sin lógica de negocio compleja aquí.
"""

from django.conf import settings
from django.db import connection
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers as drf_serializers
from rest_framework import status
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
    throttle_classes,
)
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from accounts.authentication import CsrfEnforcingSessionAuthentication
from accounts.permissions import IsVerifiedUser
from accounts.throttling import (
    AskThrottle,
    CollectionThrottle,
    HistoryReadThrottle,
    MessagesThrottle,
    TeachThrottle,
)

from . import conversations as conversation_service
from . import learning, retrieval, services
from .ai import AIProviderError, create_ai_provider
from .models import Conversation, Personality
from .serializers import (
    AskRequestSerializer,
    AskResponseSerializer,
    ConversationCreateSerializer,
    ConversationSerializer,
    ConversationTitleSerializer,
    HealthSerializer,
    MessageOutSerializer,
    PetNotSeededSerializer,
    PetStateSerializer,
    SendMessageRequestSerializer,
    SendMessageResponseSerializer,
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
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([IsVerifiedUser])
@throttle_classes([TeachThrottle])
def teach_view(request):
    """Enseñar algo a la mascota (ruta legada, sin persistir conversación).

    Solo cuentas verificadas. Escribe memoria colectiva solo a través del
    servicio `learning` con `submitted_by=request.user`. Si el proveedor
    falla, 503 honesto y ninguna escritura.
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
            submitted_by=request.user,
            session_ref=None,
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
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([IsAuthenticated])
@throttle_classes([AskThrottle])
def ask_view(request):
    """Preguntar a la mascota (ruta legada, sin persistir conversación).

    Requiere cuenta (verificada o no). Solo lee la memoria global: no crea
    conocimiento. UNKNOWN/DISPUTED/AMBIGUOUS nunca llaman al proveedor;
    KNOWN redacta con plantilla conservadora ante cualquier fallo.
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
            "id": pet.id,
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


def _pagination(request):
    try:
        limit = int(request.query_params.get("limit", 50))
        offset = int(request.query_params.get("offset", 0))
    except (TypeError, ValueError):
        raise drf_serializers.ValidationError("Parámetros de paginación no válidos.")
    if limit < 1 or offset < 0:
        raise drf_serializers.ValidationError("Parámetros de paginación no válidos.")
    return min(limit, 100), offset


def _owned(user, pk):
    return get_object_or_404(Conversation.objects.filter(owner=user), pk=pk)


@extend_schema(
    operation_id="listConversations",
    tags=["conversations"],
    methods=["GET"],
    responses={200: ConversationSerializer(many=True)},
)
@extend_schema(
    operation_id="createConversation",
    tags=["conversations"],
    methods=["POST"],
    request=ConversationCreateSerializer,
    responses={201: ConversationSerializer},
)
@api_view(["GET", "POST"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([IsAuthenticated])
@throttle_classes([CollectionThrottle])
def list_conversations_view(request):
    if request.method == "POST":
        return _create_conversation_response(request)
    limit, offset = _pagination(request)
    include_archived = request.query_params.get("archived") in ("true", "1")
    qs = Conversation.objects.filter(owner=request.user)
    if not include_archived:
        qs = qs.filter(archived_at__isnull=True)
    page = qs.order_by("-updated_at", "-id")[offset : offset + limit]
    return Response(ConversationSerializer(page, many=True).data)


def _create_conversation_response(request):
    serializer = ConversationCreateSerializer(data=request.data or {})
    serializer.is_valid(raise_exception=True)
    conversation = Conversation.objects.create(
        owner=request.user,
        title=serializer.validated_data.get("title") or None,
        content_language=serializer.validated_data.get("content_language"),
    )
    return Response(
        ConversationSerializer(conversation).data, status=status.HTTP_201_CREATED
    )


@extend_schema(
    operation_id="getConversation",
    tags=["conversations"],
    methods=["GET"],
    responses={200: ConversationSerializer},
)
@extend_schema(
    operation_id="updateConversation",
    tags=["conversations"],
    methods=["PATCH"],
    request=ConversationTitleSerializer,
    responses={200: ConversationSerializer},
)
@extend_schema(
    operation_id="deleteConversation",
    tags=["conversations"],
    methods=["DELETE"],
    responses={204: None},
)
@api_view(["GET", "PATCH", "DELETE"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([IsAuthenticated])
@throttle_classes([HistoryReadThrottle])
def get_conversation_view(request, pk):
    if request.method == "PATCH":
        return _update_conversation_title(request, pk)
    if request.method == "DELETE":
        return _delete_conversation(request, pk)
    return Response(ConversationSerializer(_owned(request.user, pk)).data)


@extend_schema(
    operation_id="listConversationMessages",
    tags=["conversations"],
    methods=["GET"],
    responses={200: MessageOutSerializer(many=True)},
)
@extend_schema(
    operation_id="sendConversationMessage",
    tags=["conversations"],
    methods=["POST"],
    request=SendMessageRequestSerializer,
    responses={200: SendMessageResponseSerializer},
)
@api_view(["GET", "POST"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([IsAuthenticated])
@throttle_classes([MessagesThrottle])
def list_messages_view(request, pk):
    """GET: últimos `limit` mensajes, saltando `offset` desde el final.
    POST: envía un mensaje (ask/teach) con clave de idempotencia."""
    if request.method == "POST":
        return _send_message_response(request, pk)
    conversation = _owned(request.user, pk)
    limit, offset = _pagination(request)
    newest_first = list(
        conversation.messages.order_by("-created_at", "-id")[offset : offset + limit]
    )
    page = list(reversed(newest_first))
    return Response(MessageOutSerializer(page, many=True).data)


def _send_message_response(request, pk):
    conversation = _owned(request.user, pk)
    serializer = SendMessageRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    # Sin proveedor configurado: teach registrará el par «unavailable» y
    # ask caerá a su plantilla conservadora; nada se escribe en memoria.
    try:
        provider = create_ai_provider()
    except AIProviderError:
        provider = None
    if data["kind"] == "teach" and request.user.email_verified_at is None:
        raise PermissionDenied("Verifica tu email para enseñar.")
    try:
        sent = conversation_service.send_message(
            request.user,
            conversation,
            kind=data["kind"],
            content=data["content"],
            language=data["language"],
            idempotency_key=data["idempotency_key"],
            provider=provider,
        )
    except conversation_service.PetNotSeededError:
        return Response(
            {"error": "pet_not_seeded"}, status=status.HTTP_503_SERVICE_UNAVAILABLE
        )
    except conversation_service.ArchivedConversationError:
        return Response(
            {"detail": "Conversación archivada."}, status=status.HTTP_409_CONFLICT
        )
    except conversation_service.OperationConflictError:
        return Response(
            {"detail": "Conflicto de idempotencia."}, status=status.HTTP_409_CONFLICT
        )
    except conversation_service.OperationInProgressError:
        return Response(
            {"detail": "Operación en curso."}, status=status.HTTP_409_CONFLICT
        )
    body = SendMessageResponseSerializer(
        {
            "conversation": sent.conversation,
            "user_message": sent.user_message,
            "assistant_message": sent.assistant_message,
            "replayed": sent.replayed,
        }
    ).data
    return Response(body)


def _update_conversation_title(request, pk):
    conversation = _owned(request.user, pk)
    serializer = ConversationTitleSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    conversation.title = serializer.validated_data.get("title") or None
    conversation.save(update_fields=["title", "updated_at"])
    return Response(ConversationSerializer(conversation).data)


@extend_schema(
    operation_id="archiveConversation",
    tags=["conversations"],
    request=OpenApiTypes.NONE,
    responses={200: ConversationSerializer},
)
@api_view(["POST"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([IsAuthenticated])
@throttle_classes([HistoryReadThrottle])
def archive_conversation_view(request, pk):
    conversation = _owned(request.user, pk)
    if conversation.archived_at is None:
        conversation.archived_at = timezone.now()
        conversation.save(update_fields=["archived_at", "updated_at"])
    return Response(ConversationSerializer(conversation).data)


def _delete_conversation(request, pk):
    conversation = _owned(request.user, pk)
    conversation.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)
