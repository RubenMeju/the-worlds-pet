# Voz autogestionada (STT/TTS locales)

**Norma:** `PROJECT_SPEC.md` §10.2/§14 y `docs/voice-spike.md` (mediciones y
decisión de modelos, P-16). Solo `es`/`en` hasta cerrar todo en ambos idiomas.

## Piezas

```text
Navegador (micrófono / altavoz)
  → POST /api/voice/transcribe   (multipart, cuenta, throttle voice_transcribe)
  → Django `VoiceProvider` (worldpet/voice.py)
  → sidecar apps/voice (red interna, sin puertos en prod)
       POST /v1/transcribe?language=es|en   cuerpo binario crudo
       faster-whisper small int8, VAD, un motor de uno en uno
  ← {text, language}   (la transcripción se edita en el composer;
                          solo persiste si la persona la envía, y entonces
                          pasa por la moderación del pipeline normal)

Respuesta (si la cuenta tiene voice_output_enabled)
  → POST /api/voice/synthesize   (JSON ≤500 caracteres, throttle voice_synthesize)
  → sidecar POST /v1/synthesize  Piper (es_ES-davefx / en_US-ljspeech)
  ← audio/wav efímero (no-store), reproducido por el AudioContext compartido
```

## Garantías y límites

- **Audio efímero:** entra y sale en memoria. Django lee el multipart con
  límite (`FILE_UPLOAD_MAX_MEMORY_SIZE`, sin temporales) y reenvía bytes al
  sidecar, que decodifica con PyAV a float32 16 kHz en RAM. Nada en disco,
  BD, logs ni `ai_invocations`; los logs solo llevan operación/idioma/
  bytes/duración/resultado.
- **Un motor, de uno en uno:** mutex sin cola en el sidecar; ocupado ⇒
  503 `voice_busy` inmediato. Límites: ≤30 s y ≤2 MB de audio (413 si se
  exceden), timeouts de 30 s (transcribir) y 15 s (sintetizar) por entorno.
- **Degradación:** `VOICE_ENABLED=false`, sidecar caído u ocupado degradan a
  texto con boca estimada; el frontend muestra el aviso localizado y nunca
  bloquea la conversación.
- **Chunking TTS:** el cliente parte respuestas largas en trozos ≤500
  caracteres (`chunkSpeechText`), sintetiza en orden, decodifica y reproduce
  en cadena; barge-in (enviar, micrófono o parar) aborta peticiones y
  detiene las fuentes. La última respuesta queda en memoria para reescuchar.
- **Boca con audio real:** el reproductor escribe `{level, progress}` en un
  estado mutable; el canvas usa el progreso para situar el visema y el RMS
  para modular la apertura. Sin audio vuelve al reloj estimado. Con
  `prefers-reduced-motion` la pose se conserva (el audio puede sonar).
- **Preferencia por cuenta:** `voice_output_enabled` (defecto `False`) vía
  `GET/PATCH /api/auth/me`; el toggle de la cabecera no afecta al sonido del
  mundo (`worldAudio` comparte el mismo `AudioContext`).
- **CI:** el sidecar se prueba con motor `fake` (sin modelos ni red); el
  backend inyecta `FakeVoiceProvider`. Lo real solo se verifica en manual.

## Operación local

```bash
pnpm voice:up         # construye el sidecar con modelos horneados (perfil voice)
VOICE_ENABLED=true pnpm dev:local   # o en .env: levanta también el sidecar
```

En producción el servicio `voice` va sin puertos (red interna, 2,5 GB de
RAM y 4 CPU de techo fijados desde el spike); `VOICE_SERVICE_URL` apunta a
`http://voice:8080`.
