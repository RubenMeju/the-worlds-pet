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
    # accounts antes que auth: el modelo de usuario personalizado es el
    # AUTH_USER_MODEL; el grafo resuelve sus M2M (PermissionsMixin) contra
    # las migraciones de auth vía dependencia swappable, sin ciclo.
    "accounts",
    "django.contrib.auth",
    "django.contrib.sessions",
    "corsheaders",
    "rest_framework",
    "drf_spectacular",
    "worldpet",
]

# Sprint 1 (Fase 3 multiusuario): usuario por email, introducido antes de la
# primera FK a usuario del proyecto (auth_user estaba vacío).
AUTH_USER_MODEL = "accounts.User"

# Sprint 2: política de contraseñas (validación en registro y cambio).
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
        "OPTIONS": {"user_attributes": ("email",)},
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 10},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # AUD-02: cabecera anti-clickjacking (el frontend no se incrusta en iframes).
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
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

# Guarda de entorno e2e (Sprint 5): con WORLDS_PET_RUNTIME=e2e la BD debe
# ser la aislada *_e2e; jamás la de desarrollo ni la de tests de pytest.
if os.environ.get("WORLDS_PET_RUNTIME", "").strip().lower() == "e2e":
    _db_name = (_parsed_db.get("NAME") or "").strip()
    if not (_db_name.startswith("worlds_pet_e2e") and _db_name != "worlds_pet"):
        raise ImproperlyConfigured(
            "WORLDS_PET_RUNTIME=e2e exige una base *_e2e (p. ej. worlds_pet_e2e)."
        )

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

CORS_ALLOWED_ORIGINS = _env_list("WEB_ORIGIN", "http://localhost:5173,http://127.0.0.1:5173")
CSRF_TRUSTED_ORIGINS = _env_list("DJANGO_CSRF_TRUSTED_ORIGINS")

# Sesiones persistidas en BD (Sprint 1): la cookie solo lleva el ID de sesión;
# sobreviven al reinicio del backend mientras se conserve BD y SECRET_KEY.
SESSION_ENGINE = "django.contrib.sessions.backends.db"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAME_SITE = "Lax"
SESSION_COOKIE_SECURE = _env_bool("SESSION_COOKIE_SECURE", default=not DEBUG)
SESSION_COOKIE_AGE = 60 * 60 * 24 * 14
# La cookie CSRF no es httpOnly: el frontend la lee para el double-submit
# (patrón del Sprint 2). La de sesión sí es httpOnly (arriba).
CSRF_COOKIE_SAME_SITE = "Lax"
CSRF_COOKIE_SECURE = _env_bool("CSRF_COOKIE_SECURE", default=not DEBUG)
CSRF_COOKIE_HTTPONLY = False

# --- Endurecimiento AUD-02 -----------------------------------------------------
# Fuera de DEBUG (producción tras Caddy): redirección HTTPS, HSTS y detección
# del esquema real mediante la cabecera que añade el proxy inverso. En
# desarrollo (DEBUG=true) se mantiene HTTP local y HSTS a 0.
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "no-referrer"
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = _env_bool("SECURE_SSL_REDIRECT", default=not DEBUG)
SECURE_HSTS_SECONDS = _env_int("SECURE_HSTS_SECONDS", 3600 if not DEBUG else 0)
SECURE_HSTS_INCLUDE_SUBDOMAINS = _env_bool("SECURE_HSTS_INCLUDE_SUBDOMAINS", default=not DEBUG)
# La lista de preload de los navegadores exige max-age >= 1 año; activarla
# con un HSTS corto no surte efecto y es difícil de revertir, así que el
# defecto es false y se valida la coherencia.
SECURE_HSTS_PRELOAD = _env_bool("SECURE_HSTS_PRELOAD", default=False)
if SECURE_HSTS_PRELOAD and SECURE_HSTS_SECONDS < 31_536_000:
    raise ImproperlyConfigured(
        "SECURE_HSTS_PRELOAD=true exige SECURE_HSTS_SECONDS >= 31536000 (1 año)."
    )
X_FRAME_OPTIONS = "DENY"

# Caché compartida entre procesos (throttles): en producción usa la tabla de
# PostgreSQL (crear con `manage.py createcachetable`), no LocMem por proceso
# (2 workers de Gunicorn dividirían los límites). En desarrollo y tests,
# LocMem para no requerir la tabla. Alternativa por entorno: CACHE_BACKEND /
# CACHE_LOCATION.
CACHE_LOCATION = os.environ.get("CACHE_LOCATION", "").strip()
CACHES = {
    "default": {
        "BACKEND": os.environ.get("CACHE_BACKEND", "").strip()
        or (
            "django.core.cache.backends.locmem.LocMemCache"
            if DEBUG
            else "django.core.cache.backends.db.DatabaseCache"
        ),
        "LOCATION": CACHE_LOCATION or ("worlds_pet_cache" if not DEBUG else "worlds-pet-dev"),
    }
}

REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    # Sin autenticación por defecto: cada vista declara explícitamente su
    # autenticación (p. ej. CsrfEnforcingSessionAuthentication) y permisos;
    # los GET públicos no imponen sesión.
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    # Tasas por scope para las vistas con throttle explícito (auth,
    # conversación, teach/ask legadas, cuidados, constelación).
    "DEFAULT_THROTTLE_RATES": {
        "auth_register": "5/day",
        "auth_login": "10/min",
        "auth_authenticated": "10/min",
        "auth_resend": "5/day",
        "auth_reset_request": "5/day",
        "auth_token_confirm": "10/min",
        # Sprint 5: conversación/ask/teach/history por cuenta (valores
        # iniciales configurables; la caché compartida entre procesos está en
        # CACHES, arriba).
        "conv_create": "30/day",
        "pet_ask": "30/min",
        "pet_teach": "10/min",
        "history_read": "120/min",
        "pet_care": "60/min",
        # Sprint 5 (constelación): cielo público por IP; el cuerpo además
        # va cacheado 5 min, así que este límite solo corta abuso.
        "constellation_read": "60/min",
        # Revisión staff (saneamiento): la cola solo la toca personal
        # autorizado; el límite por cuenta acota el reproceso con IA.
        "staff_review": "30/min",
        # Voz autogestionada: el STT es lo caro en CPU (un motor, de uno en
        # uno); la síntesis es barata pero también pasa por el mismo motor.
        "voice_transcribe": "20/min",
        "voice_synthesize": "40/min",
        # Prueba limitada sin cuenta (v0.7, apagada por defecto): por IP.
        "trial_ask": "10/day",
    },
}

# Beta cerrada (v0.7): preguntas de prueba sin cuenta. Apagado por defecto;
# no guarda texto ni memoria; solo lee memoria global. Límite por sesión
# (cookie opaca) y por IP (throttle `trial_ask`).
TRIAL_ASK_ENABLED = _env_bool("TRIAL_ASK_ENABLED", default=False)
TRIAL_ASK_MAX_PER_SESSION = _env_int("TRIAL_ASK_MAX_PER_SESSION", 2)
if TRIAL_ASK_MAX_PER_SESSION < 1:
    raise ImproperlyConfigured("TRIAL_ASK_MAX_PER_SESSION debe ser >= 1.")

# CORS con credenciales solo a orígenes explícitos (WEB_ORIGIN, arriba):
# nunca comodín, porque las vistas de auth usan cookie de sesión.
CORS_ALLOW_CREDENTIALS = True

# Cabecera del proxy inverso de confianza con la IP real del cliente para los
# throttles por IP. Vacío = usar REMOTE_ADDR directamente (desarrollo/tests).
# En producción tras Caddy se configura `X-Real-IP` y Caddy la sobrescribe
# con {remote_host}; no se confía en X-Forwarded-For enviado por el cliente.
TRUST_PROXY_IP_HEADER = os.environ.get("TRUST_PROXY_IP_HEADER", "").strip()

SPECTACULAR_SETTINGS = {
    "TITLE": "THE WORLD'S PET API",
    "DESCRIPTION": "API REST del backend Django (PROJECT_SPEC.md v0.6).",
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

# --- IA (PROJECT_SPEC.md §10) -------------------------------------------------

# --- Email (Sprint 4): verificación y recuperación ---------------------------
# Desarrollo: console (0 USD, nada sale de la máquina). Tests: locmem.
# Producción: SMTP configurado por entorno; console está prohibido fuera de
# DEBUG para que un enlace con token nunca se imprima en logs de producción.
EMAIL_BACKEND = os.environ.get("EMAIL_BACKEND", "").strip() or (
    "django.core.mail.backends.console.EmailBackend"
    if DEBUG
    else "django.core.mail.backends.smtp.EmailBackend"
)
if not DEBUG and EMAIL_BACKEND.endswith("console.EmailBackend"):
    raise ImproperlyConfigured("El backend de email console no está permitido fuera de DEBUG.")
EMAIL_HOST = os.environ.get("EMAIL_HOST", "localhost").strip()
EMAIL_PORT = _env_int("EMAIL_PORT", 587)
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "").strip()
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = _env_bool("EMAIL_USE_TLS", default=not DEBUG)
EMAIL_USE_SSL = _env_bool("EMAIL_USE_SSL", default=False)
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "").strip() or (
    "no-reply@localhost" if DEBUG else ""
)
if EMAIL_BACKEND == "django.core.mail.backends.smtp.EmailBackend":
    if not EMAIL_HOST or not DEFAULT_FROM_EMAIL:
        raise ImproperlyConfigured("Con EMAIL_BACKEND=smtp faltan EMAIL_HOST o DEFAULT_FROM_EMAIL.")
    if bool(EMAIL_HOST_USER) != bool(EMAIL_HOST_PASSWORD):
        raise ImproperlyConfigured("EMAIL_HOST_USER y EMAIL_HOST_PASSWORD deben ir juntos.")
