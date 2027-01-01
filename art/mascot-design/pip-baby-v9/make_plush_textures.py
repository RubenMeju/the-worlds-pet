#!/usr/bin/env python3
"""Genera el normal map de peluche V9 (tileable, 512x512).

Uso: python3 art/mascot-design/pip-baby-v7/make_plush_textures.py
Salida: sources/textures/plush_fuzz_normal.jpg
"""
from pathlib import Path

import numpy as np
from PIL import Image

N = 512
OUT = Path(__file__).resolve().parent / "sources" / "textures" / "plush_fuzz_normal.jpg"


def fft_noise(rng, sx, sy):
    """Ruido periódico filtrado con anchuras (sx, sy) en frecuencias normalizadas."""
    white = rng.standard_normal((N, N))
    f = np.fft.fft2(white)
    fx = np.fft.fftfreq(N)[None, :]
    fy = np.fft.fftfreq(N)[:, None]
    filt = np.exp(-(fx ** 2 / sx ** 2 + fy ** 2 / sy ** 2))
    h = np.real(np.fft.ifft2(f * filt))
    return (h - h.mean()) / (h.std() + 1e-9)


def main():
    rng = np.random.default_rng(7)
    # Fibras verticales suaves + motas isotrópicas finas + ondulación amplia.
    fibers = fft_noise(rng, 0.20, 0.045)
    fuzz = fft_noise(rng, 0.24, 0.24)
    ripple = fft_noise(rng, 0.05, 0.05)
    height = 0.55 * fibers + 0.45 * fuzz + 0.25 * ripple
    height = (height - height.mean()) / (height.std() + 1e-9)
    # Gradientes centrales periódicos
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
    strength = 1.65
    nx = -dx * strength
    ny = -dy * strength
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / ln, ny / ln, nz / ln
    rgb = np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5], axis=-1)
    img = Image.fromarray(np.clip(rgb * 255.0 + 0.5, 0, 255).astype(np.uint8), "RGB")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT, quality=92)
    print("PLUSH NORMAL", OUT, OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
