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

## Visión de producto v0.6 — conversación viva, memoria privada y voz autogestionada (30 dic 2026)

El promotor cierra la visión de producto terminado y fija las decisiones
que `PROJECT_SPEC.md` v0.6 recoge (este documento no las duplica: véase el
spec para el detalle normativo y `docs/ROADMAP_PRODUCTO_VIVO.md` para el
plan por fases). Resumen operativo:

1. **Experiencia:** un único campo de conversación (sin separar enseñar/preguntar;
   el backend clasifica intención y ámbito, §8 paso 0); voz autogestionada en
   STT y TTS, audio efímero nunca almacenado ni enviado a terceros (§10.2/§14);
   la voz de salida es opcional por usuario y viene apagada por defecto.
2. **Memoria privada por usuario** (`user_memories`, `(owner, entity_key,
   fact_type)` con catálogo cerrado de tipos de hecho, supersesión, borrado por
   el dueño y con la baja de cuenta). Lo privado nunca se mezcla entre cuentas
   ni alimenta la memoria colectiva sin pasar por el pipeline de enseñanza
   verificado (§7.6/§3.13).
3. **Curiosidad / iniciativa intermedia** (`pending_questions`, un hueco por
   vez, topes duros configurables, preferencia `initiative_level` por usuario
   separada de la personalidad global, §8.1/§9/§17 P-15).
4. **Una sola mascota: Pip V4** (Three.js vanilla; sin selector de criaturas ni
   herramientas de evaluación en el runtime; semilla nueva con nombre `Pip`).
   La **boca se mueve al hablar**, con audio real (RMS) o reloj de habla
   estimado en modo texto, con revelado progresivo; director de animación por
   capas con prioridades (§11).
5. **Presupuesto de invocaciones por turno (§10.1):** 0 llamadas para
   saludo/cuidado/plantillas; 1 para enseñanza o pregunta con memoria; nunca
   encadenar clasificación→extracción→generación. Se mantiene la suscripción
   actual (OpenCode Go) como proveedor de desarrollo en el PC; la decisión de
   proveedor público (P-03) es puerta pre-VPS.
6. **Desarrollo y pruebas en el PC del promotor**; el VPS (Fase 7) no se toca
   hasta que el producto esté terminado y haya cerrado la puerta pre-VPS
   (hardening `--deploy`, backups y restauración probados, moderación/cola de
   revisión/retirada, baja de cuenta, retención P-10, proveedor público).
7. **Hablar exige cuenta** (registrada); enseñar a la memoria colectiva exige
   email verificado; los recuerdos privados solo se leen/escriben con la
   propia cuenta.

**Bugs de la auditoría 2026-12-30 que bloquean el arranque (entran en la
fase S0 del plan):** `apps/api/Dockerfile` no copia la app `accounts`
(`ModuleNotFoundError` ejecutado en la imagen real); `docker-compose.prod.yml`
no pasa la configuración SMTP/email que `DEBUG=false` exige (falla al arrancar)
ni el resto de variables nuevas de `.env.example`; `check --deploy` sigue con
AUD-02; la caché de throttles es LocMem por proceso; no hay CI. Detalle y
evidencia ejecutada en la auditoría entregada el 30-12-2026.

**Estado de la suite al fecha de este registro:** 184 tests backend + 62
frontend verdes, `typecheck`/`build` OK, `check` y `makemigrations --check`
limpios, `schema.d.ts` sin deriva frente a OpenAPI.

### S0 — Saneamiento ejecutado (30 dic 2026)

Primera fase del plan `docs/ROADMAP_PRODUCTO_VIVO.md`, sin cambios de producto:

- **Imagen API de producción arreglada:** `apps/api/Dockerfile` copia también
  la app `accounts` (antes fallaba al arrancar con `ModuleNotFoundError`).
  Verificado en Docker real con `DEBUG=false`, PostgreSQL temporal, `migrate`,
  `createcachetable`, `seed_pet`, Gunicorn y `GET /health` + `GET /api/pet`
  detrás de cabecera de proxy HTTPS (301 HTTP→HTTPS, HSTS, X-Frame-Options,
  nosniff, Referrer-Policy).
- **`docker-compose.prod.yml` alineado con `.env.example`:** email SMTP
  obligatorio (con `DEBUG=false` el backend exige `EMAIL_HOST` y
  `DEFAULT_FROM_EMAIL`), `FRONTEND_BASE_URL`, `OPENCODE_BASE_URL` correcta
  (`.../openai/v1`, formato/sesión), carril `openai-compatible`, precios,
  límites de mensaje/confianza, flags de endurecimiento y documentación de
  `migrate` + `createcachetable` + `seed_pet` antes del arranque.
- **AUD-02:** `XFrameOptionsMiddleware` (`X-Frame-Options: DENY`),
  `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS` (3600 por defecto fuera de
  DEBUG), HSTS include-subdomains/preload, `SECURE_PROXY_SSL_HEADER`
  (`X-Forwarded-Proto`), `SECURE_CONTENT_TYPE_NOSNIFF`,
  `SECURE_REFERRER_POLICY`; cookies seguras ya por defecto fuera de DEBUG.
  `manage.py check --deploy` limpio en simulación `DEBUG=false` (y `check`
  normal limpio). En desarrollo (`DEBUG=true`) todo sigue en HTTP local/HSTS 0.
- **Caché compartida de throttles:** `CACHES` usa `DatabaseCache` (PostgreSQL,
  tabla `worlds_pet_cache` vía `manage.py createcachetable`) fuera de DEBUG y
  LocMem en desarrollo/tests; configurable con `CACHE_BACKEND`/
  `CACHE_LOCATION`. Sin Redis ni Celery.
- **CI (`.github/workflows/ci.yml`):** jobs `backend` (PostgreSQL 17 servicio,
  `uv sync --frozen`, ruff, `manage.py check`, `makemigrations --check`,
  pytest con mock, `pip-audit`), `frontend` (typecheck, Vitest, build,
  `pnpm audit`), `contracts` (OpenAPI `spectacular --validate` + deriva de
  `schema.d.ts`) y `docker-api` (build de la imagen API + `manage.py check`
  dentro del contenedor).
- **Lint:** `ruff` añadido a dev deps (`apps/api/pyproject.toml` + `uv.lock`),
  configuración `[tool.ruff]` (E/F/I, línea 100, migraciones excluidas) y
  correcciones de imports sin uso/orden en backend y tests; `ruff check .`
  limpio.
- **Verificación:** 184 tests backend + 62 frontend verdes, `typecheck`/`build`
  OK, `check`/`check --deploy` (prod sim) limpios, `compose config` válido,
  `pip-audit` y `pnpm audit` sin vulnerabilidades, smoke test Docker real OK.

### S1 — Pip único y boca que habla en modo texto (30 dic 2026)

Segunda fase del plan, sin cambios de backend salvo la semilla:

- **Pip V4 como única criatura en runtime:** `expressions.ts` expone `PIP_V4`
  y `RIG_MORPHS` (vocabulario canónico); se eliminan `CLAUDE_CREATURES`,
  `CLAUDE_01_MORPHS`, `creatureById`, `DEFAULT_CLAUDE_CREATURE_ID` y las
  variantes temporales. `PetViewport` queda sin selector «Elige tu mascota»,
  sin desplegable de evaluación/gesto, sin overrides por query (`?creature=`,
  `?gesture=`) y sin toggle 2D/3D: solo Pip 3D (con fallback CSS + póster).
  Retirados de `apps/web/public/pet`: `claude/`, Pip V2/V3/V4 sin rig y
  avatares Nimbo/Lumi/Mo; el runtime de `public/pet` baja de ~19 MB a ~6 MB.
  Las fuentes de arte siguen en `art/`. Claves i18n de evaluación/selector
  eliminadas en ES/EN (paridad mantenida); `placeholderNote` actualizado.
- **Boca que habla en texto:** nuevo `pet3d/speech.ts` puro y determinista
  (`estimateSpeechDurationMs`, `speechProgress`, `speechLevelAt`,
  `visibleText`): duración ∝ longitud con pausas por puntuación (coma/pausa
  corta, punto/interrogación/cierre larga), code points (emoji/CJK/RTL sin
  romper), nivel 0..1 con envolvente y silencios en pausas. Nueva capa
  `speechMouth(base, level, options)` en `rig.ts` que **mezcla** la apertura
  (`o`, `tiny`, `wavy`) sobre la boca del gesto base sin sustituir
  `smile`/`open_happy`/`frown` ni tocar párpados/cejas/mirada; con
  `reducedMotion` devuelve la pose base (sin aleteo). `PetCanvas3D` la aplica
  durante `action === "speaking"`; `composeMorphWeights` sigue normalizando
  la apertura.
- **Estados y UI:** nuevo estado `speaking` en `PetAction`/`GESTURES`; en
  `App.tsx` la respuesta recién recibida arranca `speaking`, el transcript
  revela el texto progresivamente sincronizado con `speechProgress` y al
  terminar pasa al gesto del outcome (`actionForOutcome`); con
  `prefers-reduced-motion` no hay boca animada ni revelado lento. Cancelar
  envío, cambiar/borrar/archivar conversación o cerrar sesión corta el habla.
- **Semilla:** `seed_pet` crea la mascota con nombre **Pip** (nuevas
  instalaciones); la BD local ya sembrada «Mascota» se renombró con un
  `UPDATE` revisado del operador (`Pet.objects.filter(pk=1,
  name="Mascota").update(name="Pip")`), sin migración de datos que pise otros
  entornos. Tests de pet/API actualizados.
