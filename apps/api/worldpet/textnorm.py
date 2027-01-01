"""
Normalización de texto e idiomas (PROJECT_SPEC.md §7/§14, decisiones I6).

Tres formas separadas, nunca mezcladas:
- término original: tal como se escribió (solo NFC + trim exterior);
- término normalizado: para búsqueda/deduplicación (§7);
- idioma: etiqueta BCP 47 canonicalizada, dato libre (nunca un enum cerrado).

La normalización NUNCA elimina diacríticos con significado (ñ != n) ni
assume que las palabras se separan por espacios (chino/japonés): las
variantes se guardan como alias adicionales, no se «corrigen» aquí.
"""

import re
import unicodedata
from dataclasses import dataclass

_LANGUAGE_TAG_RE = re.compile(r"^[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*$")

# Puntuación final que se retira del término normalizado (consciente del
# script: incluye puntuación CJK y el signo de interrogación árabe).
# Incluye los signos invertidos españoles ¿¡: quien cierra con «¿» pegado a
# la palabra («…sobre un coche¿») no debe perder el término buscado.
_TRAILING_PUNCTUATION = ".!?…,。！？،؛؞؟·:;¿¡"
_LEADING_PUNCTUATION = "¿¡"

# Lenguas habitualmente RTL (el ``dir`` final lo decide el frontend por
# locale; esto solo clasifica la etiqueta).
_RTL_PRIMARY_SUBTAGS = frozenset({"ar", "dv", "fa", "he", "ks", "ku", "ps", "sd", "ug", "ur", "yi"})


def canonicalize_language_tag(tag: str | None) -> str | None:
    """Canonicaliza una etiqueta BCP 47: ``ES→es``, ``zh-hans→zh-Hans``.

    Devuelve ``None`` para ``None``/vacío. Lanza ``ValueError`` ante una
    etiqueta mal formada (nunca se adivina un idioma en silencio).
    """
    if tag is None:
        return None
    cleaned = tag.strip().replace("_", "-")
    if not cleaned:
        return None
    if not _LANGUAGE_TAG_RE.match(cleaned):
        raise ValueError(f"Etiqueta BCP 47 no válida: {tag!r}")
    parts = cleaned.split("-")
    canonical = [parts[0].lower()]
    for part in parts[1:]:
        if len(part) == 4 and part.isalpha():  # script: Hans, Hant, Latn…
            canonical.append(part[:1].upper() + part[1:].lower())
        elif len(part) == 2 and part.isalpha():  # región: ES, TW, 419…
            canonical.append(part.upper())
        elif part.isdigit():  # región numérica (UN M.49): 419
            canonical.append(part)
        else:  # variantes/extensiones: minúsculas
            canonical.append(part.lower())
    return "-".join(canonical)


def is_rtl_language(tag: str | None) -> bool:
    """True si la lengua primaria de la etiqueta se escribe RTL."""
    canonical = canonicalize_language_tag(tag)
    if canonical is None:
        return False
    return canonical.split("-")[0] in _RTL_PRIMARY_SUBTAGS


def preserve_original(text: str) -> str:
    """Forma original: NFC y trim exterior. Nada más se toca."""
    return unicodedata.normalize("NFC", text).strip()


# Muletillas conversacionales delante de la pregunta real («entonces dime
# …», «y quién puede…»): no deben ocultar el interrogativo imperativo.
DISCOURSE_LEADS = frozenset(
    {
        "entonces",
        "y",
        "e",
        "vale",
        "bueno",
        "pues",
        "oiga",
        "oye",
        "mira",
        "escucha",
        "ah",
        "so",
        "and",
        "also",
        "well",
        "ok",
    }
)


def strip_discourse_leads(clean: str) -> str:
    """Quita muletillas iniciales de una pregunta ya normalizada/plegada."""
    tokens = clean.split()
    while tokens and tokens[0].strip(",.;:") in DISCOURSE_LEADS:
        tokens = tokens[1:]
    return " ".join(tokens)


