"""Sidecar de voz autogestionada (PROJECT_SPEC.md §10.2).

STT/TTS locales en CPU, audio efímero: el audio entra como cuerpo binario,
se decodifica a memoria (float32 a 16 kHz) y jamás se escribe a disco ni se
registra. Un solo mutex para todo el motor: ocupado ⇒ busy inmediato, sin
cola. Los logs anotan operación, idioma, tamaño y duración — nunca texto.
"""

import asyncio
import io
import logging
import os
import threading
import wave
from dataclasses import dataclass

import av
import numpy as np
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

logger = logging.getLogger("voice_sidecar")

SUPPORTED_LANGUAGES = ("es", "en")
TARGET_RATE = 16000


class VoiceSidecarError(Exception):
    code = "voice_unavailable"
    status = 503


class VoiceBusyError(VoiceSidecarError):
    code = "voice_busy"


class VoiceUnsupportedError(VoiceSidecarError):
    code = "voice_unsupported"
    status = 400


class VoiceInvalidAudioError(VoiceSidecarError):
    code = "invalid_audio"
    status = 400


class VoiceAudioTooLargeError(VoiceSidecarError):
    code = "audio_too_large"
    status = 413


class VoiceAudioTooLongError(VoiceSidecarError):
    code = "audio_too_long"
    status = 413


def _primary(language: str | None) -> str:
    return (language or "es").strip().lower().replace("_", "-").split("-")[0]


def decode_audio_16k(data: bytes) -> np.ndarray:
    """Decodifica cualquier contenedor (wav/webm/mp4…) a mono float32 16 kHz."""
    try:
        container = av.open(io.BytesIO(data), mode="r")
    except Exception as exc:
        raise VoiceInvalidAudioError("audio no decodificable") from exc
    try:
        streams = container.streams.audio
        if not streams:
            raise VoiceInvalidAudioError("sin pista de audio")
        resampler = av.audio.resampler.AudioResampler(
            format="fltp", layout="mono", rate=TARGET_RATE
        )
        chunks: list[np.ndarray] = []
        for frame in container.decode(streams[0]):
            for converted in resampler.resample(frame):
                chunks.append(converted.to_ndarray().flatten())
        for converted in resampler.resample(None):
            chunks.append(converted.to_ndarray().flatten())
    except VoiceSidecarError:
        raise
    except Exception as exc:
        raise VoiceInvalidAudioError("audio no decodificable") from exc
    finally:
        container.close()
    if not chunks:
        raise VoiceInvalidAudioError("audio vacío")
    samples = np.concatenate(chunks).astype(np.float32, copy=False)
    if samples.size == 0:
        raise VoiceInvalidAudioError("audio vacío")
    return samples


def silence_wav(seconds: float = 0.4, rate: int = 22050) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(b"\x00\x00" * int(rate * seconds))
    return buffer.getvalue()


class FakeEngine:
    """Motor determinista para tests/CI: sin modelos, sin red, sin disco."""

    name = "fake"

    def transcribe(self, samples: np.ndarray, language: str) -> str:
        if language == "en":
            return "Hello, I am Ana, and my dog is called Toby."
        return "Hola, soy Ana, y mi perro se llama Toby."

    def synthesize(self, text: str, language: str) -> bytes:
        return silence_wav()


class RealEngine:
    """faster-whisper (STT) + Piper (TTS), modelos fijados por el spike."""

    name = "real"

    def __init__(self) -> None:
        self._whisper = None
        self._whisper_lock = threading.Lock()
        self._voices: dict[str, object] = {}
        self._stt_path = os.environ.get("VOICE_STT_MODEL_PATH", "/app/models/faster-whisper-small")
        self._stt_name = os.environ.get("VOICE_STT_MODEL", "small")
        self._cpu_threads = int(os.environ.get("VOICE_CPU_THREADS", "8"))
        self._voice_paths = {
            "es": os.environ.get("VOICE_PIPER_ES", "/app/models/voices/es_ES-davefx-medium.onnx"),
            "en": os.environ.get("VOICE_PIPER_EN", "/app/models/voices/en_US-ljspeech-medium.onnx"),
        }

    def ensure_stt_loaded(self) -> None:
        if self._whisper is not None:
            return
        with self._whisper_lock:
            if self._whisper is not None:
                return
            from faster_whisper import WhisperModel

            kwargs = {"device": "cpu", "compute_type": "int8", "cpu_threads": self._cpu_threads}
            if os.path.isdir(self._stt_path):
                self._whisper = WhisperModel(self._stt_path, local_files_only=True, **kwargs)
            else:
                revision = os.environ.get("VOICE_STT_REVISION") or None
                self._whisper = WhisperModel(self._stt_name, revision=revision, **kwargs)

    def transcribe(self, samples: np.ndarray, language: str) -> str:
        self.ensure_stt_loaded()
        segments, _info = self._whisper.transcribe(
            samples,
            language=language,
            vad_filter=True,
            beam_size=1,
            condition_on_previous_text=False,
        )
        return "".join(segment.text for segment in segments).strip()

    def _voice(self, language: str):
        if language in self._voices:
            return self._voices[language]
        path = self._voice_paths.get(language)
        if not path or not os.path.isfile(path):
            raise VoiceUnsupportedError(f"sin voz instalada para {language}")
        from piper import PiperVoice

        voice = PiperVoice.load(path)
        self._voices[language] = voice
        return voice

    def synthesize(self, text: str, language: str) -> bytes:
        voice = self._voice(language)
        chunks = list(voice.synthesize(text))
        if not chunks:
            raise VoiceInvalidAudioError("síntesis vacía")
        raw = b"".join(chunk.audio_int16_bytes for chunk in chunks)
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(chunks[0].sample_rate)
            wf.writeframes(raw)
        return buffer.getvalue()


