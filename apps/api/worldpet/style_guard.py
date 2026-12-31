"""Guardia de estilo para respuestas de conversación (Fase 5+).

Limpia saludos/vocativos repetidos cuando la conversación ya está en marcha.
La fuente de verdad sigue siendo el prompt y el estado de conversación; esta
capa evita que un modelo o plantilla vuelva a abrir con «Hola, Nombre…».
"""

from __future__ import annotations

import re

_GREETING_WORDS = (
    r"hola|hello|hi|hey|buenas|buenos\s+d[ií]as|buenas\s+tardes|"
    r"buenas\s+noches|good\s+morning|good\s+afternoon|good\s+evening|"
    r"saludos|saludo|greetings"
)


def _greeting_re(user_name: str | None = None) -> re.Pattern[str]:
    if user_name and user_name.strip():
        name_part = rf"(?i:{re.escape(user_name.strip())})"
        optional_name = rf"(?:\s*,?\s*{name_part})?"
    else:
        # Un nombre propio genérico tras el saludo («Hola Rubén, ...»).
        optional_name = r"(?:\s*,?\s*(?-i:[A-ZÁÉÍÓÚÑ][\wáéíóúñ]+))?"
    return re.compile(
        rf"^\s*[¡!]*\s*(?:{_GREETING_WORDS})\b{optional_name}"
        r"\s*[,!.:;¡\-–—]*\s*",
        re.IGNORECASE,
    )


def strip_repeated_greeting(text: str, user_name: str | None = None) -> str:
    """Quita un saludo inicial (y el vocativo del usuario) si lo hay."""
    original = (text or "").lstrip()
    if not original:
        return original
    cleaned = _greeting_re(user_name).sub("", original, count=1).lstrip()
    # También «Rubén, ...» sin saludo, cuando se conoce el nombre.
    if user_name and user_name.strip():
        name = re.escape(user_name.strip())
        cleaned = re.sub(
            rf"^\s*{name}\s*[,:;\-–—]\s*",
            "",
            cleaned,
            count=1,
            flags=re.IGNORECASE,
        ).lstrip()
    if not cleaned:
        return original
    if cleaned.startswith("¿") or cleaned.startswith("¡"):
        return cleaned
    return cleaned[:1].upper() + cleaned[1:]


def sanitize_assistant_text(
    text: str,
    *,
    allow_greeting: bool = True,
    user_name: str | None = None,
) -> str:
    if not text:
        return text
    if allow_greeting:
        return text
    return strip_repeated_greeting(text, user_name=user_name)