def normalized_term(text: str) -> str:
    """Término normalizado para búsqueda (índice ``(language, normalized_term)``).

    Pasos: NFC → case-fold Unicode consciente del script → espacios
    colapsados (incl. espacio ideográfico) → puntuación final retirada.
    No elimina acentos/diacríticos ni inserta separaciones por espacios.
    """
    folded = unicodedata.normalize("NFC", text).strip().casefold()
    collapsed = " ".join(folded.split())
    while collapsed and collapsed[-1] in _TRAILING_PUNCTUATION:
        collapsed = collapsed[:-1]
    collapsed = collapsed.strip()
    while collapsed and collapsed[0] in _LEADING_PUNCTUATION:
        collapsed = collapsed[1:].lstrip()
    return collapsed.strip()


@dataclass(frozen=True)
class NormalizedText:
    """Las tres formas de un texto, separadas (§7)."""

    original: str
    normalized: str
    language: str | None = None


def normalize_text(text: str, language: str | None = None) -> NormalizedText:
    """Construye las tres formas sin perder la original."""
    return NormalizedText(
        original=preserve_original(text),
        normalized=normalized_term(text),
        language=canonicalize_language_tag(language),
    )


# --- Variantes morfológicas de alias (Sprint 5, backend) -------------------
# Reglas deterministas y estrechas para ES/EN sobre el ÚLTIMO token del
# término normalizado. Nunca se eliminan letras a ciegas: hay excepciones
# frecuentes y, ante cualquier duda, se devuelve el término intacto. Otros
# idiomas: sin variantes (conservador) hasta tener reglas propias probadas.

_ES_SINGULAR_EXCEPTIONS = {
    "pies": "pie",
    "meses": "mes",
    "intereses": "interés",
    "luces": "luz",
    "voces": "voz",
}
_EN_SINGULAR_EXCEPTIONS = {
    "octopuses": "octopus",
    "people": "person",
    "children": "child",
    "feet": "foot",
    "teeth": "tooth",
    "men": "man",
    "women": "woman",
    "mice": "mouse",
    "geese": "goose",
    "buses": "bus",
    "houses": "house",
    "lenses": "lens",
    "shoes": "shoe",
}
_ES_PLURAL_EXCEPTIONS = {v: k for k, v in _ES_SINGULAR_EXCEPTIONS.items()}
_EN_PLURAL_EXCEPTIONS = {v: k for k, v in _EN_SINGULAR_EXCEPTIONS.items()}


def _singularize_es(token: str) -> str:
    if token in _ES_SINGULAR_EXCEPTIONS:
        return _ES_SINGULAR_EXCEPTIONS[token]
    if token.endswith("ces") and len(token) > 3:
        return token[:-3] + "z"
    if token.endswith("es") and len(token) > 3:
        return token[:-2]
    if token.endswith("s") and not token.endswith("ss") and len(token) > 2:
        return token[:-1]
    return token


def _singularize_en(token: str) -> str:
    if token in _EN_SINGULAR_EXCEPTIONS:
        return _EN_SINGULAR_EXCEPTIONS[token]
    if token.endswith("ies") and len(token) > 3:
        return token[:-3] + "y"
    if token.endswith(("ches", "shes", "sses", "xes", "zes")):
        return token[:-2]
    if token.endswith("s") and not token.endswith(("ss", "us", "is")) and len(token) > 2:
        return token[:-1]
    return token


def _pluralize_es(token: str) -> str:
    if token in _ES_PLURAL_EXCEPTIONS:
        return _ES_PLURAL_EXCEPTIONS[token]
    if token.endswith("z"):
        return token[:-1] + "ces"
    if token and token[-1] in "aeiouáéíóú":
        return token + "s"
    return token + "es"


def _pluralize_en(token: str) -> str:
    if token in _EN_PLURAL_EXCEPTIONS:
        return _EN_PLURAL_EXCEPTIONS[token]
    if token.endswith(("s", "x", "z", "ch", "sh")):
        return token + "es"
    if token.endswith("y") and len(token) > 1 and token[-2] not in "aeiou":
        return token[:-1] + "ies"
    return token + "s"


