from drf_spectacular.extensions import OpenApiAuthenticationExtension

from .authentication import CsrfEnforcingSessionAuthentication


class DjangoSessionCsrfAuthExtension(OpenApiAuthenticationExtension):
    """Registra la subclase CSRF-aware como autenticación por cookie."""

    target_class = CsrfEnforcingSessionAuthentication
    name = "djangoSessionAuth"

    def get_security_definition(self, auto_schema):
        return {"type": "apiKey", "in": "cookie", "name": "sessionid"}
