# Spike de voz (Fase 0) — mediciones y decisión (P-16)

**Fecha:** 31 de diciembre de 2026 · **Máquina:** AMD Ryzen 5 5600X
(6 núcleos/12 hilos), 31 GiB RAM, Python 3.13 · **Método:** muestras
generadas con Piper (sin voces humanas), transcritas con faster-whisper
(`beam_size=1`, VAD, idioma forzado, int8, 8 hilos). Las muestras sintéticas
sirven para latencia/RAM/contenedores; la precisión con voz humana se
confirma en la puerta manual de S5. Audio webm/opus (el de Chrome/Firefox)
decodificado correctamente por PyAV.

## TTS: Piper (descartado Kokoro en esta fase)

Kokoro-ONNX no se midió: pesa varias veces más, exige fonemizador espeak-ng
completo y Piper cumple los techos con un margen de ~10×. Si en la escucha
del promotor Piper suena demasiado robótico, se reabre Kokoro con la misma
tabla de métricas (la interfaz `VoiceProvider` no cambia).

| Caso | Voz | Carga | Síntesis | Audio | RTF | RSS |
|---|---|---:|---:|---:|---:|---:|
| es corta (2,6 s) | es_ES-davefx-medium | 0,27 s | 0,08 s | 2,6 s | 0,031 | 117 MB |
| es media (7,4 s) | ídem | 0,20 s | 0,22 s | 7,4 s | 0,029 | 178 MB |
| es larga (14,9 s) | ídem | 0,19 s | 0,43 s | 14,9 s | 0,029 | 185 MB |
| en corta (3,2 s) | en_US-ljspeech-medium | 0,38 s | 0,09 s | 2,8 s | 0,032 | ~190 MB |
| en media (7,5 s) | ídem | — | 0,22 s | 7,5 s | 0,029 | ~200 MB |

- Voces fijadas (61 MB cada una, 22 050 Hz), servidas desde el commit
  `8d2c956a41f53fda9e69322732b123196795ab29` de `rhasspy/piper-voices`
  (no desde el tag `v1.0.0`: la voz española cambió después del tag y su
  SHA-256 ya no coincide con el medido):
  - `es_ES-davefx-medium` — dataset CC0 (tarjeta del modelo en el repo de
    voces de Piper). SHA-256 `.onnx`:
    `d2c9224e122321aac3c33343957fff4d0f465226cb74c66b0f520ca3f8c0dd07`
    (`.onnx.json`: `7d82d069eccca0f87963bd23c33166fe1ef6d24a6b231543931bfe692397f256`).
  - `en_US-ljspeech-medium` — dataset LJSpeech, dominio público.
    SHA-256 `.onnx`: `6f52a751e2349abe7a76735eb09dc1875298c77ea2342ffd2fef79ff81b87f22`
    (`.onnx.json`: `141d612cc0a95ed7efc1ca936b845c2364967f2e9217c5dbfcf69fc4d6c65860`).
    Se descartó `en_US-lessac-medium` pese a medir bien: su dataset
    (Blizzard 2013) trae licencia restrictiva y hay alternativas libres.
- Uso por API Python (`PiperVoice.synthesize` → chunks PCM en memoria),
  nunca por la CLI de Piper, que lee/escribe ficheros WAV.

## STT: faster-whisper `small` int8 (revisión fijada)

| Modelo | Disco | Carga (caché caliente) | RSS tras transcribir | RTF frase corta | RTF frase media | RTF frase larga |
|---|---:|---:|---:|---:|---:|---:|
| `base` | 139 MB | 0,55 s | ~340 MB | 0,16–0,22 | ~0,10 | ~0,06 |
| **`small` (elegido)** | 462 MB | 0,99 s | ~850 MB | 0,45–0,60 | 0,25–0,26 | 0,17 |

- Revisión de `Systran/faster-whisper-small`:
  `536b0662742c02347bc0e980a01041f333bce120`. `av~=16.0` es obligatorio:
  PyAV 19 rompe la decodificación de faster-whisper 1.2.1
  (`metadata_errors`) y PyAV 14 no tiene wheels para Python 3.13.
