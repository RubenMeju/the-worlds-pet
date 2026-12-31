"""Etapa de personaje de la voz de Meli (DSP local en CPU, sin red).

Convierte la salida del TTS en la voz de una criatura pequeña y cálida:
pitch + formantes (tracto más corto), rango melódico, aire, brillo y EQ
suave. Parámetros validados por perfil (`character` en el JSON de voz).
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass, fields

import numpy as np

# Rangos admitidos para cada parámetro del personaje.
_RANGES = {
    "pitch_st": (-12.0, 12.0),
    "formants": (0.7, 1.6),
    "formant_curve": (-0.5, 0.5),
    "pitch_range": (0.5, 1.8),
    "bounce_st": (0.0, 3.0),
    "bounce_hz": (0.5, 3.5),
    "vibrato_st": (0.0, 0.8),
    "vibrato_hz": (4.0, 8.0),
    "breath": (0.0, 0.5),
    "twang_db": (0.0, 8.0),
    "presence_db": (-12.0, 12.0),
    "air_db": (-12.0, 12.0),
    "warmth_db": (-12.0, 12.0),
    "low_cut": (20.0, 400.0),
}


@dataclass(frozen=True)
class CharacterParams:
    pitch_st: float = 0.0
    formants: float = 1.0
    formant_curve: float = 0.0
    pitch_range: float = 1.0
    bounce_st: float = 0.0
    bounce_hz: float = 1.5
    vibrato_st: float = 0.0
    vibrato_hz: float = 5.5
    breath: float = 0.0
    twang_db: float = 0.0
    presence_db: float = 0.0
    air_db: float = 0.0
    warmth_db: float = 0.0
    low_cut: float = 90.0


def parse_character(raw: object) -> CharacterParams | None:
    """Valida el bloque `character` de un perfil de voz."""
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise ValueError("character debe ser un objeto")
    known = {field.name for field in fields(CharacterParams)}
    unknown = sorted(set(raw) - known)
    if unknown:
        raise ValueError(f"parámetro de personaje desconocido: {unknown[0]}")
    values: dict[str, float] = {}
    for key, value in raw.items():
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ValueError(f"{key} debe ser numérico")
        low, high = _RANGES[key]
        if not low <= float(value) <= high:
            raise ValueError(f"{key} fuera de rango ({low}–{high})")
        values[key] = float(value)
    return CharacterParams(**values)


def _import_pyworld():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        import pyworld as pw

    return pw


def spectral_eq(
    audio: np.ndarray,
    sample_rate: int,
    *,
    low_cut: float = 90.0,
    presence_db: float = 0.0,
    air_db: float = 0.0,
    warmth_db: float = 0.0,
    twang_db: float = 0.0,
) -> np.ndarray:
    """EQ suave en dominio frecuencial (cero fase, sin dependencias)."""
    n = len(audio)
    if n == 0:
        return audio
    pad = 2048
    padded = np.concatenate([np.zeros(pad), audio, np.zeros(pad)])
    spectrum = np.fft.rfft(padded)
    freqs = np.fft.rfftfreq(len(padded), 1.0 / sample_rate)
    gain = 1.0 / np.sqrt(1.0 + (low_cut / np.maximum(freqs, 1e-3)) ** 4)
    db = np.zeros_like(freqs)
    if presence_db:
        db += presence_db * np.exp(-0.5 * ((freqs - 3200.0) / 1300.0) ** 2)
    if air_db:
        db += air_db / (1.0 + np.exp(-(freqs - 6500.0) / 1200.0))
    if warmth_db:
        db += warmth_db * np.exp(-0.5 * ((freqs - 320.0) / 180.0) ** 2)
    if twang_db:
        db += twang_db * np.exp(-0.5 * ((freqs - 2800.0) / 500.0) ** 2)
        db -= 0.5 * twang_db * np.exp(-0.5 * ((freqs - 1000.0) / 380.0) ** 2)
    gain *= 10.0 ** (db / 20.0)
    return np.fft.irfft(spectrum * gain, len(padded))[pad : pad + n]


def apply_character(
    audio: np.ndarray,
    sample_rate: int,
    params: CharacterParams,
) -> np.ndarray:
    """Aplica la transformación de personaje a audio float32 mono (0..1)."""
    x = np.asarray(audio, dtype=np.float64).copy()
    if x.size == 0:
        return x.astype(np.float32)
    y: np.ndarray
    if x.size < int(0.08 * sample_rate):
        y = x
    else:
        pw = _import_pyworld()
        frame_period = 5.0
        f0, times = pw.dio(x, sample_rate, f0_floor=60.0, f0_ceil=800.0, frame_period=frame_period)
        f0 = pw.stonemask(x, f0, times, sample_rate)
        voiced = f0 > 0
        f0_new = f0.copy()
        if voiced.any():
            mean = float(f0[voiced].mean())
            ratio = 2.0 ** (float(params.pitch_st) / 12.0)
            shifted = ratio * (mean + float(params.pitch_range) * (f0[voiced] - mean))
            if params.bounce_st or params.vibrato_st:
                mod = np.zeros(int(voiced.sum()), dtype=np.float64)
                if params.bounce_st:
                    mod += float(params.bounce_st) * np.sin(
                        2.0 * np.pi * float(params.bounce_hz) * times[voiced] + 0.5
                    )
                if params.vibrato_st:
                    mod += float(params.vibrato_st) * np.sin(
                        2.0 * np.pi * float(params.vibrato_hz) * times[voiced]
                    )
                shifted = shifted * (2.0 ** (mod / 12.0))
            f0_new[voiced] = np.clip(shifted, 60.0, 900.0)
        fft_size = int(2 ** np.ceil(np.log2(0.04 * sample_rate)))
        sp = pw.cheaptrick(x, f0, times, sample_rate, f0_floor=60.0, fft_size=fft_size)
        ap = pw.d4c(x, f0, times, sample_rate, fft_size=fft_size)
        if abs(float(params.formants) - 1.0) > 1e-6 or abs(float(params.formant_curve)) > 1e-6:
            nbin = sp.shape[1]
            grid = np.arange(nbin, dtype=np.float64)
            if abs(float(params.formant_curve)) > 1e-6:
                ref_bin = 1000.0 * fft_size / sample_rate
                src = ref_bin * np.power(
                    grid / (float(params.formants) * ref_bin),
                    1.0 / (1.0 + float(params.formant_curve)),
                )
            else:
                src = grid / float(params.formants)
            sp_new = np.empty_like(sp)
            ap_new = np.empty_like(ap)
            for i in range(sp.shape[0]):
                sp_new[i] = np.interp(src, grid, sp[i], left=sp[i, 0], right=sp[i, -1])
                ap_new[i] = np.interp(src, grid, ap[i], left=ap[i, 0], right=ap[i, -1])
            sp, ap = sp_new, np.clip(ap_new, 0.0, 1.0)
        if params.breath > 0:
            ap = np.clip(ap + float(params.breath) * (1.0 - ap), 0.0, 1.0)
        y = pw.synthesize(f0_new, sp, ap, sample_rate, frame_period=frame_period)
    y = spectral_eq(
        y,
        sample_rate,
        low_cut=float(params.low_cut),
        presence_db=float(params.presence_db),
        air_db=float(params.air_db),
        warmth_db=float(params.warmth_db),
        twang_db=float(params.twang_db),
    )
    fade = int(0.005 * sample_rate)
    if len(y) > 2 * fade:
        y[:fade] *= np.linspace(0.0, 1.0, fade)
        y[-fade:] *= np.linspace(1.0, 0.0, fade)
    peak = float(np.max(np.abs(y))) if y.size else 0.0
    if peak > 0:
        y = y / peak * 0.92
    return y.astype(np.float32)
