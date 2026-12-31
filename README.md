# LA MASCOTA DEL MUNDO 🐾

<p align="center">
  <img src="./docs/visual/readme-cover.png" alt="Captura de la aplicación LA MASCOTA DEL MUNDO: Meli, la mascota 3D, con su cuadro de conversación" width="100%">
</p>

> **«Un mundo. Una mascota. Toda una vida de aprendizaje colectivo.»**

**Leer en:**
[Español](./README.md) ·
[English](./README.en.md) ·
[简体中文](./README.zh-Hans.md) ·
[繁體中文](./README.zh-Hant.md) ·
[हिन्दी](./README.hi.md) ·
[العربية](./README.ar.md) ·
[Français](./README.fr.md) ·
[বাংলা](./README.bn.md) ·
[Português](./README.pt.md) ·
[Русский](./README.ru.md) ·
[اردو](./README.ur.md) ·
[Bahasa Indonesia](./README.id.md) ·
[Deutsch](./README.de.md) ·
[日本語](./README.ja.md)

> **Idioma principal: español.** Esta es la versión canónica del README; si
> alguna traducción difiere, prevalece esta versión.

LA MASCOTA DEL MUNDO (*THE WORLD'S PET*) es una única criatura digital
compartida por toda la humanidad. Hay una sola mascota —una identidad, una
memoria, una historia y una personalidad— que crece gracias a las aportaciones
de personas de todo el mundo.

Cualquiera, en cualquier lugar del mundo, puede ayudarla a aprender y crecer.
Una persona puede enseñarle algo hoy y otra, en un país y un idioma distintos,
puede beneficiarse del mismo conocimiento. Lo que la mascota aprende de forma
válida pasa a formar parte de una única memoria colectiva global y persistente
que pertenece a la mascota compartida, no a ningún usuario individual.

Este repositorio contiene el código, la documentación y las especificaciones
necesarios para construir esa criatura. Están implementadas y probadas la Fase
1 (base técnica), el ciclo local de enseñanza → persistencia → pregunta de la
Fase 2, las cuentas y conversaciones privadas de la Fase 3, **Meli** (la
mascota 3D Pip V4), los sprints **S0–S4** del producto vivo (conversación
natural, memoria privada, curiosidad, cuidados y director de animación) y la
**voz autogestionada S5–S6** en es/en (ver
[Estado actual del desarrollo](#estado-actual-del-desarrollo)). Lo restante
—pulido de relación y puerta pre-VPS— está especificado en
`PROJECT_SPEC.md` v0.7 (núcleo) y planificado en
[`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md). Sigue
siendo un prototipo local, no una beta pública.

---

## Visión y filosofía

Casi todas las mascotas virtuales pertenecen a una sola persona. LA MASCOTA DEL
MUNDO se basa en la idea contraria:

- **Existe exactamente una mascota para todo el mundo.** No una mascota por
  usuario, ni por país, ni por idioma: una sola criatura con una única
  identidad y una única vida compartida.
- **Empieza sabiendo muy poco.** No es un chatbot que ya lo sabe todo ni una
  piel de animal parlante sobre un asistente genérico. Si no tiene conocimiento
  válido sobre algo, debe decirlo con honestidad: *«Todavía no lo sé. ¿Me lo
  enseñas?»*.
- **Aprende de la comunidad y recuerda.** Lo que las personas le enseñan —
  validado, comprobado y aceptado— pasa a formar parte de su memoria duradera.
- **Crece con el tiempo.** Su conocimiento, sus experiencias, su comprensión
  del mundo y su personalidad evolucionan poco a poco mediante la experiencia
  colectiva.
- **La memoria pertenece a la aplicación, no a un proveedor de IA.** La
  inteligencia artificial ayuda a la mascota a comprender y expresarse; el
  conocimiento vive en nuestra propia base de datos y sobrevive a cualquier
  cambio de proveedor o modelo.
- **Sin dueños.** Nadie posee la personalidad ni la memoria de la mascota, y
  nadie puede imponer conocimiento sin validación. El conocimiento aceptado no
  puede ser borrado simplemente por un usuario individual.

El objetivo es demostrar que una comunidad puede criar a una criatura digital
cuya evolución merezca la pena seguir: enséñale algo hoy, vuelve mañana y
descubre que de verdad lo recuerda.

## Qué hace diferente a LA MASCOTA DEL MUNDO

| No es… | LA MASCOTA DEL MUNDO es… |
|---|---|
| Una mascota por usuario | **Una mascota compartida** para todos |
| Una colección de mascotas independientes | Una identidad, una historia y una personalidad |
| Un chatbot con aspecto de animal | Una criatura que debe admitir lo que no sabe |
| Conocimiento encerrado en un modelo de IA | Una memoria colectiva guardada en nuestra propia base de datos |
| Conocimiento aislado por idioma | Conocimiento recuperable entre idiomas |

La IA propone; el backend decide. Ningún mensaje —humano o artificial— modifica
directamente la memoria de la mascota. Las aportaciones se interpretan, se
validan, se deduplican, se comprueban contradicciones y solo entonces se
aceptan en la memoria.

## Cómo funciona la mascota compartida

Cuando alguien llega, conoce a la mascota como centro de la experiencia:

- Puede **hablar** con ella y hacerle preguntas.
- Puede **enseñarle** cosas: *«Un pulpo tiene tres corazones»*, *«Esto es un
  perro»*, palabras de su propio idioma, ideas y experiencias.
- Puede **cuidarla** —alimentarla, acariciarla, jugar con ella— con acciones
  sencillas que nunca requieren IA y que cambian su energía, su ánimo y su
  afectividad.
- Puede ver **lo que sabe**, lo que todavía está descubriendo y lo que aún no
  sabe, y consultar sus recuerdos e historia.

Todo lo que aprende puede rastrearse hasta su origen: en términos generales,
puede recordar qué aprendió primero, en qué idioma se lo enseñaron y cuándo,
sin exponer datos personales de quien se lo enseñó.

> **Estado honesto (actualizado el 31-12-2026, v0.7 núcleo):** el ciclo local de
> enseñanza → persistencia → pregunta está implementado y demostrado
> manualmente desde la interfaz. También están implementadas y probadas las
> cuentas con correo verificado, las conversaciones privadas, la memoria
> privada por usuario con transparencia y borrado, el borrado de cuenta,
> **Meli** (la criatura Pip V4 con rig facial y boca animada en modo texto), la
> conversación natural con un único composer, la curiosidad acotada de Meli,
> los cuidados (alimentar/acariciar/jugar) y el director de animación. El
> composer unificado clasifica la intención y responde sin IA a saludos, estado
> del usuario y preguntas sobre Meli/Valo. La voz autogestionada (S5–S6) está
> implementada en local en es/en con la **voz propia de Meli** (`meli-v1`,
> Kokoro-ONNX; Piper como respaldo) en sidecar propio, apagada por defecto y
> pendiente de escucha humana (ver `docs/architecture/voice.md` y
> `docs/product/VOICE_BRIEF.md`). Esto es un **prototipo local en una sola
> máquina**, no una beta pública ni un servicio multiusuario desplegado: la
> moderación es una primera capa mínima ES/EN con cola staff mínima y el proveedor real de IA
> (OpenCode Go) sigue **experimental y no autorizado para producción pública**
> hasta verificar sus condiciones de uso (P-03). No lo expongas a Internet
> todavía. **v0.7 (núcleo):** la interfaz avisa de que Meli es una IA
> (`docs/legal/AI_TRANSPARENCY.md`); staff puede retirar todas las aportaciones
> de una cuenta y recalcular claims; las crisis en ES/EN reciben plantilla
> segura con recursos de emergencia; y existe una **prueba limitada sin cuenta**
> apagada por defecto (`TRIAL_ASK_ENABLED=false`) para la beta cerrada
> (`docs/beta/closed-beta.md`). El acompañamiento de salud está separado en
> `docs/architecture/companion-health.md` y **no** forma parte del lanzamiento.

## La memoria colectiva global

La mascota tiene **una memoria global**, y las reglas son sencillas:

- **No hay memoria separada por usuario, país o idioma.** El conocimiento
  aceptado es compartido por todos.
- La memoria es **persistente**: sobrevive a los reinicios y pertenece a la
  vida continua de la única mascota.
- Lo enseñado en cualquier lugar del mundo puede recuperarse después por
  cualquiera, **incluso en otro idioma**: los conceptos se guardan por
  identidad, no por la palabra usada para enseñarlos, de modo que lo enseñado
  en español puede responderse en inglés, chino o cualquier otro idioma
  verificado.
- La memoria **crece y evoluciona con el tiempo**, con la comunidad.
- No todo lo que escribe un usuario se convierte en conocimiento. Las
  aportaciones pasan por validación, moderación, deduplicación y gestión de
  contradicciones. Hechos, opiniones y preferencias nunca se mezclan como si
  fueran lo mismo.
- Las conversaciones privadas y los datos personales **no** se incorporan en
  bloque a la memoria colectiva. Solo se conserva el texto original de las
  aportaciones realmente usadas para enseñar, vinculado a lo que originó.

Los conceptos pueden tener varios nombres en el mismo idioma y la misma palabra
puede significar conceptos distintos (piensa en *banco*): la ambigüedad es
esperable y debe resolverse con contexto o preguntando, nunca fusionando en
silencio conceptos distintos ni eligiendo uno al azar.

### GitHub guarda el proyecto, no la memoria viva de la mascota

Esta distinción importa:

**GitHub aloja el proyecto, no la memoria de la mascota.**

En este repositorio público encontrarás:

- Código fuente y documentación
- La especificación del proyecto y las decisiones técnicas
- Reglas de aprendizaje, diseño de moderación y herramientas
- Todo lo necesario para ejecutar y evolucionar el software

La infraestructura propia del proyecto almacenará:

- Conocimiento colectivo aceptado, conceptos y relaciones
- Aportaciones y su procedencia
- Recuerdos y acontecimientos vitales relevantes
- El estado persistente y la personalidad de la mascota

La memoria viva **no** se guardará en el repositorio Git y los datos de usuario
**no** se publicarán automáticamente en GitHub. Publicar el código no significa
que la base de datos de producción sea pública o descargable. Cualquier
política futura de acceso, reutilización y derechos sobre las aportaciones de
la comunidad se definirá aparte y de forma explícita.

## Cómo puede contribuir la humanidad

Hay tres formas distintas de ayudar a construir la única mascota:

### A. Enseñar a la mascota (en la aplicación)

Las personas pueden enseñar a la mascota conocimiento, idiomas, experiencias e
ideas sobre el mundo directamente en la aplicación. Las aportaciones aceptadas
alimentan la misma memoria colectiva, de modo que lo que enseña una persona
beneficia a todas.

> Estas aportaciones de conocimiento ocurren **dentro de la aplicación** y **no**
> requieren crear Pull Requests en GitHub. El ciclo local ya funciona; la
> enseñanza pública espera throttling, autenticación y moderación completa.

### B. Mejorar el proyecto (código e ingeniería)

Los desarrolladores pueden contribuir al código, la arquitectura, la interfaz,
el rendimiento, la seguridad, la integración de IA y las funcionalidades,
siguiendo la especificación del proyecto.

### C. Ayudar a dar forma a su evolución (ideas y debate)

Cualquiera puede proponer mejoras a la personalidad, el comportamiento, las
capacidades, el aprendizaje, la memoria y la experiencia de la mascota, y
debatirlas en GitHub mediante issues y discusiones.

## Arquitectura y tecnologías

El sistema es deliberadamente sencillo y autogestionado:

```mermaid
flowchart LR
    U[Visitante] --> W[React + TypeScript + Vite<br/>frontend]
    W -->|API REST| A[Django + DRF backend<br/>único escritor de la memoria]
    A --> P[(PostgreSQL<br/>memoria colectiva)]
    A -.-> AI[Proveedor de IA<br/>propone, nunca decide<br/>adaptador local experimental<br/>vía pública pendiente P-03]
    C[Caddy<br/>HTTPS + proxy inverso en producción] --> W
    C --> A
```

| Capa | Tecnología | Papel |
|---|---|---|
| Frontend | React + TypeScript + Vite | La experiencia de la mascota, i18n preparada (español/inglés hoy), home de una sola pantalla sin scroll de página en escritorio y móvil |
| Backend | Python 3.13 · Django 5.2 LTS · Django REST Framework | API, servicios de dominio, validación — el único escritor de la memoria |
| Base de datos | PostgreSQL 17 mediante ORM de Django | Conceptos, alias, claims, aportaciones, recuerdos, personalidad — con migraciones versionadas |
| IA | Nuestra interfaz `AIProvider` + adaptadores | Los proveedores solo proponen conocimiento estructurado; el backend valida y decide |
| Infraestructura | Docker Compose · Gunicorn · Caddy | Configuración local reproducible hoy; servidor Linux propio en producción más adelante |

Los servicios de dominio (aprendizaje, recuperación de memoria, personalidad)
están separados de la capa HTTP, y la representación visual está separada del
estado de la mascota mediante `PetViewport`, para que el motor 3D pueda cambiar
después sin tocar la lógica del juego.

Los idiomas objetivo a largo plazo para la *memoria y la conversación* se
guardan como datos BCP 47 en la arquitectura —`en`, `es`, `zh-Hans`,
`zh-Hant`, `hi`, `ar`, `fr`, `bn`, `pt`, `ru`, `ur`, `id`, `de`, `ja`—, pero
ningún idioma se declara «soportado» hasta superar la verificación con el
proveedor real de IA. El README, `CONTRIBUTING.md` y `CODE_OF_CONDUCT.md`
están disponibles en los 14 idiomas objetivo.

## Estado actual del desarrollo

**La Fase 1 (base), el ciclo local de enseñanza → persistencia → pregunta de
la Fase 2, la Fase 3 (cuentas, conversaciones privadas y memoria privada),
Meli (la mascota 3D Pip V4 con rig de producción y animación híbrida) y los
sprints S0–S4c del producto vivo están implementados y verificados como se
describe abajo — solo en local, no es una
beta pública:** no confundas el prototipo local con un producto multiusuario
terminado. La visión restante (voz autogestionada S5–S6 y relación/pulido S7)
está especificada en `PROJECT_SPEC.md` y planificada por fases seguras en
[`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md).

Leyenda de estado: ✅ implementado · 🧪 verificado por pruebas automáticas ·
🖐️ demostrado manualmente desde la interfaz · ⏳ implementado, pendiente de
validación más amplia · 🔜 aún no disponible.

| Área | Estado hoy |
|---|---|
| Estructura del proyecto, tooling (uv/pnpm), configuración por entorno | ✅ Implementado |
| Esquema y migraciones de base de datos (mascota, personalidad, conceptos, alias, claims, aportaciones, recuerdos, invocaciones IA, cuentas, conversaciones) | ✅ Implementado 🧪 |
| La única mascota: identidad singleton impuesta por PostgreSQL (`id = 1`), semilla idempotente | ✅ Implementado y probado 🧪 |
| API de lectura: `GET /health`, `GET /api/pet`, OpenAPI en `/api/schema/` | ✅ Implementado 🧪 |
| Abstracción `AIProvider` con mock determinista (sin red, sin coste) | ✅ Implementado (pruebas/desarrollo) 🧪 |
| Endpoint de enseñanza `POST /api/interactions/teach` (moderación → extracción → resolución/dedup/disputas del backend → escritura atómica en PostgreSQL) | ✅ Implementado 🧪 🖐️ demo local 29-12-2026 |
| Endpoint de pregunta `POST /api/ask` (el backend decide conocido/disputado/desconocido/ambiguo; «no lo sé» sin llamar al proveedor) | ✅ Implementado 🧪 🖐️ demo local 29-12-2026 |
| Persistencia entre recargas/reinicios (el conocimiento vive en PostgreSQL, no en la sesión) | ✅ Implementado 🧪 🖐️ demo local 29-12-2026 |
| Recuperación entre idiomas (enseñado en español, preguntado en inglés) | ✅ Implementado para las rutas ES/EN ejercitadas por pruebas 🧪 · ⏳ matriz de idiomas con proveedor real pendiente |
| Proveedor real de IA: OpenCode Go + Muse Ember 1.1 (Responses API) y carril genérico compatible con OpenAI | ✅ Implementado para experimentación local 🖐️ una demo manual · ⚠️ **experimental — no autorizado para producción pública (P-03 abierto)** |
| Cuentas: registro, verificación/reset de correo, sesiones, CSRF, throttling por cuenta | ✅ Implementado 🧪 |
| Conversaciones privadas por cuenta (historial, idempotencia, aislamiento de propiedad) | ✅ Implementado 🧪 |
| Moderación determinista de primera capa (listas ES/EN, patrones de PII/URL/spam/manipulación) aplicada a enseñanzas, preguntas y transcripciones de voz (cuando existan) | ✅ Implementado 🧪 · ⏳ moderación completa (P-09) pendiente — **no exponer públicamente todavía** |
| Meli — rig 3D Pip V4 (30 morphs, 37 huesos, 51 clips), gestos procedurales y fallback CSS — única criatura en runtime, sin selector de criaturas/evaluación | ✅ Implementado 🧪 |
| Boca que habla en modo texto (reloj de habla estimado, revelado progresivo del texto) | ✅ Implementado (S1) 🧪 · 🖐️ comprobación manual pendiente |
| Shell frontend con i18n (ES/EN), páginas de acceso, página `/account`, historial de conversaciones, home responsive de una sola pantalla y composer unificado | ✅ Implementado 🧪 |
| Docker: PostgreSQL para desarrollo; imágenes de producción preparadas (no desplegadas) | ✅ Preparado — **no desplegado** |
| Caché compartida de throttles (`DatabaseCache` fuera de DEBUG, S0) | ✅ Implementado 🧪 |
| Borrado de cuenta (confirmado con contraseña; borra datos privados, anonimiza procedencia global, revoca sesiones) | ✅ Implementado (S2a) 🧪 |
| Cola de revisión para enseñanzas `pending_review`, retirada de conocimiento aceptado | ✅ Mínimo staff implementado 🧪 (`/api/staff/pending-reviews`: listar, aceptar reprocesando por el pipeline, rechazar; retirar claims; y **retirar todas las aportaciones de una cuenta** recalculando claims, v0.7) — la moderación completa sigue en la puerta pre-VPS |
| Transparencia de IA (v0.7) | ✅ Aviso visible en el composer ES/EN + respuesta determinista de autoconocimiento (`docs/legal/AI_TRANSPARENCY.md`) 🧪 |
| Respuesta segura de crisis en el núcleo (v0.7) | ✅ Plantilla determinista ES/EN con recursos de emergencia, 0 IA; detección por palabras clave limitada (anexo salud pendiente) 🧪 |
| Prueba limitada sin cuenta (v0.7, beta cerrada) | ✅ Backend `POST /api/trial/ask` + UI, apagada por defecto (`TRIAL_ASK_ENABLED=false`), sin memoria ni persistencia de texto, throttle por IP/sesión 🧪 |
| Conversaciones por texto o voz autogestionada (STT/TTS locales, sin nube, audio efímero) | ✅ Implementado (S5–S6) 🧪 sidecar `apps/voice/` (Whisper `small` + Kokoro-ONNX con perfil de voz propia `meli-v1`, es/en, uno en uno; Piper como respaldo), micrófono push-to-talk con transcripción editable y voz de salida por cuenta con boca sincronizada al audio real; apagado por defecto y degradado a texto si el sidecar no está |
| Memoria privada por usuario, transparencia y borrado (`GET/DELETE /api/me/memories`, panel UI, aislada de la memoria colectiva) | ✅ Implementado (S2a) 🧪 |
| Conversación natural con un único composer (intención/alcance en backend, 0/1 llamada IA por turno; rutas ask/teach legadas siguen como envoltorios) | ✅ Implementado (S2b) 🧪 |
| Núcleo de aprendizaje relacional (S2d): predicados canónicos, `qualifiers`/`polarity` en claims, extracción multi-concepto con candidatos existentes (1 llamada IA), fusión/corroboración entre usuarios, disputas contextuales, comparación multi-concepto y consultas inversas | ✅ Implementado (S2d) 🧪 |
| Autoconocimiento y lore de Meli (identidad, Valo, edad terrestre/Valo, dueño, número de aprendizajes, capacidades; 0 IA), respuestas empáticas de estado del usuario («me encuentro bien hoy», 0 IA, nunca guardadas como conocimiento) | ✅ Implementado (S2c) 🧪 |
| Preguntas por iniciativa de Meli (S3): `pending_questions` (una viva por conversación), detección determinista de huecos (cantidad, término desconocido, ambigüedad, alias ausente, raza privada), plantillas de seguimiento, respuestas validadas, cooldown/topes diarios/caducidad, `initiative_level` por usuario | ✅ Implementado (S3) 🧪 |
| Director de animación por prioridades (`director.ts`), sueño por inactividad, acciones de cuidado (alimentar/acariciar/jugar, 0 IA), decaimiento perezoso de ánimo/energía, diario público `/api/pet/history` y conceptos `/api/concepts` | ✅ Implementado (S4) 🧪 |
| Reglas evolutivas de personalidad y sus efectos | ✅ Implementado 🧪 curiosidad al aprender, sociabilidad al acertar y afectividad al cuidar, con topes ±2/evento y ±4/día por rasgo (calibración P-07 pendiente) |
| Moderación comunitaria completa, anti-spam, revisión/retirada | 🔜 Fase 6 / S7, puerta pre-VPS |
| Despliegue público en servidor propio, backups, monitorización | 🔜 Fase 7 — solo con el producto terminado (puerta pre-VPS) |

El documento autoritativo del proyecto es
[`PROJECT_SPEC.md`](./PROJECT_SPEC.md) (v0.7 núcleo); las decisiones operativas están
en [`docs/implementation-decisions.md`](./docs/implementation-decisions.md) y
el plan de implementación por fases en
[`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md). Las
auditorías validaron esta base y sus hallazgos de endurecimiento conocidos no
se ocultan.

## Ejecutar el proyecto en local

Requisitos: **Python 3.13** (gestionado con [uv](https://docs.astral.sh/uv/)),
**Node.js 24 + pnpm** (solo frontend) y **Docker** (PostgreSQL en desarrollo).

### Arranque rápido

La forma más sencilla de ver y usar la mascota en tu navegador (solo local,
nada se expone a Internet):

```bash
cp .env.example .env   # rellena los secretos locales (nunca los subas al repo)
pnpm dev:local
```

Esto arranca PostgreSQL (Docker), aplica migraciones y la semilla idempotente, y
pone en marcha:

- **App:** http://localhost:5173
- **API:** http://127.0.0.1:8001/health

En la página puedes hablar con Meli desde el composer, cuidarla y, si inicias
sesión, gestionar tus conversaciones y tu cuenta. Todo lo aprendido queda en
PostgreSQL: recarga la página y la mascota seguirá recordándolo (el historial
de conversación visible es solo de la sesión). Para detener los servicios, pulsa
**Ctrl+C** en la terminal del script: los datos se conservan.

> La demo usa el proveedor configurado en tu `.env`. Con `AI_PROVIDER=mock` las
> respuestas salen del mock determinista (sin coste); con un proveedor real,
> cada enseñanza/pregunta puede consumir tu suscripción según su configuración.

### Arranque manual (dos terminales)

```bash
cp .env.example .env        # rellena los secretos locales:
openssl rand -hex 24        # contraseña de PostgreSQL (mismo valor en POSTGRES_PASSWORD y DATABASE_URL)
openssl rand -hex 32        # DJANGO_SECRET_KEY

pnpm install                # dependencias del frontend
uv --directory apps/api sync   # dependencias de Python (crea apps/api/.venv)
docker compose up -d db     # PostgreSQL en 127.0.0.1:5433 (POSTGRES_PORT)
pnpm db:migrate             # migraciones de Django
pnpm db:seed                # siembra la mascota provisional si no existe (idempotente)
```

Después, en dos terminales (ambas solo en loopback):

```bash
pnpm dev:api   # Django en http://127.0.0.1:8001
pnpm dev:web   # Vite en http://localhost:5173
```

Comprobaciones rápidas:

```bash
curl http://127.0.0.1:8001/health
curl http://127.0.0.1:8001/api/pet
curl http://127.0.0.1:8001/api/schema/ -H 'Accept: application/json'   # OpenAPI
```

Notas:

- Si el puerto `5433` está ocupado, cambia `POSTGRES_PORT` **y** el puerto
  dentro de `DATABASE_URL` en `.env` para que coincidan.
- Las credenciales de IA viven solo en el backend (`.env`), nunca en el
  frontend. `.env.example` usa `AI_PROVIDER=mock` por defecto (sin coste, sin
  red). Un proveedor real (`opencode-go` / `openai-compatible`) está
  implementado para **experimentación local únicamente**; OpenCode Go no está
  autorizado para producción pública hasta resolver P-03 (ver
  `docs/provider-verification.md`).
- El frontend habla con la API en el mismo origen por defecto (`VITE_API_URL`
  vacío): en desarrollo Vite redirige `/api` y `/health` a `VITE_PROXY_TARGET`
  (`http://127.0.0.1:8001`), para que las cookies de sesión/CSRF
  (`SameSite=Lax`) funcionen desde `http://localhost:5173`. Ver
  `docs/architecture/web-visual.md`.

| Comando | Qué hace |
|---|---|
| `pnpm dev:local` | Arranque local completo (DB, migraciones, semilla, API y web) |
| `pnpm dev:api` / `pnpm dev:web` | Ejecutar Django / Vite en desarrollo |
| `pnpm test` | Pruebas del frontend (Vitest) + backend (pytest, BD de test aislada) |
| `pnpm typecheck` | Comprobación de tipos TypeScript del frontend |
| `pnpm build` | Build de producción del frontend |
| `pnpm db:migrate` / `pnpm db:seed` | Aplicar migraciones / sembrar la mascota singleton |
| `pnpm api:check` | Comprobación de sistema de Django |
| `pnpm api:schema` | Regenerar tipos TypeScript desde OpenAPI (requiere Django en marcha) |
| `uv --directory apps/api run ruff check .` | Lint del backend (también en CI) |

CI ejecuta las mismas comprobaciones en GitHub Actions
(`.github/workflows/ci.yml`): pruebas del backend contra PostgreSQL + ruff +
`pip-audit`, typecheck/pruebas/build del frontend, deriva de OpenAPI +
`schema.d.ts` y smoke test de la imagen de API de producción.

La configuración de producción (`docker-compose.prod.yml`, imagen de API con
Gunicorn, imagen web con Caddy, `Caddyfile`) está preparada para un futuro
servidor propio (Fase 7), pero **no hay nada desplegado todavía**. Antes de
arrancar la API fuera de DEBUG, aplica migraciones, crea la tabla de caché
compartida de throttles y siembra la mascota (`manage.py migrate`,
`manage.py createcachetable`, `manage.py seed_pet`), y proporciona las
variables SMTP/correo que exige `DEBUG=false`. El despliegue real —dominio,
secretos, backups y verificación de condiciones del proveedor— pertenece a la
puerta pre-VPS de la Fase 7.

### Primer hito funcional verificado (demostración local manual, 29-12-2026)

Secuencia realizada desde la interfaz, en una sola máquina local:

1. Enseñar: «Los coches tienen 4 ruedas» → la mascota respondió: «¡He aprendido
   algo nuevo! Lo guardaré en mi memoria: coche».
2. Recargar la página.
3. Preguntar: «¿Cuántas ruedas tiene un coche?» → la mascota respondió: «Un
   coche tiene 4 ruedas».

Qué demuestra: el ciclo completo enseñanza → persistencia en PostgreSQL →
recuperación tras recargar → respuesta basada en lo enseñado, sin que la
respuesta estuviera en la sesión del navegador.

Qué **no** demuestra (no confundir): no es una beta pública, no es una
demostración multiusuario ni de la «memoria global» en producción, y no valida
por sí sola la matriz completa de idiomas con el proveedor real.

Proveedor/modelo de esta demostración (confirmado en los registros locales
`ai_invocations` y en la configuración no secreta del entorno, sin mostrar
credenciales): **OpenCode Go — `muse-ember-1.1`** para extracción
(22:00:51 UTC, estado `ok`) y para generación de la respuesta (22:02:04 UTC,
estado `ok`); coste registrado `unknown` (suscripción por allowance, no importe
USD por llamada). Go se mantiene como proveedor **experimental**, no autorizado
para atender público hasta resolver P-03. El timeout efectivo en esa demo fue
`AI_TIMEOUT_MS=30000` en el `.env` local (el defecto del repositorio sigue
siendo 20000; ver `docs/provider-verification.md` §5).

## Contribuir al proyecto

Las contribuciones al *software y a la idea* son bienvenidas. Cómo colaborar
(configuración, comprobaciones, proceso de revisión, borrador de CLA) se
detalla en [`CONTRIBUTING.md`](./CONTRIBUTING.md); cómo se revisan y aceptan
las decisiones, en [`GOVERNANCE.md`](./GOVERNANCE.md); los estándares
comunitarios, en [`CODE_OF_CONDUCT.md`](./CODE_OF_CONDUCT.md):

- **Código:** haz fork, crea una rama desde `main`, mantén los cambios
  coherentes con [`PROJECT_SPEC.md`](./PROJECT_SPEC.md) y ejecuta las
  comprobaciones antes de un PR: `pnpm test`, `pnpm typecheck`, `pnpm build` y
  `pnpm api:check`.
- **Ideas y diseño:** abre un issue o discusión sobre personalidad,
  comportamiento, aprendizaje, memoria o experiencia, recordando que las
  decisiones de la lista de pendientes del spec (§17) no deben inventarse en
  silencio.
- **Nunca** subas secretos, archivos `.env` reales, volcados de base de datos ni
  datos personales.
- ¿Quieres traducir la documentación? Consulta
  [`docs/i18n/TRANSLATION_STATUS.md`](./docs/i18n/TRANSLATION_STATUS.md).

Enseñar conocimiento a la mascota ocurre dentro de la aplicación; por favor, no
intentes «enseñarle» editando código o subiendo datos a este repositorio.

## Seguridad y privacidad

- Los secretos existen solo en el entorno del backend; `.env.example` contiene
  únicamente valores de ejemplo seguros. `.env` está ignorado por Git y nunca
  debe subirse.
- El proyecto está diseñado para ser apto para público general, incluidos
  menores: moderación y privacidad van antes que la velocidad, y los conflictos
  se resuelven a favor de moderación y privacidad. La moderación completa llega
  con las fases comunitarias. Los endpoints de escritura existen para la demo
  local: **uso solo local — no los expongas a una red que no controles hasta que
  lleguen throttling, autenticación y moderación completa.**
- Esta fase no requiere identidad personal para participar y los datos de
  usuario producidos por la aplicación no se publicarán en GitHub.
- Informa de problemas de seguridad de forma responsable y privada — nunca
  abras un issue público con secretos o detalles de explotación. Consulta
  [`SECURITY.md`](./SECURITY.md) para el procedimiento.

El trabajo de endurecimiento conocido lo rastrea el proyecto con honestidad en
lugar de ocultarlo.

## Licencia y términos de participación

LA MASCOTA DEL MUNDO sigue un modelo **público y de código disponible
(source-available)**: el código es visible para que cualquiera pueda leerlo,
estudiarlo y participar en el proyecto oficial, pero **no es open source** según
la definición OSI y no se aplica ninguna licencia estándar de código abierto.
Reutilizar el software, desplegar instancias independientes, distribuir copias o
derivados, o comercializarlo requiere autorización específica del titular del
proyecto.

> **Todavía no se ha publicado una licencia definitiva.** Los términos previstos
> están redactados provisionalmente en
> [`docs/legal/CODE_USE_TERMS.md`](./docs/legal/CODE_USE_TERMS.md) —pendientes
> de revisión legal profesional— y las futuras autorizaciones comerciales se
> concederían caso por caso (ver
> [`docs/legal/COMMERCIAL_LICENSING_POLICY.md`](./docs/legal/COMMERCIAL_LICENSING_POLICY.md)).
> Hasta entonces, todos los derechos no concedidos expresamente quedan
> reservados.

Se pretende que contribuir código o documentación ocurra bajo un Acuerdo de
Licencia de Colaborador en el que quienes contribuyen conservan sus derechos de
autor y conceden al proyecto permisos amplios no exclusivos (borrador:
[`docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md`](./docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md)).

Nada de esto transfiere derechos sobre la futura memoria comunitaria de la
mascota —cuyos principios están redactados en
[`docs/legal/MEMORY_POLICY.md`](./docs/legal/MEMORY_POLICY.md)— y nadie posee
la memoria colectiva ni la personalidad de la mascota. Enseñar a la mascota
desde la futura aplicación tendrá sus propios términos borrador
([`docs/legal/APP_CONTRIBUTION_TERMS.md`](./docs/legal/APP_CONTRIBUTION_TERMS.md))
y nunca requerirá un CLA ni un Pull Request. Ver también *GitHub guarda el
proyecto, no la memoria viva de la mascota* más arriba.

Los documentos legales están en inglés y esa versión es la autoritativa.

## Hoja de ruta

Solo pasos ya respaldados por la especificación
([`PROJECT_SPEC.md` §15](./PROJECT_SPEC.md)) y la visión de producto v0.6
([`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md)):

1. **Fase 2 — Prototipo de memoria:** el pipeline local de aprendizaje ya
   existe y se demostró de extremo a extremo (enseñar en español → recargar →
   preguntar, respondido desde PostgreSQL). Pendiente dentro de la Fase 2: la
   matriz completa de idiomas con proveedor real (enseñar ES → preguntar EN
   tras un reinicio completo) y resolver P-03 antes de cualquier uso público de
   OpenCode Go.
2. **Fase 3 — La mascota 3D:** implementada con Three.js vanilla y **Meli**
   (el único activo rigado Pip V4, con boca que habla en modo texto). El
   director de animación (S4) también está implementado.
3. **Fase 4 — Personalidad:** rasgos graduales y explicables y sus efectos;
   la preferencia de iniciativa/curiosidad por usuario (S3) ya está
   implementada. La evolución de personalidad más allá de la semilla
   provisional sigue pendiente.
4. **Fase 5 — Primera experiencia viva:** conversación natural con un único
   composer, memoria privada por usuario, curiosidad acotada, cuidados y diario
   ya implementados (S2b–S4); queda la **voz autogestionada** (STT/TTS local,
   audio efímero, S5–S6), que empieza en ES/EN. El desarrollo y las pruebas se
   hacen en el PC del promotor.
5. **Fase 6 — Comunidad:** las cuentas y conversaciones privadas ya existen;
   quedan anti-spam, moderación completa (preguntas y transcripciones de voz
   incluidas), cola de revisión/retirada y pulido de relación (S7).
6. **Fase 7 — Despliegue (puerta pre-VPS):** solo cuando el producto esté
   terminado —seguridad, backups y restauración, decisión de proveedor,
   dimensionado de voz en CPU-only, lanzamiento en servidor propio con
   Caddy/HTTPS, de forma gradual.
7. **Fase 8 — Evolución solo si hay demanda:** procesamiento en segundo plano,
   búsqueda semántica o caché, medidos por necesidades reales.

Ver [`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md) para el
orden seguro de fases S0→S7 y la puerta de aceptación de cada una.

## Agradecimientos

Gracias a todas las personas que ayudarán a construir esta única criatura para
el mundo entero —quienes la enseñarán, quienes traducirán su voz a nuevos
idiomas, quienes diseñarán y desarrollarán su cuerpo y su comportamiento, y
quienes probarán, revisarán y debatirán cómo debe aprender y crecer.

*Un mundo. Una mascota. Toda una vida de aprendizaje colectivo.*
