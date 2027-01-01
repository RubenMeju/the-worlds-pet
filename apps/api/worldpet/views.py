"""
Vistas DRF finas (PROJECT_SPEC.md §6.1): traducen HTTP <-> servicios.
Sin lógica de negocio compleja aquí.
"""

import hashlib
import secrets

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import signing
from django.core.cache import cache
from django.db import connection
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers as drf_serializers
from rest_framework import status
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    parser_classes,
    permission_classes,
    throttle_classes,
)
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from accounts.authentication import CsrfEnforcingSessionAuthentication
from accounts.permissions import IsVerifiedUser
from accounts.throttling import (
    AskThrottle,
    CareThrottle,
    CollectionThrottle,
    ConstellationReadThrottle,
    HistoryReadThrottle,
    MessagesThrottle,
    StaffReviewThrottle,
    TeachThrottle,
    TrialAskThrottle,
    VoiceSynthesizeThrottle,
    VoiceTranscribeThrottle,
)

from . import conversation_flow, learning, retraction, retrieval, services
from . import conversations as conversation_service
from .ai import AIProviderError, create_ai_provider
from .models import (
    Concept,
    Contribution,
    Conversation,
    KnowledgeClaim,
    Memory,
    Personality,
    UserMemory,
)
from .serializers import (
    AccountContributionsWithdrawResponseSerializer,
    AskRequestSerializer,
    AskResponseSerializer,
    CareRequestSerializer,
    CareResponseSerializer,
    ClaimWithdrawResponseSerializer,
    ConceptListSerializer,
    ConstellationSerializer,
    ConversationCreateSerializer,
    ConversationSerializer,
    ConversationTitleSerializer,
    HealthSerializer,
    MessageOutSerializer,
    NotFoundDetailSerializer,
    PendingReviewListSerializer,
    PetHistoryEntrySerializer,
    PetNotSeededSerializer,
    PetStateSerializer,
    ReviewActionResponseSerializer,
    SendMessageRequestSerializer,
    SendMessageResponseSerializer,
    StaffErrorSerializer,
    TeachRequestSerializer,
    TeachResponseSerializer,
    TeachUnavailableSerializer,
    TrialAskResponseSerializer,
    UserMemorySerializer,
    VoiceErrorSerializer,
    VoiceSynthesizeRequestSerializer,
    VoiceTranscribeRequestSerializer,
    VoiceTranscribeResponseSerializer,
)
from .textnorm import canonicalize_language_tag
from .voice import VoiceError, create_voice_provider

_TRIAL_COOKIE_SALT = "worldpet.trial.cookie"