- **Verificación:** tests frontend nuevos de `speech.ts` y `speechMouth`
  (reloj, pausas, code points, reducción de movimiento, mezcla sobre gesto);
  `PetViewport` sin selector/evaluación verificado por test; 184 backend + 74
  frontend verdes, `typecheck` y `build` OK; `ruff check` limpio;
  `manage.py check` y `makemigrations --check` limpios.

### S2a — Memoria privada y privacidad operable (30 dic 2026)

Tercera fase del plan. Respeta los `kind` actuales (el toggle enseñar/preguntar
sigue; el clasificador de intención llega en S2b).

- **Modelo `UserMemory` (migración `worldpet.0004`):** `owner` CASCADE,
  `entity_key`, `fact_type` con **catálogo cerrado** (`user.name`,
  `user.pet.name`, `user.pet.breed`, `user.like`, con check en BD),
  `value_text`, `value_language`, `confidence` 0–1, `source_contribution`
  SET_NULL, `source_message` CASCADE (borrar conversación ⇒ borra el recuerdo
  derivado), `valid_from`/`valid_to` (supersesión), timestamps; único vigente
  por `(owner, entity_key, fact_type)` + checks e índices.
- **Servicio `worldpet/private_memory.py`:** reglas de ámbito del backend
  (`is_personal_text`: primera persona/posesivos ES/EN), validación contra
  catálogo, normalización de entidad v1 (`user`, `pet`, `like:<tema>`),
  `apply_facts` con supersesión e idempotencia, aislamiento por `owner`,
  `context_facts` (nombre siempre; resto solo relevante), `matching_facts`
  con puntuación y `render_answer` determinista localizado ES/EN (sin IA).
- **Extracción IA (`ai.py`):** `KnowledgeProposal` admite `scope`
  (`global|private`) y `private_facts` (`PrivateFactProposal`) sin exigir
  claims globales para propuestas privadas; el prompt HTTP pide separar hechos
  personales de mundo; `MockAIProvider` añade fixtures privadas deterministas
  (nombre, mascota, raza, gustos). `MemoryContext` añade `private_facts`
  separados de `claims`; el prompt de respuesta indica que no son conocimiento
  mundial.
- **Aprendizaje (`learning.py`):** lo personal o `scope=private` nunca entra
  en la memoria colectiva: va a `user_memories` del dueño (contribución con
  texto original, sin Concept/Claim) o a `pending_review` si no hay hechos
  válidos; sin cuenta ⇒ `rejected/private_requires_account`. Arreglo de
  **objeto ambiguo**: `_resolve_object_concept` ya no usa `.first()` ante
  homónimos: devuelve `AMBIGUOUS` y la enseñanza va a `pending_review`
  (`reason=ambiguous_object_concept`).
- **Recuperación (`retrieval.py`):** moderación previa también en preguntas
  (`rejected` con plantilla localizada, sin IA, sin leer memoria); estado
  `rejected` añadido a `KnowledgeStatus`/serializer/TS; si no hay memoria
  global pero sí un hecho privado que responde, respuesta determinista del
  backend (`ai_used=False`); en `KNOWN` global se pasan al proveedor solo los
  hechos privados relevantes del propio usuario en sección separada.
- **Conversaciones (`conversations.py`):** `_persist_pair` usa el
  `contribution_id` bloqueado de `MessageOperation` (verdad de la operación) y
  enlaza los `UserMemory` destilados con el mensaje del usuario para la
  cascada; preguntas rechazadas no guardan el texto del usuario (mismo
  criterio que enseñanzas). Borrar conversación elimina además las
  contribuciones privadas sin `claim_sources` que respaldaban.
- **Endpoints/UI:** `GET /api/me/memories`, `DELETE /api/me/memories/{id}`
  (solo dueño, 404 ajeno; borra todas las versiones del hecho);
  `POST /api/auth/delete-account` (contraseña actual, borra conversaciones/
  mensajes/operaciones/memorias privadas/tokens, revoca sesiones, borra
  contribuciones privadas sin fuentes, `SET_NULL` en procedencia global y
  conserva Concept/Claim aceptados). Panel «Lo que Pip recuerda de ti» con
  borrado por recuerdo y formulario de baja con confirmación (ES/EN).
- **Contrato:** `schema.d.ts` regenerado; además se corrigieron los
  `responses={204: OpenApiTypes.NONE}` (que rompían `spectacular --validate`
  con `schema: null`) a `204: None`, dejando la validación de CI limpia.
- **Verificación:** 14 tests nuevos en `tests/test_private_memory.py`
  (extracción privada, aislamiento A/B, respuestas localizadas, supersesión,
  borrado de conversación, constraints BD, contexto del proveedor, moderación
  de preguntas, objeto ambiguo, baja de cuenta, contrato HTTP privado) +
  frontend de cliente/formulario; **198 backend + 77 frontend verdes**,
  `typecheck`, `build`, `check`, `makemigrations --check`, `ruff` y
  `spectacular --validate` limpios.

### S2b — Conversación natural unificada (30 dic 2026)

Cuarta fase del plan: el composer único deja de tener toggle enseñar/preguntar
y el backend clasifica intención y ámbito con presupuesto de IA acotado.

- **Intención determinista (`worldpet/conversation_flow.py`):**
  `detect_intent` (ES/EN, 0 IA) clasifica `greeting`, `emotion`, `question` o
  `teach` (por defecto). Un saludo con contenido personal («Hola soy Ana») NO
  se traga como saludo corto: va a enseñanza/extracción. `smalltalk_answer`
  responde saludo (personalizado con `user.name` si existe) y emoción/gracias
  con plantillas localizadas, aplicando moderación previa; 0 llamadas IA.
- **Envío único (`conversations.send_message`):** `kind` pasa a ser opcional
  (compatibilidad transitoria con clientes viejos; si viene explícito se
  respeta la puerta estricta de siempre). Sin `kind`: saludo/emoción →
  plantilla (outcome `greeting`/`emotion`); pregunta → `retrieval` (0/1
  llamada); resto → `learning.teach_pet` (1 extracción, ámbito backend).
  `SendMessageResponse` añade `intent`; `SendMessageRequest.kind` es opcional.
  Replay idempotente conserva `intent`; el hash de payload usa el `kind`
  efectivo (`ask`/`teach`), compatible con las operaciones existentes.
- **Verificación de email sin bloquear lo privado:** el `kind=teach` legado
  sigue dando 403 a cuentas sin verificar; por el composer único, una cuenta
  sin verificar puede enseñar hechos privados (`user_memories`) pero no
  colectivos: `learning.teach_pet` devuelve `rejected/verification_required`
  con mensaje localizado sin escribir Concept/Claim/Contribution y sin llamar
  a generación (1 extracción como máximo). `ask`/`question` funciona con
  cuenta sin verificar (como antes).
- **Rutas legacy:** `/api/ask` y `/api/interactions/teach` se **mantienen
  soportadas** como wrappers finos sobre los mismos servicios (documentado;
  no se usan ya desde la UI). Se elimina del cliente web el código muerto
  `askPet`/`teachPet`; `sendMessage` acepta `timeoutMs` opcional para pruebas.
- **Frontend:** desaparece el toggle `ask/teach` y el estado `mode`; un solo
  composer con ayuda/placeholder unificados (`composerHint`,
  `composerPlaceholder`, `sendButton`), `maxLength` 1000, sin pre-bloqueo de
  envío por verificación (el backend explica el rechazo si toca); aviso de
  correo sin verificar sigue en el panel superior. `outcome` `greeting`/
  `emotion` no muestran chip y animan `happy` (`ACTION_FOR_OUTCOME`).
- **Contrato:** `schema.d.ts` regenerado (sin deriva); `sendMessage` sin
  `kind`, con `intent` en la respuesta. Tests frontend actualizados (503/
  timeout ahora ejercitan `sendMessage`; el cuerpo no lleva `"kind"`).
- **Verificación:** 6 tests nuevos en `tests/test_conversation_natural.py`
  (detección de intención, saludo/emoción 0 IA con nombre, teach+ask 1 llamada
  por turno, sin verificar privado sí/global no, respuesta privada 0 IA,
  replay con intención y 0 llamadas extra); **204 backend + 77 frontend
  verdes**, `typecheck`, `build`, `check`, `makemigrations --check`, `ruff`,
  `spectacular --validate` y deriva de `schema.d.ts` limpios.

### S2b hotfix — preguntas sociales («¿Cómo estás?») (30 dic 2026)

Detectado en la primera prueba manual: «hola» respondía bien, pero «¿Cómo
estás?» se clasificaba como `question` y acababa en «No sé qué es eso todavía»
(chip «Todavía no lo sabe»). Corregido:

- **Nuevo `Intent.SOCIAL`** en `conversation_flow.py`, detectado antes de
  `QUESTION` con reglas ES/EN exactas (y variantes sin tilde/signos):
  `¿cómo estás? / how are you?`, `¿quién eres? / ¿cómo te llamas? / who are
  you? / what's your name? / cuéntame algo de ti`, `¿qué puedes hacer? / what
  can you do?`, `¿estás ahí? / are you there?`, admitiendo un saludo delante
  («Hola, ¿cómo estás?»). Preguntas reales como «¿Qué es un avión?» o «Hola,
  ¿qué es un avión?» siguen siendo `QUESTION`; «¿Qué tal?» sigue `GREETING`.
- **Respuestas deterministas sin IA** (`smalltalk_answer`, outcome `social`):
  estado («¡Estoy bien, gracias por preguntar! ¿Y tú?»), identidad (usa el
  nombre real de la BD: «Soy Pip, una criatura compartida que aprende de las
  personas.»), capacidades y presencia, en ES/EN; moderación previa y sin
  persistir texto si se rechaza. 0 llamadas de IA.