FRONTEND_BASE_URL = os.environ.get("FRONTEND_BASE_URL", "").strip().rstrip("/") or (
    CORS_ALLOWED_ORIGINS[0] if CORS_ALLOWED_ORIGINS else "http://127.0.0.1:5173"
)
EMAIL_VERIFY_TTL_HOURS = _env_int("EMAIL_VERIFY_TTL_HOURS", 24)
PASSWORD_RESET_TTL_HOURS = _env_int("PASSWORD_RESET_TTL_HOURS", 1)
EMAIL_TOKEN_RESEND_COOLDOWN_SECONDS = _env_int("EMAIL_TOKEN_RESEND_COOLDOWN_SECONDS", 60)
if EMAIL_VERIFY_TTL_HOURS <= 0 or PASSWORD_RESET_TTL_HOURS <= 0:
    raise ImproperlyConfigured("Los TTL de tokens de email deben ser > 0.")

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
    raise ImproperlyConfigured("Los valores TEACH_* de confianza deben estar en [0, 1].")

# Curiosidad (S3, §8.1). Topes iniciales provisionales (P-15): cooldown en
# intercambios de la conversación, tope diario por cuenta y caducidad de la
# pregunta pendiente. La preferencia por cuenta (`initiative_level`) los modula.
CURIOSITY_COOLDOWN_EXCHANGES = _env_int("CURIOSITY_COOLDOWN_EXCHANGES", 3)
CURIOSITY_DAILY_LIMIT = _env_int("CURIOSITY_DAILY_LIMIT", 8)
CURIOSITY_TTL_MINUTES = _env_int("CURIOSITY_TTL_MINUTES", 120)
if CURIOSITY_COOLDOWN_EXCHANGES < 0 or CURIOSITY_DAILY_LIMIT < 1 or CURIOSITY_TTL_MINUTES < 1:
    raise ImproperlyConfigured("Los valores CURIOSITY_* deben ser positivos.")

# Vida/cuidado (S4, §9/§11). Decaimiento perezoso al leer (sin cron): la
# energía baja con las horas desde el último cuidado y el mood se deriva.
CARE_ENERGY_DECAY_PER_HOUR = _env_float_or_none("CARE_ENERGY_DECAY_PER_HOUR")
if CARE_ENERGY_DECAY_PER_HOUR is None:
    CARE_ENERGY_DECAY_PER_HOUR = 3.0
CARE_SLEEP_AFTER_HOURS = _env_float_or_none("CARE_SLEEP_AFTER_HOURS")
if CARE_SLEEP_AFTER_HOURS is None:
    CARE_SLEEP_AFTER_HOURS = 8.0
CARE_HAPPY_MINUTES = _env_int("CARE_HAPPY_MINUTES", 45)
if CARE_ENERGY_DECAY_PER_HOUR < 0 or CARE_SLEEP_AFTER_HOURS <= 0 or CARE_HAPPY_MINUTES < 1:
    raise ImproperlyConfigured("Los valores CARE_* deben ser válidos.")

# Consenso social (P-07/P-15: valores provisionales configurables).
CONSENSUS_MIN_USERS = _env_int("CONSENSUS_MIN_USERS", 10)
CONSENSUS_MIN_SHARE = _env_float_or_none("CONSENSUS_MIN_SHARE") or 0.8
CONSENSUS_MIN_SPAN_DAYS = _env_int("CONSENSUS_MIN_SPAN_DAYS", 5)
CONSENSUS_MIN_DISTINCT_DAYS = _env_int("CONSENSUS_MIN_DISTINCT_DAYS", 3)
CONSENSUS_BURST_WINDOW_MINUTES = _env_int("CONSENSUS_BURST_WINDOW_MINUTES", 30)
CONSENSUS_BURST_MIN_USERS = _env_int("CONSENSUS_BURST_MIN_USERS", 3)
CONSENSUS_CORE_DEGREE = _env_int("CONSENSUS_CORE_DEGREE", 20)
CONSENSUS_CORE_EXTRA_USERS = _env_int("CONSENSUS_CORE_EXTRA_USERS", 10)
CONSENSUS_OVERTURN_SHARE = _env_float_or_none("CONSENSUS_OVERTURN_SHARE") or 0.9
CONSENSUS_OVERTURN_MIN_USERS = _env_int("CONSENSUS_OVERTURN_MIN_USERS", 30)
CONSENSUS_CLUSTER_TEXT_SIMILARITY = _env_float_or_none("CONSENSUS_CLUSTER_TEXT_SIMILARITY") or 0.85
# Fiabilidad opaca de cuenta (no pública, acotada): peso por historial.
RELIABILITY_MIN_WEIGHT = _env_float_or_none("RELIABILITY_MIN_WEIGHT") or 0.3
RELIABILITY_MAX_WEIGHT = _env_float_or_none("RELIABILITY_MAX_WEIGHT") or 1.0

