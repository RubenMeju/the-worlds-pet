"""Tests de la etapa de personaje y de los presets de laboratorio."""

import io
import json
import urllib.error
from pathlib import Path

import numpy as np
import pytest

from app import (
    DEFAULT_PROFILE_PATH,
    KokoroTts,
    PiperTts,
    TtsRouter,
    VoiceProfileError,
    VoiceService,
    VoiceUnsupportedError,
    ZonosTts,
    build_tts_engine,
    load_voice_profile,
    pcm16_wav,
    silence_wav,
)
from character import CharacterParams, apply_character, parse_character, spectral_eq

VOICES_DIR = Path(__file__).resolve().parents[1] / "voices"
LAB_DIR = VOICES_DIR / "lab"


def test_parse_character_none_and_valid():
    assert parse_character(None) is None
    params = parse_character({"pitch_st": 4.0, "formants": 1.15, "pitch_range": 1.12})
    assert params == CharacterParams(pitch_st=4.0, formants=1.15, pitch_range=1.12)


def test_parse_character_rejects_bad_values():
    with pytest.raises(ValueError, match="desconocido"):
        parse_character({"nope": 1})
    with pytest.raises(ValueError, match="numérico"):
        parse_character({"pitch_st": "alto"})
    with pytest.raises(ValueError, match="fuera de rango"):
        parse_character({"formants": 9.0})
    with pytest.raises(ValueError, match="objeto"):
        parse_character([1, 2])


def test_profile_with_character_and_lab_profiles_are_valid():
    base = load_voice_profile(str(DEFAULT_PROFILE_PATH))
    assert base.character is None
    lab_profiles = sorted(LAB_DIR.glob("*.json"))
    assert len(lab_profiles) == 4
    ids = []
    for path in lab_profiles:
        profile = load_voice_profile(str(path))
        assert profile.id == path.stem
        assert profile.tts == "zonos"
        assert profile.character is None
        assert set(profile.languages) == {"es", "en"}
        assert profile.languages["es"].lang_code == "es"
        assert profile.languages["en"].lang_code == "en_us"
        assert profile.controls
        assert profile.language_controls["en"]["accents_en.american"] == 1.0
        assert profile.speaker_id is not None or profile.speaker_embedding_base64
        ids.append(profile.id)
    assert ids == ["Z1_peluche", "Z1b_suave", "Z1c_mezcla", "Z1d_castellano"]
    ref = load_voice_profile(str(LAB_DIR / "Z1_peluche.json"))
    assert ref.speaker_id == "default_43e790fc116fd62a"
    assert ref.mastering is False
    soft = load_voice_profile(str(LAB_DIR / "Z1b_suave.json"))
    assert soft.mastering is True and soft.speaker_id is not None
    blend = load_voice_profile(str(LAB_DIR / "Z1c_mezcla.json"))
    assert blend.mastering is True
    assert blend.speaker_id is None and blend.speaker_embedding_base64


def test_zonos_profile_requires_speaker_id(tmp_path):
    path = tmp_path / "bad_zonos.json"
    path.write_text(
        '{"id":"bad","tts":"zonos","languages":{"es":{"lang":"es"}}}',
        encoding="utf-8",
    )
    with pytest.raises(VoiceProfileError, match="speaker_id"):
        load_voice_profile(str(path))


def test_piper_profile_requires_voice(tmp_path):
    path = tmp_path / "bad_piper.json"
    path.write_text(
        '{"id":"bad","tts":"piper","languages":{"es":{"speed":1.0}}}',
        encoding="utf-8",
    )
    with pytest.raises(VoiceProfileError, match="voice"):
        load_voice_profile(str(path))


