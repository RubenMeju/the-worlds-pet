# Plan por fases seguras — producto vivo de THE WORLD'S PET (v0.6)

**Estado:** plan acordado con el promotor (30 dic 2026), pendiente de ejecución.
**Norma rectora:** `PROJECT_SPEC.md` v0.6. Este documento es operativo y no
contradice el spec; si hay duda, manda el spec y se corrige aquí.
**Base de código:** backend Django 5.2/DRF + PostgreSQL 17; frontend React 19 +
Vite + Three.js vanilla; Pip V8 con 30 morphs, 50 huesos y 54 clips (31 corporales + 23 faciales portables)
(`apps/web/public/pet/pip-baby-v8-rig.glb` + LOD `pip-baby-v8-lod.glb`).
**Modo de trabajo:** desarrollo y pruebas **en el PC del promotor**; la
suscripción actual de OpenCode Go se mantiene como proveedor de prototipo hasta
terminar; el VPS (Fase 7 del spec) queda detrás de una puerta pre-VPS explícita.

## 1. Decisiones cerradas (no se reabren)

1. **Voz 100 % autogestionada** (STT/TTS locales en CPU, sidecar propio, sin
   APIs de voz en la nube, audio efímero nunca almacenado ni enviado a
   terceros).
2. **Memoria privada por usuario** además de la memoria colectiva mundial, con
   transparencia y borrado por el dueño y aislamiento estricto entre cuentas.
3. **Iniciativa intermedia:** Meli pregunta cuando hay un hueco claro, un hueco
   por vez, con cooldown/topes/caducidad y preferencia por usuario
   (`discreet|balanced|chatty`, por defecto `balanced`).
4. **Una sola mascota: Meli (activo 3D Pip V4).** Fuera el selector de criaturas
   y los assets temporales del runtime; semilla nueva con nombre `Meli`.
5. **La boca de Meli se mueve al hablar** también en modo texto (reloj de habla
   estimado + revelado progresivo), y con audio real (RMS) en modo voz.
6. **Desarrollo/pruebas en el PC**; el VPS se aborda al terminar el producto,
   con el sidecar de voz dimensionado en CPU-only con techos escritos.
7. **Proveedor de cerebro:** se mantiene la suscripción actual (OpenCode Go)
   durante todo el desarrollo; la decisión para público (P-03) es puerta
   pre-VPS.
8. **Hablar exige cuenta** (registrada); enseñar a la memoria colectiva exige
   email verificado; los recuerdos privados solo se leen/escriben con la
   propia cuenta.
9. **Nombre y lore (confirmado 30 dic 2026): mascota Meli, planeta Valo.**
   Meli = *miel* en griego (orbe dorado, parche crema, peluche); Valo = *luz*
   en finés (halo, mundo de luz lenta y noche índigo). Canon narrativo en
   `docs/lore/MELI_AND_VALO.md`; constantes en `worldpet/lore.py`.
10. **Autoconocimiento desde el minuto 0 (`self_model.py`, 0 IA):** identidad,
    origen, edad terrestre y de Valo (1 día terrestre = 1 mes de Valo; 12 días
    = 1 año), nacimiento, dueño/comunidad, capacidades, presencia, bienestar,
    conteo real de lo aprendido y estado de la persona («me encuentro bien
    hoy») con respuestas empáticas sin extracción.

## 2. Arquitectura de un turno (con presupuesto de IA)

```text
Persona (texto escrito o voz, siempre con cuenta)
  → [voz] micrófono push-to-talk (audio efímero) → POST /api/voice/transcribe
     → sidecar STT local → transcripción editable en el composer
  → POST /api/conversations/{id}/messages   (único envío; sin toggle enseñar/preguntar)
  → backend: moderación previa → intención + ámbito → ¿responde a pending_question?
       · saludo/cuidado/emoción/plantilla → 0 llamadas IA
       · enseñanza/afirmación              → 1 llamada extracción (intención+ámbito+
                                              claims+hechos privados propuestos)
       · pregunta con memoria conocida     → 1 llamada generación (texto + refs +
                                              follow_up_question propuesto)
       · desconocido/ambiguo/disputado     → 0 llamadas (plantilla + hueco para §8.1)
  → respuesta (máx. 1 follow_up_question, creada atómicamente en _persist_pair)
  → [voz] POST /api/voice/synthesize → sidecar TTS local → WAV efímero → altavoz
  → director de animación: listening → thinking → speaking (boca) → reacción → reposo
```