def _primary_subtag(language: str | None) -> str | None:
    canonical = canonicalize_language_tag(language)
    return canonical.split("-")[0] if canonical else None


def singularize_last_token(term: str, language: str | None) -> str:
    """Singulariza el último token de un término normalizado (ES/EN)."""
    if not term:
        return term
    primary = _primary_subtag(language)
    funcs = {"es": _singularize_es, "en": _singularize_en}
    func = funcs.get(primary) if primary else None
    if func is None:
        return term
    parts = term.split(" ")
    parts[-1] = func(parts[-1])
    return " ".join(parts)


def pluralize_last_token(term: str, language: str | None) -> str:
    """Pluraliza el último token de un término (ES/EN) para texto natural."""
    if not term:
        return term
    primary = _primary_subtag(language)
    func = {"es": _pluralize_es, "en": _pluralize_en}.get(primary or "")
    if func is None:
        return term
    parts = term.split(" ")
    parts[-1] = func(parts[-1])
    return " ".join(parts)


def alias_variants(normalized: str, language: str | None) -> set[str]:
    """{original, singular, plural} del último (y primero si multi-token)."""
    if not normalized:
        return set()
    primary = _primary_subtag(language)
    if primary not in {"es", "en"}:
        return {normalized}
    parts = normalized.split(" ")
    last = parts[-1]
    if primary == "es":
        singular = _singularize_es(last)
        plural = _pluralize_es(singular)
        first_singular = _singularize_es(parts[0])
        first_plural = _pluralize_es(first_singular)
    else:
        singular = _singularize_en(last)
        plural = _pluralize_en(singular)
        first_singular = _singularize_en(parts[0])
        first_plural = _pluralize_en(first_singular)
    variants = {normalized}
    for candidate in (singular, plural):
        variants.add(" ".join([*parts[:-1], candidate]))
    # Concordancia de multi-palabra: «ser vivo» ↔ «seres vivos» (solo
    # variar el último token daba «ser vivos», que no existe).
    if len(parts) > 1:
        for first_candidate in (parts[0], first_singular, first_plural):
            for last_candidate in (last, singular, plural):
                variants.add(" ".join([first_candidate, *parts[1:-1], last_candidate]))
    return {v for v in variants if v}


def _is_non_space_script_char(char: str) -> bool:
    code = ord(char)
    return (
        0x0590 <= code <= 0x08FF  # hebreo, árabe y relacionados
        or 0x3040 <= code <= 0x30FF  # hiragana/katakana
        or 0x4E00 <= code <= 0x9FFF  # CJK
        or 0xAC00 <= code <= 0xD7AF  # hangul
    )


def term_matches(normalized_alias: str, normalized_question: str, language: str | None) -> bool:
    """True si el alias (o su variante singular/plural) aparece en la pregunta.

    Misma disciplina que la búsqueda exacta: token completo en escrituras
    con espacios; subcadena solo en términos compuestos o scripts sin
    espacios (CJK/RTL). Las variantes comparten el concepto del alias
    original: nunca fusionan dos conceptos entre sí.
    """
    tokens = normalized_question.split()
    for variant in alias_variants(normalized_alias, language):
        if variant in tokens:
            return True
        if " " in variant and variant in normalized_question:
            return True
        if any(_is_non_space_script_char(c) for c in variant) and (variant in normalized_question):
            return True
    return False