- Con muestras sintéticas ambos modelos fallan igual en nombres propios
  («Meli» → «Melia/Melly»); eso es el techo de la voz sintética, no una
  comparación válida entre modelos. Se elige `small` (objetivo del spec)
  porque los techos se cumplen y su precisión con voz humana es superior;
  la puerta manual de S5 lo confirma con frases reales del promotor.
- Contenedor `webm/opus` transcrito sin problema (0,68 s, es correcto).

## Techos fijados y decisión

- RTF STT ≤ 0,5 en frases de 15 s: cumplido (`small`, ~0,17–0,25).
- Sidecar completo ≤ 2,5 GB de RAM cargado: `small` (~0,85 GB) + dos voces
  Piper (~0,2 GB) + runtime ≈ 1,2 GB estimado; `mem_limit` de compose 2,5 GB.
- Primer audio TTS ≤ 1,5 s tras la respuesta: la síntesis de una frase
  típica tarda 0,1–0,4 s; el cuello real será la red local (despreciable).
- Modelos **horneados en la imagen** con revisión/hash fijados
  (`VOICE_BAKE_MODELS=1`); CI construye con `=0` y motor `fake`.
- Versiones medidas: faster-whisper 1.2.1, PyAV 16.1.0, piper-tts 1.9.3,
  onnxruntime 1.32.0. El sidecar fijará estas versiones en su lock.
- Pendiente de escucha del promotor (no bloquea la construcción):
  naturalidad de las dos voces; si no convence, se cambian voces Piper
  (misma tabla/hash) o se reabre Kokoro sin tocar la interfaz.

## Voz propia de Meli — Kokoro-ONNX + perfil `meli-v1` (31 dic 2026)

**Motivo:** Piper no permite diseñar una voz nueva (el timbre está en un
modelo entrenado por voz) y usar dos voces Piper distintas por idioma rompía
la identidad única de Meli (ES masculina, EN femenina). Se adopta Kokoro-ONNX
con mezcla de estilos de voz y un perfil versionado por idioma.

**Modelos y licencias:**

- `kokoro-onnx==0.7.0` (MIT) + modelo y voces de Kokoro-82M (Apache 2.0),
  release `model-files-v1.1` de `thewh1teagle/kokoro-onnx`:
  - `kokoro-v1.0.fp16.onnx` — SHA-256
    `f3a290d384fbb27966d462905c71a46cef9e5fd00516b40df32a0b4afe77ac96`
  - `voices-v1.0.bin` — SHA-256
    `bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d`
- Dependencias de fonemización: `phonemizer==3.6.0` + `espeakng-loader==0.2.4`
  (libespeak-ng, GPL-3.0; dependencia de runtime separada, no contamina el
  código del proyecto; obligaciones GPL se cumplen distribuyendo/declarando
  la librería y su fuente).
- Se conserva Piper (voces CC0 / dominio público) como respaldo con
  `VOICE_TTS_ENGINE=piper`.

**Mediciones** (Ryzen 5 5600X, 6c/12t, 31 GiB RAM; frases ES de 49 y 80
caracteres → 2,82 s y 4,80 s de audio):

| Modelo / hilos | 49 ch synth | RTF | 80 ch synth | RTF |
|---|---:|---:|---:|---:|
| `fp16` · 4 hilos | 0,69 s | 0,25 | 1,30 s | 0,27 |
| `fp16` · 6 hilos | 0,61 s | 0,22 | 1,10 s | 0,23 |
| `int8` · 4 hilos | 1,72 s | 0,61 | 2,78 s | 0,58 |

- `int8` se descarta: en CPU es ~2,4× más lento que `fp16` (sobrecoste de
  descuantización). 12 hilos empeora (hiperhilo): usar 4–6 hilos.
- End-to-end por HTTP (TestClient, 4 hilos): arranque con STT+TTS 2,15 s;
  ES 49 ch 0,71 s; EN 51 ch 0,86 s; ES 80 ch 1,22 s; EN 69 ch 1,06 s;
  `maxrss` 945 MB con Whisper `small` + Kokoro `fp16` + FastAPI (cabe en el
  techo de 2,5 GB). El RSS solo de Kokoro es ~656 MB.