**Regla dura (§10.1 del spec):** nunca encadenar clasificación → extracción →
generación en el mismo turno. Si un caso dudoso lo exigiría, se degrada a
plantilla o se pide aclaración. Los tests verifican el gasto de cada caso.

**Degradado:** sin IA configurada o con fallo del proveedor, el turno responde
con plantillas del backend y memoria almacenada; sin sidecar de voz, 503
`voice_unavailable` y la conversación de texto sigue completa.

## 3. Definición de «hecho» por sprint (aplica a todos)

- Tests backend y frontend verdes; `pnpm typecheck`, `pnpm build`, `manage.py
  check`, `makemigrations --check` limpios; `pnpm api:check`.
- Si cambió la API: `schema.d.ts` regenerado y **sin deriva** (check en CI).
- Toda clave UI nueva entra con paridad ES/EN (el test existente lo exige).
- Si cambió el comportamiento observable: entrada en
  `docs/implementation-decisions.md` y actualización del `README.md` (estado).
- Ninguna prueba de CI usa red, micrófono, altavoz, modelos de voz ni BD de
  desarrollo (fakes/inyección, patrón `AIProvider`).
- Cada fase tiene su **verificación ejecutable** y su **puerta** al final: no se
  pasa a la siguiente sin superarla o registrar por qué no se superó.

## 4. Fases

### S0 — Saneamiento y red de seguridad (bloqueante)

**Objetivo:** dejar el repositorio arrancando de verdad en modo producción y
con CI, antes de añadir cualquier función.

Tareas:
1. `apps/api/Dockerfile`: copiar `accounts` (hoy la imagen falla al arrancar:
   `ModuleNotFoundError: No module named 'accounts'`). Revisar que la copia
   cubra todo `apps/api` necesario.
2. `docker-compose.prod.yml`: igualar con `.env.example` — SMTP/email
   (`EMAIL_BACKEND`, `EMAIL_HOST`, `DEFAULT_FROM_EMAIL`…, obligatorios con
   `DEBUG=false`), `FRONTEND_BASE_URL`, `OPENCODE_API_FORMAT`,
   `OPENCODE_SESSION_ID`, `OPENCODE_BASE_URL` correcta (sin `/openai/v1`),
   carril `openai-compatible`, precios, límites/longitudes.
3. Smoke test de arranque en Docker con `DEBUG=false`: `check`, `migrate`,
   `seed_pet`, arranque Gunicorn y `GET /health` + `GET /api/pet`.
4. AUD-02 (hardening `--deploy`): `XFrameOptionsMiddleware`, HSTS,
   `SECURE_PROXY_SSL_HEADER` tras Caddy, cookies `Secure` efectivas en prod;
   `check --deploy` sin warnings en simulación prod.
5. Caché de throttles compartida entre procesos: `DatabaseCache` (sin Redis ni
   Celery) y migración de caché si hace falta; un solo worker no es excusa si
   Gunicorn usa 2.
6. CI mínima en GitHub Actions: servicios PostgreSQL + env dummy
   (`DJANGO_SECRET_KEY`, `DATABASE_URL` a la BD de servicio), pasos `pnpm test`,
   `pnpm typecheck`, `pnpm build`, `manage.py check`,
   `makemigrations --check --dry-run`, `spectacular --validate` + check de
   deriva de `schema.d.ts`, `ruff check` y `pip-audit`/`pnpm audit`.
   Añadir `ruff` a dev deps y `pyproject.toml` si no está.
7. Revisar el `README.md` de estado para que deje de mentir (ver S1/README).

**Aceptación / puerta:** imagen API prod construye y arranca con `DEBUG=false`
y responde `/health`; `check --deploy` limpio; CI verde en un PR de prueba.
**Riesgo/rollback:** cambios de config aislados; si `DatabaseCache` ralentiza,
revertir a LocMem solo en desarrollo (nunca en prod).