@dataclass
class VoiceService:
    engine: object
    max_audio_bytes: int = 2 * 1024 * 1024
    max_audio_seconds: float = 30.0

    def __post_init__(self) -> None:
        self.lock = threading.Lock()

    @property
    def engine_name(self) -> str:
        return getattr(self.engine, "name", "unknown")

    def transcribe(self, data: bytes, language: str | None) -> tuple[str, float]:
        lang = _primary(language)
        if lang not in SUPPORTED_LANGUAGES:
            raise VoiceUnsupportedError("idioma sin voz")
        if len(data) > self.max_audio_bytes:
            raise VoiceAudioTooLargeError("audio demasiado grande")
        if not self.lock.acquire(blocking=False):
            raise VoiceBusyError("motor ocupado")
        try:
            samples = decode_audio_16k(data)
            duration = samples.size / TARGET_RATE
            if duration > self.max_audio_seconds:
                raise VoiceAudioTooLongError("audio demasiado largo")
            text = self.engine.transcribe(samples, lang)
            return text, duration
        finally:
            self.lock.release()

    def synthesize(self, text: str, language: str | None) -> tuple[bytes, float]:
        lang = _primary(language)
        if lang not in SUPPORTED_LANGUAGES:
            raise VoiceUnsupportedError("idioma sin voz")
        if not self.lock.acquire(blocking=False):
            raise VoiceBusyError("motor ocupado")
        try:
            wav_bytes = self.engine.synthesize(text, lang)
            with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
                duration = wf.getnframes() / wf.getframerate()
            return wav_bytes, duration
        finally:
            self.lock.release()


class SynthesizeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    language: str = "es"


def _error_response(exc: VoiceSidecarError) -> JSONResponse:
    return JSONResponse({"error": exc.code}, status_code=exc.status)


def _default_service() -> VoiceService:
    engine = FakeEngine() if os.environ.get("VOICE_ENGINE", "real") == "fake" else RealEngine()
    return VoiceService(
        engine,
        max_audio_bytes=int(os.environ.get("VOICE_MAX_AUDIO_BYTES", str(2 * 1024 * 1024))),
        max_audio_seconds=float(os.environ.get("VOICE_MAX_AUDIO_SECONDS", "30")),
    )


def create_app(service: VoiceService | None = None) -> FastAPI:
    svc = service or _default_service()

    async def lifespan(_app: FastAPI):
        # En modo real se carga el STT al arrancar: si el modelo falta, el
        # contenedor no pasa el healthcheck en vez de fallar a la primera voz.
        ensure = getattr(svc.engine, "ensure_stt_loaded", None)
        if callable(ensure):
            await asyncio.to_thread(ensure)
        yield

    app = FastAPI(
        title="worlds-pet-voice",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )
    app.state.service = svc

    @app.get("/healthz")
    async def healthz():
        return {"status": "ok", "engine": svc.engine_name, "busy": svc.lock.locked()}

    @app.post("/v1/transcribe")
    async def transcribe(request: Request, language: str = "es"):
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > svc.max_audio_bytes:
                return _error_response(VoiceAudioTooLargeError("audio demasiado grande"))
        lang = _primary(language)
        try:
            text, duration = await asyncio.to_thread(svc.transcribe, bytes(body), lang)
        except VoiceSidecarError as exc:
            logger.info("voice_transcribe lang=%s bytes=%d result=%s", lang, len(body), exc.code)
            return _error_response(exc)
        logger.info(
            "voice_transcribe lang=%s bytes=%d duration_s=%.2f result=ok",
            lang,
            len(body),
            duration,
        )
        return {"text": text, "language": lang}

    @app.post("/v1/synthesize")
    async def synthesize(payload: SynthesizeRequest):
        lang = _primary(payload.language)
        try:
            wav_bytes, duration = await asyncio.to_thread(svc.synthesize, payload.text, lang)
        except VoiceSidecarError as exc:
            logger.info(
                "voice_synthesize lang=%s chars=%d result=%s",
                lang,
                len(payload.text),
                exc.code,
            )
            return _error_response(exc)
        logger.info(
            "voice_synthesize lang=%s chars=%d duration_s=%.2f result=ok",
            lang,
            len(payload.text),
            duration,
        )
        return Response(
            content=wav_bytes,
            media_type="audio/wav",
            headers={"Cache-Control": "no-store"},
        )

    return app


app = create_app()
