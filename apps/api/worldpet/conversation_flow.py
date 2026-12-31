"""Conversación natural: intención determinista y respuestas triviales (S2b/S2c).

El composer único no manda `kind`: el backend clasifica la intención con
reglas deterministas (0 llamadas de IA) antes de decidir el camino:

- `greeting` / `emotion` / `social` → respuesta corta localizada sin IA
  (presupuesto 0). `social` cubre cortesía, estado del usuario («me encuentro
  bien hoy»), y preguntas sobre Meli (identidad, edad, origen, capacidades,
  presencia) que NO son conocimiento colectivo.
- `question` → recuperación de memoria (0 llamadas si no sabe o es privado;
  1 generación si hay memoria global; nunca más).
- `teach` → pipeline de aprendizaje (1 extracción; ámbito privado/global lo
  decide el backend). Un texto que no es saludo/emoción/estado/pregunta se
  trata como enseñanza/afirmación, como hasta ahora.
"""

import re
import unicodedata
from dataclasses import dataclass
from enum import StrEnum

from . import private_memory, self_model
from .moderation import ModerationDecision, pre_moderate
from .textnorm import canonicalize_language_tag


class Intent(StrEnum):
    GREETING = "greeting"
    EMOTION = "emotion"
    SOCIAL = "social"
    QUESTION = "question"
    TEACH = "teach"


@dataclass(frozen=True)
class QuickReply:
    outcome: str
    pet_text: str
    language: str


_REJECTED_TEMPLATES = {
    "es": "No puedo responder a eso. Prueba a preguntarlo de otra forma.",
    "en": "I can't answer that. Try asking in another way.",
}

_UNAVAILABLE_TEMPLATES = {
    "es": "Ahora mismo no puedo pensar con claridad. Inténtalo de nuevo en un rato.",
    "en": "I can't think clearly right now. Please try again in a little while.",
}

_PET_TAIL = r"(?:[ ,]+meli)?[!?.,;:¡¿\s]*"

_GREETING_RE = re.compile(
    r"^(?:hola|hello|hi|hey|buenas|buenos dias|buenas tardes|buenas noches|"
    r"good morning|good afternoon|good evening|saludos|saludo|greetings|"
    r"que tal|q tal|whats up|what's up)"
    r"(?:[ ,]+(?:meli|a todos|everyone))?[!.,¿?¡\s]*$"
)
_EMOTION_RE = re.compile(
    r"^(?:muchas )?(?:gracias|thanks|thank you|thx)[!.,\s]*$|"
    r"^(?:te quiero|te adoro|me encantas|i love you|love you)[!.,\s]*$|"
    r"^(?:eres (?:genial|la mejor|muy bonita)|you are (?:great|the best))[!.,\s]*$"
)

