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
