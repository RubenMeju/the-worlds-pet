"""Mastering ligero de la voz de Meli (laboratorio, CPU, numpy).

Cadena determinista sobre el WAV de ZONOS3-Mini: paso alto, EQ suave,
compresor estático, normalización a -1 dBFS, fades y dither TPDF a 16 bits.
No añade reverb ni efectos creativos: solo pule y homogeneiza el audio.
"""

from __future__ import annotations

import io
import wave

import numpy as np

from character import spectral_eq


def master_samples(sample_rate: int, samples: np.ndarray) -> np.ndarray:
    """Aplica la cadena de mastering a muestras float32/64 mono en [-1, 1]."""
    x = np.asarray(samples, dtype=np.float64).copy()
    n = x.size
    if n == 0:
        return x.astype(np.float32)
    peak = float(np.max(np.abs(x)))
    if peak > 0:
        x *= 0.85 / peak
    # EQ suave: quita retumbe, doma dureza (presencia negativa), da calidez y aire.
    x = spectral_eq(
        x,
        sample_rate,
        low_cut=70.0,
        presence_db=-1.2,
        air_db=1.0,
        warmth_db=1.2,
    )
    # Compresor suave con envolvente RMS de 20 ms y ganancia alisada.
    win = max(1, int(0.02 * sample_rate))
    kernel = np.ones(win, dtype=np.float64) / win
    envelope = np.sqrt(np.convolve(x * x, kernel, mode="same"))
    threshold = 0.34
    ratio = 2.0
    gain = np.ones_like(x)
    loud = envelope > threshold
    gain[loud] = (threshold + (envelope[loud] - threshold) / ratio) / envelope[loud]
    gain = np.convolve(gain, kernel, mode="same")
    x = x * gain
    # Fades cortos para evitar clics en los bordes.
    fade = min(int(0.006 * sample_rate), n // 2)
    if fade > 0:
        ramp = np.linspace(0.0, 1.0, fade)
        x[:fade] *= ramp
        x[-fade:] *= ramp[::-1]
    peak = float(np.max(np.abs(x)))
    if peak > 0:
        x *= 0.89 / peak
    return x.astype(np.float32)


def master_wav(wav_bytes: bytes) -> bytes:
    """Masteriza un WAV PCM16 mono y devuelve WAV PCM16 con dither TPDF."""
    with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
        channels = wf.getnchannels()
        width = wf.getsampwidth()
        sample_rate = wf.getframerate()
        frames = wf.readframes(wf.getnframes())
    if width != 2:
        raise ValueError("solo se admite WAV PCM16")
    pcm = np.frombuffer(frames, dtype=np.int16).astype(np.float64) / 32768.0
    if channels > 1:
        pcm = pcm.reshape(-1, channels).mean(axis=1)
    mastered = master_samples(sample_rate, pcm).astype(np.float64)
    # Dither triangular determinista antes de cuantizar a 16 bits.
    rng = np.random.default_rng(0)
    dither = (rng.random(mastered.size) - rng.random(mastered.size)) / 32768.0
    quantized = np.clip(np.round((mastered + dither) * 32767.0), -32768, 32767)
    output = io.BytesIO()
    with wave.open(output, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(quantized.astype(np.int16).tobytes())
    return output.getvalue()