- **Conversaciones/UI:** `conversations.send_message` enruta `SOCIAL` por la
  vía rápida; el replay conserva `intent=social`; `chipForOutcome` no muestra
  chip para `social`/`greeting`/`emotion` y `ACTION_FOR_OUTCOME.social =
  "happy"` (Pip sonríe).
- **Verificación:** test de detección ampliado (incluye compuestas y no
  regresión de preguntas reales) + test de API con 0 `AiInvocation`, respuestas
  localizadas, transcripción con outcome `social` y unknown posterior;
  **205 backend + 77 frontend verdes**; `typecheck`, `build`, `check`,
  `makemigrations --check`, `ruff`, `spectacular --validate` y deriva de
  `schema.d.ts` limpios.


### S2c — Hotfix social/estado + autoconocimiento Meli/Valo + renombrado (30 dic 2026)

Quinta fase del plan, con el nombre y el planeta ya confirmados por el
promotor: **Meli** (mascota) y **Valo** (planeta). El activo de arte conserva
su nombre interno `Pip V4` (`pip-baby-v4-rig.glb`); el nombre visible de la
mascota pasa a ser Meli en semilla, BD local, UI, docs y tests. Las secciones
históricas anteriores mencionan «Pip» como nombre provisional de entonces.

- **Canon (`worldpet/lore.py` + `docs/lore/MELI_AND_VALO.md`):** Meli = *miel*
  en griego (orbe dorado, parche crema, peluche); Valo = *luz* en finés (halo,
  mundo de luz lenta y noche índigo). Tono adulto, tierno y sereno, con humor
  seco; no tiene dueño (la cría la comunidad), no inventa conocimiento y las
  respuestas sobre sí misma no se guardan como conocimiento colectivo. Edad de
  Valo: 1 día terrestre = 1 mes de Valo; 12 días = 1 año (constantes en
  `lore.py`).
- **Autoconocimiento (`worldpet/self_model.py`, 0 IA):** identidad, edad
  terrestre con calendario real (primeras 24 h «acabo de nacer»; después días,
  meses y años, p. ej. «tengo 2 meses y 6 días terrestres»), edad de Valo,
  fecha de nacimiento (`Pet.birth_date`), origen/Valo, dueño/comunidad,
  conteo real de lo aprendido (Concept/Claim/Memory), capacidades, presencia y
  bienestar; localizado ES/EN y con fechas inyectables para tests.
- **Estado de la persona (`conversation_flow.py`):** frases como «me encuentro
  bien hoy», «estoy cansado», «no estoy bien», «I'm fine», «I feel sad» se
  clasifican como `social` (no `teach`), reciben respuesta empática localizada
  según positivas/negativas, 0 llamadas IA, sin chip, sin escritura en memoria
  ni contribución. Así se evita el error real observado con OpenCode Go
  (`extract_knowledge` → `invalid_response` sobre chit-chat).
- **Preguntas sociales ampliadas:** identidad, edad («¿qué edad tienes?»,
  «q edad tienes?»), nacimiento, origen/Valo, dueño, cuánto ha aprendido,
  capacidades, presencia y bienestar; se admiten sin tilde/signos y con saludo
  delante, sin tragarse preguntas reales («¿Estoy cansado?» sigue `question`,
  «Me llamo Ana» sigue `teach`).
- **Renombrado:** `services.initialize_pet` crea `Meli`; `seed_pet` informa
  Meli; textos visibles de frontend (`expressions.ts` `label`, i18n, docs,
  `PROJECT_SPEC`, README) y tests actualizados; `schema.d.ts` actualizado
  (comentario OpenAPI de memorias privadas). BD local: `UPDATE` revisado de la
  fila única `Pet` (`Pip`→`Meli`) sin tocar energía/personalidad/fecha.
- **Verificación:** tests nuevos en `tests/test_self_model_s2c.py` (detección
  de estado/autoconocimiento, edades con fechas congeladas, respuestas de API
  con datos reales y 0 IA, estado empático sin escrituras); **209 backend +
  77 frontend verdes**; `ruff`, `makemigrations --check`, `check`, `typecheck`,
  `build`, `spectacular --validate` y deriva de `schema.d.ts` limpios. BD e2e
  aislada (`worlds_pet_e2e`) migrada/preparada y renombrada a Meli para las
  pruebas manuales con mock (coste cero). Verificación real con OpenCode Go
  (`muse-ember-1.1`): las tres extracciones de prueba («Los pulpos tienen tres
  corazones», «Me llamo Ana», «Mi perro se llama Toby») devolvieron
  `KnowledgeProposal` válido, sin `invalid_response`; las frases de estado ya
  no llegan a extracción por diseño (0 IA).

### S2d — Núcleo de aprendizaje relacional y escalable (30 dic 2026)

Sexta fase del plan, tras replantear el aprendizaje para que Meli no solo
almacene afirmaciones sueltas sino que integre y relacione conceptos de varios
usuarios (caso avión/pájaro: ambos pueden volar, pero con motor y con alas).

- **Memoria (`models.py`, migración `0005_knowledge_claim_context`):**
  `knowledge_claims` añade `qualifiers` (JSONB de contexto/marco: actividad,
  instrumento, lugar…), `polarity` (`affirm|deny`, check en BD) e índice
  `(relation, object_concept)` para consultas inversas. Sin romper datos ni
  esquema previo.
- **Predicados canónicos (`relations.py`):** vocabulario controlado ES/EN
  (`is_a`, `can`, `has_part`, `uses`, `lives_in`, `located_in`, `made_of`,
  `causes`, `has_quantity_*`, `has_property`, `related_to`) con sinónimos
  (`es un`, `puede`, `vuela con`, `está en`, `hecho de`…); lo desconocido
  conserva su slug conservador. `qualifiers_semantic_key` normaliza contextos
  para dedup/disputa.
- **Propuesta multi-concepto (`ai.py`):** `ConceptProposal` (`ref`, `concept`,
  `category`, `aliases`, `candidate_id`), `ClaimProposal` con
  `subject_ref`/`object_ref`/`qualifiers`/`polarity`, y `KnowledgeProposal`
  con `concepts` + campos legados compatibles. El adaptador HTTP pide el nuevo
  formato y sigue aceptando el antiguo; `generate_pet_response` recibe sujeto,
  qualifiers y polaridad por claim y puede comparar/responder consultas
  inversas. `AIProvider.extract_knowledge` acepta candidatos existentes.
- **Integración determinista (`learning.py`):** antes de extraer, el backend
  busca conceptos existentes mencionados en el texto y se los pasa como
  `ConceptRef` (ids opacos); el extractor puede devolver `candidate_id`, que
  se valida contra esos candidatos. Resuelve todos los conceptos de la
  propuesta por `canonical_key`, alias y variantes singular/plural; crea
  aliases y conceptos nuevos una vez; persiste claims de varios sujetos.
  Duplicados = mismo contexto/objeto/polaridad (suma fuente y confianza si es
  otra identidad); conflicto = mismo contexto con objeto o polaridad distintos
  (ambos en `disputed`); contexto distinto (`qualifiers`) = conviven sin
  disputarse. Sigue siendo **1 llamada de extracción** por turno.
- **Recuperación relacional (`retrieval.py`):** resuelve varios conceptos
  mencionados con términos propios (p. ej. «avión y pájaro») y recupera sus
  claims juntos con `subject_text`; ante un concepto sin claims propios pero
  usado como objeto (p. ej. `volar` en «¿qué puede volar?») ejecuta consulta
  inversa y lista los sujetos; la comparación/consulta inversa respeta
  `qualifiers` y `polarity`; la redacción recibe `MemoryContext.concepts`,
  sujeto/qualifiers/polaridad por claim y refs validadas. Fallback
  determinista multi-concepto y ambigüedad de homónimos se conserva.
- **Pruebas:** `tests/test_relational_learning.py` (6 tests: predicados y
  qualifiers, avión+pájaro de dos usuarios con acción compartida, comparación,
  consulta inversa, generación con contexto/qualifiers/polaridad, acumulación
  y corroboración del mismo concepto con plurales, contextos que conviven y
  conflicto de polaridad disputado, candidatos existentes y enlace validado) +
  test del adaptador HTTP para el esquema multi-concepto/candidatos +
  normalización de `has_part + quantity` al claim cuantitativo canónico;
  **217 backend + 77 frontend verdes**. `ruff`, `check`,
  `makemigrations --check`, `spectacular --validate` y deriva de
  `schema.d.ts` limpios; BD local y e2e migradas con `0005`. Verificación
  real con OpenCode Go (`muse-ember-1.1`): el nuevo prompt devolvió
  conceptos múltiples y claims con refs para «El avión vuela con motores»
  (airplane/fly/engine, can+uses) y «El pájaro vuela con alas»
  (bird/fly/wing), y una propuesta válida para «Los pulpos tienen tres
  corazones» (normalizada por backend a `has_quantity_heart=3`).


### S3 — Curiosidad equilibrada (30 dic 2026)

Séptima fase del plan: Meli pregunta una sola cosa cuando detecta un hueco
claro, sin interrogar ni repetirse.

- **Modelo (`models.py`, migración `0006_pending_questions`):** entidad
  `pending_questions` con `gap_type` (`missing_quantity_or_object`,
  `unknown_term`, `ambiguous_term`, `missing_alias_language`,
  `missing_private_fact`), `status` (`pending|answered|dismissed|expired`),
  `subject_concept`, `relation`, `attribute`, `language`, `question_text`,
  `context` JSONB, `asked_at`, `expires_at`, `attempts`,
  `answered_by_message`, `resolved_at`; constraint parcial de **una sola
  `pending` viva por conversación** e índices por conversación/estado y
  owner/fecha. `conversation_messages` añade `follow_up_question`;
  `accounts.User` añade `initiative_level` (`discreet|balanced|chatty`,
  defecto `balanced`, migración `accounts.0003`). `GET/PATCH /api/auth/me`
  expone y valida la preferencia.
