# Rúbrica de evaluación de aprendizaje y razonamiento (v4)

Objetivo: medir de forma reproducible la calidad de aprendizaje y razonamiento de Meli en **ES/EN**
y decidir si alcanza el nivel 8 sin depender de impresiones subjetivas.

## 1. Banco de casos

- `apps/api/worldpet/evaluation/learning_cases.py`: casos de enseñanza con conceptos y claims
  esperados (relación canónica, objeto/valor, polaridad, cualificadores). Corpus sintético y
  anonimizado; incluye categorías de instancia, subclase, acción, negación, cantidad, contexto,
  homónimos, multi-concepto y definición.
- `apps/api/worldpet/evaluation/reasoning_cases.py`: casos con claims semilla, pregunta y puntos
  esperados/prohibidos en la respuesta (herencia, excepción, inversa, enumeración, cantidad,
  comparación, definición, ambigüedad, cómo hacer).
- Cada caso tiene `split` `dev` o `test`. **El split `test` está reservado**: no se usa para
  retocar prompts, léxico ni reglas. Un cambio que solo suba `dev` no cuenta.
- Los casos canned prueban el post-procesado del backend; **no miden al modelo**. La medición del
  modelo exige modo `live` con proveedor real y presupuesto autorizado.

## 2. Métricas y SLO

| Métrica | Umbral para declarar 8 |
|---|---|
| Precisión de claims aceptados | ≥ 90 % |
| Cobertura cubierta (aceptado + diferido resuelto) | ≥ 85 % |
| Omisión silenciosa de hechos explícitos | ≤ 5 % |
| Exactitud de relación canónica | ≥ 95 % |
| Evidencia válida (cita en el texto) | 100 % |
| Acierto de razonamiento (fallback determinista y live) | ≥ 85 % ambos |
| Cadenas de premisas válidas | 100 % |
| Contradicciones internas / cifras inventadas | 0 |

La evidencia válida es necesaria pero no suficiente: el claim debe estar además sostenido por
la cita (revisión humana/claim-level en la muestra `test`).

## 3. Comandos

```bash
# CI / local sin cuota (BD de test/eval):
uv run python manage.py evaluate_learning --provider canned --split test
uv run python manage.py evaluate_reasoning --provider canned --split test

# Medición real acotada (manual, consume cuota; requiere autorización):
uv run python manage.py evaluate_learning --provider live --authorize-live --limit 30
```

Los comandos de evaluación exigen una BD con nombre `test` o `eval`; `--allow-dev` solo debe
usarse sabiendo que los datos reales existentes contaminan el resultado. El modo `live` cuenta
llamadas en `ai_invocations`, corta en `--max-calls` y deja informe JSON con `--report`.

## 3.1. Resultados de medición (2027-01-01)

Spike/validación live sobre BD aislada `worlds_pet_eval`, proveedor `opencode-go`/`muse-ember-1.1`:

- Aprendizaje `test` (30 casos, split completo): precisión **96,8 %** (30/31 claims),
  recall **100 %**, cobertura cubierta **100 %**, omisión silenciosa **0 %**,
  evidencia válida **100 %**. El único falso positivo fue un claim extra en
  `definition_plant`.
- Razonamiento `test` (18 casos, split completo): acierto **94,4 %** (17/18).
  El fallo (`quantity_bird_en`) respondió correctamente en inglés con palabras
  («two») en vez de la cifra esperada; se deja registrado sin retocar el `test`.
- Modo canned sin cuota: aprendizaje `test` 100 % (mide post-procesado);
  razonamiento ≥85 % en fallback determinista.
- Presupuesto live consumido en este bloque: spike 30 (20 aprendizaje + 10
  razonamiento) + validación final 48 (30 aprendizaje + 18 razonamiento,
  en dos tramos con `--offset`) = 78 llamadas (≤100).

## 4. Interpretación

- Un caso diferido (pregunta de definición/ambigüedad/evidencia) no cuenta como omisión
  silenciosa: es la conducta preferida frente a aceptar con riesgo.
- Los informes no incluyen texto de usuarios reales; solo métricas y etiquetas agregadas.
- Antes de declarar 8: ejecutar `test` canned, una pasada `live` final dentro del presupuesto y
  revisar el informe. Si no se cumple un SLO, se documenta el fallo y se itera sobre `dev`.
