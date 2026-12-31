#!/usr/bin/env bash
# Laboratorio de voz ZONOS3-Mini (provisional, solo desarrollo local).
# Uso: scripts/zonos-lab.sh start|stop|status
# Requiere el checkout/compilación y los GGUF en ZONOS3_LAB_DIR (defecto
# ~/meli-lab/zonos3). No es parte de producción ni se hornea en la imagen.
set -euo pipefail

LAB_DIR="${ZONOS3_LAB_DIR:-$HOME/meli-lab/zonos3}"
MODEL_DIR="${ZONOS3_MODEL_DIR:-$LAB_DIR/dl/gguf}"
BIN="${ZONOS3_SERVER_BIN:-$LAB_DIR/servers/ggml/build/zonos3-server}"
PORT="${ZONOS3_PORT:-1919}"
PID_FILE="$LAB_DIR/server.pid"
LOG_FILE="$LAB_DIR/server.log"

is_running() {
  [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null
}

wait_ready() {
  for _ in $(seq 1 60); do
    if curl -fsS "http://127.0.0.1:${PORT}/v2/capabilities" >/dev/null 2>&1; then
      return 0
    fi
    sleep 1
  done
  return 1
}

case "${1:-start}" in
  start)
    if is_running; then
      echo "ZONOS3 ya está en marcha (pid $(cat "$PID_FILE"))."
      exit 0
    fi
    if [ ! -x "$BIN" ]; then
      echo "No se encuentra el binario: $BIN" >&2
      echo "Compila ZONOS3-Mini y descarga los GGUF (ver docs/voice-spike.md)." >&2
      exit 1
    fi
    cd "$MODEL_DIR"
    LD_LIBRARY_PATH="$LAB_DIR/servers/ggml/build/ggml/src${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
      nohup "$BIN" backbone-ptq.gguf --steer steer.gguf \
      --tts-default-voices-dir voices \
      --host 0.0.0.0 --port "$PORT" >"$LOG_FILE" 2>&1 &
    echo $! >"$PID_FILE"
    if ! wait_ready; then
      echo "ZONOS3 no respondió a tiempo; revisa $LOG_FILE" >&2
      exit 1
    fi
    echo "ZONOS3 escuchando en http://127.0.0.1:${PORT} (pid $(cat "$PID_FILE"))."
    ;;
  stop)
    if is_running; then
      kill "$(cat "$PID_FILE")" 2>/dev/null || true
      rm -f "$PID_FILE"
      echo "ZONOS3 detenido."
    else
      rm -f "$PID_FILE"
      echo "ZONOS3 no estaba en marcha."
    fi
    ;;
  status)
    if is_running; then
      echo "ZONOS3 en marcha (pid $(cat "$PID_FILE"))."
      curl -fsS "http://127.0.0.1:${PORT}/v2/capabilities" >/dev/null 2>&1 \
        && echo "API OK en http://127.0.0.1:${PORT}"
    else
      echo "ZONOS3 detenido."
      exit 1
    fi
    ;;
  *)
    echo "Uso: $0 start|stop|status" >&2
    exit 2
    ;;
esac