- **Curiosidad (`worldpet/curiosity.py`):**
  - Detección determinista tras enseñanza: hecho privado incompleto
    (`user.pet.name` sin `user.pet.breed` → «¿Qué raza es Toby?»), término
    de raza desconocido (`galgo` → pregunta encadenada solo si el tope
    diario lo permite) y claim cuantitativo sin cantidad (`has_quantity_*`
    no parseable o `has_part` con posesión plural → «¿Cuántos corazones?»).
  - Detección tras pregunta: `UNKNOWN` con término extraíble → pendiente
    `unknown_term`; `AMBIGUOUS` → pendiente con candidatos; `KNOWN` con
    concepto sin alias en el idioma pedido → `missing_alias_language`.
  - Plantillas localizadas ES/EN en el backend (0 llamadas IA extra); el
    campo `follow_up_question` se separa del contenido principal y se
    persiste en el mensaje; en `unknown_term`/`ambiguous_term` la respuesta
    principal ya pregunta, así que no se duplica.
  - **Nacimiento/muerte en `_persist_pair`:** resuelve/caduca la pendiente
    anterior, caduca en silencio las ignoradas por tema nuevo y crea la
    nueva con su `follow_up_question` en la misma transacción; replay y
    `resume_memory` no la duplican. La dedupe key por conversación evita
    repetir el mismo asunto (descartado o caducado).
  - **Respuesta primero contra el hueco:** `Tres` actualiza el claim
    `has_quantity_*` con validación `parse_quantity` sin IA; raza privada
    «Es un galgo» valida hecho privado (`user_memories`), crea contribución
    enlazada y encadena la duda de `galgo`; alias de idioma añade
    `ConceptAlias` enseñado; ambigüedad selecciona candidato y responde la
    pregunta original; `unknown_term` procesa la respuesta por el pipeline
    de enseñanza normal; «no»/«pasa»/«skip» descarta la pendiente; si no
    encaja, caduca y se procesa el tema nuevo.
  - **Topes (settings P-15):** `CURIOSITY_COOLDOWN_EXCHANGES=3` (cuenta el
    turno actual como intercambio), `CURIOSITY_DAILY_LIMIT=8`,
    `CURIOSITY_TTL_MINUTES=120`; `initiative_level` modula cooldown/tope
    (discreta ×2 cooldown, ÷3 diario; charlatana ÷2 cooldown, ×2 diario)
    sin tocar la personalidad global. Métrica por filas históricas.
- **Frontend:** `MessageOut` con `follow_up_question` y UI que lo muestra
  junto a la respuesta (y lo incluye en el reloj de habla/revelado);
  selector discreto «Iniciativa de Meli» en la cuenta; `schema.d.ts`
  regenerado sin deriva.
- **Pruebas (`tests/test_curiosity_s3.py`, 10 tests):** cantidad
  pregunta/responde/replay, descarte, caducidad silenciosa, cooldown, tope
  diario, flujo privado Ana/Toby → raza → `galgo` encadenado y respondido,
  `unknown_term`, `ambiguous_term` con aclaración, `missing_alias_language`
  ES↔EN e `initiative_level`/límites. **227 backend + 77 frontend verdes**;
  `ruff`, `check`, `makemigrations --check`, `typecheck`, `build`,
  `spectacular --validate`, deriva de esquema limpias; BD local y e2e
  migradas (`worldpet.0006`, `accounts.0003`). Verificación real con
  OpenCode Go del caso incompleto «Los pulpos tienen corazones»: devolvió
  `has_part -> heart` sin cantidad, ruta cubierta por la detección
  (`missing_quantity_or_object`).


### S4 — Director de animación + vida/cuidado (30 dic 2026)

Octava fase del plan: Meli se siente viva sin IA — estados con prioridades,
cuidado real, decaimiento perezoso y caída a reposo/sueño.

- **Director puro (`apps/web/src/pet3d/director.ts`):** `PetDirector` + eventos
  (`focus/blur/interact`, `mic_start/mic_level/mic_stop`, `transcribing`,
  `send`, `response`, `speech_done/reaction`, `care`, `audio_start/end`,
  `error`, `idle_timeout`, `cancel`). Prioridades
  `error > reacción transitoria > speaking > thinking > listening > idle/sleep`
  con dwell mínimo (un estado de menor prioridad espera; uno mayor entra ya),
  reacciones con duración y sueño tras 45 s sin interacción. `App.tsx` deja de
  dispersar `setAction`: usa un único `dispatchDirector` + tick periódico;
  focus/blur, puntero/teclado, envío, respuesta, habla terminada, error y
  cuidado pasan por el director. `speech_done` mapea el outcome a la reacción
  transitoria (`actionForOutcome`).
- **Gestos/animación:** `PetAction` añade `eat`, `play`, `affection`, `sleep`;
  `GESTURES`/`REACTIONS` (`delight`) y canvas añaden respiración lenta en
  sueño, ciclo de boca al comer, salto/giro al jugar, cariño con pulso cálido
  del orbe; capas existentes (mirada ambiental, boca, parpadeo, reduced-motion,
  capacidades del rig) se mantienen. CSS de respaldo para los nuevos estados.
- **Estado vital (`services.py`):**
  `compute_pet_state` calcula energía/mood **al leer** con decaimiento
  perezoso desde la última `Contribution` tipo `care` (sin cron/Celery):
  `CARE_ENERGY_DECAY_PER_HOUR=3.0`, `CARE_SLEEP_AFTER_HOURS=8.0`,
  `CARE_HAPPY_MINUTES=45`; energía ≤20 o inactividad ≥8 h → `sleepy`; cuidado
  reciente → `happy`; el `happy` persistido caduca con la ventana.
  `apply_care` registra `Contribution(contribution_type="care",
  session_ref="care:feed|pet|play", original_text=null)` sin IA, sube
  energía (feed +15, pet +5, play +10, tope 100), pone mood `happy` y aplica
  `apply_trait_change(affection, +1)` con topes (si el tope diario se alcanza,
  el cuidado sigue siendo válido).
- **API:** `GET /api/pet` devuelve estado calculado; `POST
  /api/care/feed|pet|play` (cuenta, CSRF, `CareThrottle` `pet_care=60/min`,
  sin IA, 404 acción inválida) devuelve `{action, pet}`; `GET /api/pet/history`
  (diario público desde `Memory`, paginado) y `GET /api/concepts` (conceptos
  `accepted` paginados con aliases) implementados en S4 (no se difiere S4b).
- **Frontend cuidado:** cliente `carePet`, botones discretos
  Alimentar/Acariciar/Jugar (requieren cuenta), actualización inmediata de
  `pet` y disparo del director (`feed→eat`, `pet→affection`, `play→play`);
  textos ES/EN; `schema.d.ts` regenerado sin deriva.
- **Pruebas:** `tests/test_care_s4.py` (6 tests: permisos/acción inválida,
  cuidado sin IA con contribución/afectividad/evento, decaimiento a 10 h →
  energía 70 y `sleepy`, ventana happy, tope diario de afectividad sin
  bloquear cuidado, diario/conceptos públicos paginados) y
  `director.test.ts` (6 tests: prioridades/dwell, send/response/speech_done,
  error, cuidado, sueño/despertar, mic/cancel). **233 backend + 83 frontend
  verdes**; `ruff`, `check`, `makemigrations --check`, `typecheck`, `build`,
  `spectacular --validate` y deriva de `schema.d.ts` limpios.

### S4b — Rig de producción y animación híbrida de Meli (30 dic 2026)

Mejora real de la mascota (sin parches): Pip V4 deja de ser un modelo rígido y
pasa a ser un personaje animado por capas con esqueleto, clips autorales y
procedimiento en runtime. Sin cambios de contrato de API.

- **Blender (`art/mascot-design/legado/pip-baby-v4/build_pip_v4_character.py`):**
  esqueleto de 23 huesos (`root/hips/spine/chest/neck/head`, orejas y patas
  con 2 huesos por lado, antena/orbe y cola y bufanda con cadenas de 3), pesos
  reproducibles (rígidos para cara, gradiente para torso, distancia a segmentos
  con anclaje de base para cadenas; `WEIGHTS OK` en 35 mallas), 22 morphs
  (nuevos `joy`, `perk`, `droop`, `yawn`; `smile` también en párpado inferior;
  mirada ampliada ±18°/±13°) y 21 clips Bezier a 30 fps exportados en
  `pip_baby_v4_rig.glb` (9,3 MB, `skins: 1`, `animations: 21`).
  `pip_baby_v4_character.blend` es la copia de trabajo; renders de verificación
  en `renders/v4_anim/`. `verify_glb.py` exige los 22 morphs.
- **Runtime (`apps/web/src/pet3d/`):** `performance.ts` (catálogo de clips,
  acción→clip, `IdleScheduler` puro), `gaze.ts` (saccades + contacto visual),
  `springs.ts` (física secundaria en orejas/cola/antena/bufanda),
  `PetCanvas3D.tsx` (AnimationMixer + capas aditivas + look-at + lip-sync v2
  desde el texto real + vitalidad `mood/energy` + encadenado
  `sleep_enter→sleep_loop→wake_stretch`). `PetViewport`/`App` pasan `moodKey` y
  `speechText`; `PetDirector` duerme aunque el composer tenga foco y ajusta
  duraciones de reacción a los clips (learn 2,4 s, happy 1,6 s, curious 2,2 s,
  confused 2,4 s, play 2,6 s, affection 2,8 s). `prefers-reduced-motion` pausa
  clips y desactiva capas procedurales conservando la pose.
