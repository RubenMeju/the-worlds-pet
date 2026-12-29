# Decisiones operativas de implementación — Fase 1

Fecha: 29 de diciembre de 2026. Estas notas registran decisiones confirmadas por el
promotor para arrancar la Fase 1. **No modifican** `PROJECT_SPEC.md`; si una decisión de
aquí contradijera el spec, prevalece el spec y debe corregirse esta nota.

> **Actualización v0.5 (dic. 2026):** el spec vigente es la **v0.5** (sustituye a la
> v0.4, que a su vez sustituyó el backend Node.js/Fastify/Drizzle por
> **Python + Django + DRF + Django ORM**). Las secciones siguientes describen la
> implementación histórica de la Fase 1 original (Fastify/Drizzle) y su parche de
> auditoría, y se conservan como registro histórico. La migración a Django **ya se ha
> ejecutado**: el estado resultante y las decisiones que lo fijan están en la sección
> «Reconstrucción Django de la Fase 1 — decisiones resueltas» al final de este documento
> y en el propio `PROJECT_SPEC.md`.

1. **Paquetes y runtime:** pnpm (con `packageManager: pnpm@12.31.0`, actualizado tras
   la auditoría I3) y Node.js 24, fijados en `.nvmrc` (`24`) y en `engines` del
   `package.json` raíz. Override acotado en `pnpm-workspace.yaml` para el `esbuild`
   transitivo de drizzle-kit (ver §Parche de auditoría).
2. **Docker en desarrollo:** `docker-compose.yml` levanta únicamente PostgreSQL.
   Frontend y backend corren en el host con hot-reload (`pnpm dev`).
   La configuración de producción en contenedores queda preparada en
   `docker-compose.prod.yml` + `apps/api/Dockerfile` + `apps/web/Dockerfile` +
   `Caddyfile`; el despliegue real es la Fase 7 (§15 del spec) y no se ha ejecutado.
   En este equipo el puerto 5432 estaba ocupado por otro proyecto, así que el puerto
   del host es configurable (`POSTGRES_PORT`, por defecto `5433`); en producción el
   puerto ni siquiera se publica.
3. **Semilla inicial provisional:** un único registro de mascota con nombre «Mascota»,
   los seis rasgos de personalidad a 50, energía 100, mood `neutral` y fecha de
   nacimiento = fecha de creación de la semilla. Valores **no definitivos**
   (spec §17 P-06). La semilla es idempotente (`pnpm db:seed`).
4. **Placeholder visual:** `apps/web/src/pet3d/PetViewport.tsx` muestra una
   representación mínima (formas CSS) sin invertir en el modelo 3D todavía.
   La separación estado ↔ representación de §11 se mantiene desde la Fase 1.

## Alcance exacto de la Fase 1 entregado

- Estructura del monorepo (§13 del spec), React/Vite/TS, Fastify, PostgreSQL + Drizzle
  con migraciones versionadas y el esquema inicial de §12 (sin lógica de memoria).
- Interfaz `AIProvider` (§10) con `MockAIProvider` determinista para pruebas y la
  estructura `OpenCodeGoProvider` seleccionada por `AI_PROVIDER`. Las llamadas reales
  a OpenCode Go son la Fase 2; en Fase 1 el adaptador valida configuración y falla
  claramente si se le invoca.
- i18n preparado (diccionarios ES/EN, sin librería i18n todavía; spec §17 P-11) y
  requisitos UTF-8/RTL reflejados en la estructura, sin traducir aún la interfaz a
  todos los idiomas objetivo de §7.
- Sin funcionalidades de fases posteriores: no hay enseñanza/preguntas, ni cuidado,
  ni personalidad evolutiva, ni cuentas, ni mascota 3D definitiva.

## Parche de auditoría de Fase 1 (dic. 2026)

Correcciones aplicadas: identidad singleton garantizada en BD con id fijo y semilla
transaccional/idempotente que repara la personalidad ausente (C1/I1); PostgreSQL de
desarrollo solo en `127.0.0.1` y sin contraseña por defecto, backend en loopback
salvo producción (`HOST`, I8/C2); pin de pnpm actualizado a 12.31.0 con
`pnpm audit` limpio, incluido un override acotado del `esbuild` transitivo de
drizzle-kit a `^0.28.2` (I3); pruebas de integración contra BD de test aislada
(`TEST_DATABASE_URL`, I4). Detalle en el informe entregado al promotor.

### Decisiones de diseño para la Fase 2 — I5 (procedencia de aportaciones)

- Se guardará el **texto original** de las aportaciones usadas para enseñar
  conocimiento a la mascota, como referencia auditable de los claims extraídos
  (relación vía `claim_sources` y, para alias, `source_contribution_id`).
- Cada aportación conserva idioma (BCP 47), fecha, tipo y estado de validación
  (campos ya previstos en `contributions`); el campo de texto se añadirá al esquema
  en la migración de la Fase 2, antes del primer endpoint de enseñanza.
