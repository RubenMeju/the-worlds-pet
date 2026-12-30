# Plan de financiación y lanzamiento — THE WORLD'S PET

**Versión:** v0.1
**Fecha:** 30 de diciembre de 2026
**Relación:** desarrolla la sostenibilidad de
[`MONETIZATION_SPEC.md`](./MONETIZATION_SPEC.md). Si hay conflicto, manda
`PROJECT_SPEC.md`.

## 1. Principio rector

> **Financiación → beta cerrada → coste medido → lanzamiento gradual.**

El coste se mide *dentro* de la beta cerrada; esa medición es la puerta que
decide cuotas, precios y si se puede abrir el servicio. El nivel gratuito
**no es gratis para el proyecto**: cada turno con IA, la voz, el servidor, el
correo y las copias de seguridad tienen coste aunque Meli aprenda en
PostgreSQL y no se reentrene ningún modelo (`PROJECT_SPEC.md §3.3`, §10.1).

Regla de oro: **ningún gasto de infraestructura o IA se financia con deuda ni
con ahorros personales.** Si no hay fondo, el proyecto permanece en local.

## 2. Fase F0 — Preparación sin coste

**Objetivo:** tener algo demostrable y un presupuesto antes de pedir dinero.

- Trabajo local con `AI_PROVIDER=mock`; gasto real de IA solo en pruebas
  mínimas ya autorizadas.
- Demo de 60–90 segundos: enseñar algo a Meli → recargar → preguntar →
  responde desde memoria.
- Presupuesto de arranque en tres escenarios (10–30, 100 y 500 usuarios):

  | Concepto | Mensual estimado | Notas |
  |---|---|---|
  | Servidor/VPS | _(rellenar)_ | Incluye margen para voz local en CPU |
  | Dominio y correo (SMTP) | _(rellenar)_ | Verificación y recuperación de cuentas |
  | Backups y monitorización | _(rellenar)_ | Restauración probada antes de público |
  | Proveedor de IA | _(rellenar)_ | Por turno; hoy `unknown` con Go (P-03) |
  | Moderación/soporte | _(rellenar)_ | Tiempo propio o servicios |
  | Colchón (10–20 %) | _(calcular)_ | Sobre el subtotal |
  | **Total 3 meses de beta** | _(calcular)_ | Objetivo mínimo de financiación |

- Dossier breve: problema, diferenciación, estado real (prototipo local, no
  beta pública), qué financiaría exactamente y qué no se promete.
- Revisión administrativa previa: cómo afectan donaciones/patrocinios/
  suscripciones a la situación personal y fiscal del promotor, y qué figura
  (alta, asociación u otra) corresponde. **No abrir cobros antes de esto.**

**Puerta F0:** presupuesto, demo, dossier y revisión administrativa inicial
documentados. Sin fondo, se continúa en F0 sin gastar.

## 3. Fase F1 — Financiación inicial

**Objetivo:** cubrir una beta cerrada de 3 meses, no «lanzar todo».

La petición debe ser concreta y transparente, por ejemplo: «cubrir 3 meses de
servidor, IA con cupo cerrado y revisión legal para una beta de 20–30
personas», publicando el presupuesto de F0.

Vías, por orden de prioridad:

1. **Donaciones de mecenas** (Ko-fi, Patreon, GitHub Sponsors u otra):
   reconocimiento y regalos globales, sin derechos extra ni influencia.
   Elegir plataforma tras revisar comisiones, fiscalidad y condiciones.
2. **Patrocinadores locales:** escuelas de idiomas, bibliotecas, asociaciones
   culturales, universidades. Visibilidad como patrocinador de la beta; nunca
   control sobre memoria o moderación.
3. **Ayudas, premios y programas de emprendimiento** (locales, autonómicos,
   universitarios o fundaciones): enfoque educativo, multilingüismo y cultura
   digital. Revisar antes si exigen licencia open source; este proyecto es
   source-available.
4. **Créditos de proveedor o apoyo en especie** (IA, alojamiento, diseño,
   asesoría): verificar condiciones, retención de datos y uso previsto. Nunca
   depender de que se concedan.
5. **BYOK en beta técnica cerrada** (solo si hace falta): usuarios avanzados
   con invitación pagan sus tokens. No es financiación del servidor y requiere
   spec propia de seguridad (cifrado, proveedores aprobados, límites, sin
   menores). No sustituye a las vías anteriores.

**Puerta F1:** fondo que cubre ≥ 3 meses de beta cerrada + colchón, o se
permanece en F0. No se abre nada externo por debajo de ese mínimo.

## 4. Fase F2 — Beta cerrada

**Objetivo:** validar retorno de usuarios y medir el coste real sin quemar el
fondo.

### Diseño de la beta