- **Verificación:** pruebas nuevas `performance.test.ts` (clips, scheduler,
  vitalFace, gaze, springs, lip-sync); **103 tests frontend verdes**,
  typecheck y build limpios; comprobación real en Chromium headless con
  WebGL sobre las 13 acciones + despertar, sin errores de consola y con hojas
  de contacto en `art/mascot-design/legado/pip-baby-v4/renders/v4_anim/` y capturas
  de runtime.

### S4c — Cuello/cabeza anatómicos y capa base idempotente (30 dic 2026)

Corrección del giro descontrolado de cabeza/cuello ("exorcista") observado en
runtime y mejora del comportamiento natural del cuello.

- **Causa raíz:** `PropertyMixer.apply` de Three compara la mezcla con la del
  frame anterior y no reescribe la propiedad del hueso si el resultado del
  clip no cambia (canales constantes/STEP). Al mutar `bone.quaternion` después
  de `mixer.update(dt)` para look-at y muelles, los deltas se acumulaban frame a
  frame sobre huesos constantes (p. ej. `neck` en `idle_breath`), girando la
  cabeza sin control. Además los one-shot terminaban con `enabled=false` antes
  del tick del director (250 ms) y los fades se cerraban con reloj real.
- **Corrección de capas (`poseBase.ts` + `PetCanvas3D.tsx`):** `BasePoseLayer`
  restaura la pose base limpia antes de `mixer.update` y la captura después;
  las capas aditivas se calculan siempre desde esa base. One-shot con
  `clampWhenFinished=true` (se quedan activos hasta el crossfade) y parada de
  fades en tiempo del mixer. Física secundaria acotada y sin acumulación.
- **Cuello/cabeza (`head.ts` + Blender):** `HeadController` puro con muelle
  críticamente amortiguado, límites aditivos (yaw ±20°, pitch -8/+10°, roll
  ±6°), velocidad angular acotada y reparto pecho/cuello/cabeza; pivote de
  `neck/head` bajado a z=0,56 con mezcla suave `neck/head` en la base de la
  malla Head; `sanitize_pose` acota la cadena a límites anatómicos en todos
  los clips y atenúa el yaw/roll de los clips cuyo "mirar" gobierna el
  runtime; `verify_glb.py` valida continuidad/velocidad de rotación.
- **QA:** `animationLayers.test.ts` (reproduce el bug de PropertyMixer y
  valida `BasePoseLayer`, límites/velocidad/reparto de `HeadController`),
  `verify_glb.py` (max delta de cadena ≤25°/frame), comprobación en Chromium
  con puntero en la esquina (cuello/cabeza acotados, sin acumulación ni
  errores), renders de Blender actualizados; `?debugRig=1` expone yaw/pitch/
  roll en `data-rig-*`. 109 tests frontend verdes, typecheck y build limpios;
  GLB 9,28 MB (skins 1, animaciones 21, 22 morphs).

### S4d — Paseo de Meli por la pantalla (30 dic 2026)

Capa de locomoción en pantalla separada del rig y de la animación interna.

- **Capa (`pet3d/PetRoamLayer.tsx` + `roaming.css`):** portal a `<body>` con
  capa `fixed`, `pointer-events: none` y `z-index: 30`; dentro viaja el mismo
  `.pet-frame` (póster + `PetCanvas3D` + carga), que se monta una sola vez.
  `PetViewport` reserva el hueco de casa con `.pet-home-anchor` y conserva el
  markup inline cuando no hay `document` (tests estáticos).
- **Controlador puro (`pet3d/roaming.ts`):** máquina `home → standup → move →
  dwell → return → settle → home` con límites de viewport (margen 12 px),
  obstáculos duros (controles, composer, cuidados, panel de información) y
  zonas blandas de lectura (transcript/conversaciones): puede cruzar el chat
  y usarlo como destino de paso, pero no se detiene tapando texto; en destino
  libre hace una pausa breve, gira a cámara y vuelve. Paseo local dentro de
  `.pet-scene` mientras el usuario está activo; excursión por toda la ventana
  tras **12 s de inactividad** sin puntero/teclado/rueda/input/foco.
  Cualquier actividad, escritura (`input`/`textarea`/`contenteditable`/
  `details[open]`), `action !== "idle"`, `prefers-reduced-motion` o pestaña
  oculta fuerza o mantiene en casa. La traslación va siempre a lo largo del
  rumbo; si el destino queda detrás se para y gira en el sitio y al llegar a
  casa se orienta de frente antes de sentarse.
- **Rig y clips (`build_pip_v4_character.py` → GLB 9,6 MB):** 33 huesos,
  piernas bípedas `leg_L/R_1/2` + `foot_L/R` + `toe_L/R` y brazos con
  `hand_L/R`; cuartos traseros, planta, dedos y manos repesados en
  `PipV4_Body`/`ArmSrc`; 7 clips nuevos `stand_idle`, `sit_to_stand`,
  `stand_to_sit` (5 claves con anticipación/empuje/overshoot/asentamiento),
  `walk_loop`, `trot_loop`, `turn_left`, `turn_right` (root en el sitio,
  bucles exactos; IK analítico de pierna para planta plana sin penetración,
  rodilla adelante, puntera flexible en el vuelo, brazos con hombro/codo/mano
  y torso con contragiro/balanceo) y los 21 clips de actuación conservados.
  `verify_glb.py` exige los 10 huesos nuevos, los 7 clips y los 22 morphs.
- **Runtime (`pet3d/locomotion.ts` + `PetCanvas3D`):** `LocomotionDirector`
  elige clip y `timeScale` según `active/standingUp/speed/turning/turnDir`
  con zancada calibrada (paso 0,255 w/s, trote 0,52 w/s); al cambiar
  paso↔trote se conserva la fase normalizada (`phaseMatchedTime`) para evitar
  saltos de piernas. `gaitRoot` orienta el modelo 360° con el `heading` (se ve
  de frente, perfil y espaldas); cara/mirada/boca/reacciones y muelles
  secundarios siguen por capas. El wrapper DOM solo traslada; rAF solo
  mientras camina/gira/arranca y latido de 4 Hz para descansos.
- **Verificación:** `roaming.test.ts` (22 tests) y `locomotion.test.ts` (8
  tests) cubren umbral, recorrido local, cruce del chat, zonas blandas,
  retorno por actividad/escritura/acción, reduced motion, pestaña oculta,
  energía/mood, resize, `dt` extremo, determinismo, giro en el sitio sin
  marcha atrás, orientación al llegar a casa, selección/sincronía de clips y
  emparejamiento de fase paso↔trote. **139 tests frontend verdes**, typecheck
  y build limpios; `verify_glb.py` válido (33 huesos, 28 animaciones, 22
  morphs); comprobación en Chromium headless con WebGL viendo el ciclo bípedo
  de levantarse → caminar/trotar → girar → sentarse, incluidas vistas de
  frente, perfil y espaldas, sin errores de consola. En Blender se comprobó
  que el pie de apoyo mantiene z de tobillo constante, recorre y linealmente
  durante todo el stance y que el punto más bajo del mesh Body queda 0,005–
  0,008 por encima del suelo (sin penetración).

### S7 — Auditoría de home, mundo y Meli (31 dic 2026)

Correcciones derivadas de la auditoría de solo lectura del home, el mundo y el
activo Pip V4. Sin cambios de contrato de producto.

- **Entrega (`Caddyfile` + `index.html` + `styles.css`):** `encode zstd gzip`
  con matcher explícito de Content-Type que incluye `model/gltf-binary` (Caddy
  no comprime GLB por defecto); caché inmutable un año para `/assets/*` y
  `/fonts/*`, una semana con `stale-while-revalidate` para `/pet/*` y
  `no-cache` para HTML/fallback SPA; preload de Fredoka 600 y Nunito 400/700;
  póster `pip-poster.webp` (72 KB) con fallback PNG vía `image-set()`.
- **Fuentes del activo:** los tres `.blend` de V4 se versionan en Git
  (excepciones en `.gitignore`); `SOURCE_MANIFEST.json` fija hashes de fuentes
  y GLB; `verify_sources.py` se ejecuta en el job `asset-qa` de CI.
- **Runtime (`director.ts`, `App.tsx`, `PetCanvas3D.tsx`):** `PetDirector`
  actualiza `sleepAfterMs` sin recrearse al cambiar la fase del día (conserva
  `speaking/thinking` en curso); con `prefers-reduced-motion` no se programa el
  `IdleScheduler` ni one-shots de idle y el render se limita a ~5 fps.
- **Animación (Blender):** `f8_fix_ground_penetration()` eleva la raíz de los
  8 clips con baseline de suelo hasta +0.5 mm (offset constante, bucles
  intactos); `f8_fix_arm_contact()` abre 0.08 rad los brazos en `idle_yawn`
  (frame 4) y `wake_stretch` (frames 0–11). `qa_blender_fase8.py` exige suelo
  ≥ 0 y 0 solapes sin baselines; GLB reexportado y optimizado con
  `optimize_fase6.py`, `?v=9`, **4.826.100 bytes**. Los 23 clips faciales
  portables se conservan (15,6 KB, contrato de 51 clips).
- **QA/CI:** `scripts/qa-home-smoke.mjs` (Chromium CDP: escritorio, móvil 390,
  `reduced-motion` >10 s, overflow, consola, paseo), job `home-e2e` en CI,
  `scripts/check-bundle-budget.mjs` + validación de `Caddyfile` en CI.