- Ida y vuelta STT→TTS: inteligible en ES/EN; «Meli» se transcribe como
  «Melly» (mismo techo de nombres propios que Piper).
- Imagen Docker real con modelos horneados (`VOICE_BAKE_MODELS=1`): hash de
  los 4 modelos verificados; ES 49 ch 0,69 s (RTF 0,24), EN 51 ch 0,80 s
  (RTF 0,24); `docker stats` ~854 MiB RSS.
- **Pendiente:** medir en el VPS objetivo (4 vCPU) y escucha humana a ciegas
  del promotor sobre los candidatos (`apps/voice/samples/audition/`) para
  congelar o ajustar la receta. Si la latencia no cumple en el VPS, opciones:
  `VOICE_TTS_ENGINE=piper` de respaldo o trocear más fino delante; si la
  calidad no convence, nueva receta `meli-v2.json` o reabrir TTS.

**Receta `meli-v1` (`apps/voice/voices/meli-v1.json`, pendiente de escucha):**

| Idioma | Mezcla | Velocidad | f0 mediana (muestra) |
|---|---|---:|---:|
| ES | `ef_dora` 0,80 + `em_alex` 0,20 | 1,0 | ~175 Hz |
| EN | `af_nova` 0,70 + `af_heart` 0,30 | 1,0 | ~176 Hz |

Candidatos alternativos generados para la escucha (A: `ef_dora` / `af_nova`;
C: 70/30 con `em_alex` + `af_nova`/`bf_emma`; D: `em_santa` +
`af_sky`/`af_heart`; E: 65/35 con `em_alex` + `af_kore`) quedan en
`apps/voice/samples/audition/` (ignorado por git) y se regeneran con
`apps/voice/scripts/audition_voice.py`.

### Corrección castellana del laboratorio (v3, 31 dic 2026)

- **Motivo:** la escucha del promotor rechazó las voces Kokoro en español
  por sonar latinoamericanas y por usar voicepacks ingleses cruzados con
  fonemas ES. Kokoro solo trae 3 voces ES (`ef_dora`, `em_alex`, `em_santa`)
  y su prosodia/acento no es castellano de España. Se cambia la base de los
  presets de laboratorio a **Piper con voz castellana**:
  - ES: `es_ES-sharvard-medium` (dataset Sharvard, speaker 1 = femenina,
    f0 ~200 Hz), licencia del dataset **CC-BY 3.0** (atribución a University
    of Edinburgh DataShare). Hashes fijados en `Dockerfile`:
    `.onnx` `234dc4cf…528a54`, `.onnx.json` `c3d92a57…41a90`.
  - EN: `en_US-ljspeech-medium` (LJSpeech, dominio público), ya horneada.
- **Presets C0–C5** (`apps/voice/voices/lab/`, motores Piper + etapa
  `character`): `C0_base` sin personaje (castellano base de referencia),
  `C1_clara` (+4 st/1,15), `C2_juguetona` (+6/1,20), `C3_valo` (+3/1,12,
  aire), `C4_dibujo` (+7/1,25), `C5_suave` (+2,5/1,10). El sidecar enruta
  presets Kokoro/Piper con `TtsRouter`; el preset por defecto sigue siendo
  `meli-v1` hasta que el promotor elija.
- **Rendimiento** (contenedor real, 8 hilos): C0 ES 0,11 s; C1–C5 ES
  0,27–0,30 s; EN 0,38–0,55 s; RSS ~1,0 GB con Kokoro + Piper cargados.
  ASR ES/EN inteligible en los seis.
- **Pendiente:** elección del promotor y ajuste de la receta elegida; después
  se congelará `meli-v2` y se retirará el laboratorio.

### Caricatura v4 — presets D1–D4 (31 dic 2026)

