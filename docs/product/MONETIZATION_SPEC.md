# Especificación de monetización — THE WORLD'S PET

**Versión:** v0.2 (borrador confirmado para la Fase F0)
**Fecha:** 30 de diciembre de 2026
**Norma rectora:** `PROJECT_SPEC.md` v0.6. Si este documento y el spec se
contradicen, prevalece el spec y este documento se corrige.
**Estado:** especificación y vista informativa. **No hay cobro real.**

## 1. Propósito

Definir cómo se sostiene económicamente LA MASCOTA DEL MUNDO sin romper sus
principios: una sola mascota, memoria colectiva sin propietarios, honestidad
epistémica y aptitud para público general, incluidos menores
(`PROJECT_SPEC.md §3`, §14).

La monetización vende **capacidad, comodidad y apoyo**, nunca verdad,
influencia ni acceso a lo que Meli ya ha aprendido para todas las personas.

## 2. Alcance de la Fase F0

F0 comprende únicamente:

1. Este documento, `MONETIZATION_DECISIONS.md` y
   [`FUNDING_AND_LAUNCH_PLAN.md`](./FUNDING_AND_LAUNCH_PLAN.md).
2. Una vista informativa `/support` en el frontend.
3. Mecenas y Amigo presentados como «Próximamente», sin botón de compra falso.
4. Ninguna llamada a pasarela de pago, ninguna suscripción real y ningún
   cambio de backend, base de datos ni OpenAPI.

Queda fuera de F0, expresamente:

- Checkout, tarjetas, suscripciones, créditos o reembolsos reales.
- BYOK (trae tu propia API key).
- Planes para instituciones/aulas y API comercial.
- Publicidad comportamental.
- Precios definitivos presentados como oferta.

## 3. Principios no negociables

1. **La memoria colectiva es gratuita.** Leer lo que Meli sabe, su diario
   público y lo aprendido por la comunidad no se vende.
2. **Pagar no compra influencia.** Ningún plan da más peso a una enseñanza,
   cambia la moderación, altera la personalidad global ni permite imponer
   hechos. Una cuenta es una fuente; varias aportaciones de la misma cuenta
   no refuerzan el mismo claim (§7/§8 del spec).
3. **La privacidad no se vende.** Consultar, corregir, exportar lo que el
   derecho aplicable exija y borrar los datos privados no depende del plan.
4. **Sin planes ilimitados.** Toda capacidad de IA o voz tiene presupuesto,
   porque cada turno con proveedor tiene coste aunque Meli aprenda en BD y
   no se reentrene ningún modelo (§3.3, §10.1).
5. **Degradación antes que pérdida.** Al agotar cuota, Meli responde con
   plantillas/acciones de 0 IA cuando sea posible; no se borran datos ni se
   pierde la conversación por falta de saldo.
6. **Transparencia.** Los límites deben ser visibles antes de agotarlos. Nada
   de patrones oscuros, letra pequeña ni precios presentados como definitivos
   antes de medir costes.
7. **Seguridad y menores primero.** Sin pagos ni BYOK para cuentas de
   menores; la moderación prevalece sobre la conversión (§14, P-09).
8. **Sin publicidad dirigida.** No se monetiza la atención de menores con
   tracking publicitario.
9. **Sostenibilidad antes que lanzamiento.** El nivel gratuito tiene coste
   real (IA, voz, servidor, correo, backups) y debe financiarse antes de
   abrirse: primero financiación, después beta cerrada con cupos, y solo con
   el coste medido se decide el lanzamiento (ver
   `FUNDING_AND_LAUNCH_PLAN.md`). Nunca se financia con deuda ni ahorros
   personales.

## 4. Planes iniciales

### 4.1. Gratuito

Para descubrir a Meli y participar en su vida colectiva:

- Ver el estado de Meli, su diario público y la memoria colectiva.
- Cuidarla (alimentar, acariciar, jugar): acciones de 0 IA.
- Conversar con una **cuota gratuita limitada** de turnos con IA (pequeña,
  visible y degradable a plantillas/0 IA al agotarla). El objetivo es que el
  gratuito sea barato por diseño, no ilimitado.
- Enseñar con límites antiabuso y verificación de correo, como ya exige el
  producto.
- Memoria privada básica y borrado siempre disponibles.

