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
_parsed_db = dj_database_url.parse(_database_url, conn_max_age=600)
DATABASES = {
    "default": {
        **_parsed_db,
        # AUD-03: la BD de tests se deriva de DATABASE_URL (antes era un nombre
        # fijo que podía colisionar con una BD ajena en un servidor compartido).
        "TEST": {"NAME": f"{_parsed_db.get('NAME') or 'worlds_pet'}_test"},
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


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ImproperlyConfigured(f"{name} debe ser un entero válido.")
    if value < 0:
        raise ImproperlyConfigured(f"{name} no puede ser negativo.")
    return value


def _env_float_or_none(name: str) -> float | None:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return None
    try:
        value = float(raw)
    except ValueError:
        raise ImproperlyConfigured(f"{name} debe ser un número válido.")
    if value < 0:
        raise ImproperlyConfigured(f"{name} no puede ser negativo.")
    return value


# Límite de longitud de la pregunta en POST /api/ask (caracteres Unicode).
ASK_QUESTION_MAX_LENGTH = _env_int("ASK_QUESTION_MAX_LENGTH", 500)

# Enseñanza (POST /api/interactions/teach). Valores provisionales
# configurables (P-07): confianza inicial de un claim aceptado y umbral
# mínimo de la pista de confianza del modelo para procesar sin revisión.
TEACH_TEXT_MAX_LENGTH = _env_int("TEACH_TEXT_MAX_LENGTH", 1000)
TEACH_INITIAL_CONFIDENCE = _env_float_or_none("TEACH_INITIAL_CONFIDENCE")
if TEACH_INITIAL_CONFIDENCE is None:
    TEACH_INITIAL_CONFIDENCE = 0.55
TEACH_MIN_CONFIDENCE_HINT = _env_float_or_none("TEACH_MIN_CONFIDENCE_HINT")
if TEACH_MIN_CONFIDENCE_HINT is None:
    TEACH_MIN_CONFIDENCE_HINT = 0.3
if not (0 <= TEACH_INITIAL_CONFIDENCE <= 1 and 0 <= TEACH_MIN_CONFIDENCE_HINT <= 1):
    raise ImproperlyConfigured(
        "Los valores TEACH_* de confianza deben estar en [0, 1]."
    )

AI_PROVIDER = os.environ.get("AI_PROVIDER", "mock").strip().lower()
AI_TIMEOUT_MS = _env_int("AI_TIMEOUT_MS", 20_000)
# 0 = sin límite explícito (lo fija el proveedor). Ver ai_usage.py.
AI_MAX_OUTPUT_TOKENS = _env_int("AI_MAX_OUTPUT_TOKENS", 0)
# Precios opcionales para estimar coste en AiInvocation; sin ellos el coste
# queda "unknown" (nunca se inventa). USD por 1M tokens.
AI_PRICE_INPUT_PER_1M = _env_float_or_none("AI_PRICE_INPUT_PER_1M")
AI_PRICE_OUTPUT_PER_1M = _env_float_or_none("AI_PRICE_OUTPUT_PER_1M")

OPENCODE_API_KEY = os.environ.get("OPENCODE_API_KEY", "")
OPENCODE_BASE_URL = os.environ.get(
    "OPENCODE_BASE_URL", "https://opencode.ai/inference/go/openai/v1"
)
OPENCODE_MODEL_EXTRACTION = os.environ.get("OPENCODE_MODEL_EXTRACTION", "")
OPENCODE_MODEL_CONVERSATION = os.environ.get("OPENCODE_MODEL_CONVERSATION", "")
# Formato recomendado por el metadata de Go para muse-ember-1.1: responses.
OPENCODE_API_FORMAT = os.environ.get("OPENCODE_API_FORMAT", "responses").strip().lower()
if OPENCODE_API_FORMAT not in {"responses", "chat_completions"}:
    raise ImproperlyConfigured(
        "OPENCODE_API_FORMAT debe ser 'responses' o 'chat_completions'."
    )
# Header x-opencode-session para sesiones de evaluación (opcional, sin PII).
OPENCODE_SESSION_ID = os.environ.get("OPENCODE_SESSION_ID", "").strip()

# Proveedor genérico OpenAI-compatible (API oficial programática, p. ej. la
# API directa de un proveedor): mismo contrato, otra configuración.
AI_API_KEY = os.environ.get("AI_API_KEY", "")
AI_BASE_URL = os.environ.get("AI_BASE_URL", "https://api.openai.com/v1")
AI_MODEL_EXTRACTION = os.environ.get("AI_MODEL_EXTRACTION", "")
AI_MODEL_CONVERSATION = os.environ.get("AI_MODEL_CONVERSATION", "")

if AI_PROVIDER == "opencode-go" and not OPENCODE_API_KEY:
    raise ImproperlyConfigured(
        "AI_PROVIDER=opencode-go requiere OPENCODE_API_KEY en el entorno del backend."
    )
if AI_PROVIDER == "openai-compatible" and not AI_API_KEY:
    raise ImproperlyConfigured(
        "AI_PROVIDER=openai-compatible requiere AI_API_KEY en el entorno del backend."
    )
