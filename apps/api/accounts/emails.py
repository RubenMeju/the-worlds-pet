"""Envío de emails de verificación y recuperación (Sprint 4).

Texto plano, sin HTML. Backend por entorno: `console` en desarrollo
(ningún correo sale de la máquina), `locmem` en tests, `smtp` cuando se
configure en despliegue. Nunca se registran el enlace ni el token: ante un
fallo de envío solo se anota el tipo de excepción.
"""

import logging

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)

_TEXTS = {
    "verify": {
        "es": {
            "subject": "Verifica tu correo en THE WORLD'S PET",
            "body": (
                "Has creado una cuenta en THE WORLD'S PET, una mascota "
                "digital única y compartida por todo el mundo.\n\n"
                "Para verificar tu correo y poder enseñarle cosas, abre "
                "este enlace (válido {hours} horas):\n{link}\n\n"
                "Si no pediste esta cuenta, ignora este correo: nadie "
                "podrá verificar la dirección sin el enlace.\n"
            ),
        },
        "en": {
            "subject": "Verify your email for THE WORLD'S PET",
            "body": (
                "You created an account on THE WORLD'S PET, a single "
                "digital pet shared by the whole world.\n\n"
                "To verify your email and be able to teach it things, "
                "open this link (valid for {hours} hours):\n{link}\n\n"
                "If you did not ask for this account, ignore this email: "
                "no one can verify the address without the link.\n"
            ),
        },
    },
    "reset": {
        "es": {
            "subject": "Recupera tu contraseña de THE WORLD'S PET",
            "body": (
                "Recibimos una solicitud para restablecer la contraseña "
                "de tu cuenta.\n\n"
                "Abre este enlace para elegir una nueva contraseña "
                "(válido {hours} hora{s}):\n{link}\n\n"
                "Si no pediste este cambio, ignora este correo: tu "
                "contraseña no se modificará.\n"
            ),
        },
        "en": {
            "subject": "Reset your THE WORLD'S PET password",
            "body": (
                "We received a request to reset the password for your "
                "account.\n\n"
                "Open this link to choose a new password "
                "(valid for {hours} hour{s}):\n{link}\n\n"
                "If you did not ask for this change, ignore this email: "
                "your password will not be changed.\n"
            ),
        },
    },
}


def _language_for(user) -> str:
    language = getattr(user, "ui_language", None)
    return language if language in ("es", "en") else "en"


def _send(user, purpose: str, raw_token: str) -> bool:
    language = _language_for(user)
    texts = _TEXTS[purpose][language]
    base = getattr(settings, "FRONTEND_BASE_URL", "http://127.0.0.1:5173")
    path = "/verify-email" if purpose == "verify" else "/reset-password"
    if purpose == "verify":
        hours = int(getattr(settings, "EMAIL_VERIFY_TTL_HOURS", 24))
        plural = ""
    else:
        hours = int(getattr(settings, "PASSWORD_RESET_TTL_HOURS", 1))
        plural = "s" if hours != 1 else ""
    link = f"{base}{path}?token={raw_token}"
    body = texts["body"].format(link=link, hours=hours, s=plural)
    try:
        send_mail(
            texts["subject"],
            body,
            getattr(settings, "DEFAULT_FROM_EMAIL", None),
            [user.email],
            fail_silently=False,
        )
    except Exception as exc:  # sin contenido sensible en el log
        logger.warning(
            "email_send_failed purpose=%s error=%s", purpose, type(exc).__name__
        )
        return False
    return True


def send_verification_email(user, raw_token: str) -> bool:
    return _send(user, "verify", raw_token)


def send_password_reset_email(user, raw_token: str) -> bool:
    return _send(user, "reset", raw_token)