### 4.2. Mecenas (donación voluntaria)

Apoyo económico sin derechos adicionales de IA:

- Reconocimiento público/opt-in como mecenas.
- Insignia o mención cosmética.
- Posibles regalos globales para Meli (objetos, celebraciones) financiados
  colectivamente; el objeto lo disfruta toda la comunidad porque hay una
  sola mascota.
- Informe transparente de costes cuando exista.

Mecenas **no** compra turnos, influencia ni ventajas de moderación. Su
función es financiar el bien común: servidor, proveedor de IA, correo y
backups.

### 4.3. Amigo (suscripción futura)

Suscripción de capacidad y relación, todavía sin precio ni fecha:

- Mayor cuota mensual de conversación con IA.
- Mayor cuota de voz autogestionada (STT/TTS locales, limitados por CPU).
- Modelos de conversación mejores o más rápidos, dentro de un catálogo
  verificado por operación e idioma; la extracción para memoria colectiva
  sigue usando el modelo validado por el backend.
- Historial y memoria privada ampliados.
- Prioridad razonable cuando haya cola, sin desplazar la seguridad.

En F0 solo se presenta como «Próximamente». Su precio y cuotas se fijarán
tras medir el coste real por usuario (ver §7).

## 5. Tabla de derechos (F0)

| Capacidad | Gratuito | Mecenas | Amigo (futuro) |
|---|---|---|---|
| Memoria colectiva y diario público | Sí | Sí | Sí |
| Cuidados (0 IA) | Sí | Sí | Sí |
| Conversación con IA | Cuota incluida | Cuota gratuita | Cuota ampliada |
| Enseñar a la memoria colectiva | Sí, con límites antiabuso | Igual que gratuito | Igual; el pago no da peso extra |
| Voz | Cuota básica futura | Cuota gratuita | Cuota ampliada futura |
| Memoria privada y borrado | Sí | Sí | Ampliada, sin cobrar derechos básicos |
| Influencia en hechos/moderación/personalidad | Nunca | Nunca | Nunca |

Ninguna celda de esta tabla autoriza hoy un cobro: es la especificación de
producto a confirmar antes de implementar pagos.

## 6. Especificación de la vista `/support`

- Ruta estable: `/support`; título localizado «Apoyar a Meli» / «Support Meli».
- Secciones: cabecera, hero breve «¿Qué estás apoyando?» (qué es Meli, su
  memoria colectiva y los costes que cubre el apoyo, con su avatar), regla de
  memoria gratuita, aviso visible de que aún no se aceptan pagos, tres
  tarjetas (Gratuito/Mecenas/Amigo), «Qué nunca se vende» y preguntas
  frecuentes con preguntas reales.
- Botón Gratuito funcional: a la home si hay sesión; a registro si no.
- Mecenas y Amigo: badge «Próximamente» sin botón de compra; el aviso de
  pagos no aceptados va encima de las tarjetas, cerca de los badges.
- Contraste: los paneles de esta vista son casi opacos sobre el fondo
  nocturno; el texto principal no debe depender de la Tierra translúcida
  ni de animaciones para ser legible (WCAG: contraste ≥ 4.5:1 en texto).
- Sin `fetch` a endpoints de pago ni recogida de datos de tarjeta.
- Textos solo en ES/EN con paridad de claves; el resto de idiomas objetivo
  llega en oleadas i18n posteriores (§14/P-11).
- Feature flag `VITE_MONETIZATION_VIEW_ENABLED`:
  - `true`: vista visible también en producción.
  - `false`: vista oculta y `/support` vuelve a la home.
  - Sin definir: visible en desarrollo (`import.meta.env.DEV`), oculta en
    producción hasta activar pagos o revisarla para publicación.

## 7. Medición previa a fijar precios

El coste se mide **dentro de la beta cerrada** (F2 del plan de financiación),
no antes en abstracto ni después del lanzamiento. Antes de publicar precio o
cuota de Amigo hay que medir, con `ai_invocations` y el presupuesto por
turno (§10.1):

- Coste por turno, por enseñanza aceptada y por usuario activo/mes.
- Coste por idioma y modelo; las escrituras no latinas no cuestan lo mismo.
- Porcentaje de turnos con 0 llamadas IA.
- Coste desconocido (`unknown`): un proveedor sin coste medido no puede
  sostener un plan de pago. OpenCode Go/P-03 sigue siendo solo prototipo
  local hasta verificar condiciones para público.