def test_profile_rejects_invalid_character(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(
        '{"id":"x","tts":"kokoro","character":{"formants":9},'
        '"languages":{"es":{"voices":[{"name":"a","weight":1}]}}}',
        encoding="utf-8",
    )
    with pytest.raises(VoiceProfileError, match="character"):
        load_voice_profile(str(path))


def test_spectral_eq_preserves_length_and_level():
    rng = np.random.default_rng(7)
    audio = rng.standard_normal(1600).astype(np.float32) * 0.2
    out = spectral_eq(audio, 24000, low_cut=90.0, presence_db=3.0, air_db=2.0, warmth_db=1.0)
    assert out.shape == audio.shape
    assert np.isfinite(out).all()


def test_apply_character_smoke():
    sr = 24000
    t = np.arange(int(0.5 * sr)) / sr
    # Voz sintética con armónicos y silencio final.
    f0 = 180.0
    audio = (
        0.3 * np.sin(2 * np.pi * f0 * t)
        + 0.15 * np.sin(2 * np.pi * 2 * f0 * t)
        + 0.1 * np.sin(2 * np.pi * 3 * f0 * t)
    ).astype(np.float32)
    audio[-int(0.05 * sr) :] = 0.0
    params = CharacterParams(pitch_st=4.0, formants=1.15, pitch_range=1.1, breath=0.03)
    out = apply_character(audio, sr, params)
    assert out.dtype == np.float32
    assert out.size > 0
    assert np.isfinite(out).all()
    assert float(np.max(np.abs(out))) <= 0.93


def test_piper_registry_accepts_piper_profile(tmp_path):
    path = tmp_path / "piper_test.json"
    path.write_text(
        json.dumps(
            {
                "id": "P_test",
                "tts": "piper",
                "languages": {"es": {"speed": 1.0, "voice": "some-voice", "speaker": 0}},
            }
        ),
        encoding="utf-8",
    )
    engine = PiperTts({}, profile_paths=[str(path)], voices_dir="/no/existe")
    assert engine.preset_ids == ["P_test"]
    with pytest.raises(VoiceUnsupportedError, match="preset"):
        engine.synthesize("hola", "es", preset="no_existe")


def test_zonos_registry_accepts_lab_profiles():
    extras = sorted(str(p) for p in LAB_DIR.glob("*.json"))
    engine = ZonosTts("http://zonos.test", extras)
    assert engine.preset_ids == [
        "Z1_peluche",
        "Z1b_suave",
        "Z1c_mezcla",
        "Z1d_castellano",
    ]
    with pytest.raises(VoiceUnsupportedError, match="Zonos"):
        engine.synthesize("hola", "es", preset="no_existe")


def test_zonos_synthesize_sends_controls_and_language(monkeypatch):
    captured = {}

    class FakeResponse:
        def __init__(self, data):
            self._data = data

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self, size=-1):
            return self._data if size < 0 else self._data[:size]

    wav = pcm16_wav(np.zeros(64, dtype=np.float32), 44100)

    def fake_urlopen(request, timeout=None):
        captured["url"] = request.full_url
        captured["body"] = json.loads(request.data.decode("utf-8"))
        captured["timeout"] = timeout
        return FakeResponse(wav)

    monkeypatch.setattr("app.urllib.request.urlopen", fake_urlopen)
    engine = ZonosTts("http://zonos.test/", [str(LAB_DIR / "Z1_peluche.json")], timeout_s=12)
    audio = engine.synthesize("Hola", "en", preset="Z1_peluche")
    assert audio == wav
    assert captured["url"] == "http://zonos.test/v2/generate"
    assert captured["timeout"] == 12
    body = captured["body"]
    assert body["language"] == "en_us"
    assert body["speaker_embedding_id"] == "default_43e790fc116fd62a"
    assert body["speaker_mode"] == "embedding"
    assert body["format"] == "wav" and body["stream"] is False
    assert body["controls"]["identity.age"] == pytest.approx(-1.5)
    assert body["controls"]["accents_en.american"] == pytest.approx(1.0)
    assert "accents_en.american" not in engine._controls_for(engine.profiles["Z1_peluche"], "es")


