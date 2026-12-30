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

## Sprint 1 de Fase 2 — fundamentos del cerebro y la identidad (29 dic. 2026)

Ejecutado según `docs/ROADMAP_PHASE_2.md` §7. Sin endpoints nuevos, sin
frontend, sin `PROJECT_SPEC.md` tocado. Detalle en
`docs/architecture/ai-provider.md` y `docs/architecture/personality.md`.

- **OpenCode Go: APTO SOLO PARA EXPERIMENTACIÓN.** Documentación oficial
  (29-12-2026): Go está diseñado para coding agents (tráfico de agente de
  código, user-agent propio, header de sesión); decisión/embeddings sí
  admiten cualquier cliente. Su uso para atender público **no** se presume
  compatible: P-03 sigue abierto y exige verificación expresa. Se preparó
  además el carril `openai-compatible` (API oficial programática) tras la
  misma interfaz, para producción pública si el spike descarta Go.
- **AUD-06 cerrado:** checks en PostgreSQL para `claim_type`/`status`
  (`knowledge_claims`), `origin` (`concept_aliases`),
  `validation_status` (`concepts`), rangos de `confidence` 0–1 en las tres
  tablas, `source_count >= 0` y `cost_kind`/coste no negativo en
  `ai_invocations`. Los vocabularios abiertos por diseño (`actor_type`,
  `contribution_type`, `status` de contribución, `kind` de memoria) quedan
  deliberadamente sin check hasta que tengan catálogo cerrado.
- **AUD-09 cerrado (con regla):** check BD — `contribution_type='teaching'`
  exige `original_text` no nulo y no vacío. No hay datos históricos en
  riesgo: verificado `contributions = 0` antes de migrar (la enseñanza nunca
  ha existido). Diseño asociado: las aportaciones rechazadas en la
  pre-moderación no se persisten como fila (sin texto que conservar).
- **AUD-03 cerrado:** la BD de tests se deriva de `DATABASE_URL`
  (`<nombre>_test`) en lugar del nombre fijo `worlds_pet_test`.
- **AUD-02, AUD-05, AUD-07 siguen abiertos**, con fase asignada en el
  roadmap: AUD-02 → Fase H (antes de exposición pública), AUD-05 y AUD-07
  → Fase D (al cablear el frontend). AUD-01/AUD-04 constan cerrados por
  evidencia del código actual (secreto fail-closed; patrones anti-backup en
  `.gitignore`), pendientes de reflejarlo en los informes locales de
  auditoría cuando se revisen.
- **Personalidad:** módulo `worldpet/personality.py` (bandas 33/66,
  instrucciones de voz derivadas de la BD, cambios ±2/evento y tope diario
  con `PersonalityEvent` obligatorio). Son valores de arranque
  recomendados; su calibración es P-07, pendiente del propietario.
- **Normalización:** módulo `worldpet/textnorm.py` (BCP 47 canonicalizado,
  NFC, case-fold, puntuación final por script; acentos/ñ intactos; sin
  asumir espacios: chino/japonés/árabe probados).
- **Proveedor y registro:** errores tipados con `code`, transporte
  inyectable (urllib stdlib por defecto; tests sin red), `max_tokens`
  configurable, y `ai_usage.invoke_and_record` que escribe
  `AiInvocation` siempre (tokens solo si el proveedor los reporta; coste
  `known|estimated|unknown` nunca inventado). Campos nuevos en
  `ai_invocations`: `cost_kind`, `error_code`. Migración `0002` aplicada y
  verificable desde BD vacía (la suite crea/destruye su BD de tests).
- **Variables de entorno nuevas:** `AI_MAX_OUTPUT_TOKENS`,
  `AI_PRICE_INPUT_PER_1M`, `AI_PRICE_OUTPUT_PER_1M`, `AI_API_KEY`,
  `AI_BASE_URL`, `AI_MODEL_EXTRACTION`, `AI_MODEL_CONVERSATION`
  (ver `.env.example`). Sin dependencias nuevas; sin Redis/Celery.
- **Tests:** 47 en total (14 previos de Fase 1 sin cambios de comportamiento
  + 33 nuevos: integridad, normalización, personalidad, proveedor HTTP con
  transporte falso y registro). Ningún test llama a un proveedor real.

## Sprint 2 de Fase 2 — memoria, recuperación y POST /api/ask (29 dic. 2026)

