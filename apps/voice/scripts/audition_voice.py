#!/usr/bin/env python3
"""Audición reproducible de la voz de Meli (fuera de CI, modelos locales).

Uso (desde la raíz del repo, con los modelos ya descargados):
  apps/voice/.venv/bin/python apps/voice/scripts/audition_voice.py \
      --model /ruta/kokoro-v1.0.fp16.onnx --voices /ruta/voices-v1.0.bin \
      --out /tmp/meli-audition

Por defecto usa el perfil `voices/meli-v1.json`; admite `--profile` para
probar otra receta (p. ej. un borrador `meli-v2.json`). Escribe WAVs de
prueba en `--out` (no los versiona) y mide tiempo de síntesis, RTF y RSS.
"""

from __future__ import annotations

import argparse
import resource
import sys
import time
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import KokoroTts  # noqa: E402

PHRASES = {
    "es": [
        "Hola, soy Meli. Todavía no lo sé, ¿me lo enseñas?",
        "Vivo en Valo, un mundo de luz lenta. Me gusta aprender cosas nuevas de la gente.",
        "¡Qué bonito! Gracias por enseñármelo. Lo recordaré para siempre.",
    ],
    "en": [
        "Hi, I am Meli. I don't know yet, will you teach me?",
        "I live on Valo, a world of slow light. I love learning new things from people.",
        "That's lovely! Thank you for teaching me. I will remember it forever.",
    ],
}


def wav_duration(data: bytes) -> float:
    import io

    with wave.open(io.BytesIO(data), "rb") as wf:
        return wf.getnframes() / wf.getframerate()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", default=str(ROOT / "voices" / "meli-v1.json"))
    parser.add_argument("--model", default="/app/models/kokoro/kokoro-v1.0.fp16.onnx")
    parser.add_argument("--voices", default="/app/models/kokoro/voices-v1.0.bin")
    parser.add_argument("--out", default="/tmp/meli-audition")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument(
        "--list-voices",
        action="store_true",
        help="lista los nombres de voz disponibles en --voices y sale",
    )
    args = parser.parse_args()

    if args.list_voices:
        import numpy as np

        with np.load(args.voices) as data:
            print("\n".join(sorted(data.files)))
        return 0

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    tts = KokoroTts(
        model_path=args.model,
        voices_path=args.voices,
        profile_path=args.profile,
        cpu_threads=args.threads,
    )
    started = time.time()
    tts.ensure_loaded()
    print(f"perfil={tts.profile.id} carga={time.time() - started:.2f}s")
    for lang, phrases in PHRASES.items():
        for index, text in enumerate(phrases, start=1):
            t0 = time.time()
            data = tts.synthesize(text, lang)
            elapsed = time.time() - t0
            duration = wav_duration(data)
            name = f"{tts.profile.id}_{lang}_{index}.wav"
            (out / name).write_bytes(data)
            print(
                f"{name} chars={len(text)} dur={duration:.2f}s "
                f"synth={elapsed:.2f}s rtf={elapsed / duration:.2f}"
            )
    rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    print(f"maxrss={rss_mb:.0f} MB salida={out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