### S1 — Meli único y boca que habla (modo texto)

**Objetivo:** una sola criatura en runtime y la boca de Meli animada al
«hablar» por texto, sin esperar a la voz.

Tareas:
1. Runtime único: `expressions.ts` con una sola criatura constante (Pip V4,
   `pip-baby-v4-rig.glb?v=2`); retirar de `apps/web/public/pet` las criaturas
   Claude (`pet/claude/*`), Pip V2/V3, el V4 sin rig y avatares
   Nimbo/Lumi/Mo; quitar de `PetViewport` el selector «Elige tu mascota», el
   desplegable de evaluación/gestos y los overrides por query (`?creature=`,
   `?gesture=`). El CSS queda solo como fallback sin WebGL/modelo (sin toggle
   2D/3D de usuario). Las fuentes de arte siguen en `art/`, fuera del runtime.
   Objetivo de dist: de ~19 MB de GLB a ~6 MB.
2. Semilla nueva: nombre `Meli` en `services.initialize_pet` (y test). La BD
   local ya sembrada «Mascota» no se toca automáticamente: renombrar en S1 es
   un comando/dato del operador documentado (un solo `UPDATE` revisado, sin
   migración de datos que sorprenda a otros entornos).
3. `PetAction` + gesto `speaking`: capa pura `speechMouth(level, t)` en
   `rig.ts` (ataque/liberación suaves, morphs `o`/`tiny`/`wavy` de boca) que
   **se mezcla sobre** la boca del gesto base (no la sustituye: la sonrisa de
   `happy` sobrevive) y conserva párpados/cejas/mirada; `composeMorphWeights`
   normaliza la suma de apertura como hoy. Tests en `rig.test.ts`.
4. Reloj de habla estimado desde el texto: duración ∝ longitud, ritmo
   silábico determinista, pausas en puntuación; expone progreso y nivel 0..1
   para la boca y para el revelado del texto en el transcript (el texto se
   revela de forma progresiva sincronizada: no se lee completo mientras la
   boca sigue hablando).
5. `prefers-reduced-motion`: se atenúa el movimiento de boca (pose fija o
   amplitud mínima), sin aleteo.
6. README: estado real al día (cuentas, conversaciones, 3D Pip V4).

**Aceptación:** al responder por texto, Meli abre/cierra la boca durante ~la
duración estimada del texto, el texto aparece progresivamente y al terminar
vuelve a su gesto base; sin WebGL el fallback CSS es digno y cubre `speaking`;
ninguna criatura alternativa accesible desde la UI.

### S2a — Memoria privada + privacidad operable

**Objetivo:** que Meli recuerde cosas de una cuenta en privado, con aislamiento
y borrado reales, **desde los `kind` actuales** (el toggle aún existe).

Tareas:
1. Modelo y migración `user_memories`: `owner` (CASCADE), `entity_key`
   normalizada, `fact_type` de **catálogo cerrado del backend** (no libre del
   modelo), `value_text`, `value_language`, `confidence`, `source_message`,
   `valid_from`/`valid_to` (supersesión), timestamps; único vigente por
   `(owner, entity_key, fact_type)`; índices.
2. Servicio `private_memory.py` (Python puro): catálogo v1 inicial — como
   mínimo `user.name`, `user.pet.name`, `user.pet.breed`, `user.like` (el
   catálogo final lo fija el promotor en P-15; lo que no encaje no se destila a
   memoria privada v1). Extracción de hechos privados: el proveedor propone
   `scope` + hechos; el backend valida con reglas (primera persona/posesivo/
   entidad personal → privado salvo indicación; universal → colectivo solo con
   cuenta verificada). «Mi perro se llama Toby» se destila a
   `entity=pet:toby, fact_type=user.pet.name` o similar; **no** crea claim
   colectivo.
3. Contexto al responder: hechos privados del propio usuario, **relevancia
   mínima**: `user.name` siempre (para saludo), el resto solo si el mensaje
   menciona la entidad/asunto o un término relacionado; sección separada y
   etiquetada con refs validadas (subconjunto permitido), sin mezclarse con
   claims globales. El historial reciente de *esta* conversación puede usarse
   para redacción, nunca como conocimiento global.
