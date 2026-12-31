# Historial de cambios de `PROJECT_SPEC.md`

Este documento conserva las notas de versión que antes vivían dentro de
`PROJECT_SPEC.md`. El spec vigente contiene solo requisitos normativos; el estado de
implementación vive en `docs/implementation-decisions.md` y `README.md`, y la visión
futura de acompañamiento de salud en `docs/architecture/companion-health.md`.

## v0.7 — 31 de diciembre de 2026 (núcleo reordenado)

- Se separa el acompañamiento de salud/hábitos/tratamientos a
  `docs/architecture/companion-health.md` como línea futura, fuera del lanzamiento y de
  la beta cerrada.
- Se añade el principio de **transparencia de IA** (§3.15/§14): Meli es una inteligencia
  artificial, no una persona ni un profesional, y debe indicarlo de forma clara desde el
  primer uso.
- Se corrige la contradicción entre el presupuesto de llamadas (§10.1) y la resolución
  de concepto sin alias (§7): se permite una excepción acotada y medida de dos llamadas
  (resolución + generación) con caché de alias, manteniendo la regla normal de una.
- Se corrigen referencias de fase obsoletas y numeración duplicada de §18; las notas de
  versión se mueven a este changelog.
- Sin cambios en identidad única, principios de memoria, arquitectura
  Django/DRF/PostgreSQL/React ni en el proveedor OpenCode Go.

## v0.6 — 30 de diciembre de 2026 (visión de producto vivo)

La criatura conversa con la comunidad por **chat o voz** con un único campo de
conversación —sin separar «enseñar» y «preguntar»: el backend interpreta la intención
(§6.1/§8)—; la **voz es autogestionada** (STT/TTS locales en infraestructura propia,
audio efímero nunca almacenado, sin APIs de voz en la nube, §4/§10/§14); existe una
**memoria privada por usuario** además de la memoria colectiva mundial, con ámbito
decidido por el backend y borrado/transparencia para el dueño (§3/§7/§12/§14); la
mascota puede **preguntar por iniciativa propia** cuando detecta un hueco claro de
conocimiento (iniciativa intermedia, con topes y preferencia por usuario, §8/§9); la
representación definitiva es **Pip V4** como única criatura y su **boca se mueve al
hablar**, con un director de animación por capas (§11); el desarrollo y las pruebas se
hacen en local y la puerta hacia el VPS se aplaza a que el producto esté terminado
(§15/§17 P-12). Se añaden dos principios en §3; no cambia la arquitectura
Django/DRF/PostgreSQL/React del §4.

## v0.5 — revisión arquitectónica, sin cambios funcionales

Los alias dejan de ser únicos por término para admitir ambigüedad (§7/§12); la
identidad de la mascota única queda fijada por restricción de BD con inicialización
transaccional (§12); las aportaciones de enseñanza conservan su texto original
vinculado al conocimiento (§7/§8/§12/§14); la identidad de los conceptos la asigna solo
el backend (§7/§8/§10/§12); y la configuración del backend se expresa en variables
propias de Django, sin `NODE_ENV` (§14). La arquitectura Django de la v0.4 no cambia.

## v0.4

El backend pasa de Node.js + Fastify + Drizzle a **Python + Django + Django REST
Framework + Django ORM** (§4–§6, §12, §13, §15), porque el proyecto necesita madurez
en gestión de conocimiento, usuarios, moderación, relaciones entre datos y herramientas
administrativas. Se mantienen intactos la visión, los principios (§3), la memoria
mundial (§7), el aprendizaje (§8), la personalidad (§9), el `AIProvider` con OpenCode Go
como primer proveedor previsto (§10), la mascota 3D (§11) y el multilingüismo
(§7/§14). La implementación que ya existe en el repositorio es anterior a esta decisión
(Fase 1 con Fastify/Drizzle) y deberá migrarse en una tarea separada y aprobada.

## Nota histórica sobre acompañamiento de salud (v0.7 inicial, movida a anexo)

La primera redacción v0.7 de este spec (31 dic 2026) incluía en el mismo documento un
sistema completo de acompañamiento de salud, tratamientos y adicciones. Tras la
revisión de producto se decidió separarlo para no diluir el lanzamiento comunitario ni
mezclar requisitos de alto riesgo con el núcleo. Todo ese contenido se conserva,
ampliado y ordenado, en `docs/architecture/companion-health.md`; no forma parte del
lanzamiento ni de la beta cerrada.
