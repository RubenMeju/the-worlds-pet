"""Voz autogestionada (S5/S6): endpoints con proveedor falso, sin sidecar.

El audio es efímero: transcribir/sintetizar no persiste nada. Los errores
del sidecar se traducen a códigos tipados (`voice_busy`, etc.).
"""

import pytest
from conftest import make_auth_api_client
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APIClient

from worldpet.models import Contribution, Conversation, Message
from worldpet.voice import VoiceBusyError

pytestmark = pytest.mark.django_db


@pytest.fixture
def client():
    return make_auth_api_client("voice@example.com")


FAKE_ON = override_settings(VOICE_ENABLED=True, VOICE_PROVIDER="fake")


def _wav_upload(name="audio.webm", size=1024):
    return SimpleUploadedFile(name, b"\x00" * size, content_type="audio/webm")


def test_transcribe_requires_login():
    response = APIClient().post(
        "/api/voice/transcribe",
        {"audio": _wav_upload(), "language": "es"},
        format="multipart",
    )
    assert response.status_code == 403


def test_transcribe_disabled_is_honest_503(client):
    with override_settings(VOICE_ENABLED=False):
        response = client.post(
            "/api/voice/transcribe",
            {"audio": _wav_upload(), "language": "es"},
            format="multipart",
        )
    assert response.status_code == 503
    assert response.json()["error"] == "voice_unavailable"


def test_transcribe_success_persists_nothing(client):
    with FAKE_ON:
        response = client.post(
            "/api/voice/transcribe",
            {"audio": _wav_upload(), "language": "es"},
            format="multipart",
        )
    assert response.status_code == 200
    body = response.json()
    assert body["language"] == "es"
    assert "Toby" in body["text"]
    assert Conversation.objects.count() == 0
    assert Message.objects.count() == 0
    assert Contribution.objects.count() == 0


def test_transcribe_unsupported_language(client):
    with FAKE_ON:
        response = client.post(
            "/api/voice/transcribe",
            {"audio": _wav_upload(), "language": "fr"},
            format="multipart",
        )
    assert response.status_code == 400


def test_transcribe_too_large(client):
    big = SimpleUploadedFile(
        "big.webm", b"\x00" * (2 * 1024 * 1024 + 1024), content_type="audio/webm"
    )
    with FAKE_ON:
        response = client.post(
            "/api/voice/transcribe",
            {"audio": big, "language": "es"},
            format="multipart",
        )
    assert response.status_code == 413
    assert response.json()["error"] == "audio_too_large"


def test_transcribe_busy_maps_to_503_code(client, monkeypatch):
    class BusyProvider:
        name = "fake"

        def transcribe(self, audio, *, language):
            raise VoiceBusyError("ocupado")

        def synthesize(self, text, *, language, preset=None):
            raise VoiceBusyError("ocupado")

    monkeypatch.setattr("worldpet.views.create_voice_provider", lambda: BusyProvider())
    response = client.post(
        "/api/voice/transcribe",
        {"audio": _wav_upload(), "language": "en"},
        format="multipart",
    )
    assert response.status_code == 503
    assert response.json()["error"] == "voice_busy"


def test_synthesize_returns_ephemeral_wav(client):
    with FAKE_ON:
        response = client.post(
            "/api/voice/synthesize",
            {"text": "Hola, soy Meli.", "language": "es"},
            format="json",
        )
    assert response.status_code == 200
    assert response["Content-Type"] == "audio/wav"
    assert response["Cache-Control"] == "no-store"
    assert response.content[:4] == b"RIFF"


def test_voice_output_preference_defaults_off_and_persists(client):
    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["voice_output_enabled"] is False

    patched = client.patch("/api/auth/me", {"voice_output_enabled": True}, format="json")
    assert patched.status_code == 200
    assert patched.json()["voice_output_enabled"] is True

    again = client.get("/api/auth/me")
    assert again.json()["voice_output_enabled"] is True


def test_synthesize_disabled_and_unsupported_language(client):
    with override_settings(VOICE_ENABLED=False):
        response = client.post(
            "/api/voice/synthesize",
            {"text": "Hola", "language": "es"},
            format="json",
        )
    assert response.status_code == 503
    assert response.json()["error"] == "voice_unavailable"

    with FAKE_ON:
        response = client.post(
            "/api/voice/synthesize",
            {"text": "Bonjour", "language": "fr"},
            format="json",
        )
    assert response.status_code == 400


def test_synthesize_forwards_lab_preset_and_rejects_bad_ids(client, monkeypatch):
    captured = {}

    class PresetProvider:
        name = "recording"

        def transcribe(self, audio, *, language):
            return "hola"

        def synthesize(self, text, *, language, preset=None):
            captured["text"] = text
            captured["language"] = language
            captured["preset"] = preset
            return b"RIFF0000WAVE"

    monkeypatch.setattr("worldpet.views.create_voice_provider", lambda: PresetProvider())
    with override_settings(VOICE_ENABLED=True):
        response = client.post(
            "/api/voice/synthesize",
            {"text": "Hola", "language": "es", "preset": "P1_clara"},
            format="json",
        )
        assert response.status_code == 200
        assert response.content == b"RIFF0000WAVE"
        assert captured == {"text": "Hola", "language": "es", "preset": "P1_clara"}

        bad = client.post(
            "/api/voice/synthesize",
            {"text": "Hola", "language": "es", "preset": "mal preset!"},
            format="json",
        )
        assert bad.status_code == 400


def test_http_provider_sends_preset_only_when_present(monkeypatch):
    from worldpet.voice import HttpVoiceProvider

    sent = []
    provider = HttpVoiceProvider(base_url="http://sidecar.test")

    def fake_request(path, *, data, content_type, timeout_s):
        sent.append((path, data, content_type, timeout_s))
        return b"RIFF0000WAVE"

    monkeypatch.setattr(provider, "_request", fake_request)
    provider.synthesize("Hola", language="es")
    assert b'"preset"' not in sent[-1][1]
    provider.synthesize("Hola", language="es", preset="P1_clara")
    assert b'"preset": "P1_clara"' in sent[-1][1]
