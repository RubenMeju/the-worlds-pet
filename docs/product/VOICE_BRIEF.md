# Brief de la voz de Meli — THE WORLD'S PET

**Versión:** v0.1 · **Fecha:** 31 de diciembre de 2026
**Estado:** `meli-v1` (Kokoro) descartada en escucha por sonar latinoamericana;
presets de laboratorio `C0–C5` sobre base castellana Piper
(`es_ES-sharvard-medium`, speaker 1) pendientes de escucha del promotor
(ver `docs/voice-spike.md`).
**Relación:** ejecuta la voz propia de Meli decidida para el producto vivo.
Norma rectora: `PROJECT_SPEC.md` §10.2 y `docs/voice-spike.md` (P-16).

## 1. Idea

Meli es una sola criatura para todo el mundo: su voz debe ser **la misma en
todos los idiomas**, reconocible, cálida y honesta. No es la voz de un
asistente genérico ni una voz humana imitada: es la voz de Meli.

La identidad de la voz se compone de tres capas:

1. **Timbre** — mezcla versionada de estilos de voz (receta `meli-v1`).
2. **Prosodia** — velocidad, pausas y entonación (curiosa, sin prisa).
3. **Personaje** — manera de hablar: "Mmm…", "Todavía no lo sé, ¿me lo
   enseñas?", honestidad sin vergüenza, entusiasmo tranquilo.

## 2. Brief

- **Acento/idioma:** **castellano de España** (es-ES) obligatorio; nunca
  acento latinoamericano. En inglés, voz equivalente en timbre.
- **Género percibido:** neutra tirando a femenina.
- **Edad percibida:** joven-adulta; pequeña criatura de Valo, nunca infantil
  ni caricaturesca.
- **Carácter:** cálida, curiosa, honesta, ligeramente juguetona.
- **Textura:** un punto etérea / no del todo humana (mundo de luz lenta).
- **Ritmo:** pausado-medio; debe dejar respirar las frases.

**Nunca:**

- Voz infantil o de dibujo animado.
- Asistente corporativo plano o robótico.
- Tono seductor o grandilocuente.
- Imitar una voz real (famosa o no) sin consentimiento escrito.

## 3. Criterios de aceptación (puerta)

Escucha a ciegas con 5–8 personas del entorno, sobre 3 frases ES y 3 EN:

- Naturalidad ≥ 3,5/5.
- Calidez ≥ 4/5.
- ≥ 70–80 % identifican "es la misma criatura" entre ES y EN.
- Primer audio ≤ 1,5 s tras la respuesta típica (objetivo; medir en VPS de
  4 vCPU).
- Licencia comercial verificada y sin imitación de personas reales.
- Audio efímero, sin salida a servicios en la nube (se mantiene la garantía
  del sidecar).

## 4. Receta v1 (integrada; a validar por escucha)

`apps/voice/voices/meli-v1.json`:

| Idioma | Mezcla | Velocidad |
|---|---|---|
| ES | `ef_dora` 0,80 + `em_alex` 0,20 | 1,0 |
| EN | `af_nova` 0,70 + `af_heart` 0,30 | 1,0 |

La receta es solo configuración: si la escucha humana pide ajustar, se crea
`meli-v2.json` (o se retoca la v1 antes de congelarla) sin tocar código.