AI_PROVIDER = os.environ.get("AI_PROVIDER", "mock").strip().lower()
AI_TIMEOUT_MS = _env_int("AI_TIMEOUT_MS", 30_000)
# La extracción de enseñanzas largas/multi-concepto tardaba habitualmente
# 15-25 s y superaba los 30 s en casos reales: timeout propio más amplio.
AI_EXTRACTION_TIMEOUT_MS = _env_int("AI_EXTRACTION_TIMEOUT_MS", 60_000)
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
    raise ImproperlyConfigured("OPENCODE_API_FORMAT debe ser 'responses' o 'chat_completions'.")
# Header x-opencode-session para sesiones de evaluación (opcional, sin PII).
OPENCODE_SESSION_ID = os.environ.get("OPENCODE_SESSION_ID", "").strip()

# Proveedor genérico OpenAI-compatible (API oficial programática, p. ej. la
# API directa de un proveedor): mismo contrato, otra configuración.
AI_API_KEY = os.environ.get("AI_API_KEY", "")
AI_BASE_URL = os.environ.get("AI_BASE_URL", "https://api.openai.com/v1")
AI_MODEL_EXTRACTION = os.environ.get("AI_MODEL_EXTRACTION", "")
AI_MODEL_CONVERSATION = os.environ.get("AI_MODEL_CONVERSATION", "")

# --- Voz autogestionada (spec §10.2): sidecar local, audio efímero ----------
VOICE_ENABLED = _env_bool("VOICE_ENABLED", default=False)
VOICE_PROVIDER = os.environ.get("VOICE_PROVIDER", "http").strip().lower()
if VOICE_PROVIDER not in {"http", "fake"}:
    raise ImproperlyConfigured("VOICE_PROVIDER debe ser 'http' o 'fake'.")
VOICE_SERVICE_URL = os.environ.get("VOICE_SERVICE_URL", "").strip()
if VOICE_ENABLED and VOICE_PROVIDER == "http" and not VOICE_SERVICE_URL:
    raise ImproperlyConfigured(
        "VOICE_ENABLED=true con VOICE_PROVIDER=http requiere VOICE_SERVICE_URL."
    )
VOICE_TRANSCRIBE_TIMEOUT_MS = _env_int("VOICE_TRANSCRIBE_TIMEOUT_MS", 30_000)
VOICE_SYNTHESIZE_TIMEOUT_MS = _env_int("VOICE_SYNTHESIZE_TIMEOUT_MS", 15_000)
VOICE_MAX_AUDIO_BYTES = _env_int("VOICE_MAX_AUDIO_BYTES", 2 * 1024 * 1024)
VOICE_MAX_AUDIO_SECONDS = _env_int("VOICE_MAX_AUDIO_SECONDS", 30)
if VOICE_MAX_AUDIO_BYTES <= 0 or VOICE_MAX_AUDIO_SECONDS <= 0:
    raise ImproperlyConfigured("Los límites VOICE_MAX_AUDIO_* deben ser > 0.")
# El multipart de voz (≤ VOICE_MAX_AUDIO_BYTES) se queda en memoria: por
# encima de FILE_UPLOAD_MAX_MEMORY_SIZE Django escribiría a temporal.
DATA_UPLOAD_MAX_MEMORY_SIZE = VOICE_MAX_AUDIO_BYTES + 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = VOICE_MAX_AUDIO_BYTES + 1024 * 1024

if AI_PROVIDER == "opencode-go" and not OPENCODE_API_KEY:
    raise ImproperlyConfigured(
        "AI_PROVIDER=opencode-go requiere OPENCODE_API_KEY en el entorno del backend."
    )
if AI_PROVIDER == "openai-compatible" and not AI_API_KEY:
    raise ImproperlyConfigured(
        "AI_PROVIDER=openai-compatible requiere AI_API_KEY en el entorno del backend."
    )