4. Endpoints `GET /api/me/memories`, `DELETE /api/me/memories/{id}` (y
   corrección = crear nueva versión vigente) con `IsAuthenticated`, throttle y
   ownership; UI «Lo que Meli recuerda de ti» (listar/borrar) en el panel de
   cuenta, i18n ES/EN.
5. Borrar conversación de origen borra el recuerdo derivado (FK/on_delete o
   servicio); verificar.
6. **Baja de cuenta** (`POST /api/auth/delete-account` o equivalente, con
   confirmación de contraseña, throttle): borra conversaciones, mensajes,
   operaciones y memorias privadas; revoca sesiones/tokens; `submitted_by`
   queda `SET_NULL` (procedencia anónima) sin borrar conocimiento aceptado.
   UI y tests.
7. Moderación previa también en preguntas y en texto transcrito; una pregunta
   rechazada por PII no se conserva en el historial (misma regla que
   enseñanzas). Ajustar `retrieval`/`conversations` y tests.
8. Refuerzo del aprendizaje: `learning.py` deja de usar `.first()` ante alias
   ambiguos para `_resolve_object_concept` (eligir por clave exacta o marcar
   pendiente; nunca un concepto arbitrario).

**Aceptación:** «Mi perro se llama Toby» con cuenta A → lo recuerda con A y
nunca con B ni en memoria colectiva; listar y borrar en UI funciona;
borrar la conversación origen elimina el recuerdo derivado; borrar la cuenta
elimina todo lo privado y anonimiza procedencia; pregunta con PII se rechaza y
no queda en historial; tests de aislamiento entre usuarios.

### S2b — Conversación natural (un único envío)

**Objetivo:** quitar el toggle enseñar/preguntar y unificar intención/ámbito en
el backend, con presupuesto de llamadas respetado.

Tareas:
1. Esquema de frontera IA ampliado (Pydantic) en la misma llamada de
   extracción: intención propuesta, ámbito, hechos privados, y en generación:
   `follow_up_question` propuesto. Un solo schema por operación.
2. `conversations.py` / servicio conversacional: entrada sin `kind` obligatorio
   (campo opcional transitorio para clientes viejos; nuevo cálculo de
   `payload_hash` compatible con lo ya guardado). Flujo: moderación →
   intención por reglas deterministas (saludo, cuidado, emoción, pregunta,
   afirmación, manipulación) y solo con 1 llamada cuando hace falta →
   pipeline actual de enseñanza (ámbito validado) o retrieval (global +
   privado relevante).
3. **Retirar** (o declarar soportadas) las rutas legacy `/api/ask` y
   `/api/interactions/teach` y el cliente muerto `askPet/teachPet` (que ni
   envía CSRF) en el mismo sprint en que el composer único las sustituya.
   `schema.d.ts` regenerado; tests de contrato actualizados.
4. Frontend: composer único sin toggle; `mode` desaparece; los avisos de
   «verifica tu email para enseñar» aplican solo cuando la intención es
   enseñar; el backend indica la intención/resultado para la UI.
5. Tests de gasto: saludo/cuidado/manipulación = 0 llamadas; enseñanza y
   pregunta con memoria = 1 llamada; nunca 2 encadenadas.

**Aceptación:** «Hola» responde sin IA; «Los pulpos tienen tres corazones»
(verificado) enseña y se recupera en inglés; «¿Cuántos corazones tiene un
pulpo?» responde desde memoria con 1 llamada; «Mi perro se llama Toby» va a
memoria privada (S2a) sin tocar lo colectivo; no existe toggle en la UI.

### S2c — Hotfix social/estado + autoconocimiento Meli/Valo + renombrado

**Objetivo:** que Meli se conozca a sí misma desde el primer día y que las
frases de estado/ánimo de la persona no acaben en extracción ni en error de IA.

Tareas:
1. **Estado de la persona (`conversation_flow.py`):** reglas ES/EN para
   afirmaciones como «me encuentro bien hoy», «estoy cansado», «no estoy
   bien», «I'm fine», «I feel sad», etc. → intención `social`, respuesta
   empática localizada (positiva/negativa), 0 llamadas IA, nunca a `teach`,
   sin persistir como memoria.
