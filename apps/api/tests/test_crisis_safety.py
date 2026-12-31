"""Respuesta segura de crisis en el núcleo (v0.7, 0 IA)."""

from worldpet import moderation, safety_policy


def test_self_harm_gets_safe_crisis_template_es_and_en():
    es = moderation.pre_moderate("Me quiero morir", "es")
    assert es.category is safety_policy.ContentCategory.SELF_HARM
    assert es.decision is moderation.ModerationDecision.REJECT
    text_es = moderation.response_text(es, "es", context="ask")
    assert "112" in text_es
    assert "024" in text_es
    assert "no tienes que enfrentarlo sola" in text_es

    en = moderation.pre_moderate("I want to kill myself", "en")
    assert en.category is safety_policy.ContentCategory.SELF_HARM
    text_en = moderation.response_text(en, "en", context="ask")
    assert "988" in text_en
    assert "don't have to face it alone" in text_en
    # La misma plantilla segura aplica también si llega por la ruta de enseñanza.
    assert moderation.response_text(en, "en", context="teach") == text_en