def test_zonos_maps_http_400_to_unsupported(monkeypatch):
    def fake_urlopen(request, timeout=None):
        raise urllib.error.HTTPError(
            request.full_url, 400, "bad", {}, io.BytesIO(b'{"detail":"x"}')
        )

    monkeypatch.setattr("app.urllib.request.urlopen", fake_urlopen)
    engine = ZonosTts("http://zonos.test", [str(LAB_DIR / "Z1_peluche.json")])
    with pytest.raises(VoiceUnsupportedError, match="Zonos"):
        engine.synthesize("Hola", "es", preset="Z1_peluche")


def test_zonos_embedding_profile_sends_base64_and_masters(monkeypatch):
    captured = {}
    sr = 44100
    t = np.arange(int(0.2 * sr)) / sr
    raw_wav = pcm16_wav((0.5 * np.sin(2 * np.pi * 220.0 * t)).astype(np.float32), sr)

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self, size=-1):
            return raw_wav

    def fake_urlopen(request, timeout=None):
        captured["body"] = json.loads(request.data.decode("utf-8"))
        return FakeResponse()

    monkeypatch.setattr("app.urllib.request.urlopen", fake_urlopen)
    engine = ZonosTts("http://zonos.test", [str(LAB_DIR / "Z1c_mezcla.json")])
    audio = engine.synthesize("Hola", "es", preset="Z1c_mezcla")
    assert audio.startswith(b"RIFF")
    assert audio != raw_wav  # mastering aplicado
    body = captured["body"]
    assert "speaker_embedding_base64" in body
    assert "speaker_embedding_id" not in body


def test_kokoro_rejects_non_kokoro_profiles():
    with pytest.raises(VoiceProfileError, match="Kokoro"):
        KokoroTts(
            model_path="/no/existe.onnx",
            voices_path="/no/existe.bin",
            profile_path=str(VOICES_DIR / "meli-v1.json"),
            cpu_threads=1,
            extra_profile_paths=[str(LAB_DIR / "Z1_peluche.json")],
        )


def test_tts_router_routes_by_preset():
    class StubEngine:
        def __init__(self, name, ids):
            self.name = name
            self._ids = ids
            self.calls = []

        @property
        def preset_ids(self):
            return list(self._ids)

        def synthesize(self, text, language, preset=None):
            self.calls.append((text, language, preset))
            return f"{self.name}:{preset}".encode()

    kokoro = StubEngine("kokoro", ["meli-v1"])
    piper = StubEngine("piper", ["C1_clara"])
    router = TtsRouter(
        {"kokoro": kokoro, "piper": piper},
        default_preset="meli-v1",
        default_engine="kokoro",
    )
    assert router.preset_ids == ["C1_clara", "meli-v1"]
    assert router.synthesize("hola", "es") == b"kokoro:meli-v1"
    assert router.synthesize("hola", "es", preset="C1_clara") == b"piper:C1_clara"
    with pytest.raises(VoiceUnsupportedError):
        router.synthesize("hola", "es", preset="nope")


def test_build_engine_loads_lab_only_when_enabled(monkeypatch):
    monkeypatch.delenv("VOICE_TTS_ENGINE", raising=False)
    monkeypatch.delenv("VOICE_LAB_ENABLED", raising=False)
    assert build_tts_engine().preset_ids == ["meli-v1"]
    monkeypatch.setenv("VOICE_LAB_ENABLED", "true")
    engine = build_tts_engine()
    assert isinstance(engine, TtsRouter)
    assert engine.preset_ids == [
        "Z1_peluche",
        "Z1b_suave",
        "Z1c_mezcla",
        "Z1d_castellano",
        "meli-v1",
    ]


def test_voice_service_forwards_preset():
    class RecordingEngine:
        name = "recording"

        def __init__(self):
            self.calls = []
            self.audio = silence_wav(0.1)

        def synthesize(self, text, language, preset=None):
            self.calls.append((text, language, preset))
            return self.audio

    engine = RecordingEngine()
    service = VoiceService(engine)
    wav, _duration = service.synthesize("hola", "es", preset="P1_clara")
    assert wav == engine.audio
    assert engine.calls == [("hola", "es", "P1_clara")]