Solo lectura: sin `/teach`, sin escritura de conocimiento, sin frontend.

- **Servicio** `worldpet/retrieval.py`: resolución exacta por alias
  (idioma declarado y, en su defecto, cualquier idioma), desambiguación
  por contexto con alias únicos (nunca elección arbitraria ni mezcla),
  clasificación backend `known|disputed|unknown|ambiguous` (máx. 5 claims,
  provisional) y generación ceñida a refs `c1..cn` solo en `known`, con
  plantilla conservadora ante cualquier fallo del proveedor.
- **Endpoint** `POST /api/ask` (el spec §6.1 lo anunciaba como
  `/api/interactions/ask`; se adopta la ruta del sprint y queda anotado
  en `docs/architecture/teaching-and-conversation-flows.md`).
  `question` obligatoria (máx. `ASK_QUESTION_MAX_LENGTH`, defecto 500
  caracteres), `language` BCP 47 opcional canonicalizado; si se omite se
  infiere del alias coincidente o `es` por defecto. Respuesta:
  `status`, `pet_text`, `language`, `ai_used`, `concept_term`,
  `learned_from_language`, `ambiguous_term`, `candidate_count`.
  Sin sesión ni persistencia de preguntas; sin pet semilla → 503.
- **Coste:** UNKNOWN/DISPUTED/AMBIGUOUS no llaman al proveedor;
  KNOWN registra su invocación. Límite conocido: sin throttling hasta
  definir estrategia de usuarios/sesiones (antes de exposición pública).
- **Tests:** 17 nuevos (`tests/test_ask.py`); total backend 64/64,
  frontend 2/2, OpenAPI con `/api/ask` validado, `/api/teach` → 404.
- **AUD-02/AUD-05/AUD-07 siguen abiertos** (Fases H/D/D del roadmap);
  P-03/P-07/P-10 sin cambios; P-14 avanza: el contrato OpenAPI ya incluye
  `ask`, los tipos TS se unificarán en la Fase D (AUD-07).

## Sprint 3 de Fase 2 — enseñanza y memoria colectiva (29 dic. 2026)

Primer circuito real de aprendizaje, sin commit (revisión del propietario):

- **Endpoint** `POST /api/interactions/teach` (`text` ≤ `TEACH_TEXT_MAX_LENGTH`,
  defecto 1000; `language` BCP 47 opcional; `session_ref` opaca provisional
  solo para idempotencia, sin cuentas). Respuesta: `outcome`
  (`accepted|duplicate|disputed|pending_review|rejected`), `pet_text`,
  `language`, `concept_term`, `learned_from_language`, `reason`. Proveedor
  caído/salida inválida → 503 `ai_unavailable` sin escribir nada.
- **Moderación previa** (`worldpet/moderation.py`, determinista, sin IA,
  antes de extraer): vacíos, repetición-spam, URLs, patrones de email/
  teléfono, manipulación de instrucciones (ES/EN) y lista mínima de
  malsonante. Rechazo ⇒ no se persiste texto ni se llama a la IA.
  Primera capa, no seguridad absoluta (P-09 abierto).
- **Aprendizaje** (`worldpet/learning.py`): extracción validada multi-claim
  (`extra_claims` del Sprint 1) → resolución backend (canonical_key/alias,
  ambigüedad ⇒ `pending_review`, nunca fusión) → dedup (fuente nueva;
  +0.05 solo si la sesión difiere — la misma sesión reenviando es reintento
  idempotente sin IA) → contradicción (ambas `disputed`, nada se borra) →
  **todo en una transacción** (aportación íntegra, conceptos, alias, claims,
  fuentes, recuerdo `learning`); personalidad +1 curiosidad solo tras
  persistir. Confianza inicial `TEACH_INITIAL_CONFIDENCE` (0.55) y umbral
  de pista del modelo `TEACH_MIN_CONFIDENCE_HINT` (0.3): provisionales
  configurables (P-07), la pista del modelo nunca acepta por sí sola.
- **Frontend mínimo real:** paneles enseñar/preguntar sobre `App.tsx` +
  `api/client.ts` (timeout 15 s, guardas de runtime), `PetViewport` con
  acción derivada del resultado, mood localizado. Sin respuestas simuladas.