2. **Autoconocimiento (`self_model.py` + `lore.py`):** identidad («¿quién
   eres?», «¿cómo te llamas?»), edad terrestre/Valo («¿qué edad tienes?»,
   «q edad tienes?»), nacimiento, origen/planeta Valo, dueño/comunidad,
   cuánto ha aprendido (conteo real de Concept/Claim/Memory), capacidades,
   presencia y bienestar, en ES/EN, 0 IA. La edad usa `Pet.birth_date` y
   fechas del calendario real; nunca se guarda como `KnowledgeClaim`.
3. **Lore y renombrado:** `docs/lore/MELI_AND_VALO.md`; semilla `Meli` en
   `services.initialize_pet`; BD local actualizada con un `UPDATE` revisado
   (`Pip`→`Meli`); textos visibles de frontend/i18n, tests y docs
   actualizados (el activo de arte conserva su nombre `Pip V4` /
   `pip-baby-v4-rig.glb`).
4. **Contrato y pruebas:** `schema.d.ts` sin deriva (comentario OpenAPI);
   tests de intención/estado, edades con fechas congeladas, respuestas de
   autoconocimiento con datos reales, 0 IA y 0 escrituras; verificación real
   con OpenCode Go de extracción («Los pulpos…», «Me llamo…», «Mi perro…») y
   diagnóstico si reaparece `invalid_response`.

**Aceptación:** «me encuentro bien hoy» responde con empatía sin error ni
llamada IA; «¿qué edad tienes?», «¿quién eres?», «¿de dónde vienes?»,
«¿tienes dueño?» y «¿cuánto has aprendido?» responden con datos reales de
Meli/Valo; los tests están verdes y el esquema no tiene deriva.

### S2d — Núcleo de aprendizaje relacional y escalable

**Objetivo:** pasar de «afirmaciones sueltas por concepto» a una red de
conocimiento capaz de integrar enseñanzas de varios usuarios, relacionar
conceptos y comparar marcos (p. ej. avión y pájaro: ambos vuelan, pero con
motor y con alas), sin crear reglas por tema.

Tareas:
1. **Memoria más expresiva (aditiva):** `knowledge_claims` añade
   `qualifiers` (contexto: instrumento, actividad, lugar…), `polaridad`
   (`affirm|deny`) e índice inverso `(relation, object_concept)`; se
   mantiene todo lo existente. Los predicados canónicos (`is_a`, `can`,
   `has_part`, `uses`, `lives_in`, `located_in`, `made_of`, `causes`,
   `has_quantity_*`, `has_property`) y los conceptos de acción/propiedad
   (`volar`, `motor`, `ala`…) se guardan como conceptos y claims normales.
2. **Propuesta multi-concepto (1 llamada IA):** la frontera Pydantic admite
   varios conceptos con referencias locales (`ref`) y claims que enlazan
   sujeto/objeto por `subject_ref`/`object_ref`, además de `qualifiers` y
   `polarity`; sigue aceptando el formato legado. El backend pasa al
   extractor candidatos existentes (por alias/términos del texto) para que
   enlace con conceptos ya conocidos en vez de duplicarlos; valida que las
   referencias sean suyas.
3. **Integración determinista:** resuelve todos los conceptos de la
   propuesta (clave canónica, alias, variantes y `candidate_id` validado),
   crea/reutiliza aliases, persiste claims multi-sujeto y compara duplicados
   y contradicciones **incluyendo qualifiers y polaridad**: mismo contexto y
   objeto/polaridad = corroboración; mismo contexto y distinto objeto o
   polaridad = disputa; distinto contexto = conviven. Ninguna fusión ciega
   de homónimos.
4. **Recuperación relacional:** resolver varios conceptos mencionados en una
   pregunta (sin convertirlos en ambiguos si son términos distintos),
   recuperar sus claims con sujeto/qualifiers/polaridad, responder
   comparaciones y consultas inversas («¿qué puede volar?» → avión, pájaro)
   usando el grafo; el generador recibe solo claims autorizados con refs.
