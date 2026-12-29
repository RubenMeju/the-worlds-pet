"""
Settings de Django (PROJECT_SPEC.md §14).

Toda la configuración viene de variables de entorno. En desarrollo se carga,
si existe, el `.env` de la raíz del repo **sin sobrescribir** el entorno real
del proceso (en producción manda el entorno del contenedor/servidor).
"""

import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_local_env_file() -> None:
    for parent in [BASE_DIR, *BASE_DIR.parents]:
        candidate = parent / ".env"
        if not candidate.is_file():
            continue
        for line in candidate.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue
            key, _, value = stripped.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
        return


_load_local_env_file()


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_list(name: str, default: str = "") -> list[str]:
    raw = os.environ.get(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


DEBUG = _env_bool("DEBUG", default=False)

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "").strip()
if not SECRET_KEY:
    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY es obligatoria siempre (también en desarrollo). "
        "Genera una con `openssl rand -hex 32` y configúrala en el entorno "
        "del backend (por ejemplo, en el .env local, nunca versionado)."
    )

ALLOWED_HOSTS = _env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,testserver")

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "corsheaders",
    "rest_framework",
    "drf_spectacular",
    "worldpet",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

_database_url = os.environ.get("DATABASE_URL", "")
if not _database_url:
    raise ImproperlyConfigured(
        "DATABASE_URL es obligatoria (PostgreSQL). Copia .env.example como .env."
    )
DATABASES = {
    "default": {
        **dj_database_url.parse(_database_url, conn_max_age=600),
        "TEST": {"NAME": "worlds_pet_test"},
    }
}

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

CORS_ALLOWED_ORIGINS = _env_list("WEB_ORIGIN", "http://localhost:5173")
CSRF_TRUSTED_ORIGINS = _env_list("DJANGO_CSRF_TRUSTED_ORIGINS")

REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    # Fase 1 sin autenticación: las vistas públicas lo declaran explícitamente.
    "DEFAULT_AUTHENTICATION_CLASSES": [],
}

SPECTACULAR_SETTINGS = {
    "TITLE": "THE WORLD'S PET API",
    "DESCRIPTION": "API REST del backend Django (PROJECT_SPEC.md v0.5).",
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

# --- IA (PROJECT_SPEC.md §10) -------------------------------------------------
AI_PROVIDER = os.environ.get("AI_PROVIDER", "mock").strip().lower()
AI_TIMEOUT_MS = int(os.environ.get("AI_TIMEOUT_MS", "20000"))
OPENCODE_API_KEY = os.environ.get("OPENCODE_API_KEY", "")
OPENCODE_BASE_URL = os.environ.get(
    "OPENCODE_BASE_URL", "https://opencode.ai/inference/go"
)
OPENCODE_MODEL_EXTRACTION = os.environ.get("OPENCODE_MODEL_EXTRACTION", "")
OPENCODE_MODEL_CONVERSATION = os.environ.get("OPENCODE_MODEL_CONVERSATION", "")

if AI_PROVIDER == "opencode-go" and not OPENCODE_API_KEY:
    raise ImproperlyConfigured(
        "AI_PROVIDER=opencode-go requiere OPENCODE_API_KEY en el entorno del backend."
    )