- No se guardarán indiscriminadamente todas las conversaciones ni información
  personal innecesaria. La política concreta de retención se definirá **antes** de
  cualquier exposición pública. Todavía no hay pipeline de aprendizaje.

### Decisiones de diseño para la Fase 2 — I6 (normalización multilingüe)

- Las etiquetas BCP 47 se **canonicalizan antes de almacenarlas** (`Intl.Locale`):
  nada de `ES`/`es` o `zh-hans`/`zh-Hans` como valores distintos.
- El texto se normaliza en **Unicode NFC**; el término original se conserva siempre
  tal cual se escribió.
- De esa base se genera un término normalizado para búsqueda y deduplicación, con
  plegado de mayúsculas respetuoso con el idioma/script cuando corresponda.
- No se asume que las palabras se separan por espacios (chino/japonés), ni se aplica
  una normalización tan agresiva que fusione conceptos distintos (p. ej. borrar
  diacríticos con significado): las variantes se guardan como alias adicionales.
- La identidad de cada concepto sigue siendo independiente del idioma (§7 del spec).
  El sistema completo de alias/normalización es trabajo de la Fase 2, no de este parche.

### Hallazgos diferidos y fase asignada (sin cambios cosméticos ahora)

| Hallazgo | Fase |
|---|---|
| I2 URL de API en producción: build same-origin (`VITE_API_URL=""`), proxy de `/health` | 7 |
| I7 Cabeceras seguras, `bodyLimit` explícito y rate-limit antes de endpoints de escritura/públicos | 2 (límites) / 6–7 (público) |
| I9 Migraciones/semilla en el arranque prod, usuario de BD de aplicación, backups, codificación de credenciales en `DATABASE_URL` | 7 |
| M1 Índices en FKs de memoria | 2 |
| M2 `updated_at` automático antes de las primeras escrituras | 2 |
| M3 Checks de estados/tipos restantes | 2 |
| M4 Refinamiento «exactamente un objeto» en el esquema de propuesta IA | 2 |
| M5 Clave de proveedor no expuesta como propiedad pública (`OpenCodeGoProvider`) | 2 |
| M6 Validación Zod de respuestas y timeout en el cliente web | 2/5 |
| M7 Unificar versiones de TypeScript y `@types/node` con Node 24 | Higiene previa a 2 |
| M8 Imagen de API de producción sin dependencias de desarrollo | 7 |
| M9 `pnpm --filter @worldspet/api dev` en limpio necesita compilar antes shared/database | 2 (script/doc) |
| M10 Lint e CI | Antes de crecer el equipo / Fase 2 |

## Actualización de arquitectura v0.4 — Django (dic. 2026)

Cambio de backend decidido tras revisar las necesidades a largo plazo: una parte
importante del producto es gestión de conocimiento y memoria compartida, usuarios,
moderación, relaciones entre datos y herramientas administrativas. Para ese perfil
encaja mejor un framework completo de gestión que un micro-framework de API.

- **Elección:** Python + Django + Django REST Framework + Django ORM, con migraciones
  nativas de Django; servicios de dominio (aprendizaje, memoria, personalidad)
  separados de las vistas HTTP; frontend sin cambios (React + TypeScript + Vite).
- **Motivos:** el ORM/migraciones, la autenticación de usuarios, los permisos y el
  panel de administración integrados de Django cubren directamente la gestión
  administrativa y de moderación prevista; DRF da la capa REST con serializers y
  validación. No se introducen Celery ni Redis por ahora: solo cuando una tarea en
  segundo plano real lo justifique (spec §6.3, P-13).
- **Se mantiene:** PostgreSQL como almacén central (con la unicidad de la mascota
  garantizada también en BD, §12 del spec), la memoria independiente del idioma y su
  modelo lógico (§7/§12), la interfaz `AIProvider` desacoplada con mock para
  tests/desarrollo sin consumo, OpenCode Go como primer proveedor **previsto** (sujeto
  a verificar compatibilidad técnica y contractual antes de público, spec §10/P-03),
  Docker + Caddy + VPS propio, Git, i18n/UTF-8/RTL y la mascota 3D en el navegador.
- **Se sustituye:** Node.js + Fastify + Drizzle + Zod en el backend y el paquete
  compartido de tipos (`packages/shared`) como fuente única cross-language. Pasan a
  ser Python/Django/DRF/Django ORM; la validación de entrada son los serializers de
  DRF y la de salidas de IA, esquemas Python en la frontera del proveedor. TypeScript
  y pnpm quedan solo en la mitad frontend del repo.