_SOCIAL_HOW_ARE_YOU_RE = re.compile(
    r"^(?:como estas|como te encuentras|como te sientes|como va todo|como andas|"
    r"que tal estas|que tal te va|que tal andas|como te va|estas bien|te encuentras bien|"
    r"how are you|how are you doing|how are you feeling|how is it going|"
    r"how's it going|how are things|how do you feel)" + _PET_TAIL + r"$"
)
_SOCIAL_IDENTITY_RE = re.compile(
    r"^(?:quien eres|que eres|como te llamas|cuentame (?:algo )?de ti|"
    r"hablame de ti|presentate|who are you|what are you|what's your name|"
    r"what is your name|tell me about yourself)" + _PET_TAIL + r"$"
)
_SOCIAL_AGE_RE = re.compile(
    r"^(?:que edad tienes|q edad tienes|cuantos anos tienes|cuantos anos cumples|"
    r"tu edad|how old are you|what's your age|what is your age)" + _PET_TAIL + r"$"
)
_SOCIAL_BIRTH_RE = re.compile(
    r"^(?:cuando naciste|cuando es tu cumpleanos|cuando cumples anos|"
    r"cual es tu fecha de nacimiento|tu fecha de nacimiento|"
    r"when were you born|what's your birthday|what is your birthday|"
    r"your birth date)" + _PET_TAIL + r"$"
)
_SOCIAL_ORIGIN_RE = re.compile(
    r"^(?:de donde vienes|de donde eres|de que planeta vienes|de que planeta eres|"
    r"donde naciste|donde vives|en que planeta vives|que es valo|donde esta valo|"
    r"hablame de valo|where are you from|where do you come from|"
    r"where were you born|where do you live|what is valo|tell me about valo)" + _PET_TAIL + r"$"
)
_SOCIAL_OWNER_RE = re.compile(
    r"^(?:tienes dueno|de quien eres|quien es tu dueno|quien te cuida|"
    r"quien te acompana|do you have an owner|who owns you|who is your owner|"
    r"who takes care of you)" + _PET_TAIL + r"$"
)
_SOCIAL_LEARNED_RE = re.compile(
    r"^(?:cuanto has aprendido|que has aprendido|cuantas cosas has aprendido|"
    r"cuantas cosas sabes|que sabes|how much have you learned|"
    r"what have you learned|what do you know|how many things do you know)" + _PET_TAIL + r"$"
)
_SOCIAL_CAPABILITIES_RE = re.compile(
    r"^(?:que puedes hacer|que sabes hacer|para que sirves|a que te dedicas|"
    r"what can you do|what do you do)" + _PET_TAIL + r"$"
)
_SOCIAL_PRESENCE_RE = re.compile(
    r"^(?:estas ahi|sigues ahi|me oyes|are you there|are you still there|"
    r"can you hear me)" + _PET_TAIL + r"$"
)
_LEADING_GREETING_RE = re.compile(
    r"^(?:hola|hello|hi|hey|buenas|buenos dias|buenas tardes|buenas noches|"
    r"good morning|good afternoon|good evening|saludos|saludo|greetings)"
    r"\b[\s,;:]*"
)

# S2c: afirmaciones sobre el estado/ánimo de la persona (no preguntas).
# Se responden con empatía y 0 IA; nunca deben ir al pipeline de enseñanza.
_USER_STATE_MODIFIERS_ES = (
    r"(?:(?:un\s+poco|un\s+poquito|muy|bastante|algo|super|tan|del\s+todo|"
    r"demasiado|realmente|medio)\s+)*"
)
_USER_STATE_WORDS_ES = (
    r"(?:bien|mal|genial|feliz|triste|cansad[oa]|agotad[oa]|content[oa]|"
    r"agobiad[oa]|preocupad[oa]|enferm[oa]|sol[oa]|animad[oa]|perfect[oa]|"
    r"estupend[oa]|fenomenal|mejor|peor|regular|fatal|tranquil[oa]|inquiet[oa]|"
    r"de\s+bajon|hecho\s+polvo|hecha\s+polvo|de\s+maravilla|de\s+punta)"
)
_USER_STATE_ES_RE = re.compile(
    r"^(?:hoy\s+)?(?:no\s+)?(?:yo\s+)?"
    r"(?:estoy|ando|me\s+encuentro|me\s+siento|me\s+va)\s+"
    + _USER_STATE_MODIFIERS_ES
    + _USER_STATE_WORDS_ES
    + r"(?:\s+(?:hoy|ahora|ultimamente|estos\s+dias|en\s+este\s+momento|"
    r"por\s+suerte|de\s+momento))?[!.,\s]*$"
)
_USER_STATE_EN_RE = re.compile(
    r"^(?:today\s+)?(?:"
    r"i\s*(?:'m|am)\s+(?:not\s+)?(?:feeling\s+)?|"
    r"i\s+feel\s+(?:not\s+)?|"
    r"i\s+(?:do\s+not|don'?t)\s+feel\s+|"
    r"feeling\s+(?:not\s+)?"
    r")"
    r"(?:(?:very|really|so|a\s+bit|a\s+little|kind\s+of|pretty|quite|just|"
    r"totally|too)\s+)*"
    r"(?:fine|good|great|okay|ok|alright|well|happy|sad|tired|exhausted|"
    r"lonely|sick|bad|awful|terrible|horrible|down|better|worse|wonderful|amazing)"
    r"(?:\s+(?:today|now|right\s+now|at\s+the\s+moment))?[!.,\s]*$"
)
_STATE_NEGATIVE_RE = re.compile(
    r"\b(?:no\s+(?:estoy|me\s+encuentro|me\s+siento|me\s+va)|mal|triste|"
    r"cansad[oa]|agotad[oa]|sol[oa]|agobiad[oa]|preocupad[oa]|enferm[oa]|"
    r"fatal|peor|bajon|polvo|not|tired|sad|lonely|sick|bad|awful|terrible|"
    r"horrible|exhausted|down|worse|don'?t\s+feel|do\s+not\s+feel)\b"
)