- **Documentación:** recuentos reales (30 morphs, 37 huesos, 28 clips
  corporales + 23 faciales portables), notas de estado de `web-visual.md` y
  `SOURCE_MANIFEST.md`; informe de cierre en
  `art/mascot-design/legado/pip-baby-v4/FASE8_REPORT.md`.
- **UX móvil:** `.pet-frame` pasa de `min(100%, 15rem, 23dvh)` a
  `min(100%, 17rem, 30dvh)` en ≤44rem (Meli pasa de 194×168 a 253×219 px en
  390×844, sin overflow y con el chat operativo).

### Saneamiento previo a la voz — OpenAPI, higiene y revisión staff (31 dic 2026)

Sin cambios de producto observables salvo la superficie staff interna; la voz
(S5–S6) queda expresamente para el siguiente plan.

- **Contrato OpenAPI reparado (la CI `contracts` estaba en rojo):**
  `constellation_view` pasaba `False` como `location` en `OpenApiParameter`
  (schema con `in: false`, endpoint ausente del `schema.d.ts` commiteado).
  Corregido con `location=QUERY, required=False`; `schema.d.ts` regenerado
  por fichero (método de CI) y tipos manuales de la constelación sustituidos
  por alias a `components`. `GET /api/auth/csrf` entra en el contrato como
  vista DRF (`getCsrfToken`) conservando cookie CSRF y cuerpo.
- **Carril OpenAI-compatible comprobado sin gasto:** tests con transporte
  falso verdes; sin `AI_API_KEY` el arranque falla con error claro y con
  clave dummy la factoría construye el adaptador. Sin llamada real: la
  decisión de proveedor público sigue siendo P-03 (puerta pre-VPS).
- **Timeout de IA unificado a 30 s** (defecto en settings, `.env.example`,
  compose prod y configs del adaptador), el valor de la demo local verificada
  (`provider-verification.md` §5). El cliente web mantiene 35 s.
- **Higiene:** `noUnusedLocals`/`noUnusedParameters` activos en el frontend
  (8 símbolos muertos eliminados); helper único `pet_not_seeded` y texto
  único de IA-no-disponible (`conversation_flow.unavailable_text`). La
  unificación mayor de plantillas por módulo queda diferida de forma explícita.
- **Personalidad:** sociabilidad +1 al responder bien una pregunta conocida
  (conversación unificada y ruta legada `ask`, tras persistir; la evaluación
  no lo invoca). Curiosidad/afectividad ya existían; topes P-07 sin calibrar.
- **Revisión staff mínima (P-09):** `/api/staff/pending-reviews` (listar,
  rechazar, aceptar reprocesando con `force_reprocess`) y retirada de claims
  (`/api/staff/claims/{id}/withdraw`), solo `is_staff` con CSRF y throttle
  `staff_review`. Detalle en `docs/architecture/teaching-and-conversation-flows.md` §8.
- **Legado declarado:** `ask`/`teach` quedan como API soportada y marcada
  como legada en OpenAPI (el spec §6.1 permite la opción explícita).

### Voz autogestionada S5–S6 (31 dic 2026)

- **Spike medido antes de construir** (`docs/voice-spike.md`, P-16 cerrado):
  STT `faster-whisper` `small` int8 (revisión fijada; `av~=16` obligatorio,
  PyAV 19 rompe al adaptador) y TTS Piper por API Python con voces
  `es_ES-davefx-medium` (CC0) y `en_US-ljspeech-medium` (dominio público;
  `lessac` descartada por su licencia de dataset). Kokoro descartado por
  peso/complejidad: Piper mide RTF ≈ 0,03. Modelos horneados en la imagen
  con SHA-256; CI construye sin modelos y prueba el motor `fake`.
- **Sidecar `apps/voice/`** (FastAPI, un solo worker, mutex sin cola ⇒
  `voice_busy`): audio como cuerpo binario crudo decodificado con PyAV a
  memoria (nunca `UploadFile` multipart, que haría spool a disco), ≤30 s y
  ≤2 MB, logs sin contenido. En producción va sin puertos (red interna).
- **Backend:** `VoiceProvider` propio con `HttpVoiceProvider` (urllib) y
  `FakeVoiceProvider`; endpoints `POST /api/voice/transcribe|synthesize`
  (cuenta, CSRF, throttles `voice_transcribe` 20/min y `voice_synthesize`
  40/min). Django mantiene el multipart en memoria
  (`FILE_UPLOAD_MAX_MEMORY_SIZE`). Sin `VOICE_ENABLED`, 503 honesto.
- **Preferencia de salida por cuenta:** `voice_output_enabled` (migración
  aditiva, defecto `False`) vía `GET/PATCH /api/auth/me`.
- **Frontend:** push-to-talk con controlador inyectable y transcripción
  editable; chunking de respuestas largas en trozos ≤500
  (`chunkSpeechText`); reproducción secuencial y cancelable por el
  `AudioContext` compartido con `worldAudio`; la boca usa nivel RMS +
  progreso del audio real y el texto se revela con ese progreso, con
  degradación al reloj estimado si la síntesis falla. Barge-in al enviar,
  abrir el micrófono o pulsar detener; reescucha desde memoria de sesión.
- **Feedback de chat y pose de pensar (31 dic 2026):** mientras `busy`, el
  chat muestra una burbuja de Meli «escribiendo» con puntos (`role="status"`,
  texto localizado, estática con movimiento reducido) y auto-scroll; el error
  de envío se pinta como burbuja de error en el chat con botón «Reintentar»
  dentro (se elimina el botón suelto del composer y las burbujas temporales
  viejas al editar). Meli no se interrumpe mientras piensa/habla: enviar,
  micrófono, cuidados y toggles quedan bloqueados hasta terminar y no hay
  botón de detener. En 3D `thinking` añade `HeadController` modo `thinking`
  (cabeza ladeada/elevada con vaivén lento) además de `think_paw`; el fallback
  CSS gana un balanceo de cuerpo. Se corrige el estado colgado tras
  transcribir (`transcribe_done` limpia `transcribing`) y la transcripción en
  vuelo se aborta con `AbortController` al cancelar/cambiar de conversación.
- **Congelación de idiomas:** no se añade ningún idioma (ni UI, ni voz, ni
  moderación) hasta cerrar todo en `es`/`en`; cuando se reabra, la oleada
  se decide con criterios explícitos (la lista objetivo actual no incluye
  `it` y queda pendiente de revisión en esa conversación).


### Fase 0 cognitiva — contrato previo a Fase 1 (31 dic 2026)

Sin cambios de comportamiento, API, UI ni migraciones. Se fija el contrato
que gobierna el aprendizaje de Meli a partir de usuarios:

- **Contrato:** `docs/architecture/cognitive-contract.md` (estados
  epistémicos, modalidad/cuantificador, `instance_of`/`subclass_of`, reglas
  de inferencia, curiosidad acotada, valores nucleares, lenguaje soez como
  término sensible no reutilizable, matriz `allow|boundary|review|block`,
  cobertura ES/EN y política conservadora para otros idiomas).
- **Módulos puros:** `epistemic.py`, `knowledge_semantics.py`,
  `curiosity_contract.py`, `safety_policy.py`; sin ORM ni efectos.
- **Corpus red-team:** `evaluation/cognitive_cases.py` con casos de
  epistemología, grafo, seguridad, curiosidad, comprensión y privacidad.
- **Línea base:** `docs/architecture/phase0-baseline.md`;
  `test_phase0_contract.py` verde y `test_cognitive_baseline.py` con 7
  `xfail` por fase. La moderación actual sigue siendo la capa mínima ES/EN
  descrita en `moderation.py` hasta Fase 1.


### Fase 1 cognitiva — ingesta epistémica y seguridad (31 dic 2026)

- **Esquema (`0007_claim_epistemic_fields`):** `knowledge_claims` añade
  `modality` (`asserted|reported` persistidos), `quantifier`
  (`universal|typical|existential|instance|unknown`) y `epistemic_status`
  (`told|supported|inferred|disputed|retracted`) con constraints; backfill
  `status=disputed → epistemic_status=disputed`. Se conserva `status` legado
  (`accepted|disputed|...`) para no romper API/UI. `withdrawClaim` marca
  también `retracted`.
- **Extracción/proveedor:** `ClaimProposal`/`KnowledgeProposal`/`TeachingResponse`
  añaden `modality` y `quantifier` por claim; el prompt pide distinguir
  afirmado/citado/hipotético/pregunta y cuantificador. Valores por defecto
  `asserted`/`typical` para compatibilidad de proveedores y fixtures.
- **Aprendizaje (`learning.py`):**
  - hipótesis o preguntas no se persisten (`reason=non_asserted_modality`);
  - `reported` se guarda con confianza ≤0.35, `modality=reported`, no corrobora
    ni contamina conflictos de creencias propias y queda fuera de la
    recuperación normal (`retrieval` excluye `reported`);
  - afirmación nueva → `told`; segunda fuente independiente → `supported`;
    conflicto → `disputed` en ambos; retirada staff → `retracted`;
  - `boundary`/`reject` de moderación no llaman a IA ni persisten texto/claims;
    `review` crea `Contribution(pending_review)` sin IA para revisión humana.
