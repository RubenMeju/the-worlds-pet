# Personalidad persistente — módulo `personality.py` (Sprint 1 Fase 2)

Complementa `PROJECT_SPEC.md` §9. La personalidad **no es un prompt**: es un servicio sobre la fuente persistente (`Personality` singleton + `PersonalityEvent`), independiente de cualquier proveedor de IA.

> **Nota v0.6 (30 dic 2026):** la visión vigente añade una **preferencia de iniciativa
> por usuario** (`initiative_level`: discreta/equilibrada/preguntona, defecto equilibrada)
> que modula la frecuencia de preguntas de Meli pero **no** es un rasgo de la personalidad
> global; los hechos que mueven rasgos incluyen también el cuidado (afectividad, con
> topes) y el acierto al preguntar (sociabilidad); mood/energía se calculan al leer con
> decaimiento temporal sin cron. Ver `PROJECT_SPEC.md` §8.1/§9 y
> `docs/ROADMAP_PRODUCTO_VIVO.md` (S3/S4).

## 1. Fuente de verdad

- `Pet` (id fijo = 1) + `Personality` (6 rasgos 0–100: curiosidad, sociabilidad, humor, valentía, afectividad, paciencia; `version`) + `PersonalityEvent` (rasgo, anterior, nuevo, motivo). Sobrevive a reinicios porque es PostgreSQL, no memoria de proceso.
- Valores semilla actuales (50×6, nombre «Mascota», energía 100) son **provisionales** (P-06 pendiente del propietario); este sprint no los cambia.

## 2. API del módulo (`apps/api/worldpet/personality.py`)

| Función | Qué hace |
|---|---|
| `trait_band(value) -> "low"\|"medium"\|"high"` | Banda cualitativa (umbrales 33/66). Valida entero 0–100 (bool rechazado). |
| `personality_summary(personality) -> PersonalitySummary` | Bandas por rasgo para la frontera IA — nunca los números crudos si no aportan (spec §9). |
| `build_personality_instructions(personality) -> str` | Texto breve de voz derivado de las bandas + reglas innegociables (§3 del spec): admitir ignorancia, no presentar opiniones como hechos, expresar disputas, responder en el idioma indicado. La fuente de verdad sigue siendo la BD, no este texto. |
| `apply_trait_change(personality, trait, delta, reason) -> PersonalityEvent` | Único camino de mutación: delta entero ±2 máx. por evento, tope diario por rasgo, resultado acotado 0–100, motivo obligatorio; escribe evento + incrementa `version` en transacción. Rechaza sin escribir ante cualquier violación (incl. cambio vacío en el límite). |

## 3. Reglas garantizadas por tests

- Una sola personalidad global (la del singleton); nada por usuario/sesión.
- Todo cambio genera su evento con motivo legible; la evolución es gradual y explicable.
- El proveedor de IA **no puede** modificarla: solo recibe el resumen/instrucciones; tras generar una respuesta, rasgos y eventos quedan intactos (test dedicado).
- Persistencia verificada releyendo de BD tras el cambio.

## 4. Pendiente (no decidido en este sprint)

- **P-07:** umbrales de banda (33/66), topes (±2/evento, 4/día) y reglas «qué hecho mueve qué rasgo» son valores de arranque **recomendados**, pendientes de calibración empírica con datos reales de las Fases D/E. No son decisión del propietario hasta aprobar el roadmap.
- Quién invoca `apply_trait_change` (aprendizaje/pregunta acertada) llega con los servicios de las Fases C–E; este sprint solo deja el mecanismo.
- Mood/energía: sin cambios (mood sigue siendo el campo actual; su catálogo de valores y cálculo se abordan con la experiencia visual, Fase F).
