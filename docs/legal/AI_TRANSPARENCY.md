# Transparencia de IA — aviso de producto (v0.7)

**Estado:** requisito de producto implementado en la interfaz y en el
autoconocimiento; no es asesoramiento legal. El texto definitivo de términos
debe revisarlo un profesional antes de abrir al público.

## Qué se muestra

- En la conversación (composer), de forma visible y persistente:
  - ES: «Meli es una inteligencia artificial, no una persona ni un profesional.
    Aprende de lo que le enseñas y puede equivocarse.»
  - EN: «Meli is an artificial intelligence, not a person or a professional.
    She learns from what you teach her and can be wrong.»
- Si se pregunta a Meli si es humana/IA/robot o qué es, responde de forma
  determinista (0 IA) que es una inteligencia artificial, no una persona ni un
  profesional (`worldpet/self_model.py`, tema `ai`).
- El resto de textos de identidad mencionan también que es una inteligencia
  artificial.

## Base y alcance

- La obligación de transparencia para sistemas de IA que interactúan con
  personas (Reglamento de IA de la UE, artículo 50) resulta aplicable desde el
  2 de agosto de 2026; el aviso se aplica ya al núcleo comunitario, no solo al
  futuro acompañamiento de salud.
- El aviso no convierte a Meli en asesora médica, legal ni profesional y no
  traslada responsabilidad a la persona.
- Los términos completos, la política de privacidad y la información sobre
  proveedores de IA deben revisarse antes de la beta pública (P-03/P-10).
- Las obligaciones de etiquetado de contenido sintético (voz/imagen) se
  revisarán si se generan o publican contenidos sintéticos fuera de la
  conversación; la voz actual es TTS local y el audio es efímero (§10.2).