- **AUD-05 cerrado:** `vite.config.ts` con `envDir: "../.."` — el build lee
  `VITE_API_URL` del `.env` raíz (verificado: build limpio contiene la URL
  de desarrollo; en producción el build-arg `""` sigue mandando).
- **AUD-07 cerrado:** `schema.d.ts` regenerado desde OpenAPI (incluye
  `/api/ask` y `/api/interactions/teach`) y consumido vía `api/types.ts`
  (alias sobre `components`), sin interfaces manuales paralelas.
- **Tests:** 82 backend (18 nuevos de enseñanza) + 3 frontend, typecheck y
  build OK. Sin migraciones nuevas en este sprint (se reutiliza el esquema).
- **Siguen abiertos:** AUD-02 (Fase H), P-03 (Go solo experimentación),
  P-07 (calibración), P-09 (moderación completa/cola), P-10 (retención:
  bloqueante antes de beta pública). P-14: resuelto en tipos (fuente única
  OpenAPI); el diff-check en CI queda como deuda menor.

## Sprint 4 (preparación, sin inferencia real) — OpenCode Go + Muse Ember 1.1

Decisión del propietario (29 dic. 2026): proveedor experimental = OpenCode Go
con **Muse Ember 1.1** (`muse-ember-1.1`); coste adicional 0 USD; sin APIs de
pago; ninguna llamada real ejecutada en esta fase.

- **Verificado sin autenticar:** el catálogo público de Go
  (`GET /inference/go/v1/models`) lista `muse-ember-1.1` con API recomendada
  **responses** (base `.../inference/go/openai/v1`), precio de lista
  0,07/0,35 USD por 1M in/out, allowance mensual Go 60, sin entrenamiento,
  retención 30 días, regiones limitadas (Meta). `muse-spark-1.1` no está en
  la lista de Go. Detalle y límites en `docs/provider-verification.md`.
- **Adaptador:** `ai.py` soporta Responses (defecto en Go) y Chat
  Completions vía `OPENCODE_API_FORMAT`, con `x-opencode-session`
  (`OPENCODE_SESSION_ID`) y base `.../openai/v1` por defecto. El contrato
  `AIProvider` no cambia; la lógica de negocio no depende de Go.
- **Harness:** `worldpet/evaluation/` (cases/runner/report) +
  `manage.py evaluate_ai`. Simulado por defecto (sin red ni escrituras);
  real exige `--authorize-real`, credenciales, BD aislada con
  `test`/`eval` en el nombre, baseline de allowance y topes: 40 llamadas,
  +10 puntos mensuales, 2 errores de cuota. Informe a JSON/Markdown sin
  secretos ni textos guardados.
- **Resultados simulados (29-12-2026):** PASS 13 (extracción simulada +
  moderación controlable, incluida la exención educativa nueva), FAIL 3
  (moderación: médico/menores/terceros sin control v1 — medido, no oculto),
  MANUAL_REVIEW 2 (ambigüedad banco, afirmación falsa), SKIPPED 4 (memoria:
  se ejecuta solo con escritura permitida; en tests sí pasa:
  duplicado exacto/semántico y contradicción PASS, contexto-diferente FAIL
  documentado). Ninguna llamada real: la clave sigue sin configurar.
- **Moderación:** excepción estrecha de contexto educativo (significado de
  una palabra) que ya no bloquea por vocabulario. Siguen abiertos: casos
  médico/menores/terceros sin capa específica (P-09).
- **Siguen abiertos:** AUD-02, P-03 (Go experimental, producción no
  verificada), P-07, P-09, P-10. P-14: OpenAPI sigue siendo la fuente;
  sin diff-check en CI todavía.

## Sprint 5 — canonicalización de relaciones/alias y aislamiento (29 dic. 2026)

Sin llamadas reales (prohibido en este sprint); todo verificado con mocks.

- **Relaciones** (`worldpet/relations.py`): vocabulario controlado por el
  backend. Verbos posesivos/cuantitativos (has/tiene/...) + atributo →
  `has_quantity_<attribute>`; el atributo se singulariza y se traduce con
  un diccionario ES→EN acotado (corazón/corazones/heart(s)→heart, etc;
  desconocidos conservan su slug sin fusionarse). `lives_in` fijo para
  hábitat. El resto se slugifica sin asignarse a ninguna conocida.
  `has`/`has_number_of_hearts`/`has_heart_count`/`tiene tres corazones`
  colapsan a `has_quantity_heart`, y la igualdad de objeto cuantitativa
  hace equivalentes `3`, `"tres corazones"` y `"three hearts"`.
  La relación original queda trazable en `Contribution.original_text`
  (sin migración nueva en este sprint).
