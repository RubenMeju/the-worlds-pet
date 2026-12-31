# Construir desde la raíz del repo:
#   docker build -f apps/voice/Dockerfile -t worlds-pet-voice .
# Modelos horneados solo si VOICE_BAKE_MODELS=1 (defecto); CI usa =0 + motor fake.
FROM ghcr.io/astral-sh/uv:0.13.7 AS uv

# Dependencias en etapa aparte: pyworld se compila desde fuente (gcc/g++),
# así la imagen final no arrastra el compilador.
FROM python:3.13-slim AS deps
COPY --from=uv /uv /uvx /bin/
RUN apt-get update && apt-get install -y --no-install-recommends gcc g++ \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY apps/voice/pyproject.toml apps/voice/uv.lock apps/voice/.python-version ./
RUN uv sync --frozen --no-dev && rm -rf /root/.cache/uv

FROM python:3.13-slim
COPY --from=uv /uv /uvx /bin/

RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# Usuario antes de copiar nada: las descargas y el venv nacen con su dueño
# (un chown -R al final duplicaría ~1 GB en la capa de ownership).
RUN useradd --create-home appuser && mkdir -p /app && chown appuser:appuser /app
WORKDIR /app
COPY --from=deps /app/.venv /app/.venv
USER appuser
COPY --chown=appuser:appuser apps/voice/app.py ./
COPY --chown=appuser:appuser apps/voice/character.py ./
COPY --chown=appuser:appuser apps/voice/mastering.py ./
COPY --chown=appuser:appuser apps/voice/voices ./voices

ARG VOICE_BAKE_MODELS=1
RUN if [ "$VOICE_BAKE_MODELS" = "1" ]; then \
      .venv/bin/python -c \
        "from huggingface_hub import snapshot_download; snapshot_download('Systran/faster-whisper-small', revision='536b0662742c02347bc0e980a01041f333bce120', local_dir='/app/models/faster-whisper-small')" \
      && mkdir -p /app/models/voices /app/models/kokoro \
      && curl -fsSL -o /app/models/voices/es_ES-davefx-medium.onnx \
           https://huggingface.co/rhasspy/piper-voices/resolve/8d2c956a41f53fda9e69322732b123196795ab29/es/es_ES/davefx/medium/es_ES-davefx-medium.onnx \
      && curl -fsSL -o /app/models/voices/es_ES-davefx-medium.onnx.json \
           https://huggingface.co/rhasspy/piper-voices/resolve/8d2c956a41f53fda9e69322732b123196795ab29/es/es_ES/davefx/medium/es_ES-davefx-medium.onnx.json \
      && curl -fsSL -o /app/models/voices/en_US-ljspeech-medium.onnx \
           https://huggingface.co/rhasspy/piper-voices/resolve/8d2c956a41f53fda9e69322732b123196795ab29/en/en_US/ljspeech/medium/en_US-ljspeech-medium.onnx \
      && curl -fsSL -o /app/models/voices/en_US-ljspeech-medium.onnx.json \
           https://huggingface.co/rhasspy/piper-voices/resolve/8d2c956a41f53fda9e69322732b123196795ab29/en/en_US/ljspeech/medium/en_US-ljspeech-medium.onnx.json \
      && curl -fsSL -o /app/models/voices/es_ES-sharvard-medium.onnx \
           https://huggingface.co/rhasspy/piper-voices/resolve/8d2c956a41f53fda9e69322732b123196795ab29/es/es_ES/sharvard/medium/es_ES-sharvard-medium.onnx \
      && curl -fsSL -o /app/models/voices/es_ES-sharvard-medium.onnx.json \
           https://huggingface.co/rhasspy/piper-voices/resolve/8d2c956a41f53fda9e69322732b123196795ab29/es/es_ES/sharvard/medium/es_ES-sharvard-medium.onnx.json \
      && curl -fsSL -o /app/models/kokoro/kokoro-v1.0.fp16.onnx \
           https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/kokoro-v1.0.fp16.onnx \
      && curl -fsSL -o /app/models/kokoro/voices-v1.0.bin \
           https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin \
      && echo "d2c9224e122321aac3c33343957fff4d0f465226cb74c66b0f520ca3f8c0dd07  /app/models/voices/es_ES-davefx-medium.onnx" | sha256sum -c - \
      && echo "6f52a751e2349abe7a76735eb09dc1875298c77ea2342ffd2fef79ff81b87f22  /app/models/voices/en_US-ljspeech-medium.onnx" | sha256sum -c - \
      && echo "234dc4cf0fdb53ccb76b9b2c4d7ef1330364762674c1b78c1b62d8608c528a54  /app/models/voices/es_ES-sharvard-medium.onnx" | sha256sum -c - \
      && echo "c3d92a576c2fb5ac5120c9feeb6dd09e6577a564e20c75b91981ee1ceb441a90  /app/models/voices/es_ES-sharvard-medium.onnx.json" | sha256sum -c - \
      && echo "f3a290d384fbb27966d462905c71a46cef9e5fd00516b40df32a0b4afe77ac96  /app/models/kokoro/kokoro-v1.0.fp16.onnx" | sha256sum -c - \
      && echo "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d  /app/models/kokoro/voices-v1.0.bin" | sha256sum -c - \
      && rm -rf /home/appuser/.cache/huggingface /home/appuser/.cache/uv \
      ; fi

ENV PATH="/app/.venv/bin:$PATH" \
    VOICE_ENGINE=real \
    VOICE_STT_MODEL_PATH=/app/models/faster-whisper-small \
    VOICE_TTS_ENGINE=kokoro \
    VOICE_PROFILE_PATH=/app/voices/meli-v1.json \
    VOICE_KOKORO_MODEL=/app/models/kokoro/kokoro-v1.0.fp16.onnx \
    VOICE_KOKORO_VOICES=/app/models/kokoro/voices-v1.0.bin \
    VOICE_LAB_ENABLED=false
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=3)"
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "1", "--no-access-log"]