5. **Evaluación multi-dominio:** batería de escenarios (avión/pájaro,
   dos usuarios completando un mismo concepto, corroboración, disputa,
   contexto distinto, polaridad, consulta inversa, comparación, ES/EN,
   formato legado) y verificación de que se mantiene 0/1 llamada IA.

**Aceptación:** dos usuarios enseñan partes de avión y pájaro → ambos
conceptos y la acción compartida `volar` quedan enlazados; una consulta
comparativa recupera ambos marcos y una inversa lista los sujetos que
pueden volar; las contradicciones contextuales no se mezclan; tests verdes,
migración limpia, `schema.d.ts` sin deriva y coste 1 llamada de extracción.

### S3 — Curiosidad equilibrada (preguntas de Meli)

**Objetivo:** que Meli pregunte una sola cosa cuando hay un hueco claro, sin
interrogar y sin repetirse.

Tareas:
1. Modelo/migración `pending_questions` (tipo, estado, concepto/relación/
   asunto, expiración, intentos, mensaje que la responde); una sola pendiente
   viva por conversación. Nace y muere en `_persist_pair` (exactamente una vez;
   `resume_memory`/replay no la duplican).
2. Detección determinista de huecos por tipo y plantilla del backend:
   - `missing_quantity_or_object`: enseñanza incompleta → «¿Cuántos…?»
     (relleno validado con `parse_quantity`).
   - `unknown_term`: término central desconocido → «¿qué es…?» (relleno =
     pipeline de enseñanza normal; si es solo una palabra, pasa por
     moderación/validación).
   - `ambiguous_term`: `AMBIGUOUS` → aclaración (elección entre candidatos;
     nunca fusión).
   - `missing_alias_language`: concepto conocido sin alias en el idioma →
     «¿cómo se dice…?» (relleno = alias `taught` con validación BCP 47/script).
   La redacción del modelo, si se usa, se valida contra la plantilla del tipo
   (mismo hueco, mismo concepto); máximo 1 `follow_up_question` por respuesta,
   campo nuevo en la respuesta del asistente y en el mensaje persistido.
3. Respuesta a la pendiente: el siguiente mensaje se procesa primero contra el
   hueco; si es tema nuevo, el hueco caduca en silencio y se responde a lo
   nuevo. Si la persona descarta, el asunto no se repite en esa conversación.
4. Topes iniciales en settings (provisionales, P-15): cooldown ≥3 intercambios
   en la conversación; tope diario por usuario; expiración de la pendiente;
   preferencia `initiative_level` en perfil (defecto `balanced`) con UI
   discreta. La personalidad global no cambia.
5. Degradado: sin IA la pregunta sale de plantilla o no se pregunta; nunca
   bloquea la respuesta principal.
6. Métricas en BD (respondidas/caducadas) para calibrar; entrada de
   decisiones/documentación.

**Aceptación:** tras «Los pulpos tienen corazones» Meli pregunta «¿Cuántos?» una
vez; el siguiente «Tres» completa el claim con validación (o si enseña algo
nuevo por pipeline); tras 3 intercambios sin hueco no pregunta; una pendiente
ignorada caduca y no se repite; el caso Ana/Toby de §16 v0.6 funciona en
ES/EN con mock y se verifica manualmente con proveedor real.

### S4 — Director de animación + vida/cuidado

**Objetivo:** que Meli se sienta viva: estados con prioridades, boca y
reacciones con sentido, vida en reposo, cuidado real sin IA.

Tareas:
1. `pet3d/director.ts` puro y testeado: eventos (`focus`, `mic_start/level/
   stop`, `send`, `transcribing`, `response`, `audio_start/end`, `error`,
   `idle_timeout`) → estado con prioridades y dwell mínimo: `error > reacción >
   speaking > thinking > listening > idle/sleep`. Sustituye los `setAction`
   dispersos de `App.tsx`.
2. Capas en `PetCanvas3D`: gesto base → reacción transitoria → mirada
   ambiental → **boca de habla** (RMS del audio TTS al hablar; RMS del
   micrófono en escucha sutil; reloj estimado si no hay audio) → parpadeo.
   Nuevos gestos/estados: `speaking`, `sleep` (inactividad/energía baja),
   `eat` (ciclos de boca), `play` (salto/giro de raíz), `affection`
   (`joy`/`perk`). `perk/droop` de Pip V4: si no existen, degradar por
   capacidades como ya hace el motor.
