"""
Canonicalización de relaciones (Sprint 5, backend).

El modelo propone relaciones en lenguaje libre (`has`, `has_number_of_hearts`,
`tiene tres corazones`...). Sin canonicalización, deduplicar y detectar
contradicciones por igualdad exacta de texto falla (evidencia: batería real
ES/EN del Sprint 4). Este módulo convierte la propuesta en una clave
controlada por el backend, sin perder el atributo semántico:

    has | tiene | has_number_of_hearts | has_heart_count | tiene tres corazones
        -> has_quantity_heart        (con objeto 3 / "tres corazones" / "three hearts")

Formas canónicas:
- `has_quantity_<attribute>` para presencia/cantidad: atributo singular
  canonicalizado al inglés mediante el diccionario controlado de abajo
  (corazón/corazones/heart(s) -> heart). Atributos desconocidos conservan
  su slug singularizado en su idioma (conservador: no se fusionan).
- `is_<attribute...>` / slug para el resto (p. ej. `is_closed` se conserva
  tal cual, sin fusionarlo con nada).
- `lives_in` fijo para verbos de hábitat (el lugar va en el objeto).

Las relaciones desconocidas NO se asignan arbitrariamente a las conocidas:
solo entran en `has_quantity_*` los verbos posesivos/cuantitativos
detectados; lo demás se slugifica con singularización de tokens y queda
distinto. La relación original sigue siendo trazable vía el texto íntegro
de la aportación (`Contribution.original_text` → `claim_sources`); no se
añade columna nueva en este sprint.
"""

from .textnorm import normalized_term, singularize_last_token

# Atributos ES->EN controlados (núcleo, ampliable con evidencia).
_ATTRIBUTE_IN_ENGLISH = {
    "corazon": "heart",
    "corazones": "heart",
    "ojo": "eye",
    "ojos": "eye",
    "pata": "leg",
    "patas": "leg",
    "brazo": "arm",
    "brazos": "arm",
    "ala": "wing",
    "alas": "wing",
    "cabeza": "head",
    "cabezas": "head",
    "diente": "tooth",
    "dientes": "tooth",
    "huevo": "egg",
    "huevos": "egg",
}
_QUANTITY_VERBS = {
    "has",
    "have",
    "having",
    "tiene",
    "tienen",
    "teneis",
    "posee",
    "poseen",
    "cuenta",
    "cuentan",
}
_FILLER_TOKENS = {
    "de",
    "del",
    "en",
    "the",
    "of",
    "a",
    "al",
    "con",
    "number",
    "count",
    "numero",
    "cantidad",
    "num",
}
_CANONICAL_PREDICATES = {
    "instance_of",
    "subclass_of",
    "is_a",
    "can",
    "has_part",
    "uses",
    "lives_in",
    "located_in",
    "made_of",
    "causes",
    "has_property",
    "related_to",
}
_PREDICATE_SYNONYMS = {
    "is": "is_a",
    "es": "is_a",
    "son": "is_a",
    "are": "is_a",
    "is_a": "is_a",
    "kind_of": "subclass_of",
    "type_of": "subclass_of",
    "subclass_of": "subclass_of",
    "instance_of": "instance_of",
    "es_un": "instance_of",
    "es_una": "instance_of",
    "son_un": "subclass_of",
    "son_unos": "subclass_of",
    "son_unas": "subclass_of",
    "can": "can",
    "puede": "can",
    "pueden": "can",
    "poder": "can",
    "sabe": "can",
    "saben": "can",
    "able_to": "can",
    "capable_of": "can",
    "has_part": "has_part",
    "contiene": "has_part",
    "contains": "has_part",
    "incluye": "has_part",
    "includes": "has_part",
    "uses": "uses",
    "use": "uses",
    "usa": "uses",
    "usan": "uses",
    "utiliza": "uses",
    "utilizan": "uses",
    "emplea": "uses",
    "emplean": "uses",
    "flies_with": "uses",
    "fly_with": "uses",
    "vuela_con": "uses",
    "vuelan_con": "uses",
    "se_mueve_con": "uses",
    "mueve_con": "uses",
    "mueven_con": "uses",
    "se_mueve_pedaleando": "uses",
    "funciona_con": "uses",
    "funcionan_con": "uses",
    "se_desplaza_con": "uses",
    "receives": "uses",
    "receive": "uses",
    "recibe": "uses",
    "reciben": "uses",
    "recibir": "uses",
    "needs": "uses",
    "need": "uses",
    "necesita": "uses",
    "necesitan": "uses",
    "necesitar": "uses",
    "produces": "causes",
    "produce": "causes",
    "producen": "causes",
    "producir": "causes",
    "protege": "related_to",
    "protegen": "related_to",
    "proteger": "related_to",
    "protects": "related_to",
    "protect": "related_to",
    "located_in": "located_in",
    "esta_en": "located_in",
    "está_en": "located_in",
    "estan_en": "located_in",
    "están_en": "located_in",
    "se_encuentra_en": "located_in",
    "is_located_in": "located_in",
    "made_of": "made_of",
    "hecho_de": "made_of",
    "hecha_de": "made_of",
    "compuesto_de": "made_of",
    "compuesta_de": "made_of",
    "composed_of": "made_of",
    "causes": "causes",
    "causa": "causes",
    "provoca": "causes",
    "provocan": "causes",
    "has_property": "has_property",
    "related_to": "related_to",
}
_NUMBER_WORDS = {
    # español
    "un": 1,
    "una": 1,
    "uno": 1,
    "dos": 2,
    "tres": 3,
    "cuatro": 4,
    "cinco": 5,
    "seis": 6,
    "siete": 7,
    "ocho": 8,
    "nueve": 9,
    "diez": 10,
    # english
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}


