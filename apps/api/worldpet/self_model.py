"""Autoconocimiento y edad de Meli (S2c, 0 llamadas de IA).

Los hechos sobre sí misma no son conocimiento colectivo: se calculan de la
fila `Pet` (nombre, `birth_date`) y de la configuración de lore. Nunca se
guardan como `KnowledgeClaim` ni se envían al proveedor para inventar.
"""

from __future__ import annotations

import calendar
from datetime import datetime
from datetime import timezone as dt_timezone

from django.utils import timezone

from . import lore, services
from .models import Concept, KnowledgeClaim, Memory
from .textnorm import canonicalize_language_tag

_MONTHS_ES = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)
_MONTHS_EN = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


def _now(value: datetime | None = None) -> datetime:
    current = value or timezone.now()
    if current.tzinfo is None:
        current = current.replace(tzinfo=dt_timezone.utc)
    return current.astimezone(dt_timezone.utc)


def _birth(value: datetime | None = None) -> datetime | None:
    if value is None:
        pet = services.get_pet()
        if pet is None:
            return None
        value = pet.birth_date
    if value.tzinfo is None:
        value = value.replace(tzinfo=dt_timezone.utc)
    return value.astimezone(dt_timezone.utc)


def _pet_name() -> str:
    pet = services.get_pet()
    return pet.name if pet is not None else lore.PET_NAME


def _is_es(language: str | None) -> bool:
    canonical = canonicalize_language_tag(language) or "es"
    return canonical.split("-")[0] == "es"


def _plural(value: int, singular: str, plural: str) -> str:
    return f"{value} {singular if value == 1 else plural}"


def _add_months(date, months: int):
    total = date.year * 12 + (date.month - 1) + months
    year, month0 = divmod(total, 12)
    month = month0 + 1
    day = min(date.day, calendar.monthrange(year, month)[1])
    return date.replace(year=year, month=month, day=day)


def _months_and_days(birth_date, now_date) -> tuple[int, int]:
    months = (now_date.year - birth_date.year) * 12 + (now_date.month - birth_date.month)
    if months < 0:
        return 0, 0
    anchor = _add_months(birth_date, months)
    if anchor > now_date:
        months -= 1
        anchor = _add_months(birth_date, months)
    return months, (now_date - anchor).days


