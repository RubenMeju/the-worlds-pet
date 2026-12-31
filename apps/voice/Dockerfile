# Construir desde la raíz del repo:
#   docker build -f apps/voice/Dockerfile -t worlds-pet-voice .
# Modelos horneados solo si VOICE_BAKE_MODELS=1 (defecto); CI usa =0 + motor fake.
FROM ghcr.io/astral-sh/uv:0.13.7 AS uv
FROM python:3.13-slim

COPY --from=uv /uv /uvx /bin/

RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# Usuario antes de copiar nada: las descargas y el venv nacen con su dueño
# (un chown -R al final duplicaría ~1 GB en la capa de ownership).
RUN useradd --create-home appuser && mkdir -p /app && chown appuser:appuser /app
WORKDIR /app
COPY apps/voice/pyproject.toml apps/voice/uv.lock apps/voice/.python-version ./
USER appuser
RUN uv sync --frozen --no-dev && rm -rf /home/appuser/.cache/uv
COPY --chown=appuser:appuser apps/voice/app.py ./

ARG VOICE_BAKE_MODELS=1
RUN if [ "$VOICE_BAKE_MODELS" = "1" ]; then \
      .venv/bin/python -c \
        "from huggingface_hub import snapshot_download; snapshot_download('Systran/faster-whisper-small', revision='536b0662742c02347bc0e980a01041f333bce120', local_dir='/app/models/faster-whisper-small')" \
      && mkdir -p /app/models/voices \
      && curl -fsSL -o /app/models/voices/es_ES-davefx-medium.onnx \
           https://huggingface.co/rhasspy/piper-voices/resolve/8d2c956a41f53fda9e69322732b123196795ab29/es/es_ES/davefx/medium/es_ES-davefx-medium.onnx \
      && curl -fsSL -o /app/models/voices/es_ES-davefx-medium.onnx.json \
           https://huggingface.co/rhasspy/piper-voices/resolve/8d2c956a41f53fda9e69322732b123196795ab29/es/es_ES/davefx/medium/es_ES-davefx-medium.onnx.json \
      && curl -fsSL -o /app/models/voices/en_US-ljspeech-medium.onnx \
           https://huggingface.co/rhasspy/piper-voices/resolve/8d2c956a41f53fda9e69322732b123196795ab29/en/en_US/ljspeech/medium/en_US-ljspeech-medium.onnx \
      && curl -fsSL -o /app/models/voices/en_US-ljspeech-medium.onnx.json \
           https://huggingface.co/rhasspy/piper-voices/resolve/8d2c956a41f53fda9e69322732b123196795ab29/en/en_US/ljspeech/medium/en_US-ljspeech-medium.onnx.json \
      && echo "d2c9224e122321aac3c33343957fff4d0f465226cb74c66b0f520ca3f8c0dd07  /app/models/voices/es_ES-davefx-medium.onnx" | sha256sum -c - \
      && echo "6f52a751e2349abe7a76735eb09dc1875298c77ea2342ffd2fef79ff81b87f22  /app/models/voices/en_US-ljspeech-medium.onnx" | sha256sum -c - \
      && rm -rf /home/appuser/.cache/huggingface /home/appuser/.cache/uv \
      ; fi

ENV PATH="/app/.venv/bin:$PATH" \
    VOICE_ENGINE=real \
    VOICE_STT_MODEL_PATH=/app/models/faster-whisper-small
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=3)"
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "1", "--no-access-log"]
