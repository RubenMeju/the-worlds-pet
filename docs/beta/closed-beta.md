# Beta cerrada del núcleo de Meli — runbook (v0.7)

**Estado:** preparado, pendiente de decisión de proveedor de IA de pago y de
aprobación del promotor. **Solo núcleo comunitario**: enseñar, preguntar,
memoria colectiva/privada, Pip, voz local y moderación. **Sin salud ni
acompañamiento** (ver `docs/architecture/companion-health.md`, fuera de alcance
hasta validar retención).

## 1. Objetivo y muestra

- **20 personas adultas**, 2–3 semanas, español e inglés.
- Pregunta de producto: **¿la gente vuelve sin que se lo pidas?**
- No es una beta pública: cuentas invitadas, soporte directo, sin prensa.

## 2. Condiciones previas

1. Fase 0–4 de v0.7 superadas (baseline, transparencia de IA, retracción por
   cuenta, crisis ES/EN).
2. Proveedor de IA de pago por uso elegido y verificado (P-03 cerrado para
   beta). **OpenCode Go no se usa para la beta**; su P-03 sigue abierto.
3. Revisión de términos/aviso de IA y de retención (P-10) antes de invitar.
4. Backups y restauración probados; logs sin contenido de conversaciones.
5. `TRIAL_ASK_ENABLED` decidido: por defecto `false`; si se activa, con
   `TRIAL_ASK_MAX_PER_SESSION=2` y throttle por IP configurado.

## 3. Preparación de la prueba sin cuenta (si se activa)

- Variable de entorno del backend: `TRIAL_ASK_ENABLED=true`,
  `TRIAL_ASK_MAX_PER_SESSION=2` (apagado por defecto).
- El endpoint `POST /api/trial/ask` responde solo con memoria global; no
  persiste la pregunta, no crea conversación ni recuerdo, no permite enseñar,
  no usa voz y limita por cookie opaca + IP.
- La UI muestra a Meli y un aviso claro de que para enseñar/recordar hace falta
  cuenta; al agotar las preguntas pide iniciar sesión.
- Métricas de la prueba: conversión a registro y coste/abuso; si aparece abuso,
  apagar el flag y no volver a activarlo sin análisis.
- La prueba no cambia la regla general «hablar exige cuenta» (§17 P-08).

## 4. Onboarding de participantes

- Invitación por email; cuenta con email verificado; confirmar adulto >18
  aunque la salud esté fuera (coherente con el marco del producto).
- Explicar: Meli es una IA, aprende de lo que le enseñáis, puede equivocarse,
  no es profesional; lo privado no se comparte; se puede borrar cuenta e
  historial.
- Pedir que **no introduzcan datos de salud ni de terceros** en la beta.
- Enlace a feedback breve al final de cada semana y canal de incidencias.

## 5. Métricas (sin PII nueva)

Usar timestamps de cuentas/conversaciones, `ai_invocations` y recuentos
agregados; nunca guardar IPs ni contenido en analítica.

- **Principal:** retorno espontáneo a D1 y D7 (días distintos con conversación
  sin recordatorio) y proporción de personas que vuelven ≥3 días distintos.
- **Secundarias:**
  - preguntas y enseñanzas por persona/sesión;
  - tasa de `unknown` y de respuestas con plantilla;
  - tiempo hasta primera enseñanza aceptada;
  - incidencias de moderación y de crisis (conteo, sin texto);
  - coste por persona/semana (tokens y latencia de `ai_invocations`);
  - feedback cualitativo: «¿por qué volviste / por qué no?».
- **Guardarraíl:** ninguna métrica de retención justifica activar salud ni
  ampliar alcance.

## 6. Criterios de salida

- Retención espontánea cualitativa y cuantitativa revisada con el promotor:
  - **Señal positiva:** mayoría de participantes vuelve sin recordatorio y
    enseña o pregunta de forma recurrente → preparar más núcleo/idiomas.
  - **Señal débil:** se itera el núcleo (onboarding, voz, memoria privada) y
    **no** se abre acompañamiento de salud.
- Registro de decisiones en `docs/implementation-decisions.md`.
- Cierre: exportar métricas agregadas, borrar cuentas de prueba si procede y
  documentar aprendizajes.

## 7. Qué no entra

- Salud, hábitos, medicación, citas, recordatorios o patrones agregados.
- Apps móviles nativas, VPS público abierto, pagos.
- Proveedores `:free` de OpenRouter para producción (ver decisión de proveedor).