- **Alias** (`textnorm.alias_variants`): variantes singular/plural
  deterministas ES/EN sobre el último token, con excepciones
  (pulpo↔pulpos, octopus↔octopuses, cat↔cats, butterfl(y/ies), pies↔pie...),
  aplicadas al buscar (la fila de alias original no cambia). Otros idiomas,
  sin variantes. Los homónimos siguen siendo ambiguos (bank/banks).
- **Aislamiento:** cada secuencia de memoria del harness corre en un
  savepoint con rollback (`evaluation/runner.py`); reproducibles y sin
  contaminación entre casos (antes compartían BD y el PASS de contexto
  era espurio).
- **Timeout (decisión pendiente, sin cambio de código):** el timeout de
  20 s quedó al límite en la batería (máx. 20,05 s, 1 timeout). Opciones
  sin medir en este sprint: subir `AI_TIMEOUT_MS` a 30000 vía `.env`
  (configuración del operador, recomendada para la próxima batería) o
  bajar el esfuerzo de razonamiento (el adaptador no lo envía hoy; el
  metadata de Go admite niveles, pero cambiarlo exige prueba real
  autorizada). Se conserva la configuración segura actual.
- **Tests:** 126 backend (24 nuevos de relaciones/alias/aislamiento) +
  3 frontend, typecheck y build OK. `AI_PROVIDER=mock` forzado en tests.

## Sprint 6 — fusión intra-propuesta y alias seguros (29 dic. 2026)

Sin llamadas reales; todo simulado. Corrige la causa raíz del FAIL del
escenario A de la validación Sprint 5:

- **Fusión intra-propuesta** (`learning._fuse_proposal_claims`): antes de
  comparar con memoria, las claims de una misma propuesta se agrupan por
  relación canónica. En grupos `has_quantity_*` con cantidades, las claims
  de solo-atributo (`has -> heart`) quedan absorbidas por las
  cuantitativas (`has_heart_count -> 3`) y las cantidades iguales se
  reducen a una; cantidades incompatibles se conservan todas para que la
  contradicción la decida el paso siguiente. Atributos/contextos distintos
  no se tocan; la procedencia es la misma aportación (sin filas previas).
- **Alias ES<->EN**: lexicón controlado en `textnorm` (sustantivos comunes
  verificados; sin traducción morfológica inventada y sin homónimos como
  "banco"). Al enseñar, si el término está en el lexicón se inserta
  el alias en el otro idioma (`ai_proposed`, confianza 0.7); si no está,
  no se inventa nada. Además, la recuperación acepta la `canonical_key`
  como término buscable (unigramas/bigramas), conservando la ambigüedad.
- **Tests:** 137 backend (11 nuevos de Sprint 6: doble representación
  ES/EN fusiona a un claim, equivalencias, contradicción real conservada,
  atributos/contextos separados, alias ES->EN, homónimos, ausencia de
  traducción fiable) + 3 frontend, typecheck/build y OpenAPI OK.
- **Pendiente de autorización expresa:** evaluación real del escenario A
  (máx. 2 llamadas: repetir la enseñanza doble y preguntar en singular).

## Sprint 7 — frontend, diagnóstico de errores y primer hito funcional (29 dic. 2026)

El apéndice anterior («pendiente de autorización») queda superado por la
ejecución posterior registrada aquí; se conserva como histórico.

- **Frontend:** transcript de conversación (`ChatTranscript`), `PetViewport`
  con acción derivada del resultado (`thinking/learn/happy/curious/error/
  listening`), y cliente API con errores diferenciados
  (`ApiUnavailableError` para el 503 `ai_unavailable` con `pet_text` del
  servidor, `ApiTimeoutError` por abort del cliente, error genérico en el
  resto). El adaptador registra en logs solo operación/modelo/status HTTP/
  código de error tipado — nunca cuerpos, claves ni cabeceras.