- **Motivo:** tras la base castellana, el promotor elige `C4_dibujo` como la
  más cercana, pero pide una voz más de personaje animado (no humana con pitch
  alto). Se añaden a `character.py`: `formant_curve` (deformación no lineal de
  formantes), `bounce_st/hz` (modulación lenta de prosodia), `vibrato_st/hz`
  y `twang_db` (resonancia nasal/brillante); defaults identidad para no
  alterar perfiles previos.
- **Presets nuevos** (`apps/voice/voices/lab/`): `C4_dibujo` (referencia),
  `D1_duendecilla` (+8 st, curva 0,18, bounce 1,2 st, twang 2,5),
  `D2_sidekick` (+7 st, curva 0,12, twang 3,5), `D3_valo` (+6 st, curva 0,15,
  aire 3,5, vibrato 0,25), `D4_traviesa` (+9 st, curva 0,22, bounce 1,5 st).
  Base castellana `es_ES-sharvard-medium` F + EN `en_US-ljspeech-medium`.
- **Mediciones locales:** f0 mediana ES ~286–345 Hz; coste DSP+Piper
  0,27–0,39 s por frase; ASR ES correcto en D1–D4; en EN D3/D4 pierden algo
  de inteligibilidad en «will you» (a vigilar en la escucha).
- **Estado:** pendiente de escucha del promotor en el selector «Voz (lab)».

### ZONOS3-Mini — voz generativa con personaje (v5, 31 dic 2026)

- **Motivo:** los presets D (DSP sobre Piper) seguían pareciendo humanos
  modificados y sonaban parecidos entre sí. Se cambia de motor a
  **ZONOS3-Mini** (Zyphra, nov 2026): TTS generativo con steering de identidad
  (edad, género, pitch, textura, acento) y de actuación (emoción, expresividad,
  ritmo, conversación), 44,1 kHz, 43 idiomas, pesos **Apache 2.0**, runtime
  ggml **MIT**. Ejecuta en CPU (~1,8–2,0 GB RSS) con `zonos3-server` (ggml).
- **Laboratorio (solo dev, no producción):** servidor local en el host
  (`scripts/zonos-lab.sh`, por defecto `~/meli-lab/zonos3`, puerto 1919); el
  sidecar lo llama por HTTP interno (`VOICE_ZONOS_URL`, por defecto
  `http://host.docker.internal:1919`; `docker-compose.yml` añade
  `host.docker.internal`). Los pesos/runtime **no** se hornean aún en la imagen
  del sidecar; se hará si `meli-v2` se elige y pasa la puerta de licencias y
  presupuesto VPS.
- **Pesos fijados (SHA-256):** `backbone-ptq.gguf`
  `66fceb6d73a8c30bde80249e4112bb308380ab7f3384fa11c8e4048115e4ceec` (663 MB),
  `zac-keep2.gguf` `834e5b70b88294afc3c702a478487e0664dcc6b574c16fc6167d72444aabeafd`
  (452 MB), `spk-encoder.gguf`
  `9539f340b70be246005403b9c254732e180e85e0b3c57fb1973f0d6bc6c59bdc` (45 MB),
  `steer.gguf` `6e8e3f86e89a09801ce083b9286f43263ec696acfaff72e25aca537aa9efa90c`.
  Voces por defecto del repo `Zyphra/ZONOS3-Mini` (`gguf/voices/`):
  `Ximena es F 1` (`default_43e790fc116fd62a`) como base de Meli.
- **Mediciones locales (Ryzen 5 5600X, CPU, 6 núcleos):** generación completa
  ~4–6 s para 3,5–5 s de audio (RTF ~1,0–1,2); RSS del servidor ZONOS
  ~1,9–2,0 GB; el sidecar sigue respondiendo mientras ZONOS genera. Es más
  lento que Piper (~0,3 s) y que Kokoro (~1 s); habrá que medirlo en el VPS
  (4 vCPU) y, si se elige, valorar streaming (`stream:true`) o método de
  respuesta.