3. Backend: `mood`/`energy` calculados **al leer** con decaimiento temporal
   desde la última acción de cuidado registrada como `Contribution` tipo
   `care` (sin cron/Celery). `POST /api/care/feed|pet|play` (cuenta, sin IA,
   throttle) → registra `care`, ajusta energía/mood, aplica
   `apply_trait_change(affection, …)` con topes; respuesta con estado para
   animar. Tests de decay y persistencia.
4. `GET /api/pet/history` (diario desde `Memory`) y `GET /api/concepts`
   paginado: comprometerlos en este sprint si hay margen; si no, dejarlos
   explícitamente como S4b con nombre, no «si el tiempo lo permite».
5. Saludo de regreso mínimo y sueño por inactividad en frontend.

**Aceptación:** en reposo prolongado Meli dormita y despierta al interactuar;
alimentar/acariciar/jugar cambian animación, mood y energía visibles y
persisten tras recargar; el curador de animación no parpadea entre estados;
la respuesta en texto sigue moviendo la boca y el revelado progresivo.

### S5 — Voz autogestionada: entrada (micrófono → texto)

**Objetivo:** hablarle a Meli por micrófono, con transcripción editable,
UI local y sin enviar audio a terceros.

Tareas:
1. Sidecar `apps/voice/` (Python mínimo, FastAPI o similar) en contenedor
   privado sin puerto público; nunca por worker de Gunicorn; carga el modelo
   STT una vez, exclusión mutua, `busy` honesto. Candidato `faster-whisper`
   CPU/int8 (sin PyTorch), VAD, idioma forzado desde BCP 47; tamaño por env
   (`VOICE_STT_MODEL`; objetivo `small`, mínimo `base`), medido en CPU-only con
   techos fijados (p. ej. ≤1 GB RAM cargado y RTF objetivo) antes de elegir.
2. Interfaz `VoiceProvider` en Django + adaptador HTTP al sidecar; `POST
   /api/voice/transcribe` (cuenta autenticada, throttle por cuenta, audio
   ≤30 s/~2 MB, timeout duro; formato real decidido por el decodificador, no
   por el MIME; logs sin texto/audio); 503 `voice_unavailable`/`voice_busy`.
3. Frontend: botón de micrófono *push-to-talk* (`getUserMedia` +
   `MediaRecorder`, audio efímero en memoria del navegador), medidor de nivel →
   director (`listening`); al soltar → `thinking` mientras transcribe →
   transcripción **editable en el composer** antes de enviar (no autoenvío en
   v1); manejo de permisos denegados y de navegadores sin soporte; extended
   `client.ts` para multipart/Blob (hoy `authPost` es solo JSON).
4. Tests con proveedor de voz falso (sin modelo/red/micrófono); prueba manual
   en el PC con frases ES/EN cronometradas y registro en `docs/`.
5. Perfil/estado UI de `voice_unavailable` sin romper el texto.

**Aceptación:** grabar «Los pulpos tienen tres corazones», ver la transcripción
editable, enviarla y obtener respuesta de texto (y boca animada); con el
sidecar apagado, 503 honesto y el texto funciona; ningún audio queda en disco,
BD ni logs; tests verdes sin micrófono ni modelos.

### S6 — Voz autogestionada: salida (TTS) + boca sincronizada

**Objetivo:** que Meli hable con voz local y mueva la boca al audio real.

Tareas:
1. Spike escrito y medido: **Piper** vs **Kokoro-ONNX** — RAM/disco, tiempo
   real por frase, naturalidad en `es`/`en` juzgada por el promotor,
   licencias de modelo/voces. Elegir con los números en `docs/`; voces
   instaladas solo para idiomas declarados (arranque `es`/`en`), el resto
   texto + boca estimada con aviso discreto.
2. `POST /api/voice/synthesize` (cuenta, throttle, texto ≤500 caracteres,
   idioma; WAV efímero al vuelo, sin caché persistente). Segmentación por
   frases si el texto es largo (no cortar a mitad de palabra).