- **Tests:** 138 backend + 9 frontend (verdes en esta preparación), typecheck
  y build OK, `manage.py check` y `makemigrations --check` limpios, OpenAPI
  (`/health`, `/api/pet`, `/api/ask`, `/api/interactions/teach`) y
  `schema.d.ts` sincronizado sin deriva. Los conteos de los apéndices Sprint
  2–6 (64 / 82 / 126 / 137 backend; 3 frontend) son históricos.
- **Primer hito funcional — demostración manual local (no beta pública):**
  enseñar «Los coches tienen 4 ruedas» → recargar la página → preguntar
  «¿Cuántas ruedas tiene un coche?» → «Un coche tiene 4 ruedas». Significado:
  ciclo enseñanza → persistencia en PostgreSQL → recuperación tras recargar →
  respuesta desde lo enseñado, verificado además por tests
  (`test_teach.py`/`test_ask.py` con mock). Límites: una sola máquina local;
  sin autenticación/throttling/moderación completa; la memoria global
  multiusuario y el 3D siguen sin estar disponibles.
- **Proveedor/modelo de la demo (confirmado, sin credenciales):** registros
  locales `ai_invocations` — `opencode-go` / `muse-ember-1.1`,
  `extract_knowledge` ok 2026-12-29 22:00:51 UTC (5.068 ms, 297 in / 1.619
  out) y `generate_pet_response` ok 22:02:04 UTC (2.004 ms, 187 in / 376
  out), `cost_kind=unknown` (allowance de suscripción, no USD por llamada);
  concepto `car` aceptado con alias `coche` (es) / `car` (en) y claim
  `has_quantity_wheel = 4`. La configuración local no secreta coincide
  (`AI_PROVIDER=opencode-go`, modelos `muse-ember-1.1`, header de sesión de
  evaluación presente). OpenCode Go permanece **experimental, no autorizado
  para producción pública (P-03 abierto)**; la matriz sistemática de idiomas
  con proveedor real sigue pendiente (ver `docs/provider-verification.md`).
- **Timeout — discrepancia resuelta documentalmente, decisión pendiente:**
  defecto del repo `AI_TIMEOUT_MS=20000` (settings y `.env.example`); la demo
  usó `30000` únicamente en el `.env` local (opción (a) del Sprint 5 aplicada
  en local, no formalizada en el repo); cliente web 35 s por encima de ambos.
  En esta preparación **no** se cambia el comportamiento: solo se corrigieron
  el comentario de `client.ts` y el título del test para declarar ambos
  valores. Decisión recomendada al propietario: formalizar 30 s como defecto
  (settings + `.env.example`, reproducible con la demo) o mantener 20 s y
  documentar el override local; hasta decidir, rige lo implementado hoy.
- **Sin commits todavía:** todo lo anterior sigue en el árbol de trabajo a la
  espera de la secuencia de commits propuesta y aprobada por separado.

## Fase 3 — Sprint 1: fundación de identidad (29 dic 2026)

Ejecutado tras aprobación expresa (N1–N3). Sin registro ni login públicos
todavía (Sprint 2); sin cambios en teach/ask, pet ni memoria.

- **Usuario personalizado:** app nueva `accounts` con `User`
  (`AbstractBaseUser` + `PermissionsMixin`, email como `USERNAME_FIELD`) y
  `AUTH_USER_MODEL = "accounts.User"`, antes de la primera FK a usuario.
  Pre-chequeo de solo lectura: `auth_user` tenía 0 filas (sin superusuarios);
  la tabla queda huérfana e inerte en la BD existente. Campos
  `email_verified_at`, `ui_language` (solo `es`/`en`, con validador) y
  `preferred_content_language`, todos anulables. `get_full_name()` devuelve `""`.
- **Unicidad de email:** el manager normaliza el email completo a minúsculas
  y el modelo añade `UniqueConstraint(Lower("email"))` en PostgreSQL, que
  rechaza duplicados por caja incluso saltando el manager.
- **Migraciones:** `accounts.0001_initial` (dependencia swappable correcta
  hacia `auth.0012`, sin ciclo) + `sessions.0001_initial` al activar la app.
  Aplicadas sobre la BD local sin tocar datos: `pet` sigue siendo 1 fila
  `id=1`; conceptos/claims/contribuciones intactos; `accounts_user` nace vacía.