- **Presets Z1–Z4** (`apps/voice/voices/lab/`, perfil `tts:"zonos"`):
  base común `Ximena es F 1`, `identity.gender +` y `identity.age` (-0,8 a -2,0),
  más textura/actuación ligera (`expressive` 1,2, `cute` 1,2, `happy` 1,0,
  `valence` 1,0, `arousal` 0,5, `conversational` 1,0); en inglés se añade
  `accents_en.american: 1.0`:
  - `Z1_peluche`: age −1,5, pitch +0,5, range +1,5, shrill +1,0, soft +1,0.
  - `Z2_duendecilla`: age −2,0, gender +0,5, range +2,0, shrill +1,5, soft +0,5.
  - `Z3_valo`: age −1,2, pitch +0,3, range +1,2, soft +2,0, serena/cute.
  - `Z4_sidekick`: age −1,0, pitch +0,8, range +1,8, shrill +1,2, soft +0,5.
  Primer intento con dosis altas de steering oculto (emotions/expressive ≥ 3)
  producía divagación y duraciones de 10–12 s; se descartó y se limitó a dosis
  suaves. ASR ES/EN correcto en los cuatro presets finales.
- **Sidecar:** nueva clase `ZonosTts` (HTTP local, audio efímero, timeout 60 s)
  y perfil `tts:"zonos"` con `speaker_id`, `seed`, `controls` y
  `language_controls`; `TtsRouter` enruta Kokoro/Piper/Zonos. Backend/API sin
  cambios (ya reenvían `preset`). ASR/STT sigue en Whisper local.
- **Estado:** pendiente de escucha del promotor en el selector «Voz (lab)».

### Z1 al siguiente nivel — variantes Z1a–Z1d (v6, 31 dic 2026)

- **Mastering ligero (`apps/voice/mastering.py`):** cadena numpy determinista
  (paso alto 70 Hz, EQ suave: presencia −1,2 dB para domar dureza, calidez
  +1,2 dB, aire +1,0 dB; compresor RMS 20 ms 2:1; normalización a −1 dBFS;
  fades 6 ms; dither TPDF a 16 bits). Se aplica por perfil con
  `"mastering": true`.
- **Decoder grande (`zac.gguf`, full_mr, 2,2 GB) evaluado:** mejora la
  reconstrucción de audio pero en CPU tarda ~10–24 s por frase (RTF ~6,3 en
  decode) y el servidor sube a ~6,4 GB RSS con ambos decoders; se descarta
  para voz en vivo. Queda como opción offline/pre-generación de clips
  (`apps/voice/samples/zonos2/Z1a_full_*_master.wav`), con servidor temporal
  `--zac zac.full.gguf` y mastering aplicado.
- **Referencia castellana sintética:** se generó un WAV de ~20 s con Piper
  `es_ES-sharvard` (speaker 1, CC-BY 3.0) y su embedding con
  `spk-encoder-cli` (50 s CPU); se mezcló con Ximena por slerp 50/50
  conservando norma (`emb_blend50`) y al 100 % (`emb_castellano`). El sidecar
  acepta `speaker_embedding_base64` (`.npy` en base64) en el perfil Zonos.
- **Variantes en el selector** (`apps/voice/voices/lab/`):
  - `Z1_peluche`: original sin mastering (referencia), seed 20261231.
  - `Z1b_suave`: controles más suaves (shrill 0,6, soft 1,6, clean 1,5, age
    −1,4), seed 123, mastering. ES ~3,7–4,4 s; EN ~3,8–4,9 s; ASR correcto.
  - `Z1c_mezcla`: embedding 50/50 castellano/Ximena, controles Z1, seed 42,
    mastering. ES ~4,5–5,5 s; EN ~4,1–4,2 s; ASR correcto.
  - `Z1d_castellano`: embedding 100 % castellano, controles Z1, seed
    20261231, mastering. ES ~4,5–4,6 s; EN ~4,1–4,3 s; ASR correcto.
  - Semillas elegidas tras escanear seeds 1/7/42/123 para evitar frases
    truncadas o con sílabas comidas (p. ej. Z1c seed 20261231 truncaba el
    inglés).
- **Estado:** pendiente de escucha del promotor: Z1b (suavidad/armonía),
  Z1c/Z1d (acento castellano) y Z1a solo como referencia de calidad offline.
