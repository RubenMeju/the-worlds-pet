"""Sidecar de voz autogestionada (PROJECT_SPEC.md §10.2).

STT/TTS locales en CPU, audio efímero: el audio entra como cuerpo binario,
se decodifica a memoria (float32 a 16 kHz) y jamás se escribe a disco ni se
registra. Un solo mutex para todo el motor: ocupado ⇒ busy inmediato, sin
cola. Los logs anotan operación, idioma, tamaño y duración — nunca texto.
"""

import asyncio
import base64
import binascii
import glob
import io
import json
import logging
import math
import os
import threading
import urllib.error
import urllib.request
import wave
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field

import av
import numpy as np
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

from character import CharacterParams, apply_character, parse_character

logger = logging.getLogger("voice_sidecar")

SUPPORTED_LANGUAGES = ("es", "en")
TARGET_RATE = 16000
DEFAULT_PROFILE_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "voices", "meli-v1.json"
)


def _env_str(name: str, default: str) -> str:
    value = os.environ.get(name)
    return value.strip() if value and value.strip() else default


class VoiceSidecarError(Exception):
    code = "voice_unavailable"
    status = 503


class VoiceUnavailableError(VoiceSidecarError):
    pass


class VoiceTimeoutError(VoiceSidecarError):
    code = "voice_timeout"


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

    def synthesize(self, text: str, language: str, preset: str | None = None) -> bytes:
        return silence_wav()


class VoiceProfileError(ValueError):
    """Perfil de voz ausente, ilegible o inválido."""


@dataclass(frozen=True)
class LanguageVoice:
    lang_code: str
    speed: float
    voices: tuple[tuple[str, float], ...] = ()
    voice: str | None = None
    speaker: int | None = None


def _parse_controls(raw: object, label: str) -> dict[str, float]:
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise VoiceProfileError(f"{label} debe ser un objeto")
    controls: dict[str, float] = {}
    for key, value in raw.items():
        if not isinstance(key, str) or not key.strip():
            raise VoiceProfileError(f"{label} tiene una clave inválida")
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise VoiceProfileError(f"{label}.{key} debe ser numérico")
        if not math.isfinite(float(value)):
            raise VoiceProfileError(f"{label}.{key} debe ser finito")
        controls[key.strip()] = float(value)
    return controls


@dataclass(frozen=True)
class VoiceProfile:
    id: str
    tts: str
    languages: Mapping[str, LanguageVoice]
    character: CharacterParams | None = None
    speaker_id: str | None = None
    speaker_embedding_base64: str | None = None
    seed: int = 1
    controls: Mapping[str, float] = field(default_factory=dict)
    language_controls: Mapping[str, Mapping[str, float]] = field(default_factory=dict)
    mastering: bool = False


