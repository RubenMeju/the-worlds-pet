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
  → sidecar POST /v1/synthesize  Kokoro-ONNX + perfil `meli-v1` (voz propia de Meli)
  ← audio/wav efímero (no-store), reproducido por el AudioContext compartido
```

## Voz de Meli (`meli-v1`)

- **Perfil versionado:** `apps/voice/voices/meli-v1.json` define el motor, el
  código de idioma y la mezcla de voicepacks por idioma (pesos que suman 1) y
  la velocidad. La receta se cambia editando el JSON (o publicando
  `meli-v2.json` y apuntando `VOICE_PROFILE_PATH`); no se toca código.
- **Motor por defecto:** Kokoro-ONNX 0.7.0, modelo `kokoro-v1.0.fp16.onnx` +
  `voices-v1.0.bin` (hashes fijados en `Dockerfile` y en `docs/voice-spike.md`).
  `VOICE_TTS_ENGINE=piper` mantiene el respaldo Piper con las voces fijas
  anteriores. La interfaz `/v1/synthesize`, Django y el frontend no cambian.
- **Carga al arrancar:** STT (`ensure_stt_loaded`) y TTS (`ensure_tts_loaded`)
  se precargan en el lifespan; si falta un modelo, el contenedor no pasa el
  healthcheck en vez de fallar a la primera voz.
- **Identidad:** el mismo perfil (misma receta y velocidad) se aplica a `es` y
  `en`; el brief y los criterios de escucha están en
  `docs/product/VOICE_BRIEF.md`, las mediciones en `docs/voice-spike.md`.
- **Audición local:** `apps/voice/scripts/audition_voice.py` renderiza las
  frases de prueba a WAV fuera de CI; las muestras generadas no se versionan
  (`.gitignore`: `apps/voice/samples/`).
- **Laboratorio de voz (provisional, solo desarrollo):** con
  `VOICE_LAB_ENABLED=true` el sidecar carga además los perfiles
  `apps/voice/voices/lab/*.json` (presets `Z1_peluche`/`Z1b_suave`/`Z1c_mezcla`/
  `Z1d_castellano` sobre **ZONOS3-Mini** local vía `VOICE_ZONOS_URL`, con
  `controls`, `speaker_embedding_base64` opcional y `mastering`; `TtsRouter`
  enruta Kokoro/Piper/Zonos) y acepta el campo opcional `preset` en
  `/v1/synthesize`; el backend lo
  reenvía (`VoiceSynthesizeRequest.preset`) y la UI en modo `DEV` muestra un
  selector «Voz (lab)» con botón «Probar voz». En producción el flag está
  apagado por defecto y el bloque no se renderiza. Se retirará al congelar
  `meli-v2`.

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
  backend inyecta `FakeVoiceProvider`. El perfil y la mezcla de voces se
  validan con tests puros (sin cargar el modelo). Lo real solo se verifica en
  manual.

## Operación local

```bash
pnpm voice:up         # construye el sidecar con modelos horneados (perfil voice)
VOICE_ENABLED=true pnpm dev:local   # o en .env: levanta también el sidecar
```

En producción el servicio `voice` va sin puertos (red interna, 2,5 GB de
RAM y 4 CPU de techo fijados desde el spike); `VOICE_SERVICE_URL` apunta a
`http://voice:8080`.
