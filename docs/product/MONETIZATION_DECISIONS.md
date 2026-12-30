# Registro de decisiones de monetización

Decisiones cortas y fechadas. El detalle normativo vive en
[`MONETIZATION_SPEC.md`](./MONETIZATION_SPEC.md); si hay conflicto, manda
`PROJECT_SPEC.md`.

| Fecha | ID | Decisión | Motivo |
|---|---|---|---|
| 2026-12-30 | MD-01 | Modelo mínimo: **Gratuito + Mecenas + Amigo**. | Tres niveles bastan para validar disposición a pagar sin complejidad de créditos/BYOK. |
| 2026-12-30 | MD-02 | La memoria colectiva y el diario público son **siempre gratuitos**. | Principio de una sola mascota sin propietarios; el diario es además el gancho de vuelta y descubrimiento. |
| 2026-12-30 | MD-03 | Pagar **nunca** da influencia sobre hechos, moderación o personalidad; una cuenta es una fuente. | Evita que el dinero compre verdad y que las enseñanzas de una misma cuenta se autorrefuercen. |
| 2026-12-30 | MD-04 | Mecenas es donación/reconocimiento, **sin derechos extra de IA**. | Separa financiar el bien común de comprar capacidad de consumo. |
| 2026-12-30 | MD-05 | Amigo vende capacidad (cuota IA/voz, modelos verificados, memoria ampliada), no conocimiento. | Es lo único escalable sin romper MD-02. |
| 2026-12-30 | MD-06 | F0 es solo especificación + vista informativa `/support`; Mecenas y Amigo como badges «Próximamente», sin botón de compra falso. | Permite revisar mensaje y diseño sin checkout, backend de facturación ni promesas comerciales. |
| 2026-12-30 | MD-07 | Precio y cuota de Amigo **pendientes de medición** (P-18). | Hoy el coste por usuario no está medido con proveedor público; fijar precio sería inventar el margen. |
| 2026-12-30 | MD-08 | Créditos, BYOK, Aula/instituciones y API quedan **fuera** hasta fases con demanda y puerta propia. | Reducen superficie de fraude, seguridad de secretos y soporte mientras el producto se valida. |
| 2026-12-30 | MD-09 | Sin publicidad comportamental ni tracking de menores. | Coherente con §14 del spec (aptitud para menores) y con la confianza del proyecto. |
| 2026-12-30 | MD-10 | Ningún cobro real hasta cerrar P-03/P-09/P-10, revisión legal y puerta pre-VPS. | Un checkout abierto antes que moderación/proveedor crearía riesgo legal y de menores. |
| 2026-12-30 | MD-11 | Secuencia obligatoria: **financiación → beta cerrada → coste medido → lanzamiento gradual** (`FUNDING_AND_LAUNCH_PLAN.md`). | El coste se mide dentro de la beta; sin esa puerta no se fijan precios ni se abre el público. |
| 2026-12-30 | MD-12 | No hay beta externa sin fondo para ≥ 3 meses de beta cerrada con colchón (10–20 %). | El gratuito cuesta IA/servidor/correo aunque no se reentrene ningún modelo; lanzar sin fondo convierte el éxito en deuda. |
| 2026-12-30 | MD-13 | El plan gratuito es **limitado por diseño**: núcleo 0 IA siempre disponible + cupo pequeño de IA degradable. | «Gratuito» describe el precio para el usuario, no el coste para el proyecto. |
| 2026-12-30 | MD-14 | Amigo no se vende en preventa: solo con servicio estable, coste medido y legal cerrado. | Vender una suscripción sin servicio crea obligaciones de consumo imposibles de cumplir. |
| 2026-12-30 | MD-15 | Nunca deuda ni ahorros personales para IA/infraestructura; reglas de parada escritas en el plan. | Si el proyecto exige dinero personal, se detiene el gasto y se vuelve a local. |

## Decisiones descartadas por ahora

- **BYOK como modelo principal:** fricción alta para usuarios normales,
  custodia de secretos y soporte desproporcionados. Reevaluar en M5 para
  usuarios avanzados/instituciones.
- **Créditos desde el lanzamiento:** saldo, caducidad y consumo discutido
  añaden contabilidad antes de saber si la suscripción basta.
- **Cobrar por consultar lo aprendido:** rompe MD-02 y el bucle de retorno.
- **Planes ilimitados:** incompatibles con coste por turno y voz en CPU.
