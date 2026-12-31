import unicodedata

import pytest

from worldpet.textnorm import (
    canonicalize_language_tag,
    is_rtl_language,
    normalize_text,
    normalized_term,
    preserve_original,
)


def test_espanol_conserva_acentos_y_enie():
    # ñ != n: la normalización nunca fusiona conceptos distintos.
    assert normalized_term("Niño") == "niño"
    assert normalized_term("nino") == "nino"
    assert normalized_term("corazón") == "corazón"
    assert normalized_term("Corazon") == "corazon"


def test_espanol_y_ingles_pliegan_mayusculas_y_espacios():
    assert normalized_term("  Hola   MUNDO  ") == "hola mundo"
    assert normalized_term("Hello World!") == "hello world"
    assert normalized_term("OCTOPUS") == "octopus"


def test_ingles_casefold_unicode():
    assert normalized_term("Straße") == "strasse"


def test_unicode_combinante_queda_nfc():
    combined = "café"  # e + acento combinante
    assert preserve_original(combined) == "café"
    assert len(preserve_original(combined)) == 4
    assert unicodedata.normalize("NFC", combined) == preserve_original(combined)


def test_chino_simplificado_y_tradicional_sin_espacios():
    assert normalized_term("章鱼") == "章鱼"
    assert normalized_term("章魚") == "章魚"
    # Nunca se insertan espacios donde el script no los usa.
    assert " " not in normalized_term("我喜欢章鱼")
    assert normalize_text("章鱼", "zh-hans").language == "zh-Hans"
    assert normalize_text("章魚", "ZH-HANT").language == "zh-Hant"


def test_japones_sin_espacios():
    assert normalized_term("タコ") == "タコ"
    assert normalized_term("たこ") == "たこ"
    assert " " not in normalized_term("蛸は三つの心臓")


def test_arabe_rtl_y_puntuacion_final():
    assert is_rtl_language("ar") is True
    assert is_rtl_language("ur") is True
    assert is_rtl_language("es") is False
    assert normalized_term("أخطبوط؟") == "أخطبوط"
    # El original conserva escritura/dirección tal cual.
    assert preserve_original("أخطبوط؟") == "أخطبوط؟"


def test_original_intacto_y_normalizado_separados():
    result = normalize_text("  ¡Hola,  MUNDO! ", "ES")
    assert result.original == "¡Hola,  MUNDO!"  # solo NFC + trim
    # La normalizada retira la puntuación exterior (¡…!), también la invertida.
    assert result.normalized == "hola, mundo"
    assert result.language == "es"


def test_canonicalize_language_tag():
    assert canonicalize_language_tag("ES") == "es"
    assert canonicalize_language_tag("en-us") == "en-US"
    assert canonicalize_language_tag("zh-hans") == "zh-Hans"
    assert canonicalize_language_tag("ZH-HANT-TW") == "zh-Hant-TW"
    assert canonicalize_language_tag("es_419") == "es-419"
    assert canonicalize_language_tag(None) is None
    assert canonicalize_language_tag("  ") is None
    with pytest.raises(ValueError):
        canonicalize_language_tag("no es una etiqueta!!")
    with pytest.raises(ValueError):
        canonicalize_language_tag("e")


def test_espacio_ideografico_colapsa():
    assert normalized_term("章鱼　好") == "章鱼 好"
