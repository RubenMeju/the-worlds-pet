"""
API de cuentas (Sprints 1-2 de la Fase 3 multiusuario).

- `GET  /api/auth/csrf` instala la cookie CSRF y devuelve el token en el body.
- `POST /api/auth/register` — 202 genérico siempre (crea la cuenta sin
  verificar y envía el correo de verificación; si ya existía sin verificar,
  reemite respetando el cooldown; si estaba verificada, no envía nada).
- `POST /api/auth/login` — credencial inválida ⇒ 401 genérico; éxito ⇒
  sesión de Django rotada (`login()`), respuesta = perfil.
- `POST /api/auth/logout` — flush de sesión (204).
- `GET/PATCH /api/auth/me` — perfil propio e idioma de interfaz/contenido.
- `POST /api/auth/change-password` — exige la actual, valida la política,
  rota el hash de la sesión actual y revoca las demás.

Las vistas de escritura usan `CsrfEnforcingSessionAuthentication` (CSRF
también para anónimos en registro/login). La política global de DRF y los
permisos de teach/ask no cambian en este sprint.

Nota DRF: `SessionAuthentication` no define `authenticate_header`, así que
un anónimo en un endpoint `IsAuthenticated` recibe **403** (no 401).
"""

from django.contrib.auth import authenticate, get_user_model, update_session_auth_hash
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
    throttle_classes,
)
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from . import email_tokens
from .authentication import CsrfEnforcingSessionAuthentication
from .emails import send_password_reset_email, send_verification_email
from .models import EmailToken
from .serializers import (
    ChangePasswordSerializer,
    CsrfTokenSerializer,
    DeleteAccountSerializer,
    DetailSerializer,
    EmailOnlySerializer,
    LoginSerializer,
    MeSerializer,
    MeUpdateSerializer,
    RegisterSerializer,
    ResetConfirmSerializer,
    TokenSerializer,
)
from .sessions import revoke_all_sessions, revoke_other_sessions
from .throttling import (
    AuthenticatedUserThrottle,
    LoginThrottle,
    RegisterThrottle,
    ResendThrottle,
    ResetRequestThrottle,
    TokenConfirmThrottle,
)

User = get_user_model()
_REGISTER_202 = {"detail": "Registro recibido."}
_INVALID_CREDENTIALS = {"detail": "Credenciales no válidas."}


@extend_schema(
    operation_id="getCsrfToken",
    tags=["auth"],
    responses={200: CsrfTokenSerializer},
)
@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
@ensure_csrf_cookie
def csrf_view(request):
    """Instala la cookie `csrftoken` y la devuelve también en el body."""
    return Response({"csrf_token": get_token(request)})