# --- Lexicón controlado ES<->EN (Sprint 6) --------------------------------------
# Equivalencias verificadas para sustantivos comunes (una sola palabra).
# Es un diccionario del backend, no una traducción automática general: si
# un término no está aquí, NO se inventa su traducción. La clave se busca
# en la forma singular normalizada; la homonimia (p. ej. "banco") queda
# fuera deliberadamente.
ES_EN_EQUIVALENTS: dict[str, str] = {
    "pulpo": "octopus",
    "gato": "cat",
    "perro": "dog",
    "caballo": "horse",
    "vaca": "cow",
    "cerdo": "pig",
    "oveja": "sheep",
    "pájaro": "bird",
    "pez": "fish",
    "corazón": "heart",
    "ojo": "eye",
    "pata": "leg",
    "brazo": "arm",
    "ala": "wing",
    "cabeza": "head",
    "diente": "tooth",
    "huevo": "egg",
    "árbol": "tree",
    "flor": "flower",
    "casa": "house",
    "coche": "car",
    "libro": "book",
    "agua": "water",
    "fuego": "fire",
    "tierra": "earth",
    "luna": "moon",
    "sol": "sun",
    "mar": "sea",
    "río": "river",
    "montaña": "mountain",
    "playa": "beach",
    "estrella": "star",
    "nube": "cloud",
    "lluvia": "rain",
    "nieve": "snow",
    "viento": "wind",
    "manzana": "apple",
    "volar": "fly",
    "pan": "bread",
    "leche": "milk",
    "queso": "cheese",
}
_EN_ES_EQUIVALENTS = {v: k for k, v in ES_EN_EQUIVALENTS.items()}


def _single_token_singular(term: str, language: str) -> str | None:
    if " " in term:
        return None
    return singularize_last_token(term, language)


def english_equivalent(normalized_term_es: str) -> str | None:
    """Traducción EN verificada (lexicón) de un término ES singular, o None."""
    singular = _single_token_singular(normalized_term_es, "es")
    return ES_EN_EQUIVALENTS.get(singular) if singular else None


def spanish_equivalent(normalized_term_en: str) -> str | None:
    """Traducción ES verificada (lexicón) de un término EN singular, o None."""
    singular = _single_token_singular(normalized_term_en, "en")
    return _EN_ES_EQUIVALENTS.get(singular) if singular else None


# --- Sinónimos léxicos ES/EN controlados (Fase 5) -----------------------------
# Expansión de búsqueda únicamente: no crea alias ni fusiona conceptos. Si dos
# conceptos distintos coinciden en el mismo grupo, la recuperación conserva
# la ambigüedad (clave compartida ~syn:<grupo>).
_SYNONYM_GROUPS: tuple[tuple[str, ...], ...] = (
    ("coche", "automovil", "carro", "car", "automobile"),
    ("avion", "aeroplano", "airplane", "plane", "aircraft"),
    ("ordenador", "computadora", "computador", "computer"),
    ("movil", "celular", "telefono movil", "mobile phone", "cell phone", "cellphone"),
    ("medico", "doctor", "doctora", "physician"),
    ("casa", "hogar", "home", "house"),
    ("libro", "book", "volume"),
    # Acción volar: formas verbales/adjetivales frecuentes en enseñanzas
    # («vuela», «juguete volador», «se eleva») deben poder enlazar con el
    # concepto acción existente en vez de inventar flying/rise paralelos.
    (
        "volar",
        "vuela",
        "vuelan",
        "volador",
        "voladora",
        "elevarse",
        "eleva",
        "fly",
        "flies",
        "flying",
    ),
    ("pedalear", "pedalea", "pedalean", "pedaleando", "pedaleamos"),
)


def _synonym_fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", (text or "").casefold())
    return " ".join("".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn").split())


_SYNONYM_INDEX: dict[str, tuple[int, frozenset[str]]] = {}
for _group_index, _group in enumerate(_SYNONYM_GROUPS):
    _folded_group = frozenset(_synonym_fold(term) for term in _group)
    for _term in _folded_group:
        _SYNONYM_INDEX[_term] = (_group_index, _folded_group)


def synonym_group(term: str) -> tuple[int, frozenset[str]] | None:
    """(id_grupo, términos plegados) si el término pertenece a un grupo."""
    key = _synonym_fold(normalized_term(term))
    return _SYNONYM_INDEX.get(key)