- **Sesiones:** motor en BD, cookie httpOnly `SameSite=Lax`, `Secure` según
  entorno (`SESSION_COOKIE_SECURE`/`CSRF_COOKIE_SECURE`, por defecto no-DEBUG),
  edad 14 días; middleware de sesión y autenticación tras CSRF. Sobreviven al
  reinicio del backend mientras se conserven BD y `DJANGO_SECRET_KEY`.
- **`GET /api/auth/me`:** único endpoint nuevo, con `SessionAuthentication`
  declarada en la vista (la política global de DRF no cambia). Comportamiento
  real fijado por test: anónimo ⇒ **403** (DRF no define `authenticate_header`
  para sesiones; no se fuerza 401). La sesión se ejerce en tests con
  `login()`/`force_login()` del cliente Django, **no** con login público.
- **Tests:** 11 nuevos (`tests/test_accounts_sprint1.py`); suite total
  149 backend + 9 frontend, typecheck y build OK; `check` y
  `makemigrations --check` limpios. Migraciones probadas desde BD de tests
  limpia y aplicadas sobre la local con recuento antes/después.
- **Limitaciones para el Sprint 2:** login/logout públicos y CSRF anónimo
  (subclase que lo exija también sin sesión), registro, throttling de
  credenciales y validadores de contraseña quedan pendientes; las rutas
  teach/ask siguen con su permiso actual hasta el Sprint 5, solo en local.

## Fase 3 — Sprint 2: API de cuentas, CSRF anónimo y throttling (29 dic 2026)

Endpoints nuevos bajo `/api/auth/` (sin migración; el modelo ya venía del
Sprint 1): `GET csrf` (instala la cookie), `POST register` (202 genérico
siempre: mismo cuerpo exista o no el email; crea la cuenta **sin verificar**),
`POST login` (401 genérico; `login()` rota la sesión), `POST logout`,
`GET/PATCH me` (idioma de interfaz `es`/`en` e idioma de contenido BCP 47
canonizado), `POST change-password` (exige la actual, valida la nueva,
actualiza el hash de la sesión actual y revoca las demás).

- **CSRF anónimo:** `CsrfEnforcingSessionAuthentication` aplica
  `enforce_csrf` en todo método inseguro antes de delegar, declarada por
  vista en auth. Probado con `Client(enforce_csrf_checks=True)`: POST sin
  token ⇒ 403 también sin sesión; con token ⇒ pasa. La política global de
  DRF y teach/ask no cambian hasta el Sprint 5.
- **Validadores de contraseña:** similitud con el email, longitud mínima 10,
  comunes y numéricas, en registro y cambio.
- **Throttling:** scopes `auth_register` (5/day), `auth_login` (10/min) y
  `auth_authenticated` (10/min), con clave hasheada de email+IP (o id de
  usuario). Caché LocMem por proceso en local; compartir caché es requisito
  previo a un despliegue multiproceso (Sprints 7/9), no de este sprint.
- **Perfil:** `ui_language` solo admite `es`/`en` (assistant de la ola i18n
  actual); `preferred_content_language` acepta cualquier BCP 47 válido
  canonizado (`zh-hans` → `zh-Hans`). Sin registro de baja ni verificación
  por email todavía (Sprints 7 y 4).
- **Tests:** 11 nuevos (`tests/test_accounts_sprint2.py`); suite total
  160 backend + 9 frontend, typecheck/build y schema OpenAPI regenerado sin
  avisos. `makemigrations --check` limpio (sin cambios de esquema).

## Fase 3 — Sprint 3: núcleo i18n sin i18next (29 dic 2026)

Base multilingüe antes de las pantallas de registro/login (Sprint 4), sin
dependencias nuevas y sin tocar backend salvo consumir lo del Sprint 2.

- **Catálogos tipados y `t()` propia:** `locales.ts` mantiene los dicts
  `es`/`en` con paridad de claves verificada por test; se añaden
  `translate()` (fallback a inglés e interpolación `{var}`),
  `pluralCategory()` vía `Intl.PluralRules` y `translatePlural()` por
  convención `<base>_<categoría>`. i18next no se adopta todavía: con dos
  locales y sin plurales en uso, el coste no se justifica; la interfaz
  interna (`translate`) permite adoptarlo en una oleada posterior sin
  reescribir componentes.
