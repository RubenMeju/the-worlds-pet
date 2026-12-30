from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"

    def ready(self):
        # Registra la extensión OpenAPI de la autenticación CSRF-aware
        # (la clase se registra al definirse; hay que importarla).
        from . import openapi  # noqa: F401