def load_voice_profile(path: str) -> VoiceProfile:
    """Carga y valida la receta versionada de la voz (p. ej. `meli-v1`)."""
    try:
        with open(path, encoding="utf-8") as fp:
            raw = json.load(fp)
    except (OSError, json.JSONDecodeError) as exc:
        raise VoiceProfileError(f"perfil de voz ilegible: {path}") from exc
    if not isinstance(raw, dict):
        raise VoiceProfileError("el perfil de voz debe ser un objeto JSON")
    profile_id = raw.get("id")
    tts = raw.get("tts")
    languages_raw = raw.get("languages")
    if not isinstance(profile_id, str) or not profile_id.strip():
        raise VoiceProfileError("el perfil necesita un id")
    if not isinstance(tts, str) or not tts.strip():
        raise VoiceProfileError("el perfil necesita tts")
    if not isinstance(languages_raw, dict) or not languages_raw:
        raise VoiceProfileError("el perfil necesita languages")
    try:
        character = parse_character(raw.get("character"))
    except ValueError as exc:
        raise VoiceProfileError(f"character inválido: {exc}") from exc
    tts_name = tts.strip().lower()
    speaker_id = raw.get("speaker_id")
    speaker_embedding_base64 = raw.get("speaker_embedding_base64")
    mastering = raw.get("mastering", False)
    if not isinstance(mastering, bool):
        raise VoiceProfileError("mastering debe ser booleano")
    if speaker_embedding_base64 is not None:
        if not isinstance(speaker_embedding_base64, str) or not speaker_embedding_base64.strip():
            raise VoiceProfileError("speaker_embedding_base64 inválido")
        speaker_embedding_base64 = speaker_embedding_base64.strip()
        try:
            decoded = base64.b64decode(speaker_embedding_base64, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise VoiceProfileError("speaker_embedding_base64 no es base64 válido") from exc
        if not decoded.startswith(b"\x93NUMPY"):
            raise VoiceProfileError("speaker_embedding_base64 no es un .npy")
    seed = raw.get("seed", 1)
    controls = _parse_controls(raw.get("controls"), "controls")
    language_controls_raw = raw.get("language_controls", {})
    language_controls: dict[str, dict[str, float]] = {}
    if language_controls_raw is not None:
        if not isinstance(language_controls_raw, dict):
            raise VoiceProfileError("language_controls debe ser un objeto")
        for lang_key, value in language_controls_raw.items():
            if lang_key not in SUPPORTED_LANGUAGES:
                raise VoiceProfileError(f"language_controls con idioma no soportado: {lang_key}")
            language_controls[lang_key] = _parse_controls(value, f"language_controls.{lang_key}")
    if tts_name == "zonos":
        if speaker_embedding_base64 is None and (
            not isinstance(speaker_id, str) or not speaker_id.strip()
        ):
            raise VoiceProfileError(
                "el perfil Zonos necesita speaker_id o speaker_embedding_base64"
            )
        if not isinstance(seed, int) or isinstance(seed, bool):
            raise VoiceProfileError("seed debe ser un entero")
    languages: dict[str, LanguageVoice] = {}
    for lang, spec in languages_raw.items():
        if lang not in SUPPORTED_LANGUAGES:
            raise VoiceProfileError(f"idioma no soportado en el perfil: {lang}")
        if not isinstance(spec, dict):
            raise VoiceProfileError(f"idioma inválido en el perfil: {lang}")
        lang_code = spec.get("lang", lang)
        speed = spec.get("speed", 1.0)
        voices_raw = spec.get("voices")
        if not isinstance(lang_code, str) or not lang_code.strip():
            raise VoiceProfileError(f"lang_code inválido en {lang}")
        if (
            not isinstance(speed, (int, float))
            or isinstance(speed, bool)
            or not 0.5 <= float(speed) <= 1.5
        ):
            raise VoiceProfileError(f"speed fuera de rango (0.5–1.5) en {lang}")
        if tts_name == "zonos":
            languages[lang] = LanguageVoice(lang_code=lang_code.strip(), speed=float(speed))
            continue
        if tts_name == "piper":
            voice_name = spec.get("voice")
            speaker = spec.get("speaker")
            if not isinstance(voice_name, str) or not voice_name.strip():
                raise VoiceProfileError(f"el perfil Piper necesita voice en {lang}")
            if speaker is not None and (
                not isinstance(speaker, int) or isinstance(speaker, bool) or speaker < 0
            ):
                raise VoiceProfileError(f"speaker inválido en {lang}")
            languages[lang] = LanguageVoice(
                lang_code=lang_code.strip(),
                speed=float(speed),
                voice=voice_name.strip(),
                speaker=speaker,
            )
            continue
        if not isinstance(voices_raw, list) or not voices_raw:
            raise VoiceProfileError(f"el perfil necesita voces para {lang}")
        voices: list[tuple[str, float]] = []
        total = 0.0
        for part in voices_raw:
            if not isinstance(part, dict):
                raise VoiceProfileError(f"voz inválida en {lang}")
            name = part.get("name")
            weight = part.get("weight")
            if not isinstance(name, str) or not name.strip():
                raise VoiceProfileError(f"voz sin nombre en {lang}")
            if (
                not isinstance(weight, (int, float))
                or isinstance(weight, bool)
                or float(weight) <= 0
            ):
                raise VoiceProfileError(f"peso inválido para {name!r} en {lang}")
            voices.append((name.strip(), float(weight)))
            total += float(weight)
        if abs(total - 1.0) > 1e-3:
            raise VoiceProfileError(f"los pesos de {lang} deben sumar 1 (suman {total:.3f})")
        languages[lang] = LanguageVoice(
            lang_code=lang_code.strip(), speed=float(speed), voices=tuple(voices)
        )
    return VoiceProfile(
        id=profile_id.strip(),
        tts=tts.strip(),
        languages=languages,
        character=character,
        speaker_id=speaker_id.strip() if isinstance(speaker_id, str) else None,
        speaker_embedding_base64=speaker_embedding_base64,
        seed=seed if isinstance(seed, int) and not isinstance(seed, bool) else 1,
        controls=controls,
        language_controls=language_controls,
        mastering=mastering,
    )


def blend_voices(
    get_voice: Callable[[str], np.ndarray],
    parts: tuple[tuple[str, float], ...],
) -> np.ndarray:
    """Mezcla estilos de voz con pesos normalizados (identidad de Meli)."""
    if not parts:
        raise VoiceProfileError("no hay voces que mezclar")
    total = sum(weight for _name, weight in parts)
    if total <= 0:
        raise VoiceProfileError("los pesos de la mezcla deben ser positivos")
    mixed: np.ndarray | None = None
    for name, weight in parts:
        if weight <= 0:
            raise VoiceProfileError(f"peso inválido para {name!r}")
        try:
            style = np.asarray(get_voice(name), dtype=np.float32)
        except Exception as exc:
            raise VoiceProfileError(f"voz desconocida: {name!r}") from exc
        if mixed is None:
            mixed = style * np.float32(weight / total)
        elif mixed.shape != style.shape:
            raise VoiceProfileError(f"forma incompatible para la voz {name!r}")
        else:
            mixed = mixed + style * np.float32(weight / total)
    if mixed is None:
        raise VoiceProfileError("no hay voces que mezclar")
    return mixed.astype(np.float32, copy=False)


def pcm16_wav(samples: np.ndarray, sample_rate: int) -> bytes:
    pcm = np.clip(np.asarray(samples, dtype=np.float32), -1.0, 1.0)
    raw = (pcm * 32767.0).astype(np.int16).tobytes()
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(raw)
    return buffer.getvalue()


class PiperTts:
    """TTS Piper: respaldo fijo por idioma y perfiles de laboratorio con personaje."""

    name = "piper"

    def __init__(
        self,
        voice_paths: Mapping[str, str],
        *,
        profile_paths: Sequence[str] = (),
        voices_dir: str = "/app/models/voices",
    ) -> None:
        self._voice_paths = dict(voice_paths)
        self._voices: dict[str, object] = {}
        self._voices_dir = voices_dir
        self.profiles: dict[str, VoiceProfile] = {}
        for path in profile_paths:
            profile = load_voice_profile(path)
            if profile.tts != "piper":
                raise VoiceProfileError(f"perfil no Piper para PiperTts: {profile.id!r}")
            if profile.id in self.profiles:
                raise VoiceProfileError(f"id de preset duplicado: {profile.id!r}")
            self.profiles[profile.id] = profile

    @property
    def preset_ids(self) -> list[str]:
        return sorted(self.profiles)

    def ensure_loaded(self) -> None:
        return None

    def _load_voice(self, key: str, path: str):
        cached = self._voices.get(key)
        if cached is not None:
            return cached
        if not os.path.isfile(path):
            raise VoiceUnsupportedError(f"voz Piper no instalada: {key}")
        from piper import PiperVoice

        config_path = f"{path}.json"
        voice = PiperVoice.load(
            path, config_path=config_path if os.path.isfile(config_path) else None
        )
        self._voices[key] = voice
        return voice

    def _voice(self, language: str):
        path = self._voice_paths.get(language)
        if not path or not os.path.isfile(path):
            raise VoiceUnsupportedError(f"sin voz instalada para {language}")
        return self._load_voice(f"legacy:{language}", path)

    def synthesize(self, text: str, language: str, preset: str | None = None) -> bytes:
        profile: VoiceProfile | None = None
        if preset is not None and preset != "meli-v1":
            profile = self.profiles.get(preset)
            if profile is None:
                raise VoiceUnsupportedError(f"preset no disponible en Piper: {preset}")
        if profile is None:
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
        spec = profile.languages.get(language)
        if spec is None or not spec.voice:
            raise VoiceUnsupportedError(f"sin voz instalada para {language}")
        path = os.path.join(self._voices_dir, f"{spec.voice}.onnx")
        voice = self._load_voice(f"profile:{spec.voice}", path)
        from piper import SynthesisConfig

        config = SynthesisConfig(
            speaker_id=spec.speaker,
            length_scale=1.0 / spec.speed,
        )
        chunks = list(voice.synthesize(text, syn_config=config))
        if not chunks:
            raise VoiceInvalidAudioError("síntesis vacía")
        raw = b"".join(chunk.audio_int16_bytes for chunk in chunks)
        sample_rate = chunks[0].sample_rate
        audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        if profile.character is not None:
            audio = apply_character(audio, sample_rate, profile.character)
        return pcm16_wav(audio, sample_rate)


class ZonosTts:
    """TTS ZONOS3-Mini en servidor local (laboratorio; HTTP interno, audio efímero)."""

    name = "zonos"

    def __init__(
        self,
        base_url: str,
        profile_paths: Sequence[str] = (),
        timeout_s: float = 60.0,
        max_response_bytes: int = 8 * 1024 * 1024,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout_s = timeout_s
        self._max_response_bytes = max_response_bytes
        self.profiles: dict[str, VoiceProfile] = {}
        for path in profile_paths:
            profile = load_voice_profile(path)
            if profile.tts != "zonos":
                raise VoiceProfileError(f"perfil no Zonos para ZonosTts: {profile.id!r}")
            if profile.id in self.profiles:
                raise VoiceProfileError(f"id de preset duplicado: {profile.id!r}")
            self.profiles[profile.id] = profile

    @property
    def preset_ids(self) -> list[str]:
        return sorted(self.profiles)

    def ensure_loaded(self) -> None:
        return None

    @staticmethod
    def _controls_for(profile: VoiceProfile, language: str) -> dict[str, float]:
        controls = dict(profile.controls)
        controls.update(profile.language_controls.get(language, {}))
        return controls

    def synthesize(self, text: str, language: str, preset: str | None = None) -> bytes:
        profile = self.profiles.get(preset) if preset else None
        if profile is None:
            raise VoiceUnsupportedError(f"preset no disponible en Zonos: {preset}")
        spec = profile.languages.get(language)
        if spec is None:
            raise VoiceUnsupportedError(f"sin voz instalada para {language}")
        body: dict[str, object] = {
            "text": text,
            "language": spec.lang_code,
            "speaker_mode": "embedding",
            "stream": False,
            "format": "wav",
            "seed": profile.seed,
        }
        if profile.speaker_embedding_base64:
            body["speaker_embedding_base64"] = profile.speaker_embedding_base64
        else:
            body["speaker_embedding_id"] = profile.speaker_id
        controls = self._controls_for(profile, language)
        if controls:
            body["controls"] = controls
        request = urllib.request.Request(
            f"{self._base_url}/v2/generate",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self._timeout_s) as response:
                payload = response.read(self._max_response_bytes + 1)
        except urllib.error.HTTPError as exc:
            detail = ""
            try:
                detail = exc.read(300).decode("utf-8", "replace")
            except Exception:
                detail = ""
            if exc.code == 400:
                raise VoiceUnsupportedError(f"Zonos rechazó la petición: {detail}") from exc
            raise VoiceUnavailableError(f"Zonos respondió {exc.code}") from exc
        except TimeoutError as exc:
            raise VoiceTimeoutError("el servidor Zonos tardó demasiado") from exc
        except (urllib.error.URLError, OSError) as exc:
            raise VoiceUnavailableError("servidor Zonos no disponible") from exc
        if len(payload) > self._max_response_bytes or not payload.startswith(b"RIFF"):
            raise VoiceUnavailableError("audio de Zonos no válido")
        if profile.mastering:
            from mastering import master_wav

            try:
                payload = master_wav(payload)
            except ValueError as exc:
                raise VoiceInvalidAudioError("audio de Zonos no masterizable") from exc
        return payload


class KokoroTts:
    """TTS Kokoro-ONNX con la mezcla de voces versionada de un perfil."""

    name = "kokoro"

    def __init__(
        self,
        model_path: str,
        voices_path: str,
        profile_path: str,
        cpu_threads: int,
        extra_profile_paths: Sequence[str] | None = None,
    ) -> None:
        self._model_path = model_path
        self._voices_path = voices_path
        self._cpu_threads = max(1, cpu_threads)
        self.profile = load_voice_profile(profile_path)
        self.profiles: dict[str, VoiceProfile] = {self.profile.id: self.profile}
        for extra_path in extra_profile_paths or ():
            extra = load_voice_profile(extra_path)
            if extra.tts != "kokoro":
                raise VoiceProfileError(f"perfil no Kokoro para KokoroTts: {extra.id!r}")
            if extra.id in self.profiles:
                raise VoiceProfileError(f"id de preset duplicado: {extra.id!r}")
            self.profiles[extra.id] = extra
        self._kokoro = None
        self._voices: dict[str, dict[str, np.ndarray]] = {}
        self._load_lock = threading.Lock()

    @property
    def preset_ids(self) -> list[str]:
        return sorted(self.profiles)

    def ensure_loaded(self) -> None:
        if self._kokoro is not None:
            return
        with self._load_lock:
            if self._kokoro is not None:
                return
            for path in (self._model_path, self._voices_path):
                if not os.path.isfile(path):
                    raise RuntimeError(f"modelo de voz no encontrado: {path}")
            import onnxruntime as rt
            from kokoro_onnx import Kokoro

            options = rt.SessionOptions()
            options.intra_op_num_threads = self._cpu_threads
            options.inter_op_num_threads = 1
            options.graph_optimization_level = rt.GraphOptimizationLevel.ORT_ENABLE_ALL
            options.log_severity_level = 3
            session = rt.InferenceSession(
                self._model_path, sess_options=options, providers=["CPUExecutionProvider"]
            )
            kokoro = Kokoro.from_session(session, self._voices_path)
            mixed = {
                profile_id: {
                    lang: blend_voices(kokoro.get_voice_style, spec.voices)
                    for lang, spec in profile.languages.items()
                }
                for profile_id, profile in self.profiles.items()
            }
            self._voices = mixed
            self._kokoro = kokoro

    def synthesize(self, text: str, language: str, preset: str | None = None) -> bytes:
        if preset is None or preset == self.profile.id:
            profile = self.profile
        else:
            profile = self.profiles.get(preset)
        if profile is None:
            raise VoiceUnsupportedError(f"preset de voz desconocido: {preset}")
        spec = profile.languages.get(language)
        if spec is None:
            raise VoiceUnsupportedError(f"sin voz instalada para {language}")
        self.ensure_loaded()
        audio, sample_rate = self._kokoro.create(
            text,
            voice=self._voices[profile.id][language],
            speed=spec.speed,
            lang=spec.lang_code,
        )
        if len(audio) == 0:
            raise VoiceInvalidAudioError("síntesis vacía")
        if profile.character is not None:
            audio = apply_character(audio, sample_rate, profile.character)
        return pcm16_wav(audio, sample_rate)


class TtsRouter:
    """Enruta cada preset al motor TTS que lo define (Kokoro / Piper)."""

    name = "router"

    def __init__(
        self,
        engines: Mapping[str, object],
        *,
        default_preset: str,
        default_engine: str,
    ) -> None:
        self._engines = dict(engines)
        self._default_preset = default_preset
        self._routes: dict[str, str] = {default_preset: default_engine}
        for engine_name, engine in self._engines.items():
            for preset_id in getattr(engine, "preset_ids", []):
                self._routes[preset_id] = engine_name

    @property
    def preset_ids(self) -> list[str]:
        return sorted(self._routes)

    def ensure_loaded(self) -> None:
        for engine in self._engines.values():
            ensure = getattr(engine, "ensure_loaded", None)
            if callable(ensure):
                ensure()

    def synthesize(self, text: str, language: str, preset: str | None = None) -> bytes:
        key = preset or self._default_preset
        engine_name = self._routes.get(key)
        if engine_name is None:
            raise VoiceUnsupportedError(f"preset de voz desconocido: {key}")
        engine = self._engines[engine_name]
        return engine.synthesize(text, language, preset=key)


def _piper_legacy_paths() -> dict[str, str]:
    return {
        "es": _env_str("VOICE_PIPER_ES", "/app/models/voices/es_ES-davefx-medium.onnx"),
        "en": _env_str("VOICE_PIPER_EN", "/app/models/voices/en_US-ljspeech-medium.onnx"),
    }


def _lab_profile_paths() -> list[str]:
    if _env_str("VOICE_LAB_ENABLED", "false").lower() not in {"1", "true", "yes", "on"}:
        return []
    lab_dir = _env_str(
        "VOICE_LAB_PRESETS_DIR",
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "voices", "lab"),
    )
    return sorted(glob.glob(os.path.join(lab_dir, "*.json")))


def build_tts_engine():
    engine = _env_str("VOICE_TTS_ENGINE", "kokoro").lower()
    if engine == "piper":
        return PiperTts(_piper_legacy_paths())
    if engine == "kokoro":
        kokoro_profiles: list[str] = []
        piper_profiles: list[str] = []
        zonos_profiles: list[str] = []
        for path in _lab_profile_paths():
            profile = load_voice_profile(path)
            if profile.tts == "kokoro":
                kokoro_profiles.append(path)
            elif profile.tts == "piper":
                piper_profiles.append(path)
            elif profile.tts == "zonos":
                zonos_profiles.append(path)
            else:
                raise VoiceProfileError(f"tts no soportado en preset: {profile.tts!r}")
        kokoro = KokoroTts(
            model_path=_env_str("VOICE_KOKORO_MODEL", "/app/models/kokoro/kokoro-v1.0.fp16.onnx"),
            voices_path=_env_str("VOICE_KOKORO_VOICES", "/app/models/kokoro/voices-v1.0.bin"),
            profile_path=_env_str("VOICE_PROFILE_PATH", DEFAULT_PROFILE_PATH),
            cpu_threads=int(_env_str("VOICE_CPU_THREADS", "4")),
            extra_profile_paths=kokoro_profiles,
        )
        engines: dict[str, object] = {"kokoro": kokoro}
        if piper_profiles:
            engines["piper"] = PiperTts(
                _piper_legacy_paths(),
                profile_paths=piper_profiles,
                voices_dir=_env_str("VOICE_PIPER_VOICES_DIR", "/app/models/voices"),
            )
        if zonos_profiles:
            engines["zonos"] = ZonosTts(
                _env_str("VOICE_ZONOS_URL", "http://host.docker.internal:1919"),
                zonos_profiles,
                timeout_s=float(_env_str("VOICE_ZONOS_TIMEOUT_S", "60")),
            )
        if len(engines) == 1:
            return kokoro
        return TtsRouter(
            engines,
            default_preset=kokoro.profile.id,
            default_engine="kokoro",
        )
    raise ValueError(f"VOICE_TTS_ENGINE debe ser 'kokoro' o 'piper', no {engine!r}")


class RealEngine:
    """faster-whisper (STT) + TTS (Kokoro con la voz de Meli; Piper de respaldo)."""

    name = "real"

    def __init__(self, tts=None) -> None:
        self._whisper = None
        self._whisper_lock = threading.Lock()
        self._tts = tts if tts is not None else build_tts_engine()
        self._stt_path = _env_str("VOICE_STT_MODEL_PATH", "/app/models/faster-whisper-small")
        self._stt_name = _env_str("VOICE_STT_MODEL", "small")
        self._cpu_threads = int(_env_str("VOICE_CPU_THREADS", "8"))

    @property
    def tts_name(self) -> str:
        return getattr(self._tts, "name", "unknown")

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

    def ensure_tts_loaded(self) -> None:
        ensure = getattr(self._tts, "ensure_loaded", None)
        if callable(ensure):
            ensure()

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

    def synthesize(self, text: str, language: str, preset: str | None = None) -> bytes:
        return self._tts.synthesize(text, language, preset=preset)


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

    def synthesize(
        self, text: str, language: str | None, preset: str | None = None
    ) -> tuple[bytes, float]:
        lang = _primary(language)
        if lang not in SUPPORTED_LANGUAGES:
            raise VoiceUnsupportedError("idioma sin voz")
        if not self.lock.acquire(blocking=False):
            raise VoiceBusyError("motor ocupado")
        try:
            wav_bytes = self.engine.synthesize(text, lang, preset=preset)
            with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
                duration = wf.getnframes() / wf.getframerate()
            return wav_bytes, duration
        finally:
            self.lock.release()


class SynthesizeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500)
    language: str = "es"
    preset: str | None = Field(default=None, min_length=1, max_length=64)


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
        # En modo real se cargan STT y TTS al arrancar: si falta un modelo, el
        # contenedor no pasa el healthcheck en vez de fallar a la primera voz.
        for name in ("ensure_stt_loaded", "ensure_tts_loaded"):
            ensure = getattr(svc.engine, name, None)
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
            wav_bytes, duration = await asyncio.to_thread(
                svc.synthesize, payload.text, lang, payload.preset
            )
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
