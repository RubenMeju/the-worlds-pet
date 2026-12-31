"""Voz autogestionada: protocolo propio y adaptadores (spec §10.2).

El backend Django media y autentica las cuentas; el audio va al sidecar
local (`apps/voice`) como cuerpo binario efímero y nunca se almacena,
registra ni envía a terceros. Sin sidecar, errores tipados honestos y la
conversación de texto sigue completa. Ningún adaptador conoce la memoria:
solo texto ↔ audio.
"""

import io
import json
import urllib.error
import urllib.parse
import urllib.request
import wave
from typing import Protocol

from django.conf import settings

SUPPORTED_VOICE_LANGUAGES = ("es", "en")


class VoiceError(Exception):
    """Error tipado de voz; `code` es el que ve el frontend (sin detalles)."""

    code = "voice_unavailable"
    status = 503


class VoiceUnavailableError(VoiceError):
    code = "voice_unavailable"


class VoiceBusyError(VoiceError):
    code = "voice_busy"


class VoiceTimeoutError(VoiceError):
    code = "voice_timeout"


class VoiceUnsupportedError(VoiceError):
    code = "voice_unsupported"
    status = 400


class VoiceInvalidAudioError(VoiceError):
    code = "invalid_audio"
    status = 400


class VoiceAudioTooLargeError(VoiceError):
    code = "audio_too_large"
    status = 413


class VoiceAudioTooLongError(VoiceError):
    code = "audio_too_long"
    status = 413


class VoiceProvider(Protocol):
    name: str

    def transcribe(self, audio: bytes, *, language: str) -> str:
        """Audio efímero (contenedor del navegador) → texto. No persiste."""
        ...

    def synthesize(self, text: str, *, language: str, preset: str | None = None) -> bytes:
        """Texto → WAV efímero. No persiste ni cachea."""
        ...


def _map_sidecar_error(payload: bytes) -> VoiceError:
    try:
        code = json.loads(payload.decode("utf-8", "replace")).get("error", "")
    except (ValueError, AttributeError):
        code = ""
    mapping = {
        "voice_busy": VoiceBusyError,
        "voice_unsupported": VoiceUnsupportedError,
        "invalid_audio": VoiceInvalidAudioError,
        "audio_too_large": VoiceAudioTooLargeError,
        "audio_too_long": VoiceAudioTooLongError,
    }
    return mapping.get(code, VoiceUnavailableError)()


class HttpVoiceProvider:
    """Adaptador HTTP al sidecar local (urllib de la stdlib, sin red externa)."""

    name = "http"

    def __init__(
        self,
        *,
        base_url: str,
        transcribe_timeout_ms: int = 30_000,
        synthesize_timeout_ms: int = 15_000,
        max_response_bytes: int = 8 * 1024 * 1024,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.transcribe_timeout_s = max(transcribe_timeout_ms, 1) / 1000
        self.synthesize_timeout_s = max(synthesize_timeout_ms, 1) / 1000
        self.max_response_bytes = max_response_bytes

    def _request(self, path: str, *, data: bytes, content_type: str, timeout_s: float) -> bytes:
        request = urllib.request.Request(
            f"{self.base_url}{path}",
            data=data,
            headers={"Content-Type": content_type},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout_s) as response:
                return response.read(self.max_response_bytes + 1)
        except urllib.error.HTTPError as exc:
            raise _map_sidecar_error(exc.read()) from exc
        except TimeoutError as exc:
            raise VoiceTimeoutError("el sidecar de voz tardó demasiado") from exc
        except (urllib.error.URLError, OSError) as exc:
            if isinstance(exc, TimeoutError) or "timed out" in str(exc).lower():
                raise VoiceTimeoutError("el sidecar de voz tardó demasiado") from exc
            raise VoiceUnavailableError("sidecar de voz no disponible") from exc

    def transcribe(self, audio: bytes, *, language: str) -> str:
        query = urllib.parse.urlencode({"language": language})
        payload = self._request(
            f"/v1/transcribe?{query}",
            data=audio,
            content_type="application/octet-stream",
            timeout_s=self.transcribe_timeout_s,
        )
        try:
            parsed = json.loads(payload.decode("utf-8", "replace"))
        except ValueError as exc:
            raise VoiceUnavailableError("respuesta del sidecar no válida") from exc
        text = parsed.get("text") if isinstance(parsed, dict) else None
        if not isinstance(text, str):
            raise VoiceUnavailableError("respuesta del sidecar no válida")
        return text

    def synthesize(self, text: str, *, language: str, preset: str | None = None) -> bytes:
        body: dict[str, str] = {"text": text, "language": language}
        if preset:
            body["preset"] = preset
        data = json.dumps(body).encode("utf-8")
        payload = self._request(
            "/v1/synthesize",
            data=data,
            content_type="application/json",
            timeout_s=self.synthesize_timeout_s,
        )
        if len(payload) > self.max_response_bytes or not payload.startswith(b"RIFF"):
            raise VoiceUnavailableError("audio del sidecar no válido")
        return payload


class FakeVoiceProvider:
    """Determinista para tests/desarrollo sin sidecar: WAV de silencio."""

    name = "fake"

    def transcribe(self, audio: bytes, *, language: str) -> str:
        if language == "en":
            return "Hello, I am Ana, and my dog is called Toby."
        return "Hola, soy Ana, y mi perro se llama Toby."

    def synthesize(self, text: str, *, language: str, preset: str | None = None) -> bytes:
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(22050)
            wf.writeframes(b"\x00\x00" * int(22050 * 0.4))
        return buffer.getvalue()


def create_voice_provider() -> VoiceProvider:
    """Factoría por configuración del backend. Sin fallback silencioso."""
    if not getattr(settings, "VOICE_ENABLED", False):
        raise VoiceUnavailableError("voz desactivada en la configuración")
    provider = (getattr(settings, "VOICE_PROVIDER", "http") or "http").lower()
    if provider == "fake":
        return FakeVoiceProvider()
    if provider == "http":
        base_url = (getattr(settings, "VOICE_SERVICE_URL", "") or "").strip()
        if not base_url:
            raise VoiceUnavailableError("falta VOICE_SERVICE_URL para el sidecar de voz")
        return HttpVoiceProvider(
            base_url=base_url,
            transcribe_timeout_ms=int(getattr(settings, "VOICE_TRANSCRIBE_TIMEOUT_MS", 30_000)),
            synthesize_timeout_ms=int(getattr(settings, "VOICE_SYNTHESIZE_TIMEOUT_MS", 15_000)),
        )
    raise VoiceUnavailableError(f"proveedor de voz no soportado: {provider!r}")
