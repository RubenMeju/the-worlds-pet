"""Tests del perfil de voz de Meli (receta meli-v1) y del selector de TTS."""

import io
import json
import wave
from pathlib import Path

import numpy as np
import pytest

from app import (
    DEFAULT_PROFILE_PATH,
    KokoroTts,
    PiperTts,
    VoiceProfileError,
    blend_voices,
    build_tts_engine,
    load_voice_profile,
    pcm16_wav,
)

PROFILE_PATH = Path(__file__).resolve().parents[1] / "voices" / "meli-v1.json"


def test_meli_v1_profile_is_valid():
    profile = load_voice_profile(str(PROFILE_PATH))
    assert profile.id == "meli-v1"
    assert profile.tts == "kokoro"
    assert set(profile.languages) == {"es", "en"}
    assert profile.languages["es"].lang_code == "es"
    assert profile.languages["en"].lang_code == "en-us"
    for spec in profile.languages.values():
        assert abs(sum(weight for _name, weight in spec.voices) - 1.0) < 1e-6
        assert all(weight > 0 for _name, weight in spec.voices)


def test_default_profile_path_exists():
    assert Path(DEFAULT_PROFILE_PATH) == PROFILE_PATH


def test_blend_voices_weighted_average():
    voices = {
        "a": np.array([[[1.0, 0.0]]], dtype=np.float32),
        "b": np.array([[[0.0, 2.0]]], dtype=np.float32),
    }
    mixed = blend_voices(voices.__getitem__, (("a", 0.75), ("b", 0.25)))
    assert mixed.shape == (1, 1, 2)
    np.testing.assert_allclose(mixed, [[[0.75, 0.5]]])
    assert mixed.dtype == np.float32


def test_blend_voices_normalizes_weights():
    voices = {"a": np.ones((2, 1, 2), dtype=np.float32)}
    mixed = blend_voices(voices.__getitem__, (("a", 3.0),))
    np.testing.assert_allclose(mixed, np.ones((2, 1, 2)))


def test_blend_voices_rejects_unknown_voice():
    voices = {"a": np.ones((1, 1, 2), dtype=np.float32)}
    with pytest.raises(VoiceProfileError, match="desconocida"):
        blend_voices(voices.__getitem__, (("a", 0.5), ("missing", 0.5)))


def test_blend_voices_rejects_incompatible_shape():
    voices = {
        "a": np.ones((1, 1, 2), dtype=np.float32),
        "b": np.ones((2, 1, 2), dtype=np.float32),
    }
    with pytest.raises(VoiceProfileError, match="incompatible"):
        blend_voices(voices.__getitem__, (("a", 0.5), ("b", 0.5)))


def test_blend_voices_rejects_nonpositive_weight():
    voices = {"a": np.ones((1, 1, 2), dtype=np.float32)}
    with pytest.raises(VoiceProfileError):
        blend_voices(voices.__getitem__, (("a", 0.0),))


def write_profile(tmp_path: Path, data: dict) -> str:
    path = tmp_path / "profile.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return str(path)


def test_profile_rejects_weights_not_summing_to_one(tmp_path):
    path = write_profile(
        tmp_path,
        {
            "id": "meli-test",
            "tts": "kokoro",
            "languages": {
                "es": {
                    "voices": [
                        {"name": "ef_dora", "weight": 0.5},
                        {"name": "em_alex", "weight": 0.2},
                    ]
                }
            },
        },
    )
    with pytest.raises(VoiceProfileError, match="sumar 1"):
        load_voice_profile(path)


def test_profile_rejects_unsupported_language_and_empty_voices(tmp_path):
    base = {"id": "meli-test", "tts": "kokoro", "languages": {}}
    path = write_profile(
        tmp_path,
        {**base, "languages": {"fr": {"voices": [{"name": "x", "weight": 1.0}]}}},
    )
    with pytest.raises(VoiceProfileError, match="no soportado"):
        load_voice_profile(path)
    path = write_profile(tmp_path, {**base, "languages": {"es": {"voices": []}}})
    with pytest.raises(VoiceProfileError, match="voces"):
        load_voice_profile(path)


def test_build_tts_engine_selects_kokoro_by_default(monkeypatch):
    monkeypatch.delenv("VOICE_TTS_ENGINE", raising=False)
    engine = build_tts_engine()
    assert isinstance(engine, KokoroTts)
    assert engine.profile.id == "meli-v1"


def test_build_tts_engine_piper_fallback(monkeypatch):
    monkeypatch.setenv("VOICE_TTS_ENGINE", "piper")
    engine = build_tts_engine()
    assert isinstance(engine, PiperTts)


def test_build_tts_engine_rejects_unknown(monkeypatch):
    monkeypatch.setenv("VOICE_TTS_ENGINE", "nope")
    with pytest.raises(ValueError, match="VOICE_TTS_ENGINE"):
        build_tts_engine()


def test_kokoro_missing_model_fails_loudly(tmp_path):
    engine = KokoroTts(
        model_path=str(tmp_path / "missing.onnx"),
        voices_path=str(tmp_path / "missing.bin"),
        profile_path=str(PROFILE_PATH),
        cpu_threads=2,
    )
    with pytest.raises(RuntimeError, match="modelo de voz no encontrado"):
        engine.ensure_loaded()


def test_pcm16_wav_roundtrip():
    samples = np.array([0.0, 0.5, -0.5, 1.0, -1.0], dtype=np.float32)
    data = pcm16_wav(samples, 24000)
    assert data[:4] == b"RIFF"
    with wave.open(io.BytesIO(data), "rb") as wf:
        assert wf.getnchannels() == 1
        assert wf.getsampwidth() == 2
        assert wf.getframerate() == 24000
        assert wf.getnframes() == len(samples)
        raw = wf.readframes(len(samples))
    pcm = np.frombuffer(raw, dtype=np.int16)
    assert pcm[1] == int(0.5 * 32767)
    assert pcm[2] == int(-0.5 * 32767)