- **Moderación (`moderation.py` + `safety_policy.py`):**
  decisiones `accept|boundary|review|reject`; categorías ES/EN de discurso de
  odio, acoso, sexual con menores, autolesión, amenaza, instrucciones
  peligrosas, médico/legal (review), PII, manipulación y spam; taco ocasional
  permitido sin repetir/guardar, insulto dirigido con límite sereno, enseñanza
  de palabrota no aprendida; idiomas fuera de ES/EN en `review` conservador
  (`language` opcional en `pre_moderate`). `moderate_output` bloquea salidas
  con tacos/insultos/contenido dañino y se aplica a respuestas generadas,
  `reply` de extracción y smalltalk.
- **Evaluación y línea base:** los 5 `xfail` de Fase 1 pasan a verdes; casos de
  moderación médico/menores/terceros pasan a `PASS` y `mod_offensive` a
  `accept`; quedan 2 `xfail` de Fases 2/4. Sin cambio de contrato HTTP,
  `schema.d.ts` ni frontend.


### Hotfix 1.1 y Fase 2 cognitiva — razonador seguro (31 dic 2026)

- **Hotfix 1.1:** `moderation.py` corrige el plegado de patrones con `ñ`
  (`niños/niñas`), elimina falsos positivos de palabras ambiguas («basura»)
  fuera de insulto dirigido, mantiene el patrón dirigido para insultos;
  `learning.py` busca duplicados incluyendo `reported` y promueve
  `reported→asserted` en un único claim, filtra hechos privados hipotéticos;
  las respuestas a preguntas pendientes pasan por moderación antes de resolver
  el hueco en `conversations.py`.
- **Taxonomía:** `relations.py` reconoce `instance_of`/`subclass_of` como
  predicados canónicos separados; `is_a` queda como legado directo no
  inferible. El prompt de extracción pide la distinción instancia/clase.
- **Razonador (`reasoning.py`):** reglas `R1_class_transitivity` (máx. 3
  saltos), `R2_instance_inheritance` (propiedades `INHERITABLE_RELATIONS` y
  pertenencia transitiva) y `R3_exception_override` (excepción más específica
  con mismo objeto y polaridad opuesta; no es disputa). Conflictos entre
  padres: `multiple_inheritance_conflict`, sin elegir versión. Se respeta
  `qualifiers` (misma clave contextual) y `quantifier` (`unknown` no infiere;
  solo `universal`/`typical` se heredan). Derivados efímeros con premisas,
  regla y confianza mínima; nunca se escriben en `knowledge_claims`.
- **Aprendizaje:** antes de persistir valida que un `subclass_of` no cree ciclo
  (`taxonomy_cycle`, `REJECTED`, sin escritura).
- **Recuperación:** `retrieve_knowledge` añade derivados al contexto marcados
  `epistemic_status=inferred`; `answer_question` los pasa al proveedor con
  nota de cautela; fallback determinista verbaliza herencia (`Normalmente, …`)
  y el proveedor no confunde derivado con afirmación directa. Conflictos sin
  derivados → `DISPUTED`.
- **Tests:** nuevo `tests/test_phase2_reasoning.py` (herencia, excepción
  pingüino, transitividad/límite, ciclos, multiherencia, retracción,
  cuantificador/contexto, integración extracción/retrieval); hotfix tests en
  `test_phase1_epistemic_security.py`. Queda 1 `xfail` de Fase 4.


### Fase 3 cognitiva — memoria de trabajo, referentes e intenciones mixtas (31 dic 2026)

- **Modelo (`0008_conversation_working_memory`):** `Conversation.working_memory`
  JSON privado (`active_concepts` máx. 8, `last_topic`, `last_intent`), nunca
  serializado en API ni usado como conocimiento global.
- **`working_memory.py`:** normalización/actualización determinista con
  conceptos recientes al frente y sin duplicados.
- **Referentes (`retrieval.py`):** si no hay concepto explícito y la pregunta
  es de seguimiento («y…», anáforas, «el otro/los dos»), se resuelve desde la
  memoria de trabajo; `used_referents` interno. Un tema desconocido nuevo no
  se secuestra con el referente anterior. El historial reciente acotado se
  mantiene solo para redacción.
- **Mensajes mixtos (`conversation_flow.split_mixed_message`):** separa
  enseñanza + pregunta; se procesa con la única llamada de extracción y la
  pregunta incrustada se responde con recuperación determinista (0 llamadas
  extra), preservando el texto completo del usuario, idempotencia y
  actualización de memoria de trabajo. No se añaden preguntas de curiosidad
  encadenadas en un turno mixto.
- **Revisión Fase 2 + hotfix:** patrón de insulto dirigido sin falsos
  positivos con `es/son` sobre objetos; tests de `razonador` revisados sin
  regresiones.
- **Tests:** `tests/test_phase3_working_memory.py` (estado, split, referente
  ES, «el otro», mensaje mixto con 1 sola llamada) y ampliación de hotfix en
  `test_phase1_epistemic_security.py`. Queda 1 `xfail` de Fase 4.


### Fase 4 cognitiva — curiosidad con duda y sin cadenas (31 dic 2026)

- **Modelo (`0009_pending_question_cognitive_gaps`):** `PENDING_GAP_TYPES`
  añade `contradiction`, `missing_relation`, `low_confidence`,
  `unanswered_user_question`.
- **Contradicción:** `plan_after_dispute` crea una pregunta neutra con las
  versiones en `context.options` (no visibles en el texto); `answer_contradiction`
  acepta ordinal/valor (con comparación sin tildes), elige un claim
  (`accepted/supported`, fuente nueva) y retira los demás (`rejected/retracted`);
  si no coincide, caduca y sigue el flujo normal.
- **Relación faltante:** `plan_after_teaching` detecta `has_part` sin `uses` y
  pregunta para qué se usa; la respuesta se convierte en frase de enseñanza y
  pasa por `learning.teach_pet` (extracción/validación, 1 llamada).
- **Baja confianza:** claims aceptados con confianza inferior a
  `CURIOSITY_LOW_CONFIDENCE_MAX` (0,45) piden confirmación; un «sí» añade
  fuente y sube confianza (tope 0,95).
- **Pregunta no respondida:** `plan_after_question` crea
  `unanswered_user_question` con concepto/término/hash, sin guardar el texto
  literal; al llegar la enseñanza se resuelve como respondida.
- **Sin cadenas:** `plan_after_pending_private` devuelve `None`; responder una
  pregunta de Meli no encadena otra inmediata. Se mantienen cooldown, tope
  diario, descartes y preferencia de iniciativa.
- **Tests:** nuevo `tests/test_phase4_curiosity_doubt.py` (contradicción,
  relación faltante, confianza y pregunta no respondida) y ajuste del test de
  cadena de curiosidad; `test_cognitive_baseline.py` queda sin `xfail`.
  Total: 311 tests backend verdes.



### Voz propia de Meli — Kokoro-ONNX + perfil `meli-v1` (31 dic 2026)

- **Decisión (P-16 ampliado):** el TTS por defecto del sidecar pasa de Piper
  (dos voces fijas y de género distinto por idioma) a **Kokoro-ONNX** con un
  perfil versionado `apps/voice/voices/meli-v1.json` que mezcla voicepacks por
  idioma (ES y EN) para dar a Meli una identidad consistente, neutra-femenina.
  Piper se conserva como respaldo con `VOICE_TTS_ENGINE=piper`.
- **Sidecar (`apps/voice/app.py`):** `KokoroTts` (sesión ONNX con hilos
  acotados, carga al arrancar, mezcla de estilos con pesos normalizados,
  WAV PCM16 en memoria), `PiperTts`, selector `build_tts_engine()`,
  `load_voice_profile()`/`blend_voices()` con validación y `RealEngine`
  delegando TTS. La API `/v1/synthesize`, Django y el frontend no cambian;
  audio efímero y mutex intactos.
- **Dependencias/imagen:** `kokoro-onnx==0.7.0` en `apps/voice/pyproject.toml`
  (lock actualizado); `Dockerfile` hornea `kokoro-v1.0.fp16.onnx` y
  `voices-v1.0.bin` con SHA-256 fijados, copia `voices/` y fija por defecto
  `VOICE_TTS_ENGINE=kokoro` y `VOICE_PROFILE_PATH=/app/voices/meli-v1.json`.
  `docker-compose{,.prod}.yml` pasan `VOICE_TTS_ENGINE`; `.env.example` lo
  documenta.
- **Mediciones:** `docs/voice-spike.md` (sección 31 dic 2026); muestra
  end-to-end ES/EN con RTF ~0,25–0,32 a 4 hilos y ~945 MB RSS con STT+TTS.
  Licencias: kokoro-onnx MIT, Kokoro Apache-2.0, espeak-ng GPL-3.0 (runtime).
- **Tests:** nuevo `apps/voice/tests/test_meli_profile.py` (perfil, mezcla,
  rechazos, selector de motor, WAV PCM16); sidecar 23 tests verdes.
- **Pendiente:** escucha humana a ciegas del promotor para congelar la receta
  y medición de latencia en el VPS objetivo (4 vCPU).


### Fase 5 cognitiva — consolidación, calibración y semántica (31 dic 2026)

- **Modelo (`0010_claim_source_modality`):** `ClaimSource.modality`
  (`asserted|reported`); una cita no corrobora una creencia propia.
- **Consolidación (`consolidation.py`):** identidades independientes por
  cuenta/sesión/anon, bonus 0.05 por fuente independiente con tope 0.40,
  ráfaga sospechosa ≥3 fuentes en 30 min ⇒ no `supported` y bonus ×0.25;
  `reported` con tope 0.35; respeta `disputed`/`retracted`; recálculo en
  duplicados de `learning.py` y comando `consolidate_memory [--dry-run]`.
- **Calibración:** `MemoryClaim.confidence_band` en el prompt
  (`firm/tentative/doubtful`) con instrucciones de cautela proporcional.