- Capacidad real de voz en CPU: minutos simultáneos y latencia del sidecar.

Solo entonces se fijan precio, cuota y margen con datos, y se registran como
nueva versión de esta especificación. Si el coste medido no sostiene ni la
cuota gratuita reducida, el lanzamiento se aplaza o se mantiene la beta por
invitación; **Amigo no se vende en preventa**.

## 8. Puertas antes de cobrar de verdad

Ninguna suscripción o donación real se abre hasta cerrar, como mínimo:

1. **P-03:** proveedor de IA público verificado (coste, retención, menores).
2. **P-09:** moderación completa y cola de revisión/retirada.
3. **P-10:** retención, textos de privacidad y procedimientos de borrado.
4. **Legal:** identidad del titular, términos de aportación, consumo,
   reembolsos, impuestos/IVA y proveedor de pago (checkout alojado o
   Merchant of Record). Nunca almacenar tarjetas.
5. **Técnica:** reserva de cuota antes de la llamada IA, liquidación
   posterior idempotente, webhooks firmados y conciliación.
6. **Puerta pre-VPS** del spec (§15 Fase 7) para cualquier exposición pública.
7. **Puerta de financiación** (`FUNDING_AND_LAUNCH_PLAN.md`): fondo para ≥ 3
   meses de beta cerrada con colchón, tope global de gasto con interruptor de
   emergencia y cupos por cuenta implementados y probados. Sin fondo no se
   abre beta externa, aunque el resto esté listo.

## 9. Fases siguientes (fuera de F0)

| Fase | Contenido | Puerta de salida |
|---|---|---|
| F1 | Financiación inicial (mecenas/patrocinios/ayudas) | Fondo ≥ 3 meses de beta + colchón, o se permanece en local |
| F2 | Beta cerrada por invitación con cupos y tope global | Retorno de usuarios y coste por usuario acotado y medido |
| F3 | Coste medido: precios, cuotas y decisión de lanzamiento | Presupuesto y precio fundamentados en datos de F2 |
| M1 | Medición de costes y presupuesto previo por cuenta | Coste por usuario conocido; sin `unknown` en el carril de pago |
| M2 | Cuotas del plan gratuito y degradación elegante | Sin doble gasto ni pérdida de datos al agotar cuota |
| M3 | Revisión legal y elección de proveedor de pago | Checklist legal/técnico firmado |
| M4 | Mecenas y Amigo reales (checkout alojado) | Compra/cancelación/idempotencia probadas en sandbox |
| M5 | Solo con demanda: créditos, BYOK o instituciones | Spec propia, auditoría de seguridad y margen positivo |

BYOK, créditos, Aula y API comercial no se implementan en F0 ni en M4 sin
especificación y puerta propias.

## 10. Criterios de aceptación de F0

- [ ] Este documento y el registro de decisiones existen y no contradicen
      `PROJECT_SPEC.md`.
- [ ] `/support` existe, es responsive y está localizada ES/EN.
- [ ] Gratuito, Mecenas y Amigo se distinguen sin prometer pago disponible.
- [ ] No hay checkout ni `fetch` de pago; Mecenas y Amigo son badges, no compra.
- [ ] La vista se puede ocultar en producción con el feature flag.
- [ ] Sin cambios de backend, BD ni OpenAPI.
- [ ] `pnpm typecheck`, pruebas del frontend y build en verde.

## 11. Decisiones abiertas

- **P-18 (nueva):** precio y cuota de Amigo tras la medición M1.
- **P-19 (nueva):** proveedor de pago y forma fiscal (Merchant of Record o
  pasarela con gestión de IVA) tras revisión legal.
- **P-20 (nueva):** si los mecenas aparecen públicamente y con qué texto de
  consentimiento; nunca con datos de pago.
- **P-21 (nueva):** importe objetivo de la primera ronda (3 meses de beta)
  tras rellenar el presupuesto de `FUNDING_AND_LAUNCH_PLAN.md`.
- **P-22 (nueva):** plataforma de donaciones y figura fiscal del promotor
  tras la consulta administrativa previa.
- Siguen abiertos P-03, P-09 y P-10 del spec; condicionan cualquier cobro.