@extend_schema(
    operation_id="registerAccount",
    tags=["auth"],
    request=RegisterSerializer,
    responses={202: DetailSerializer},
)
@api_view(["POST"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([AllowAny])
@throttle_classes([RegisterThrottle])
def register_view(request):
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    email = User.objects.normalize_email(data["email"])
    # Mismo 202 exista o no la cuenta (la validación de formato/política ya
    # ha ocurrido igual para ambos casos): no se revela el registro.
    existing = User.objects.filter(email=email).first()
    if existing is not None:
        if existing.email_verified_at is None:
            raw = email_tokens.issue_if_allowed(existing, EmailToken.Purpose.VERIFY)
            if raw:
                send_verification_email(existing, raw)
        return Response(_REGISTER_202, status=status.HTTP_202_ACCEPTED)
    user = User.objects.create_user(
        email,
        data["password"],
        ui_language=data.get("ui_language"),
        preferred_content_language=data.get("preferred_content_language"),
    )
    # El envío va fuera de la transacción que crea cuenta/token; si falla,
    # la cuenta queda sin verificar y cabe el reenvío (mismo 202).
    raw = email_tokens.issue(user, EmailToken.Purpose.VERIFY)
    send_verification_email(user, raw)
    return Response(_REGISTER_202, status=status.HTTP_202_ACCEPTED)


@extend_schema(
    operation_id="loginAccount",
    tags=["auth"],
    request=LoginSerializer,
    responses={200: MeSerializer, 401: DetailSerializer},
)
@api_view(["POST"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([AllowAny])
@throttle_classes([LoginThrottle])
def login_view(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    email = User.objects.normalize_email(data["email"])
    user = authenticate(request, email=email, password=data["password"])
    if user is None:
        return Response(_INVALID_CREDENTIALS, status=status.HTTP_401_UNAUTHORIZED)
    auth_login(request, user)  # rota la clave de sesión (anti-fijación)
    return Response(MeSerializer(user).data)


@extend_schema(
    operation_id="logoutAccount",
    tags=["auth"],
    request=OpenApiTypes.NONE,
    responses={204: None},
)
@api_view(["POST"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([IsAuthenticated])
def logout_view(request):
    auth_logout(request)
    return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(
    operation_id="resendVerification",
    tags=["auth"],
    request=EmailOnlySerializer,
    responses={202: DetailSerializer},
)
@api_view(["POST"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([AllowAny])
@throttle_classes([ResendThrottle])
def verify_resend_view(request):
    serializer = EmailOnlySerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    email = User.objects.normalize_email(serializer.validated_data["email"])
    user = User.objects.filter(email=email).first()
    if user is not None and user.email_verified_at is None:
        raw = email_tokens.issue_if_allowed(user, EmailToken.Purpose.VERIFY)
        if raw:
            send_verification_email(user, raw)
    return Response(_REGISTER_202, status=status.HTTP_202_ACCEPTED)


@extend_schema(
    operation_id="confirmVerification",
    tags=["auth"],
    request=TokenSerializer,
    responses={200: DetailSerializer, 400: DetailSerializer},
)
@api_view(["POST"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([AllowAny])
@throttle_classes([TokenConfirmThrottle])
def verify_confirm_view(request):
    serializer = TokenSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        email_tokens.mark_verified_with_token(serializer.validated_data["token"])
    except email_tokens.InvalidTokenError:
        return Response(
            {"detail": "Token no válido o caducado."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return Response({"detail": "Email verificado."})


@extend_schema(
    operation_id="requestPasswordReset",
    tags=["auth"],
    request=EmailOnlySerializer,
    responses={202: DetailSerializer},
)
@api_view(["POST"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([AllowAny])
@throttle_classes([ResetRequestThrottle])
def password_reset_request_view(request):
    serializer = EmailOnlySerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    email = User.objects.normalize_email(serializer.validated_data["email"])
    user = User.objects.filter(email=email).first()
    if user is not None:
        raw = email_tokens.issue_if_allowed(user, EmailToken.Purpose.RESET)
        if raw:
            send_password_reset_email(user, raw)
    return Response(
        {"detail": "Si la cuenta existe, recibirás un correo."},
        status=status.HTTP_202_ACCEPTED,
    )


@extend_schema(
    operation_id="confirmPasswordReset",
    tags=["auth"],
    request=ResetConfirmSerializer,
    responses={200: DetailSerializer, 400: DetailSerializer},
)
@api_view(["POST"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([AllowAny])
@throttle_classes([TokenConfirmThrottle])
def password_reset_confirm_view(request):
    serializer = ResetConfirmSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    # Sin consumir: si la contraseña es débil, el token sigue siendo usable.
    user = email_tokens.peek_user(data["token"], EmailToken.Purpose.RESET)
    if user is None:
        return Response(
            {"detail": "Token no válido o caducado."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    try:
        validate_password(data["new_password"], user=user)
    except DjangoValidationError as exc:
        return Response(
            {"new_password": list(exc.messages)},
            status=status.HTTP_400_BAD_REQUEST,
        )
    try:
        email_tokens.reset_password_with_token(data["token"], data["new_password"])
    except email_tokens.InvalidTokenError:
        return Response(
            {"detail": "Token no válido o caducado."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    # El reset NO verifica el email (acción independiente).
    return Response({"detail": "Contraseña actualizada."})


@extend_schema(
    operation_id="getMe",
    tags=["auth"],
    methods=["GET"],
    responses={200: MeSerializer},
)
@extend_schema(
    operation_id="updateMe",
    tags=["auth"],
    methods=["PATCH"],
    request=MeUpdateSerializer,
    responses={200: MeSerializer},
)
@api_view(["GET", "PATCH"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([IsAuthenticated])
def me_view(request):
    if request.method == "PATCH":
        serializer = MeUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updates = serializer.validated_data
        for field in (
            "ui_language",
            "preferred_content_language",
            "initiative_level",
            "voice_output_enabled",
        ):
            if field in updates:
                setattr(request.user, field, updates[field])
        if updates:
            request.user.save(update_fields=list(updates))
    return Response(MeSerializer(request.user).data)


@extend_schema(
    operation_id="changePassword",
    tags=["auth"],
    request=ChangePasswordSerializer,
    responses={204: None},
)
@api_view(["POST"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([IsAuthenticated])
@throttle_classes([AuthenticatedUserThrottle])
def change_password_view(request):
    serializer = ChangePasswordSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    if not request.user.check_password(data["current_password"]):
        return Response(
            {"current_password": ["La contraseña actual no es correcta."]},
            status=status.HTTP_400_BAD_REQUEST,
        )
    try:
        validate_password(data["new_password"], user=request.user)
    except DjangoValidationError as exc:
        return Response(
            {"new_password": list(exc.messages)},
            status=status.HTTP_400_BAD_REQUEST,
        )
    request.user.set_password(data["new_password"])
    request.user.save(update_fields=["password"])
    update_session_auth_hash(request, request.user)
    revoke_other_sessions(request.user, request.session.session_key)
    return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(
    operation_id="deleteAccount",
    tags=["auth"],
    request=DeleteAccountSerializer,
    responses={204: None, 400: DetailSerializer},
)
@api_view(["POST"])
@authentication_classes([CsrfEnforcingSessionAuthentication])
@permission_classes([IsAuthenticated])
@throttle_classes([AuthenticatedUserThrottle])
def delete_account_view(request):
    """Baja de cuenta (S2a): borra lo privado y anonimiza la procedencia.

    - Confirma la contraseña actual.
    - Borra conversaciones/mensajes/operaciones, memorias privadas, tokens y
      la propia cuenta (cascadas); revoca todas las sesiones.
    - `Contribution.submitted_by` es SET_NULL: las aportaciones globales
      conservan el conocimiento aceptado sin autoría.
    """
    serializer = DeleteAccountSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = request.user
    if not user.check_password(serializer.validated_data["password"]):
        return Response(
            {"password": ["La contraseña actual no es correcta."]},
            status=status.HTTP_400_BAD_REQUEST,
        )
    from worldpet.models import Contribution

    private_contribution_ids = list(
        Contribution.objects.filter(submitted_by=user, claim_sources__isnull=True).values_list(
            "id", flat=True
        )
    )
    with transaction.atomic():
        revoke_all_sessions(user)
        user.delete()
        # Baja de cuenta: lo privado se borra; las contribuciones que
        # sostienen conocimiento colectivo quedan anonimizadas (SET_NULL).
        if private_contribution_ids:
            Contribution.objects.filter(
                id__in=private_contribution_ids, claim_sources__isnull=True
            ).delete()
    request.session.flush()
    return Response(status=status.HTTP_204_NO_CONTENT)