- **Semántica:** expansión de búsqueda por sinónimos ES/EN controlados
  (`textnorm.synonym_group`), ambigua si dos conceptos comparten grupo.
- **Tests:** `test_phase5_consolidation_calibration.py`; suite backend 317
  verdes. Evaluación real pendiente de autorización de llamadas de pago.


### Hotfix de enrutamiento social/preguntas (31 dic 2026)

Corrige la conversación real reportada tras Fase 5:

- `conversation_flow`: normaliza la abreviatura `q` → `que`; amplía
  `_SOCIAL_PRESENCE_RE` («me escuchas», «me oyes bien», etc.); busca temas de
  autoconocimiento por segmentos («estoy bien. q edad tienes?» → `age`);
  añade prefijo interrogativo sin `?` (`de que color es…`) y prefijo de estado
  al responder temas sociales.
- `conversations`: si `learning.teach_pet` devuelve
  `reason=non_asserted_modality` en modo auto, la frase se reenruta como
  pregunta con recuperación determinista (0 llamada IA extra), conserva el
  mensaje del usuario, actualiza memoria de trabajo y no muestra el texto
  técnico de rechazo. `unanswered_user_question` solo pasa a respondida si la
  enseñanza se acepta, nunca por otra pregunta/rechazo.
- Frontend: `chipForOutcome` deja de pintar chips técnicos («No incorporado»,
  «En disputa», etc.) en el transcript; los estados siguen en la API/memoria.
- Tests nuevos: `tests/test_question_routing_fixes.py` (presencia 0 IA, estado
  + edad, `q` + origen sin `?`, pregunta sin `?`, reenrutado con mensaje
  preservado y pending no marcada respondida). Suite backend 325 verdes;
  frontend 217 verdes.



### Laboratorio de voz provisional y base castellana (31 dic 2026)

- **Selector provisional (solo DEV):** campo opcional `preset` en
  `/api/voice/synthesize` y `/v1/synthesize`; `VOICE_LAB_ENABLED=true` carga
  `apps/voice/voices/lab/*.json`. La UI (`import.meta.env.DEV`) muestra
  `Voz (lab)` + `Probar voz`; persistencia en `localStorage`; `voiceOutput.clear()`
  invalida la caché al cambiar de preset. En producción el flag está apagado
  y el bloque no se renderiza.
- **Etapa de personaje:** `apps/voice/character.py` con `pyworld==0.3.5`
  (compilado en etapa `deps` del Dockerfile) y `setuptools<81`; aplica pitch,
  formantes, rango, aire y EQ; validada por perfil (`character`) y testeada.
- **Base castellana:** los presets de laboratorio pasan a Piper
  `es_ES-sharvard-medium` (speaker 1 femenina, CC-BY 3.0) + EN
  `en_US-ljspeech-medium` (dominio público); `TtsRouter` enruta presets
  Kokoro/Piper. Kokoro `meli-v1` sigue siendo el preset por defecto hasta
  elegir `meli-v2`.
- **Tests:** sidecar 35 verdes; backend 319; frontend 217; typecheck, build,
  esquema sin deriva.


### Naturalidad conversacional: saludo único, fallback y taxonomía (31 dic 2026)

- **Saludo único:** `style_guard.py` elimina saludos/vocativos iniciales repetidos
  («Hola, Rubén…», «Rubén, …») cuando ya existe un mensaje previo de Meli; el
  prompt recibe `greeting_allowed` y las reglas de voz prohíben volver a saludar
  o repetir el nombre. `working_memory` registra `assistant_turns` y `greeted`.
  Se permite saludar de nuevo solo si el usuario vuelve a saludar explícitamente.
- **Fallback natural (`retrieval.py`):** mapa ES/EN completo de relaciones
  (incluye `instance_of/subclass_of`), artículo/concordancia básica, sin
  identificadores crudos, `Normalmente/Usually` solo en derivados `typical`, y
  priorización por relación relevante a la pregunta (p. ej. `can` en «¿puede
  volar?»), limitando a 3 frases y evitando ruido de definiciones.
- **Taxonomía real:** prompt de extracción con ejemplos explícitos
  singular→`instance_of` / plural→`subclass_of`. Verificado con 2 llamadas
  reales: «El axolote es un anfibio» → `instance_of`; «Las aves son animales»
  → `subclass_of`.
- **Tests:** `tests/test_conversation_style.py` (fallback, mixed axolote,
  saludo único, working memory); suite backend 331 verdes y frontend 217
  verdes.



### Laboratorio ZONOS3-Mini (v5, 31 dic 2026)

- **Motivo:** los presets DSP sobre Piper (`D1–D4`) seguían sonando a humano
  modificado; se prueba **ZONOS3-Mini** (Apache 2.0 pesos, MIT runtime ggml)
  en servidor local de laboratorio (`scripts/zonos-lab.sh`, puerto 1919).
- **Sidecar:** `ZonosTts` (HTTP interno, `VOICE_ZONOS_URL`, timeout 60 s) y
  perfiles `tts:"zonos"` con `speaker_id`, `seed`, `controls` y
  `language_controls`; `TtsRouter` ahora enruta Kokoro/Piper/Zonos. Backend y
  frontend solo cambian la lista de presets del selector de laboratorio.
- **Compose dev:** `VOICE_ZONOS_URL` y `extra_hosts: host-gateway` solo en el
  servicio `voice` de desarrollo; producción no cambia (lab apagado).
- **Tests:** sidecar 39 verdes (incluye ZonosTts y perfiles Z); frontend 217;
  typecheck OK. Medición y licencias en `docs/voice-spike.md`.


### Mastering y variantes Z1a–Z1d (v6, 31 dic 2026)

- **`apps/voice/mastering.py`:** cadena numpy determinista de mastering
  (EQ suave, compresor 2:1, normalización −1 dBFS, fades y dither TPDF);
  activada por perfil Zonos con `"mastering": true`. Tests propios.
- **Perfiles Zonos:** `speaker_embedding_base64` opcional (`.npy` base64
  validado) para voces derivadas; `Z1_peluche` (ref), `Z1b_suave` (seed 123),
  `Z1c_mezcla` (emb blend 50/50 castellano, seed 42), `Z1d_castellano`
  (emb castellano 100 %). Referencia castellana sintética de Piper sharvard
  (CC-BY 3.0); sin voces reales clonadas.
- **Decoder full_mr:** evaluado offline con `zac.full.gguf`; demasiado lento
  (10–24 s/frase) y 6,4 GB RSS en CPU → fuera de la app; solo muestras Z1a.
  El servidor de laboratorio usa `zac-keep2` (~1,9 GB RSS).
- **Tests:** sidecar 43, frontend 217, typecheck OK.

### Reordenado v0.7 núcleo, transparencia de IA, anti-trolls y beta (31 dic 2026)

- **Spec reordenado:** `PROJECT_SPEC.md` pasa a v0.7 (núcleo). El acompañamiento
  de salud/hábitos/tratamientos sale a `docs/architecture/companion-health.md`
  (visión futura, fuera del lanzamiento y de la beta). Las notas de versión se
  separan a `docs/spec-changelog.md`; se corrige la numeración duplicada de §18
  y las referencias «implementado en Fase 3» de §6.1/§12. Se corrige la
  contradicción de presupuesto: excepción acotada y cacheada de máximo 2
  llamadas solo para resolución de concepto sin alias (§7/§10.1).
- **Transparencia de IA:** aviso visible y persistente en el composer ES/EN
  («Meli es una inteligencia artificial, no una persona ni un profesional…»),
  tema de autoconocimiento determinista `ai` («¿eres humana/IA/robot?» → 0 IA)
  y nota `docs/legal/AI_TRANSPARENCY.md` (obligación UE aplicable desde el
  2-8-2026). Identidad también menciona que es una IA.
- **Retirada por cuenta (anti-trolls):** `worldpet/retraction.py`,
  `POST /api/staff/users/{id}/withdraw-contributions` (solo staff): marca
  aportaciones `withdrawn`, recalcula claims con fuentes activas restantes
  (`supported`→`told` con menor confianza) y deja `rejected`/`retracted` si no
  queda ninguna; `consolidation.compute_claim_standing` ignora aportaciones
  inactivas/rechazadas. Idempotente y sin borrar historia. La baja de cuenta
  mantiene la anonimización.
- **Crisis en el núcleo:** `moderation.response_text` devuelve plantilla
  determinista de apoyo y derivación para `SELF_HARM` en ES/EN (112/024, 911/988)
  en vez de rechazo genérico; 0 IA; el texto de crisis no se guarda como
  conocimiento. Limitación reconocida: detección por palabras clave ES/EN, no
  cobertura universal (queda documentado).
- **Prueba limitada sin cuenta (beta cerrada):** flag
  `TRIAL_ASK_ENABLED=false` por defecto; `TRIAL_ASK_MAX_PER_SESSION=2`;
  `POST /api/trial/ask` público con throttle `trial_ask` (10/día/IP) y límite
  por cookie opaca; solo memoria global, sin guardar pregunta/conversación ni
  enseñar ni voz; UI permite escribir en el composer anónimo cuando el flag está
  activo y pide login al agotar. Runbook en `docs/beta/closed-beta.md`.
- **Sin tocar OpenCode Go:** proveedor/configuración actuales intactos; la
  evaluación comparativa y adaptadores OpenRouter/local (Fase 3) quedan
  pospuestos por decisión del promotor.
- **Verificación:** suite backend/frontend, typecheck, build, check, migrations
  y ruff verdes; esquema OpenAPI regenerado (`TrialAskResponse`,
  `trial_ask_enabled`, endpoint staff y trial).