def _pet_not_seeded_response():
    return Response({"error": "pet_not_seeded"}, status=status.HTTP_503_SERVICE_UNAVAILABLE)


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
    description=(
        "Ruta legada soportada (sin persistir conversación). "
        "Preferir POST /api/conversations/{id}/messages."
    ),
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
        return _pet_not_seeded_response()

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
        pet_text = conversation_flow.unavailable_text(language)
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
    description=(
        "Ruta legada soportada (sin persistir conversación). "
        "Preferir POST /api/conversations/{id}/messages."
    ),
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
        return _pet_not_seeded_response()

    serializer = AskRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    try:
        provider = create_ai_provider()
    except AIProviderError:
        provider = None

    answer = retrieval.answer_question(
        data["question"],
        language=data.get("language"),
        provider=provider,
        user=request.user,
    )
    retrieval.record_successful_answer(answer)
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
    operation_id="trialAskPet",
    tags=["pet"],
    description=(
        "Prueba limitada sin cuenta (beta cerrada, v0.7). Solo si "
        "TRIAL_ASK_ENABLED=true. Lee la memoria global, no guarda la pregunta "
        "ni crea recuerdos, no permite enseñar y no usa voz. Límite por sesión "
        "(cookie opaca) y por IP."
    ),
    request=AskRequestSerializer,
    responses={
        200: TrialAskResponseSerializer,
        400: AskRequestSerializer,
        404: NotFoundDetailSerializer,
        429: StaffErrorSerializer,
        503: PetNotSeededSerializer,
    },
)
@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([TrialAskThrottle])
def trial_ask_view(request):
    """Preguntas de prueba sin cuenta, con tope y sin persistencia (v0.7)."""
    if not bool(getattr(settings, "TRIAL_ASK_ENABLED", False)):
        return Response({"error": "trial_disabled"}, status=status.HTTP_404_NOT_FOUND)
    if services.get_pet() is None:
        return _pet_not_seeded_response()

    serializer = AskRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data

    # Cookie firmada: el cliente no puede fabricarse un identificador nuevo
    # para reiniciar su cupo por sesión (la IP sigue limitando igualmente).
    token = request.COOKIES.get("meli_trial", "")
    new_token = False
    try:
        session_id = signing.loads(token, salt=_TRIAL_COOKIE_SALT, max_age=86400)
        if not isinstance(session_id, str) or len(session_id) < 16:
            raise signing.BadSignature
    except signing.BadSignature:
        session_id = secrets.token_urlsafe(16)
        token = signing.dumps(session_id, salt=_TRIAL_COOKIE_SALT, compress=True)
        new_token = True
    digest = hashlib.sha256(session_id.encode("utf-8")).hexdigest()
    cache_key = f"trial-session:{digest}"
    max_questions = int(getattr(settings, "TRIAL_ASK_MAX_PER_SESSION", 2))
    # Incremento atómico (DatabaseCache/LocMem): peticiones concurrentes de
    # la misma sesión no pueden colarse por una carrera get/add/incr.
    cache.add(cache_key, 0, timeout=86400)
    try:
        used = int(cache.incr(cache_key))
    except ValueError:
        cache.set(cache_key, 1, timeout=86400)
        used = 1
    if used > max_questions:
        response = Response(
            {"error": "trial_limit_reached"},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )
    else:
        try:
            provider = create_ai_provider()
        except AIProviderError:
            provider = None
        answer = retrieval.answer_question(
            data["question"],
            language=data.get("language"),
            provider=provider,
            user=None,
        )
        body = TrialAskResponseSerializer(
            {
                "status": answer.status.value,
                "pet_text": answer.pet_text,
                "language": answer.language,
                "ai_used": answer.ai_used,
                "concept_term": answer.concept_term,
                "learned_from_language": answer.learned_from_language,
                "ambiguous_term": answer.ambiguous_term,
                "candidate_count": answer.candidate_count,
                "trial_remaining": max(0, max_questions - used),
            }
        ).data
        response = Response(body)
    if new_token:
        response.set_cookie(
            "meli_trial",
            token,
            max_age=86400,
            httponly=True,
            samesite="Lax",
            secure=not settings.DEBUG,
        )
    return response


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
        return _pet_not_seeded_response()

    try:
        pet.personality
    except Personality.DoesNotExist:
        return _pet_not_seeded_response()

    state = services.compute_pet_state(pet)
    if state is None:
        return _pet_not_seeded_response()
    body = state.as_dict()
    body["trial_ask_enabled"] = bool(getattr(settings, "TRIAL_ASK_ENABLED", False))
    return Response(PetStateSerializer(body).data)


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
    return Response(ConversationSerializer(conversation).data, status=status.HTTP_201_CREATED)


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
    # S2b: sin `kind` el backend clasifica la intención; la verificación solo
    # bloquea la enseñanza global dentro del servicio (la memoria privada y
    # las preguntas funcionan con cuenta sin verificar). El `kind` legado
    # explícito mantiene la puerta estricta anterior.
    kind = data.get("kind")
    if kind == "teach" and request.user.email_verified_at is None:
        raise PermissionDenied("Verifica tu email para enseñar.")
    try:
        sent = conversation_service.send_message(
            request.user,
            conversation,
            kind=kind,
            content=data["content"],
            language=data["language"],
            idempotency_key=data["idempotency_key"],
            provider=provider,
        )
    except conversation_service.PetNotSeededError:
        return _pet_not_seeded_response()
    except conversation_service.ArchivedConversationError:
        return Response({"detail": "Conversación archivada."}, status=status.HTTP_409_CONFLICT)
    except conversation_service.OperationConflictError:
        return Response({"detail": "Conflicto de idempotencia."}, status=status.HTTP_409_CONFLICT)
    except conversation_service.OperationInProgressError:
        return Response({"detail": "Operación en curso."}, status=status.HTTP_409_CONFLICT)
    body = SendMessageResponseSerializer(
        {
            "conversation": sent.conversation,
            "user_message": sent.user_message,
            "assistant_message": sent.assistant_message,
            "replayed": sent.replayed,
            "intent": sent.intent,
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
    contribution_ids = list(
        conversation.messages.filter(origin_contribution__isnull=False).values_list(
            "origin_contribution_id", flat=True
        )
    )
    # Borra mensajes (cascada) y, con ellos, los recuerdos privados derivados
    # (source_message CASCADE). Las contribuciones que solo eran privadas
    # (sin claim_sources que las respalde) también se eliminan; las que
    # sostienen conocimiento colectivo se conservan.
    conversation.delete()
    if contribution_ids:
        Contribution.objects.filter(id__in=contribution_ids, claim_sources__isnull=True).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(
    operation_id="listMyMemories",
    tags=["me"],
    responses={200: UserMemorySerializer(many=True)},
)
@api_view(["GET"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([IsAuthenticated])
@throttle_classes([HistoryReadThrottle])
def my_memories_view(request):
    """Lo que Meli recuerda en privado de la cuenta autenticada (solo vigente)."""
    memories = UserMemory.objects.filter(owner=request.user, valid_to__isnull=True).order_by(
        "-updated_at"
    )
    return Response(UserMemorySerializer(memories, many=True).data)


@extend_schema(
    operation_id="deleteMyMemory",
    tags=["me"],
    responses={204: None},
)
@api_view(["DELETE"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([IsAuthenticated])
@throttle_classes([HistoryReadThrottle])
def delete_my_memory_view(request, pk):
    """Borra un recuerdo privado propio (todas sus versiones, por entidad+tipo)."""
    target = get_object_or_404(UserMemory.objects.filter(owner=request.user), pk=pk)
    UserMemory.objects.filter(
        owner=request.user,
        entity_key=target.entity_key,
        fact_type=target.fact_type,
    ).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(
    operation_id="carePet",
    tags=["pet"],
    request=CareRequestSerializer,
    responses={
        200: CareResponseSerializer,
        404: OpenApiTypes.OBJECT,
        503: PetNotSeededSerializer,
    },
)
@api_view(["POST"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([IsAuthenticated])
@throttle_classes([CareThrottle])
def care_view(request, action):
    """Acción de cuidado sin IA (feed/pet/play): energía, mood y afectividad."""
    if action not in services.CARE_ACTIONS:
        return Response({"detail": "Acción no válida."}, status=status.HTTP_404_NOT_FOUND)
    if services.get_pet() is None:
        return _pet_not_seeded_response()
    serializer = CareRequestSerializer(data=request.data or {})
    serializer.is_valid(raise_exception=True)
    try:
        _contribution, state = services.apply_care(
            action,
            user=request.user,
            language=serializer.validated_data.get("language") or "es",
        )
    except Personality.DoesNotExist:
        return _pet_not_seeded_response()
    body = CareResponseSerializer({"action": action, "pet": state.as_dict()}).data
    return Response(body)


@extend_schema(
    operation_id="getPetHistory",
    tags=["pet"],
    responses={200: PetHistoryEntrySerializer(many=True)},
)
@api_view(["GET"])
@permission_classes([AllowAny])
def pet_history_view(request):
    """Diario público: hitos y descubrimientos recientes desde `Memory`."""
    limit, offset = _pagination(request)
    entries = Memory.objects.order_by("-event_date", "-created_at")[offset : offset + limit]
    return Response(PetHistoryEntrySerializer(entries, many=True).data)


@extend_schema(
    operation_id="listConcepts",
    tags=["pet"],
    responses={200: ConceptListSerializer},
)
@api_view(["GET"])
@permission_classes([AllowAny])
def concepts_view(request):
    """Listado público paginado de conceptos aprendidos (accepted)."""
    limit, offset = _pagination(request)
    queryset = (
        Concept.objects.filter(validation_status="accepted")
        .prefetch_related("aliases")
        .order_by("created_at", "canonical_key")
    )
    count = queryset.count()
    page = queryset[offset : offset + limit]
    body = ConceptListSerializer(
        {
            "count": count,
            "limit": limit,
            "offset": offset,
            "results": page,
        }
    ).data
    return Response(body)


CONSTELLATION_MAX_STARS = 300
CONSTELLATION_CACHE_SECONDS = 300
# Idiomas para los que se cachea el cielo completo (una entrada por idioma,
# independiente de `limit`). Cualquier otra etiqueta BCP 47 válida se atiende
# sin tocar la caché: evita que valores arbitrarios de `lang` creen filas
# ilimitadas en DatabaseCache.
CONSTELLATION_CACHE_LANGUAGES = frozenset(
    {"es", "en", "fr", "de", "pt", "it", "ar", "bn", "hi", "id", "ja", "ru", "ur", "zh"}
)


def _constellation_star(concept, lang):
    """Concepto → estrella: término en el idioma pedido con degradado
    honesto de fallback (alias → descripción → clave canónica)."""
    term = None
    language = None
    if lang:
        # Con prefetch_related: sin consulta extra. Si hay varios alias en
        # el idioma, gana el último creado (el término más reciente).
        for alias in concept.aliases.all():
            if alias.language == lang:
                term = alias.term
                language = alias.language
    if not term:
        term = concept.description or concept.canonical_key
        language = concept.description_language if concept.description else None
    return {
        "id": concept.id,
        "term": term,
        "description": concept.description,
        "language": language,
        "confidence": concept.confidence,
        "created_at": concept.created_at,
    }


@extend_schema(
    operation_id="getConstellation",
    tags=["pet"],
    parameters=[
        OpenApiParameter(
            "lang",
            OpenApiTypes.STR,
            location=OpenApiParameter.QUERY,
            required=False,
            description="Idioma preferido para el término (alias); p. ej. «es».",
        ),
        OpenApiParameter(
            "limit",
            OpenApiTypes.INT,
            location=OpenApiParameter.QUERY,
            required=False,
            description="Máximo de estrellas devueltas (1–300; por defecto 300).",
        ),
    ],
    responses={200: ConstellationSerializer},
)
@api_view(["GET"])
@permission_classes([AllowAny])
@throttle_classes([ConstellationReadThrottle])
def constellation_view(request):
    """Cielo de la memoria colectiva (Sprint 5): cada concepto accepted es
    una estrella en el cielo de TODAS las personas, con su término en el
    idioma del visitante. Público y anónimo; cacheado 5 min por (lang,
    limit); sin ningún dato personal (AUD-09: jamás contribuciones)."""
    raw_lang = str(request.query_params.get("lang") or "").strip()
    lang = None
    if raw_lang:
        try:
            lang = canonicalize_language_tag(raw_lang)
        except ValueError:
            lang = None
        if lang and len(lang) > 16:
            lang = None
    try:
        limit = int(request.query_params.get("limit", CONSTELLATION_MAX_STARS))
    except (TypeError, ValueError):
        limit = CONSTELLATION_MAX_STARS
    limit = max(1, min(limit, CONSTELLATION_MAX_STARS))

    # Se cachea la lista completa (hasta 300 estrellas) por idioma y se
    # recorta `limit` por petición: una sola fila de caché por idioma.
    primary_lang = (lang or "").split("-")[0]
    cache_key = (
        f"constellation:v2:{lang or '-'}"
        if lang is None or primary_lang in CONSTELLATION_CACHE_LANGUAGES
        else None
    )
    payload = cache.get(cache_key) if cache_key else None
    if payload is None:
        queryset = (
            Concept.objects.filter(validation_status="accepted")
            .prefetch_related("aliases")
            .order_by("-created_at", "canonical_key")
        )
        count = queryset.count()
        payload = {
            "count": count,
            "lang": lang,
            "stars": [
                _constellation_star(concept, lang) for concept in queryset[:CONSTELLATION_MAX_STARS]
            ],
        }
        if cache_key:
            cache.set(cache_key, payload, CONSTELLATION_CACHE_SECONDS)
    body = ConstellationSerializer(
        {
            "count": payload["count"],
            "limit": limit,
            "lang": payload["lang"],
            "stars": payload["stars"][:limit],
        }
    ).data
    return Response(body)


# --- Voz autogestionada (spec §10.2): audio efímero, nunca persistido ------


def _voice_error_response(exc):
    return Response({"error": exc.code}, status=exc.status)


@extend_schema(
    operation_id="transcribeVoice",
    tags=["voice"],
    request=VoiceTranscribeRequestSerializer,
    responses={200: VoiceTranscribeResponseSerializer, 400: VoiceErrorSerializer},
)
@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([IsAuthenticated])
@throttle_classes([VoiceTranscribeThrottle])
def transcribe_voice_view(request):
    """Micrófono → texto editable. Exige cuenta; no guarda nada.

    La transcripción solo puede persistir si la persona la envía después
    por conversación, donde pasa por moderación como cualquier mensaje.
    """
    serializer = VoiceTranscribeRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    upload = serializer.validated_data["audio"]
    max_bytes = int(getattr(settings, "VOICE_MAX_AUDIO_BYTES", 2 * 1024 * 1024))
    if upload.size is not None and upload.size > max_bytes:
        return Response(
            {"error": "audio_too_large"}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
        )
    audio = upload.read()
    if len(audio) > max_bytes:
        return Response(
            {"error": "audio_too_large"}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
        )
    language = serializer.validated_data["language"].split("-")[0]
    try:
        provider = create_voice_provider()
        text = provider.transcribe(audio, language=language)
    except VoiceError as exc:
        return _voice_error_response(exc)
    body = VoiceTranscribeResponseSerializer({"text": text, "language": language}).data
    return Response(body)


@extend_schema(
    operation_id="synthesizeVoice",
    tags=["voice"],
    request=VoiceSynthesizeRequestSerializer,
    responses={
        200: OpenApiTypes.BINARY,
        400: VoiceErrorSerializer,
        503: VoiceErrorSerializer,
    },
)
@api_view(["POST"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([IsAuthenticated])
@throttle_classes([VoiceSynthesizeThrottle])
def synthesize_voice_view(request):
    """Texto → WAV efímero (sin caché ni persistencia). Exige cuenta."""
    serializer = VoiceSynthesizeRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    language = serializer.validated_data["language"].split("-")[0]
    try:
        provider = create_voice_provider()
        audio = provider.synthesize(
            serializer.validated_data["text"],
            language=language,
            preset=serializer.validated_data.get("preset"),
        )
    except VoiceError as exc:
        return _voice_error_response(exc)
    return HttpResponse(
        audio,
        content_type="audio/wav",
        headers={"Cache-Control": "no-store"},
    )


# --- Revisión staff (saneamiento): cola pending_review y retirada ----------
# Superficie interna y protegida (§14/P-09): solo `is_staff`, sesión propia
# con CSRF (CsrfEnforcingSessionAuthentication) y throttle por cuenta.
# Nunca pública ni alcanzable para cuentas normales.


def _pending_review_or_404(pk):
    return get_object_or_404(Contribution, id=pk, status="pending_review")


@extend_schema(
    operation_id="listPendingReviews",
    tags=["staff"],
    responses={200: PendingReviewListSerializer},
)
@api_view(["GET"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([IsAdminUser])
@throttle_classes([StaffReviewThrottle])
def pending_reviews_view(request):
    """Cola de revisión: aportaciones `pending_review` (más antiguas primero)."""
    limit, offset = _pagination(request)
    queryset = (
        Contribution.objects.filter(status="pending_review", contribution_type="teaching")
        .select_related("submitted_by")
        .order_by("created_at", "id")
    )
    count = queryset.count()
    page = queryset[offset : offset + limit]
    body = PendingReviewListSerializer(
        {"count": count, "limit": limit, "offset": offset, "results": page}
    ).data
    return Response(body)


@extend_schema(
    operation_id="rejectPendingReview",
    tags=["staff"],
    request=OpenApiTypes.NONE,
    responses={200: ReviewActionResponseSerializer, 404: NotFoundDetailSerializer},
)
@api_view(["POST"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([IsAdminUser])
@throttle_classes([StaffReviewThrottle])
def reject_pending_review_view(request, pk):
    """Rechaza una aportación en cola: no crea ni toca conocimiento."""
    contribution = _pending_review_or_404(pk)
    contribution.status = "rejected"
    contribution.save(update_fields=["status"])
    body = ReviewActionResponseSerializer(
        {"id": contribution.id, "status": contribution.status, "outcome": "rejected"}
    ).data
    return Response(body)


@extend_schema(
    operation_id="acceptPendingReview",
    tags=["staff"],
    request=OpenApiTypes.NONE,
    responses={
        200: ReviewActionResponseSerializer,
        404: NotFoundDetailSerializer,
        409: StaffErrorSerializer,
        503: TeachUnavailableSerializer,
    },
)
@api_view(["POST"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([IsAdminUser])
@throttle_classes([StaffReviewThrottle])
def accept_pending_review_view(request, pk):
    """Acepta reprocesando el texto original por el pipeline normal.

    Nunca escribe memoria a mano: `learning.teach_pet(force_reprocess=True)`
    vuelve a moderar/extraer/deduplicar. Si el reproceso sigue en revisión,
    la aportación original permanece en cola (y la fila duplicada que crea
    el reproceso se borra para no duplicar la cola); si el proveedor falla,
    503 sin cambios.
    """
    contribution = _pending_review_or_404(pk)
    if not contribution.original_text:
        return Response({"error": "missing_original_text"}, status=status.HTTP_409_CONFLICT)
    try:
        provider = create_ai_provider()
    except AIProviderError:
        provider = None
    language = contribution.language or "es"
    try:
        result = learning.teach_pet(
            contribution.original_text,
            language=language,
            provider=provider,
            submitted_by=contribution.submitted_by,
            force_reprocess=True,
        )
    except AIProviderError:
        return Response(
            {
                "error": "ai_unavailable",
                "pet_text": conversation_flow.unavailable_text(language),
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    if result.outcome is learning.TeachOutcome.PENDING_REVIEW:
        if result.contribution_id is not None and str(result.contribution_id) != str(
            contribution.id
        ):
            Contribution.objects.filter(id=result.contribution_id).delete()
        new_status = "pending_review"
    elif result.outcome is learning.TeachOutcome.REJECTED:
        new_status = "rejected"
    elif result.outcome is learning.TeachOutcome.DISPUTED:
        new_status = "disputed"
    else:  # accepted | duplicate: el pipeline ya corroboró/creó el claim
        new_status = "accepted"
    contribution.status = new_status
    contribution.save(update_fields=["status"])
    body = ReviewActionResponseSerializer(
        {
            "id": contribution.id,
            "status": new_status,
            "outcome": result.outcome.value,
            "concept_term": result.concept_term,
        }
    ).data
    return Response(body)


@extend_schema(
    operation_id="withdrawClaim",
    tags=["staff"],
    request=OpenApiTypes.NONE,
    responses={200: ClaimWithdrawResponseSerializer, 404: NotFoundDetailSerializer},
)
@api_view(["POST"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([IsAdminUser])
@throttle_classes([StaffReviewThrottle])
def withdraw_claim_view(request, pk):
    """Retira un claim aceptado/disputado: estado `rejected`, sin borrar historia."""
    claim = get_object_or_404(KnowledgeClaim, id=pk)
    claim.status = KnowledgeClaim.Status.REJECTED
    claim.epistemic_status = "retracted"
    claim.save(update_fields=["status", "epistemic_status", "updated_at"])
    body = ClaimWithdrawResponseSerializer(
        {
            "id": claim.id,
            "status": claim.status,
            "relation": claim.relation,
            "claim_type": claim.claim_type,
        }
    ).data
    return Response(body)


@extend_schema(
    operation_id="withdrawAccountContributions",
    tags=["staff"],
    request=OpenApiTypes.NONE,
    responses={
        200: AccountContributionsWithdrawResponseSerializer,
        404: NotFoundDetailSerializer,
    },
    description=(
        "Retira todas las aportaciones de una cuenta y recalcula los claims "
        "afectados (staff). Las aportaciones quedan en estado withdrawn; los "
        "claims sin fuentes activas pasan a rejected/retracted."
    ),
)
@api_view(["POST"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([IsAdminUser])
@throttle_classes([StaffReviewThrottle])
def withdraw_user_contributions_view(request, pk):
    """Retira todo lo aportado por una cuenta (anti-trolls/abuso, v0.7)."""
    user = get_object_or_404(get_user_model(), pk=pk)
    summary = retraction.withdraw_account_contributions(user)
    return Response(AccountContributionsWithdrawResponseSerializer(summary).data)
