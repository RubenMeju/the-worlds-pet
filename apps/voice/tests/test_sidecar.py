"""Tests del sidecar con el motor fake: sin modelos, sin red, sin disco."""

import io
import wave

import pytest
from fastapi.testclient import TestClient

from app import (
    FakeEngine,
    VoiceAudioTooLongError,
    VoiceBusyError,
    VoiceInvalidAudioError,
    VoiceService,
    create_app,
)


def make_wav(seconds: float = 1.0, rate: int = 16000) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(b"\x00\x00" * int(rate * seconds))
    return buffer.getvalue()


@pytest.fixture
def service():
    return VoiceService(FakeEngine(), max_audio_bytes=1024 * 1024, max_audio_seconds=30.0)


@pytest.fixture
def client(service):
    return TestClient(create_app(service))


def test_healthz(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json()["engine"] == "fake"


def test_transcribe_wav_es(client):
    response = client.post(
        "/v1/transcribe?language=es",
        content=make_wav(1.0),
        headers={"Content-Type": "audio/wav"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["language"] == "es"
    assert "Toby" in body["text"]


def test_transcribe_unsupported_language(client):
    response = client.post(
        "/v1/transcribe?language=fr",
        content=make_wav(1.0),
        headers={"Content-Type": "audio/wav"},
    )
    assert response.status_code == 400
    assert response.json()["error"] == "voice_unsupported"


def test_transcribe_invalid_audio(client):
    response = client.post(
        "/v1/transcribe?language=es",
        content=b"esto no es audio",
        headers={"Content-Type": "application/octet-stream"},
    )
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_audio"


def test_transcribe_too_long(service):
    with pytest.raises(VoiceAudioTooLongError):
        service.transcribe(make_wav(31.0), "es")


def test_transcribe_busy_when_engine_held(service):
    service.lock.acquire()
    try:
        with pytest.raises(VoiceBusyError):
            service.transcribe(make_wav(1.0), "es")
    finally:
        service.lock.release()


def test_service_invalid_audio(service):
    with pytest.raises(VoiceInvalidAudioError):
        service.transcribe(b"nope", "es")


def test_synthesize_returns_wav(client):
    response = client.post("/v1/synthesize", json={"text": "Hola", "language": "es"})
    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/wav"
    with wave.open(io.BytesIO(response.content), "rb") as wf:
        assert wf.getnframes() > 0
        assert wf.getframerate() == 22050


def test_synthesize_rejects_overlong_text(client):
    response = client.post("/v1/synthesize", json={"text": "a" * 501, "language": "es"})
    assert response.status_code == 422
