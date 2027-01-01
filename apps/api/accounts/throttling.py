"""Throttles de auth por (email, IP) o por cuenta autenticada.

El email entra en la clave solo hasheado. En desarrollo/tests la caché es
LocMem (monoproceso); fuera de DEBUG se usa DatabaseCache (PostgreSQL, tabla
creada con `manage.py createcachetable`) para que los límites se compartan
entre los workers de Gunicorn (S0). Alternativa por entorno: CACHE_BACKEND.
"""

import hashlib
import ipaddress

from django.conf import settings
from rest_framework.throttling import SimpleRateThrottle


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _client_ip(request) -> str:
    """IP del cliente, consciente del proxy inverso de confianza.

    En producción detrás de Caddy, ``REMOTE_ADDR`` es la IP del proxy para
    todas las peticiones. Con ``TRUST_PROXY_IP_HEADER`` configurado (p. ej.
    ``X-Real-IP``), Caddy sobrescribe esa cabecera con la IP real del
    cliente y aquí se lee; se valida como IP única para no aceptar listas
    ni valores inyectados. Sin la variable se usa ``REMOTE_ADDR`` directo
    (desarrollo/tests sin proxy).
    """
    header = str(getattr(settings, "TRUST_PROXY_IP_HEADER", "") or "").strip()
    if header:
        meta_key = "HTTP_" + header.upper().replace("-", "_")
        candidate = str(request.META.get(meta_key, "") or "").strip()
        if candidate:
            try:
                return str(ipaddress.ip_address(candidate))
            except ValueError:
                pass
    return request.META.get("REMOTE_ADDR", "") or ""


class _EmailIPThrottle(SimpleRateThrottle):
    scope = None

    def get_cache_key(self, request, view=None):
        data = getattr(request, "data", None) or {}
        email = str(data.get("email") or "").strip().lower()
        source = f"{email}|{_client_ip(request)}" if email else _client_ip(request)
        return self.cache_format % {"scope": self.scope, "ident": _digest(source)}


class RegisterThrottle(_EmailIPThrottle):
    scope = "auth_register"


class LoginThrottle(_EmailIPThrottle):
    scope = "auth_login"


class ResendThrottle(_EmailIPThrottle):
    scope = "auth_resend"


class ResetRequestThrottle(_EmailIPThrottle):
    scope = "auth_reset_request"


class TokenConfirmThrottle(SimpleRateThrottle):
    """Confirmaciones: límite por IP (el token ya es un secreto de 32 bytes)."""

    scope = "auth_token_confirm"

    def get_cache_key(self, request, view=None):
        ident = _digest(_client_ip(request))
        return self.cache_format % {"scope": self.scope, "ident": ident}


class ConstellationReadThrottle(SimpleRateThrottle):
    """Cielo de la memoria (Sprint 5): público y anónimo, límite por IP.

    El cuerpo se cachea 5 minutos por (lang, limit), así que 60/min solo
    existe para cortar abuso manifiesto, no para limitar visitas."""

    scope = "constellation_read"

    def get_cache_key(self, request, view=None):
        ident = _digest(_client_ip(request))
        return self.cache_format % {"scope": self.scope, "ident": ident}


class TrialAskThrottle(SimpleRateThrottle):
    """Prueba sin cuenta (v0.7): límite por IP; el límite por sesión se
    controla además con cookie opaca y caché en la vista."""

    scope = "trial_ask"

    def get_cache_key(self, request, view=None):
        ident = _digest(_client_ip(request))
        return self.cache_format % {"scope": self.scope, "ident": ident}


class PetUserThrottle(SimpleRateThrottle):
    """Base por cuenta: clave = hash del id de usuario (nunca el email)."""

    scope = None

    def get_cache_key(self, request, view=None):
        user = getattr(request, "user", None)
        ident = str(user.pk) if user is not None and user.is_authenticated else _client_ip(request)
        return self.cache_format % {"scope": self.scope, "ident": _digest(ident)}


class ConversationCreateThrottle(PetUserThrottle):
    scope = "conv_create"


class AskThrottle(PetUserThrottle):
    scope = "pet_ask"


class TeachThrottle(PetUserThrottle):
    scope = "pet_teach"


class CareThrottle(PetUserThrottle):
    scope = "pet_care"


class VoiceTranscribeThrottle(PetUserThrottle):
    scope = "voice_transcribe"


class VoiceSynthesizeThrottle(PetUserThrottle):
    scope = "voice_synthesize"


class StaffReviewThrottle(PetUserThrottle):
    """Revisión staff (cola pending_review/retirada): por cuenta staff.

    El «aceptar» reprocesa con el proveedor, así que el scope acota también
    ese coste aunque la lista sea solo de lectura."""

    scope = "staff_review"


class HistoryReadThrottle(PetUserThrottle):
    scope = "history_read"


class MessageSendThrottle(PetUserThrottle):
    """Scope según `kind` del payload (ask/teach), clave por cuenta."""

    scope = "pet_ask"  # inicial válido; allow_request lo ajusta por kind

    def allow_request(self, request, view):
        data = getattr(request, "data", None) or {}
        kind = str(data.get("kind") or "ask")
        self.scope = "pet_teach" if kind == "teach" else "pet_ask"
        from django.conf import settings as dj_settings

        rate = dj_settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"][self.scope]
        self.rate = rate
        self.num_requests, self.duration = self.parse_rate(rate)
        return super().allow_request(request, view)


class CollectionThrottle(PetUserThrottle):
    """GET lista (lectura) vs POST crea (escritura), por método."""

    scope = "history_read"  # inicial válido; allow_request lo ajusta por método

    def allow_request(self, request, view):
        self.scope = "conv_create" if request.method == "POST" else "history_read"
        from django.conf import settings as dj_settings

        rate = dj_settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"][self.scope]
        self.rate = rate
        self.num_requests, self.duration = self.parse_rate(rate)
        return super().allow_request(request, view)


class MessagesThrottle(PetUserThrottle):
    """GET mensajes (lectura) vs POST enviar (ask/teach por `kind`)."""

    scope = "history_read"  # inicial válido; allow_request lo ajusta

    def allow_request(self, request, view):
        if request.method == "GET":
            self.scope = "history_read"
        else:
            data = getattr(request, "data", None) or {}
            kind = str(data.get("kind") or "ask")
            self.scope = "pet_teach" if kind == "teach" else "pet_ask"
        from django.conf import settings as dj_settings

        rate = dj_settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"][self.scope]
        self.rate = rate
        self.num_requests, self.duration = self.parse_rate(rate)
        return super().allow_request(request, view)


class AuthenticatedUserThrottle(SimpleRateThrottle):
    scope = "auth_authenticated"

    def get_cache_key(self, request, view=None):
        user = getattr(request, "user", None)
        ident = str(user.pk) if user is not None and user.is_authenticated else _client_ip(request)
        return self.cache_format % {"scope": self.scope, "ident": _digest(ident)}