- **Resolución de idioma de interfaz** (`resolveUiLocale`, pura y testeada):
  perfil guardado > elección manual en este navegador > `navigator.languages`
  en orden (exacto → chino por script/región → subtag primario) > inglés.
  Al montar, si hay sesión se aplica el perfil y, si el perfil no tenía
  idioma, se guarda el resuelto vía `PATCH /me` (con credenciales + CSRF del
  cliente). Cambiar el selector autenticado actualiza el perfil y **no**
  escribe la preferencia manual anónima; sin sesión solo persiste en
  `localStorage`. Sin sesión, si `fetchMe` falla, la app sigue con lo local.
- **Separación interfaz/contenido:** el composer gana un selector propio de
  idioma del mensaje (independiente del de pantalla); enseñar/preguntar
  envían `contentLanguage` y su `dir` sigue al contenido. Cambiar la
  pantalla no arrastra el idioma de contenido si la persona ya lo eligió a
  mano. La preferencia de contenido se recuerda en el navegador y, con
  sesión, también en `preferred_content_language` del perfil.
- **Preparación, no promesas:** constants `TARGET_LANGUAGES` (14 tags) y
  `LANGUAGE_NAMES` (autónimos) ya existen; `SUPPORTED_UI_LANGUAGES` y
  `SUPPORTED_CONTENT_LANGUAGES` arrancan en `es`/`en` y solo crecen por
  oleadas con criterios de calidad. `ar`/`ur` ya resuelven `dir=rtl` en
  documento y burbujas (`dir="auto"` por mensaje), aunque sus catálogos
  llegan en su oleada.
- **Tests:** 7 nuevos en `frontend.test.tsx` (matriz completa del resolver,
  chino por región, RTL, `t()`/interpolación/plurales); suite total
  160 backend + 16 frontend, typecheck y build OK. Sin cambios de esquema.

## Fase 3 — Sprint 4: verificación de email y recuperación (29 dic 2026)

Flujo completo en local con backend de email `console` (tests: `locmem`);
sin correos reales, sin SMTP, presupuesto 0 USD y sin tocar teach/ask.

- **Tokens:** `accounts.EmailToken` (migración `accounts.0002`, aditiva):
  solo se guarda el SHA-256 del secreto (`secrets.token_urlsafe(32)`),
  caducidad 24 h (verificar) / 1 h (reset), cooldown de reemisión 60 s, todo
  configurable por entorno. `issue()` invalida los anteriores del mismo
  usuario+propósito; el consumo bloquea la fila (`select_for_update`) y marca
  `used_at` en la misma transacción que la acción — probado incluso con dos
  consumos concurrentes en hilos (solo uno pasa). El reset valida la
  contraseña **antes** de consumir (una débil no gasta el token) y **no**
  verifica el email.
- **Endpoints:** `verify/resend`, `verify/confirm`, `password-reset/request`
  y `password-reset/confirm`, además del registro integrado (emite y envía;
  duplicado sin verificar reemite con cooldown; verificado no envía nada).
  Respuestas genéricas anti-enumeración y throttles por scope (reenvío/reset
  5/día por email+IP; confirmaciones 10/min por IP). Fallo de envío ⇒ mismo
  202, log solo con tipo de excepción (nunca token/enlace/credenciales).
- **Configuración:** `EMAIL_BACKEND` (console por defecto solo con `DEBUG`;
  prohibido fuera de DEBUG), `EMAIL_HOST/PORT/HOST_USER/HOST_PASSWORD/
  USE_TLS`, `DEFAULT_FROM_EMAIL`, `FRONTEND_BASE_URL` y TTLs por entorno;
  SMTP incompleto ⇒ error de arranque claro. LocMem de throttling sigue
  siendo por proceso: caché compartida antes de desplegar (Sprints 7/9).
- **Frontend:** pantallas de registro/login/verificar/recuperar/restablecer
  y perfil con cambio de contraseña (ES/EN, sin router nuevo: `pathname` +
  `pushState`); el token se lee de la URL, se limpia con `replaceState` al
  instante, vive solo en memoria y la confirmación es un POST por botón
  (abrir el enlace no lo consume); `Referrer-Policy: no-referrer` en el
  HTML. Integración Sprint 3: `applyProfileResolution()` reutilizada tras
  login, selector desactivado mientras se resuelve la sesión, selector
  visible también si la carga del pet falla, y al cerrar sesión se vuelve a
  la preferencia anónima sin contaminar el `manual` del navegador. Las rutas
  teach/ask no cambian en este sprint (permisos en el Sprint 5).