3. Frontend: al llegar la respuesta se muestra texto y arranca boca con reloj
   estimado; al llegar el audio, `AnalyserNode` alimenta la capa de habla
   (transición sin salto); botón de reescuchar la última respuesta; **voz de
   salida apagada por defecto** (toggle por usuario recordado); desbloqueo del
   `AudioContext` en el gesto de enviar/abrir micrófono para evitar bloqueos de
   autoplay; *barge-in*: enviar, abrir micrófono o pulsar parar corta el audio
   y limpia nodos.
4. Pruebas manuales en el PC: conversación hablada ES de punta a punta,
   interrupción limpia, y degradado con sidecar apagado.

**Aceptación:** conversación hablada ES completa de punta a punta con la boca
de Meli sincronizada al audio real; interrumpir funciona; el texto sigue
completo sin TTS; ningún audio persiste; toggle de voz apagado por defecto.

### S7 — Relación, pulido y puerta pre-VPS

**Objetivo:** cerrar la experiencia de criatura que recuerda y preparar la
decisión de futuro sin desplegar todavía.

Tareas:
1. Saludo de regreso con recuerdos privados y aprendizajes recientes
   («mientras no estabas…» desde `Memory`); celebración de hitos como
   reacción, sin gamificación de cuentas.
2. Calibración de iniciativa con las métricas de S3; revisar topes y
   plantillas.
3. **Puerta pre-VPS (solo con el producto terminado):** medir en CPU-only
   RAM/CPU reales del conjunto (Django + PostgreSQL + sidecar de voz) y fijar
   presupuesto de hardware; decidir proveedor de IA para público (P-03:
   compatibilidad contractual, retención, menores, carril oficial si toca);
   hardening AUD-02 verificado en modo prod; backups **y restauración
   probadas**; migraciones/semilla en arranque; monitorización básica
   (`ai_invocations`, errores del sidecar, coste/allowance); moderación
   completa/cola de revisión y retirada de conocimiento aceptado; retención
   P-10 con plazos. Nada de VPS hasta cerrar esto.

**Aceptación:** checklist de puerta firmado; decisión de proveedor público
tomada; el escenario §16 v0.6 (Ana/Toby, voz ES, boca, aislamiento) grabado
como demo y registrado.

## 5. Orden de arranque recomendado

S0 → S1 → S2a → S2b → S3 → S4 → S5 → S6 → S7. Cada fase tiene puerta; no se
abre la siguiente sin las pruebas de la anterior en verde y (cuando aplique) la
demo local registrada.

## 6. Riesgos vigilados

- **Preguntas de Meli:** tontas/repetitivas matan la magia → topes duros,
  historial y métricas antes de ampliar tipos de hueco.
- **Alucinaciones/ruido de STT:** VAD, idioma forzado, guardas de vacío,
  transcripción editable antes de enviar.
- **Latencias del proveedor (5–13 s):** el director cubre la espera; streaming
  de tokens queda como mejora posterior; no añadir llamadas por turno.
- **Mezcla de ámbitos:** tests de aislamiento entre usuarios en S2a/S2b/S3;
  reglas del backend mandan sobre la propuesta del modelo.
- **Coste de voz en el PC:** benchmarks en CPU-only con techos antes de elegir
  modelo; voces/idiomas solo para lo declarado; el texto sigue siendo el
  camino completo.
- **Deuda de documentación:** la higiene por sprint (§3) evita que el README y
  `implementation-decisions.md` vuelvan a quedar obsoletos.

## 7. Anexos de referencia

- Catálogo v1 de hechos privados (`fact_type`) y campos de `pending_questions`:
  ver `PROJECT_SPEC.md` §7.6/§8.1/§12.
- Presupuesto de invocaciones: `PROJECT_SPEC.md` §10.1.
- Voz autogestionada y `VoiceProvider`: `PROJECT_SPEC.md` §10.2/§14.
- Dirección, capas y boca: `PROJECT_SPEC.md` §11 y
  `docs/architecture/pet-gestures.md` (a actualizar al implementar S1/S4).