def _tokens(text: str) -> list[str]:
    # Las propuestas llegan en snake_case ("has_number_of_hearts") o en
    # lenguaje natural ("tiene tres corazones"): ambos separadores cuentan.
    return [t for t in normalized_term(text.replace("_", " ")).split() if t]


def _canonical_attribute(token: str, language: str | None) -> str:
    # Primero la forma exacta del diccionario (evita singularizar con las
    # reglas del idioma equivocado: "corazones" con language=en).
    if token in _ATTRIBUTE_IN_ENGLISH:
        return _ATTRIBUTE_IN_ENGLISH[token]
    singular = singularize_last_token(token, language) or token
    return _ATTRIBUTE_IN_ENGLISH.get(singular, singular)


def parse_quantity(value) -> tuple[int | float, str] | None:
    """(cantidad, resto) si el valor empieza por número/dígito; si no, None."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return (value, "")
    if isinstance(value, str):
        tokens = _tokens(value)
        if not tokens:
            return None
        first = tokens[0]
        if first.isdigit():
            return (int(first), " ".join(tokens[1:]))
        if first in _NUMBER_WORDS:
            return (_NUMBER_WORDS[first], " ".join(tokens[1:]))
        # Inglés/español con artículo: "the three hearts" / "los tres corazones"
        if (
            len(tokens) > 1
            and tokens[1] in _NUMBER_WORDS
            and tokens[0]
            in {
                "the",
                "los",
                "las",
                "el",
                "la",
            }
        ):
            return (_NUMBER_WORDS[tokens[1]], " ".join(tokens[2:]))
    return None


def _attribute_from_object(object_concept: str | None, object_value, language) -> str:
    if object_concept:
        tokens = _tokens(object_concept)
        if tokens:
            return _canonical_attribute(tokens[-1], language)
    parsed = parse_quantity(object_value)
    if parsed is not None:
        _qty, rest = parsed
        tokens = _tokens(rest)
        if tokens:
            return _canonical_attribute(tokens[-1], language)
        return ""
    if isinstance(object_value, str):
        tokens = _tokens(object_value)
        if tokens:
            return _canonical_attribute(tokens[-1], language)
    return ""


def canonicalize_relation(
    relation: str,
    *,
    object_concept: str | None = None,
    object_value=None,
    language: str | None = None,
) -> str:
    """Convierte la relación propuesta en la clave canónica del backend."""
    tokens = _tokens(relation or "")
    if not tokens:
        return "unknown_relation"

    joined = "_".join(tokens)
    if joined in _CANONICAL_PREDICATES or joined.startswith("has_quantity_"):
        return joined
    # Hábitat: relación fija, el lugar vive en el objeto.
    if joined in {"lives_in", "live_in", "habita_en", "vive_en", "viven_en"} or (
        tokens[0] in {"lives", "live", "vive", "viven", "habita"} and len(tokens) <= 3
    ):
        return "lives_in"
    # S2d: vocabulario canónico de predicados ES/EN (abierto: lo desconocido
    # conserva su slug lingüístico sin inventar equivalencias).
    if joined in _PREDICATE_SYNONYMS:
        return _PREDICATE_SYNONYMS[joined]
    quantity = tokens[0] in _QUANTITY_VERBS
    rest = tokens[1:] if quantity else tokens
    # Quitar rellenos y tokens de cantidad ya embebidos en la relación
    # ("tiene tres corazones": el número forma parte del valor, no de la clave).
    content: list[str] = []
    for token in rest:
        if token in _FILLER_TOKENS or token in _NUMBER_WORDS or token.isdigit():
            continue
        content.append(token)

    if quantity:
        attribute_tokens = content or _tokens(
            _attribute_from_object(object_concept, object_value, language)
        )
        attribute = "_".join(_canonical_attribute(t, language) for t in attribute_tokens)
        return f"has_quantity_{attribute}" if attribute else "has_quantity"

    if not content:
        return "_".join(tokens)
    return "_".join(_canonical_attribute(t, language) for t in tokens)


# Catálogo controlado de marcos/contexto (ES/EN) para que «atardecer»,
# «sunset», «momento», «clima»… no creen marcos distintos que eviten o
# provoquen disputas por casualidad. Lo desconocido se conserva normalizado.
_CONTEXT_KEY_ALIASES = {
    "momento": "time_of_day",
    "hora": "time_of_day",
    "time": "time_of_day",
    "moment": "time_of_day",
    "clima": "weather",
    "meteorologia": "weather",
    "weather": "weather",
    "lugar": "location",
    "region": "location",
    "pais": "location",
    "country": "location",
    "place": "location",
    "idioma": "language",
    "language": "language",
    "mundo": "discourse",
    "world": "discourse",
    "discurso": "discourse",
    "actividad": "activity",
    "activity": "activity",
    "situacion": "condition",
    "situation": "condition",
    "condicion": "condition",
    "condition": "condition",
}
_CONTEXT_VALUE_ALIASES = {
    "atardecer": "sunset",
    "anochecer": "sunset",
    "sunset": "sunset",
    "amanecer": "sunrise",
    "sunrise": "sunrise",
    "noche": "night",
    "night": "night",
    "dia": "day",
    "day": "day",
    "manana": "morning",
    "morning": "morning",
    "tarde": "afternoon",
    "afternoon": "afternoon",
    "lluvia": "rain",
    "rain": "rain",
    "nubes": "cloudy",
    "nublado": "cloudy",
    "cloudy": "cloudy",
    "ficcion": "fiction",
    "fiction": "fiction",
}


# Claves de marco que el extractor puede usar de forma controlada. Un
# contexto con clave inventada no puede servir para evitar una disputa y
# colarse como consenso (guarda en `consensus`).
KNOWN_CONTEXT_KEYS = frozenset(
    {
        "time_of_day",
        "weather",
        "location",
        "language",
        "discourse",
        "activity",
        "condition",
        "cause",
        "purpose",
        "instrument",
        "role",
        "target",
        "degree",
        "recipient",
        "action",
        "quantity",
        "when",
        "where",
        "modality",
    }
)


def normalize_qualifier_key(key) -> str:
    text = normalized_term(str(key))
    return _CONTEXT_KEY_ALIASES.get(text, text)


def is_catalogued_context(qualifiers: dict | None) -> bool:
    if not isinstance(qualifiers, dict) or not qualifiers:
        return True
    return all(normalize_qualifier_key(key) in KNOWN_CONTEXT_KEYS for key in qualifiers)


def normalize_qualifier_value(value):
    if isinstance(value, bool) or not isinstance(value, str):
        return value
    text = normalized_term(value)
    return _CONTEXT_VALUE_ALIASES.get(text, text)


def qualifiers_semantic_key(qualifiers: dict | None) -> tuple:
    """Clave estable de contexto/marco para deduplicar y disputar claims.

    Qualifiers distintos definen contextos distintos (p. ej. volar de día o de
    noche): pueden convivir sin disputarse. El orden de claves no importa y
    los literales de texto se normalizan (case-fold/espaciado) y pasan por el
    catálogo controlado de marcos/valores.
    """
    if not isinstance(qualifiers, dict) or not qualifiers:
        return ()
    items: list[tuple[str, object]] = []
    for key in sorted(qualifiers, key=lambda item: str(item)):
        value = qualifiers[key]
        key_text = normalize_qualifier_key(key)
        if isinstance(value, bool):
            normalized: object = value
        elif isinstance(value, str):
            normalized = normalize_qualifier_value(value)
        else:
            normalized = value
        items.append((key_text, normalized))
    return tuple(items)


def object_semantic_key(canonical_relation: str, object_concept_id, object_value) -> tuple:
    """Clave de igualdad de objeto para dedup/contradicción.

    Con relación cuantitativa, `3`, `"tres corazones"` y `"three hearts"`
    colapsan a la misma cantidad; el atributo ya vive en la relación
    canónica, así que basta la cantidad.
    """
    if object_concept_id is not None:
        return ("concept", object_concept_id)
    if canonical_relation.startswith("has_quantity"):
        parsed = parse_quantity(object_value)
        if parsed is not None:
            return ("qty", float(parsed[0]))
    value = object_value
    if isinstance(value, bool):
        return ("value", repr(value))
    if isinstance(value, (int, float)):
        return ("number", float(value))
    return ("value", normalized_term(str(value)))