- Solo por invitación/lista de espera; 10–30 personas al principio.
- Texto primero; voz desactivada o muy limitada.
- Cuenta con correo verificado.
- **Cupo gratuito limitado** de IA por cuenta/día; el núcleo 0 IA sigue
  disponible siempre: cuidados, saludos, autoconocimiento, diario, plantillas
  y «no lo sé, ¿me lo enseñas?».
- Respuestas directas sin IA para preguntas simples ya conocidas, cuando el
  backend pueda garantizarlas sin llamar al proveedor.

### Controles obligatorios antes de invitar a nadie externo

1. Tope global de gasto diario/mensual con interruptor de emergencia: al
   alcanzarlo, Meli degrada a plantillas/memoria y deja de llamar a la IA.
2. Tope por cuenta y por operación.
3. Reserva de cuota antes de la llamada y liquidación posterior idempotente
   (apoyándose en `MessageOperation` e `ai_invocations`).
4. Consumo visible para el usuario y registro con cuenta, operación, idioma,
   modelo y resultado.
5. Sin proveedor público autorizado (P-03) no hay beta externa con IA real.

### Métricas de la beta

- Coste por usuario activo/mes, por turno IA y por enseñanza aceptada.
- Coste por idioma/modelo y porcentaje de turnos con 0 IA.
- Retención D1/D7/D30 y usuarios que vuelven a enseñar o preguntar.
- Usuarios que agotan cupo y abandonan.
- Calidad: errores, «no lo sé» frustrantes, disputas y quejas.
- Latencia/errores del proveedor; uso de voz si se activa.

**Puerta F2:** hay retorno tras días, el coste medio por usuario está acotado
y se conoce la parte fija/variable del gasto.

## 5. Fase F3 — Coste medido y decisiones comerciales

**Objetivo:** convertir la beta en números que permitan decidir.

Con los datos de F2 se fijan, y se registran como nueva versión de la spec:

- Coste fijo mensual y coste variable por usuario activo.
- Cuota gratuita máxima sostenible.
- Precio y cuota de Amigo (P-18) y cupo de voz incluido.
- Proveedor de IA público y su coste por turno/idioma.
- Margen bruto objetivo tras IA, servidor, comisiones de pago y soporte.

**Regla:** si el coste medido no sostiene el gratuito ni con cupo reducido,
no se abre el gratuito amplio; se mantiene invitación o se retrasa el
lanzamiento. **Amigo no se vende en preventa**: solo con servicio estable,
coste conocido y revisión legal cerrada.

**Puerta F3:** presupuesto actualizado, precio tentativo fundamentado en
datos y decisión explícita de lanzar, aplazar o reducir alcance.

## 6. Fase F4 — Lanzamiento gradual

1. **Beta ampliada:** 50–100 invitaciones, mismos topes.
2. **Mecenas/donaciones** con informe transparente de costes (tras F1 legal).
3. **Amigo** solo si se cumplen P-03/P-09/P-10, revisión legal/fiscal,
   checkout alojado y soporte de cancelaciones/reembolsos (fase M4 de la
   spec). Si no está listo, Amigo permanece «Próximamente».
4. **Apertura pública del gratuito**, siempre con cupo, correo verificado,
   topes antiabuso y tope global de gasto.

## 7. Reglas de parada (stop rules)

- Sin fondo para 3 meses de beta → no hay beta externa.
- Gasto IA sobre el tope mensual → se apaga la IA; Meli sigue con memoria y
  plantillas.
- Coste por usuario inviable tras cupos/modelo barato → no se amplía el
  gratuito.
- Sin proveedor público autorizado → no hay lanzamiento público.
- Sin revisión legal/fiscal → no se aceptan pagos ni donaciones recurrentes.
- Si el proyecto exige dinero personal → se detiene el gasto de
  infraestructura y se vuelve a local.
- Nunca deuda ni ahorros personales para sostener IA.

## 8. Primeros pasos concretos

1. Rellenar la tabla de presupuesto F0 con proveedores reales.
2. Grabar la demo de 60–90 segundos.
3. Consultar la situación administrativa/fiscal antes de abrir donaciones.
4. Preparar la campaña de mecenas con objetivo transparente (3 meses de beta).
5. Contactar 3–5 patrocinadores/ayudas locales.
6. Al pasar a ejecución técnica: primero tope global de gasto y medición por
   cuenta; después invitaciones.
7. Invitar a las primeras 10–30 personas solo tras cumplir la puerta F1.

## 9. Decisiones abiertas

- **P-21 (nueva):** importe objetivo de la primera ronda (3 meses de beta)
  tras rellenar el presupuesto F0.
- **P-22 (nueva):** plataforma de donaciones y figura fiscal del promotor
  tras la consulta administrativa.
- Siguen abiertos P-03, P-09, P-10, P-18 y P-19; condicionan F2–F4.