- **Tests:** 13 nuevos en backend (hash, un uso, caducidad, propósito
  cruzado, reemisión, concurrencia, cooldown, antienumeración, fallo de
  envío sin fuga, revocación de sesiones solo del usuario) y 6 en frontend;
  suite total 173 backend + 22 frontend, sin migraciones más allá de la
  `0002`. La BD local quedó con las tablas nuevas vacías y la memoria
  intacta (pet 1, concepts/claims/contributions previos).

## Fase 3 — Sprint 5: historial privado, aislamiento y memoria colectiva (29 dic 2026)

Cuentas independientes, una única mascota y una única memoria colectiva.
Detalle de diseño en `docs/architecture/conversations-and-memory.md`.

- **Modelos (migración `worldpet.0003`, aditiva):** `Conversation`
  (owner CASCADE, título nullable, `content_language`, `archived_at`),
  `Message` (role/kind, contenido, idioma, outcome/concepto/origen solo
  visibles para el dueño, `origin_contribution` SET_NULL interno) y
  `MessageOperation` (registro de idempotencia no serializado);
  `Contribution.submitted_by` FK nullable `SET_NULL` sin backfill (las
  aportaciones legadas conservan `submitted_by=NULL` y su `session_ref`).
- **Ownership:** todo acceso parte de `filter(owner=request.user)`; UUID
  ajeno ⇒ 404 en leer, enviar, titular, archivar y borrar. El propietario
  nunca viene del payload. `GET /api/pet` expone ahora `id=1` y sigue
  anónimo (solo presentación, sin datos privados).
- **Permisos unificados:** anónimo 403 en ask/teach/historial; sin verificar
  pregunta sí y enseña no (`IsVerifiedUser`); verificado todo. Aplica igual
  a las rutas legadas (wrappers sin persistencia de conversación) y a las
  nuevas. `actor_type="user"` con cuenta; la idempotencia clásica pasa a
  ser por `submitted_by` y la corroboración exige otra cuenta distinta.
- **Idempotencia por operación:** `idempotency_key` única por
  (usuario, conversación) con hash de payload: replay completado devuelve el
  resultado original sin repetir IA, payload distinto ⇒ 409, en curso ⇒ 409.
  Si la memoria se confirmó y falla el historial, la operación queda en
  `memory_recorded` (resultado+contribución guardados) y el reintento con la
  misma clave repara el par sin segunda extracción ni duplicados. No hay
  atomicidad total entre las dos transacciones; queda documentado.
- **Flujos:** preguntar persiste el par tras recuperar de la memoria global
  (nunca crea/toca conocimiento ni envía el historial al proveedor);
  enseñar rechazado no guarda el texto del usuario; pendiente visible solo
  para el autor con su contribución en revisión; proveedor caído ⇒ par
  `unavailable` sin memoria parcial. Borrar conversación es físico y no toca
  memoria; la baja de cuenta sigue sin habilitarse (groundwork `SET_NULL`).
- **Frontend:** lista/activa/nueva/título/archivar/eliminar con confirmación
  que avisa de que lo aceptado permanece; paginación de mensajes (últimos
  100, «cargar anteriores» desde el final); composer deshabilitado para
  anónimos y modo enseñar para no verificados; reintento con la misma clave;
  el ID activo local es solo navegación validada contra el servidor.
- **Throttling:** crear conversación 30/día, preguntar 30/min, enseñar
  10/min y lecturas 120/min por cuenta (configurables). LocMem sigue siendo
  por proceso: caché compartida antes de desplegar.
- **E2E:** `scripts/e2e-local.sh` con BD aislada `worlds_pet_e2e` (guardas de
  nombre, reset solo con confirmación exacta, `AI_PROVIDER=mock`, correo por
  consola); creada y sembrada en validación con `pet.id=1` y sin conceptos.
- **Tests:** 11 nuevos de backend (criterio coches ES→EN con dos cuentas y
  CSRF real, aislamiento 404 en todos los verbos, matriz de permisos en
  rutas viejas y nuevas, idempotencia, fallo tras memoria sin segunda
  extracción, paginación/título/archivo, 429) y 3 de frontend; suite total
  184 backend + 25 frontend. Sin llamadas al proveedor real (mock/falso).