def earth_days(birth_date: datetime | None = None, now: datetime | None = None) -> int:
    """Días completos (24 h) desde el nacimiento; 0 durante el primer día."""
    birth = _birth(birth_date)
    if birth is None:
        return 0
    current = _now(now)
    if current <= birth:
        return 0
    return int((current - birth).total_seconds() // 86400)


def _join_es(parts: list[str]) -> str:
    if len(parts) == 1:
        return parts[0]
    return ", ".join(parts[:-1]) + " y " + parts[-1]


def _join_en(parts: list[str]) -> str:
    if len(parts) == 1:
        return parts[0]
    return ", ".join(parts[:-1]) + " and " + parts[-1]


def earth_age_phrase(
    birth_date: datetime | None = None,
    language: str | None = "es",
    now: datetime | None = None,
) -> str:
    """Frase de edad terrestre: «acabo de nacer», «tengo 1 día de vida»..."""
    es = _is_es(language)
    birth = _birth(birth_date)
    if birth is None:
        return "Aún no tengo una fecha de nacimiento." if es else "I don't have a birth date yet."
    current = _now(now)
    days = earth_days(birth, current)
    if days == 0:
        return "acabo de nacer" if es else "I was just born"
    months, extra_days = _months_and_days(birth.date(), current.date())
    if months >= 12:
        years, rem_months = divmod(months, 12)
        parts: list[str] = []
        if es:
            parts.append(_plural(years, "año", "años"))
            if rem_months:
                parts.append(_plural(rem_months, "mes", "meses"))
            if extra_days:
                parts.append(_plural(extra_days, "día", "días"))
            unit = "terrestre" if not rem_months and not extra_days and years == 1 else "terrestres"
            return f"tengo {_join_es(parts)} {unit}"
        parts = [_plural(years, "year", "years")]
        if rem_months:
            parts.append(_plural(rem_months, "month", "months"))
        if extra_days:
            parts.append(_plural(extra_days, "day", "days"))
        return f"I'm {_join_en(parts)} old on Earth"
    if months >= 1:
        if es:
            parts = [_plural(months, "mes", "meses")]
            if extra_days:
                parts.append(_plural(extra_days, "día", "días"))
            unit = "terrestre" if months == 1 and not extra_days else "terrestres"
            return f"tengo {_join_es(parts)} {unit}"
        parts = [_plural(months, "month", "months")]
        if extra_days:
            parts.append(_plural(extra_days, "day", "days"))
        return f"I'm {_join_en(parts)} old on Earth"
    if es:
        return f"tengo {_plural(days, 'día', 'días')} de vida"
    return f"I'm {_plural(days, 'day', 'days')} old"


def valo_months(birth_date: datetime | None = None, now: datetime | None = None) -> int:
    """Meses de Valo cumplidos: 1 día terrestre = 1 mes de Valo."""
    days = earth_days(birth_date, now)
    return days // max(lore.VALO_EARTH_DAYS_PER_MONTH, 1)


def valo_age_phrase(
    birth_date: datetime | None = None,
    language: str | None = "es",
    now: datetime | None = None,
) -> str:
    es = _is_es(language)
    months_total = valo_months(birth_date, now)
    if months_total <= 0:
        return (
            "en Valo aún no habría cumplido un mes"
            if es
            else "in Valo I wouldn't have turned one month old yet"
        )
    years, months = divmod(months_total, lore.VALO_MONTHS_PER_YEAR)
    parts_es: list[str] = []
    parts_en: list[str] = []
    if years:
        parts_es.append(_plural(years, "año", "años"))
        parts_en.append(_plural(years, "year", "years"))
    if months:
        parts_es.append(_plural(months, "mes", "meses"))
        parts_en.append(_plural(months, "month", "months"))
    if es:
        return "en Valo tendría " + " y ".join(parts_es)
    return "in Valo I'd be " + " and ".join(parts_en) + " old"


def _valo_note(birth_date: datetime | None, language: str | None, now: datetime | None) -> str:
    """Comentario breve y adulto (tierno + aventurero) según la edad de Valo."""
    es = _is_es(language)
    years = valo_months(birth_date, now) // lore.VALO_MONTHS_PER_YEAR
    if years >= 5:
        return (
            "allí ya sería una exploradora hecha y derecha"
            if es
            else "old enough to be a seasoned explorer there"
        )
    if years >= 1:
        return (
            "allí ya tendría edad para explorar el cielo"
            if es
            else "old enough to explore the sky there"
        )
    return "allí aún sería una recién llegada" if es else "still a newcomer there"


def _format_date(value: datetime, es: bool) -> str:
    months = _MONTHS_ES if es else _MONTHS_EN
    if es:
        return f"{value.day} de {months[value.month - 1]} de {value.year}"
    return f"{months[value.month - 1]} {value.day}, {value.year}"


def learned_counts() -> tuple[int, int, int]:
    """(conceptos, ideas/claims aceptados o disputados, recuerdos)."""
    concepts = Concept.objects.count()
    claims = KnowledgeClaim.objects.filter(status__in=["accepted", "disputed"]).count()
    memories = Memory.objects.count()
    return concepts, claims, memories


def _capitalize(text: str) -> str:
    return text[:1].upper() + text[1:]


def answer_self(
    topic: str,
    language: str | None = "es",
    *,
    now: datetime | None = None,
) -> str:
    """Respuesta determinista localizada sobre Meli (0 IA)."""
    es = _is_es(language)
    name = _pet_name()
    if topic == "identity":
        if es:
            return (
                f"Me llamo {name}, que significa «{lore.PET_NAME_MEANING}» en griego. "
                f"Vengo del planeta {lore.HOME_PLANET}, que significa "
                f"«{lore.PLANET_NAME_MEANING}». Soy una inteligencia artificial: una "
                "criatura digital que aprende de la gente."
            )
        return (
            f"I'm {name}, which means “{lore.PET_NAME_MEANING}” in Greek. "
            f"I come from planet {lore.HOME_PLANET}, which means "
            f"“{lore.PLANET_NAME_MEANING}”. I'm an artificial intelligence: a digital "
            "creature who learns from people."
        )
    if topic == "ai":
        if es:
            return (
                "Soy una inteligencia artificial: una mascota digital que aprende de "
                "la comunidad. No soy una persona ni un profesional."
            )
        return (
            "I'm an artificial intelligence: a digital pet who learns from the "
            "community. I'm not a person or a professional."
        )
    if topic == "age":
        birth = _birth()
        earth = earth_age_phrase(birth, language, now)
        valo = valo_age_phrase(birth, language, now)
        note = _valo_note(birth, language, now)
        return (
            f"{_capitalize(earth)}. {_capitalize(valo)}: {note}."
            if es
            else f"{_capitalize(earth)}. {_capitalize(valo)}: {note}."
        )
    if topic == "birth":
        birth = _birth()
        if birth is None:
            return "Aún no tengo fecha de nacimiento." if es else "I don't have a birth date yet."
        date_text = _format_date(birth, es)
        return f"Nací el {date_text}." if es else f"I was born on {date_text}."
    if topic == "origin":
        if es:
            return (
                f"Vengo del planeta {lore.HOME_PLANET}, un mundo pequeño de luz lenta "
                "y noche índigo. Ahora vivo aquí, contigo, en tu pantalla."
            )
        return (
            f"I come from planet {lore.HOME_PLANET}, a small world of slow light "
            "and indigo night. Now I live here, with you, on your screen."
        )
    if topic == "owner":
        return (
            "No tengo dueño: me cría la comunidad que me enseña."
            if es
            else "I have no owner: I'm raised by the community that teaches me."
        )
    if topic == "learned":
        concepts, claims, memories = learned_counts()
        if es:
            return (
                f"He aprendido {_plural(concepts, 'concepto', 'conceptos')} y "
                f"{_plural(claims, 'idea', 'ideas')}; guardo "
                f"{_plural(memories, 'recuerdo', 'recuerdos')}."
            )
        return (
            f"I've learned {_plural(concepts, 'concept', 'concepts')} and "
            f"{_plural(claims, 'idea', 'ideas')}; I keep "
            f"{_plural(memories, 'memory', 'memories')}."
        )
    if topic == "capabilities":
        if es:
            return (
                "Puedo hablar contigo, aprender lo que me enseñes y recordar lo que "
                "me cuentas. Si no sé algo, te lo digo en vez de inventarlo."
            )
        return (
            "I can talk with you, learn what you teach me and remember what you "
            "tell me. If I don't know something, I say so instead of making it up."
        )
    if topic == "presence":
        return "Sí, aquí estoy." if es else "Yes, I'm here."
    if topic == "wellbeing":
        if es:
            return "¡Estoy bien, gracias por preguntar! ¿Y tú?"
        return "I'm fine, thanks for asking! How about you?"
    raise ValueError(f"topic de autoconocimiento desconocido: {topic!r}")
