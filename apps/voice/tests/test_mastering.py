"""Tests del mastering ligero de laboratorio."""

import io
import wave

import numpy as np

from app import pcm16_wav
from mastering import master_samples, master_wav


def test_master_wav_preserves_format_and_peak():
    sr = 44100
    t = np.arange(int(0.5 * sr)) / sr
    x = (0.5 * np.sin(2 * np.pi * 220.0 * t)).astype(np.float32)
    src = pcm16_wav(x, sr)
    out = master_wav(src)
    assert out[:4] == b"RIFF"
    with wave.open(io.BytesIO(out), "rb") as wf:
        assert wf.getnchannels() == 1
        assert wf.getsampwidth() == 2
        assert wf.getframerate() == sr
        assert wf.getnframes() == len(x)
        raw = wf.readframes(wf.getnframes())
    pcm = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    assert np.isfinite(pcm).all()
    assert float(np.max(np.abs(pcm))) <= 0.90


def test_master_samples_handles_silence():
    assert master_samples(44100, np.zeros(0, dtype=np.float32)).size == 0
    out = master_samples(44100, np.zeros(1000, dtype=np.float32))
    assert out.dtype == np.float32
    assert out.size == 1000
    assert np.all(out == 0.0)


def test_master_wav_rejects_non_pcm16():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(1)
        wf.setframerate(8000)
        wf.writeframes(b"\x00" * 10)
    try:
        master_wav(buf.getvalue())
    except ValueError as exc:
        assert "PCM16" in str(exc)
    else:
        raise AssertionError("debería rechazar PCM de 8 bits")