_SOCIAL_TOPICS: tuple[tuple[re.Pattern[str], str], ...] = (
    (_SOCIAL_HOW_ARE_YOU_RE, "wellbeing"),
    (_SOCIAL_IDENTITY_RE, "identity"),
    (_SOCIAL_AGE_RE, "age"),
    (_SOCIAL_BIRTH_RE, "birth"),
    (_SOCIAL_ORIGIN_RE, "origin"),
    (_SOCIAL_OWNER_RE, "owner"),
    (_SOCIAL_LEARNED_RE, "learned"),
    (_SOCIAL_CAPABILITIES_RE, "capabilities"),
    (_SOCIAL_PRESENCE_RE, "presence"),
)


def _clean_folded(folded: str) -> str:
    """Normaliza para reglas: quita ¿¡ y puntuación exterior (conserva tildes-fold)."""
    without_marks = folded.replace("¿", " ").replace("¡", " ")
    return " ".join(without_marks.split()).strip(" !.,;:?")


def _fold(text: str) -> str:
    normalized = (text or "").replace("\u2019", "'")
    decomposed = unicodedata.normalize("NFD", normalized.casefold())
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def _has_question_mark(raw: str) -> bool:
    return "?" in raw or "¿" in raw


def _social_candidate(clean: str) -> str:
    stripped = _LEADING_GREETING_RE.sub("", clean, count=1).strip()
    return stripped or clean


def _is_user_state(text: str) -> bool:
    raw = (text or "").strip()
    if not raw or _has_question_mark(raw):
        return False
    folded = " ".join(_fold(raw).split())
    clean = _social_candidate(_clean_folded(folded))
    return bool(_USER_STATE_ES_RE.match(clean) or _USER_STATE_EN_RE.match(clean))


def social_topic(text: str) -> str | None:
    """Tema de cortesía/autoconocimiento si el texto es una pregunta social."""
    folded = " ".join(_fold(text or "").split())
    candidate = _social_candidate(_clean_folded(folded))
    for pattern, topic in _SOCIAL_TOPICS:
        if pattern.match(candidate):
            return topic
    return None


_INTERROGATIVES = {
    "que",
    "quien",
    "como",
    "cuando",
    "donde",
    "porque",
    "cuanto",
    "cuanta",
    "cual",
    "what",
    "how",
    "who",
    "where",
    "when",
    "why",
    "which",
}
_QUESTION_STARTS = (
    "do you",
    "does ",
    "did you",
    "can you",
    "could you",
    "is ",
    "are ",
    "was ",
    "were ",
    "have ",
    "has ",
    "tell me",
    "dime",
    "cuentame",
    "explicame",
    "sabes",
    "conoces",
)


def detect_intent(text: str) -> Intent:
    """Intención determinista (ES/EN) sin IA; por defecto, enseñanza."""
    raw = (text or "").strip()
    if not raw:
        return Intent.TEACH
    folded = " ".join(_fold(raw).split())
    clean = _clean_folded(folded)
    if _GREETING_RE.match(clean):
        return Intent.GREETING
    if _EMOTION_RE.match(clean):
        return Intent.EMOTION
    # S2b/S2c: cortesía, estado de la persona o preguntas sobre Meli NO son
    # conocimiento. Se admite un saludo delante («Hola, ¿cómo estás?»,
    # «Hola, me encuentro bien hoy») sin comerse una pregunta real
    # («Hola, ¿qué es un avión?» sigue siendo QUESTION).
    if _is_user_state(raw):
        return Intent.SOCIAL
    if social_topic(raw) is not None:
        return Intent.SOCIAL
    if _has_question_mark(raw):
        return Intent.QUESTION
    tokens = clean.split(" ")
    if tokens and tokens[0] in _INTERROGATIVES:
        return Intent.QUESTION
    if any(clean.startswith(prefix) for prefix in _QUESTION_STARTS):
        return Intent.QUESTION
    return Intent.TEACH