- **Sigue pendiente de validación:** versión de Python/Django/DRF, empaquetado
  (`uv`/Poetry/pip-tools), servidor de producción (WSGI/ASGI) y runner de tests
  (spec P-01); topología Docker en desarrollo (P-02); compatibilidad y límites de
  OpenCode Go incluida la matriz por idioma (P-03/P-04); cómo se alinean los tipos
  del frontend con la API DRF y con qué se validan las salidas de IA en Python
  (P-14); y criterios para adoptar Celery + Redis (P-13).
- **Estado:** solo documentación. No se ha modificado código, migraciones, Docker ni
  la base de datos en este cambio; la migración del backend existente (Fastify/
  Drizzle) a Django requiere su propio plan aprobado —incluida la estrategia para el
  esquema y los datos actuales frente a las migraciones nativas de Django— antes de
  tocar código.

## Correcciones v0.5 (revisión arquitectónica, solo documentación)

El spec vigente es la **v0.5**. Cambios registrados sin tocar código ni configuración:

1. **Ambigüedad de alias (§7/§12 del spec):** unicidad por
   `(concept_id, language, normalized_term)` e índice de búsqueda **no único**
   `(language, normalized_term)`. Un mismo término en un idioma puede apuntar a varios
   conceptos; ante varios candidatos se desambigua por contexto o se pide aclaración,
   sin fusionar conceptos ni elegir uno arbitrario.
2. **Mascota única (§12):** PK no autoincremental con identidad fija (= 1) y check
   `id = 1` garantizado por PostgreSQL, `personality` uno-a-uno, y consultas siempre
   por esa identidad (nada de «primera fila»). La restricción **impide** duplicados;
   la inicialización (migración/semilla transaccional e idempotente, sin sobrescribir
   estado existente) es lo que **crea** la única fila.
3. **Aportaciones (§7/§8/§12/§14):** el texto original se conserva en las aportaciones
   utilizadas para enseñar (campo `original_text`), con idioma, fecha, tipo y estado de
   moderación, vinculado vía `claim_sources`/`source_contribution_id` a lo originado.
   Preguntas/conversaciones: ni todas ni indefinidamente; sin PII innecesaria.
   Plazos de retención: antes de producción pública (P-10).
4. **Identidad de conceptos (§7/§8/§10/§12):** la IA propone etiquetas, relaciones y
   alias, nunca ids persistentes. El backend resuelve coincidencias/duplicados/
   ambigüedades y crea o reutiliza el `id` y el `canonical_key` estable (único e
   inmutable, bajo su control).
5. **Configuración Django (§14):** sin `NODE_ENV`. Variables documentadas:
   `DJANGO_SECRET_KEY`, `DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DATABASE_URL`,
   `WEB_ORIGIN`, `DJANGO_CSRF_TRUSTED_ORIGINS` cuando se usen cookies/sesiones tras
   proxy HTTPS, y las del proveedor de IA. Sin credenciales funcionales en
   `.env.example` (esto se aplicará al tocar la configuración en la migración a Django;
   en esta tarea documental no se ha modificado ningún archivo de configuración).

## Reconstrucción Django de la Fase 1 — decisiones resueltas (dic. 2026)

Ejecutada la migración autorizada (stack Fastify/Drizzle eliminado; `PROJECT_SPEC.md`
v0.5 intacto). Decisiones de implementación que quedan resueltas:

- **P-01 resuelto:** Python **3.13** (fijado con `uv`, `.python-version`), Django
  **5.2.20** (LTS), DRF 3.18.3, `psycopg` 3.3.11 (v3 binario), `uv` como gestor
  (`apps/api/pyproject.toml` + `uv.lock`, `package=false`), Gunicorn 27 como servidor
  de producción en la imagen Docker, y **pytest + pytest-django** como runner.
- **P-02 resuelto:** en desarrollo solo PostgreSQL va en Docker (loopback
  `127.0.0.1:${POSTGRES_PORT}`); Django (`runserver 127.0.0.1:8001`) y Vite corren
  en el host, también solo en loopback.
- **P-14 resuelto (base):** OpenAPI servido por `drf-spectacular` en `/api/schema/`;
  el frontend mantiene tipos manuales alineados con los serializers y tiene el
  script `generate:api` (`openapi-typescript`) preparado, sin generations commiteadas
  todavía. Las salidas de IA se validan con Pydantic en la frontera del proveedor.
- **P-13:** sin Celery ni Redis (no hay tarea en segundo plano que lo justifique;
  reevaluar en Fase 8 con métricas).
- **Base de datos:** backup completo verificado por restauración en una BD scratch
  antes de limpiar; esquema `public` de la BD del proyecto reconstruido solo con
  migraciones Django (`worldpet.0001_initial` + las de `auth`/`contenttypes`),
  sin tablas legacy ni journal de Drizzle. Semilla Django (`manage.py seed_pet`)
  transaccional e idempotente.
- **P-03/P-04:** sin cambios (la verificación de OpenCode Go y sus modelos es la
  Fase 2; en esta reconstrucción el adaptador es estructura y el mock es el
  proveedor por defecto).