def _template(table: dict[str, str], language: str) -> str:
    return table.get((language or "es").split("-")[0], table["es"])


def unavailable_text(language: str | None) -> str:
    """«No puedo pensar ahora» localizado: única fuente para vistas y conversación."""
    return _template(_UNAVAILABLE_TEMPLATES, language or "es")


def _user_name(user) -> str | None:
    if user is None or not getattr(user, "is_authenticated", False):
        return None
    fact = private_memory.current_memories(user).filter(fact_type="user.name").first()
    return fact.value_text if fact is not None else None


def _state_reply(text: str, primary: str) -> str:
    folded = " ".join(_fold(text or "").split())
    clean = _social_candidate(_clean_folded(folded))
    negative = bool(_STATE_NEGATIVE_RE.search(clean))
    if primary == "en":
        if negative:
            return (
                "I'm sorry you're feeling that way. If you'd like, tell me what's "
                "going on; I'm listening."
            )
        return (
            "I'm glad you're feeling good. Has something nice happened, or is it just a calm day?"
        )
    if negative:
        return "Siento que te sientas así. Si te apetece, cuéntame qué pasa; te escucho."
    return "Me alegra que hoy te encuentres bien. ¿Ha pasado algo bonito o es un día tranquilo?"


def _social_text(text: str, language: str) -> str:
    primary = (language or "es").split("-")[0]
    if _is_user_state(text):
        return _state_reply(text, primary)
    topic = social_topic(text)
    if topic is not None:
        return self_model.answer_self(topic, primary)
    return (
        "I'm fine, thanks for asking! How about you?"
        if primary == "en"
        else "¡Estoy bien, gracias por preguntar! ¿Y tú?"
    )


def smalltalk_answer(
    text: str,
    intent: Intent,
    *,
    user=None,
    language: str | None = None,
) -> QuickReply:
    """Respuesta corta para greeting/emotion/social (0 llamadas IA), con moderación."""
    if intent not in (Intent.GREETING, Intent.EMOTION, Intent.SOCIAL):
        raise ValueError("smalltalk_answer solo atiende greeting/emotion/social")
    lang = canonicalize_language_tag(language) or "es"
    if pre_moderate(text).decision is ModerationDecision.REJECT:
        return QuickReply(
            outcome="rejected",
            pet_text=_template(_REJECTED_TEMPLATES, lang),
            language=lang,
        )
    primary = lang.split("-")[0]
    if intent is Intent.GREETING:
        name = _user_name(user)
        if primary == "en":
            pet_text = f"Hi, {name}! Good to see you." if name else "Hi! Good to see you."
        else:
            pet_text = f"¡Hola, {name}! Me alegra verte." if name else "¡Hola! Me alegra verte."
        return QuickReply(outcome="greeting", pet_text=pet_text, language=lang)
    if intent is Intent.SOCIAL:
        return QuickReply(
            outcome="social",
            pet_text=_social_text(text, lang),
            language=lang,
        )
    folded = _fold(text)
    if "gracias" in folded or "thank" in folded:
        pet_text = (
            "You're welcome! Thank you for being here."
            if primary == "en"
            else "¡De nada! Gracias a ti por estar aquí."
        )
    else:
        pet_text = (
            "That's lovely! I'm really glad you feel that way."
            if primary == "en"
            else "¡Qué bonito! Me alegra mucho que te sientas así."
        )
    return QuickReply(outcome="emotion", pet_text=pet_text, language=lang)
