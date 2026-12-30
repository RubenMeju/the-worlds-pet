# THE WORLD'S PET 🐾

> **"One world. One pet. A lifetime of collective learning."**
>
> *Un mundo. Una mascota. Toda una vida de aprendizaje colectivo.*

THE WORLD'S PET is a single digital creature shared by the whole of humanity.
There is one pet — one identity, one memory, one history and one personality —
that grows thanks to the contributions of people everywhere.

Anyone, anywhere in the world, can help it learn and grow. One person can teach
it something today, and another person, in a different country and a different
language, can benefit from that same knowledge. The knowledge the pet validly
learns becomes part of a single, persistent, global collective memory that
belongs to the one shared pet — not to any individual user.

This repository contains the code, documentation and specifications needed to
build that creature. Phase 1 (the technical foundation) is committed; a local
Phase 2 teach→persist→ask loop is implemented and manually demonstrated (see
[Current development status](#current-development-status)). The collective,
multi-user learning experience itself remains a later-phase goal.

---

## Vision and philosophy

Most virtual pets belong to one person. THE WORLD'S PET is built on the
opposite idea:

- **There is exactly one pet for the entire world.** Not one pet per user, not
  one pet per country, not one pet per language: a single creature with a
  single identity and a single shared life.
- **It starts out knowing very little.** It is not a chatbot that already knows
  everything, and it is not a talking animal skin over a generic assistant. If
  it has no valid knowledge about something, it should say so honestly:
  *"I don't know that yet. Will you teach me?"*
- **It learns from the community, and it remembers.** What people teach it —
  validated, checked and accepted — becomes part of its lasting memory.
- **It grows over time.** Its knowledge, its experiences, its understanding of
  the world and its personality evolve gradually through collective experience.
- **The memory belongs to the application, not to any AI provider.** Artificial
  intelligence helps the pet understand and express things; the knowledge itself
  lives in our own database and survives any change of provider or model.
- **No owners.** Nobody owns the pet's personality or memory, and nobody can
  impose knowledge without validation. Accepted knowledge cannot simply be
  deleted by individual users.

The goal is to prove that a community can raise a digital creature whose
evolution is worth following: teach it something today, come back tomorrow, and
discover that it really remembers.

## What makes THE WORLD'S PET different

| It is not… | THE WORLD'S PET is… |
|---|---|
| A pet per user | **One shared pet** for everyone |
| A collection of independent pets | One identity, one history, one personality |
| A chatbot with an animal appearance | A creature that must admit what it does not know |
| Knowledge locked inside an AI model | A collective memory stored in our own database |
| Knowledge siloed by language | Knowledge that can be retrieved across languages |

AI proposes; the backend decides. No message — human or artificial — modifies
the pet's memory directly. Contributions are interpreted, validated,
deduplicated, checked for contradictions and only then accepted into memory.

## How the one shared pet works

When someone arrives, they meet the pet as the centre of the experience:

- They can **talk** to it and ask it questions.
- They can **teach** it things: *"An octopus has three hearts"*, *"This is a
  dog"*, words in their own language, ideas and experiences.
- In later phases they will be able to **care** for it — feed it, pet it, play
  with it — simple actions that never require AI.
- They can see **what it knows**, what it is still discovering and what it does
  not know yet, and consult its memories and history.

Everything it learns can be traced back to its origin: in general terms, it can
remember what it learned first, in which language it was taught and when —
without exposing personal data about who taught it.

> **Honest status (updated 2026-12-29):** a local teach→persist→ask cycle now
> exists and has been demonstrated manually from the interface (teach in
> Spanish, reload the page, ask again, get the stored answer — see
> [Primera demo local](#primera-demo-local)). This is a **single-machine local
> demonstration**, not a public beta and not a demonstrated multi-user global
> memory service: the write endpoints are unauthenticated and unthrottled,
> moderation is a minimal ES/EN first layer, and the real AI provider
> (OpenCode Go) remains **experimental and not authorised for public
> production** until its terms of use are verified (P-03).

## The global collective memory

The pet has **one global memory**, and the rules are simple:

- There is **no separate memory per user, per country or per language**.
  Accepted knowledge is shared by everyone.
- The memory is **persistent**: it survives restarts and belongs to the ongoing
  life of the single pet.
- Knowledge taught anywhere in the world can later be retrieved by anyone,
  including **in a different language**: concepts are stored by identity, not by
  the word used to teach them, so what was taught in Spanish can be answered in
  English, Chinese or any other verified language.
- The memory **grows and evolves over time**, with the community.
- Not everything a user writes becomes knowledge. Contributions pass through
  validation, moderation, deduplication and contradiction handling. Facts,
  opinions and preferences are never mixed up as if they were the same thing.
- Private conversations and personal data are **not** incorporated wholesale
  into the collective memory. Only the original text of contributions actually
  used for teaching is preserved, linked to what it originated.

Concepts can have several names in the same language, and the same word can
mean different concepts (think of *bank*): ambiguity is expected and must be
resolved with context or by asking — never by silently merging different
concepts or picking one at random.

### GitHub stores the project, not the pet's living memory

This distinction matters:

**GitHub hosts the project — not the pet's memory.**

In this public repository you will find:

- Source code and documentation
- The project specification and technical decisions
- Learning rules, moderation design and tools
- Everything needed to run and evolve the software

The project's own infrastructure will store:

- Accepted collective knowledge, concepts and relationships
- Contributions and their provenance
- Relevant memories and life events
- The pet's persistent state and personality

The living memory will **not** be stored in the Git repository, and user data
will **not** be published automatically to GitHub. Open-sourcing the code does
not mean the production database is public or downloadable. Any future policy
on access, reuse and rights regarding community contributions will be defined
separately and explicitly.

## How humanity can contribute

There are three different ways to help build the one pet:

### A. Teach the pet (in the application)

People will be able to teach the pet knowledge, languages, experiences and
ideas about the world directly in the application. Accepted contributions feed
the same collective memory, so what one person teaches benefits everyone.

> These knowledge contributions happen **inside the application** — they do
> **not** require creating Pull Requests on GitHub. (The local teaching loop
> already works in the demo; see the status section. Public teaching waits for
> throttling, authentication and full moderation.)

### B. Improve the project (code and engineering)

Developers can contribute to the code, architecture, interface, performance,
security, AI integration and features, following the project specification.

### C. Help shape its evolution (ideas and discussion)

Anyone can propose improvements to the pet's personality, behaviour,
capabilities, learning, memory and experience — and debate them on GitHub
through issues and discussions.

## Architecture and technologies

The system is deliberately simple and self-hosted:

```mermaid
flowchart LR
    U[Visitor] --> W[React + TypeScript + Vite<br/>frontend]
    W -->|REST API| A[Django + DRF backend<br/>the only writer of memory]
    A --> P[(PostgreSQL<br/>collective memory)]
    A -.-> AI[AI provider<br/>proposes, never decides<br/>experimental local adapter<br/>public lane pending P-03]
    C[Caddy<br/>HTTPS + reverse proxy in production] --> W
    C --> A
```

| Layer | Technology | Role |
|---|---|---|
| Frontend | React + TypeScript + Vite | The pet experience, i18n-ready (Spanish/English today) |
| Backend | Python 3.13 · Django 5.2 LTS · Django REST Framework | API, domain services, validation — the only writer of memory |
| Database | PostgreSQL 17 via Django ORM | Concepts, aliases, claims, contributions, memories, personality — with versioned migrations |
| AI | Our own `AIProvider` interface + adapters | Providers only propose structured knowledge; the backend validates and decides |
| Infra | Docker Compose · Gunicorn · Caddy | Reproducible local setup today; own Linux server in production later |

Domain services (learning, memory retrieval, personality) are kept separate
from the HTTP layer, and the visual representation is separated from pet state
through `PetViewport`, so the 3D engine can change later without touching game
logic.

Long-term target languages for the *memory and conversation* are stored as
BCP 47 data by the architecture — `en`, `es`, `zh-Hans`, `zh-Hant`, `hi`, `ar`,
`fr`, `bn`, `pt`, `ru`, `ur`, `id`, `de`, `ja` — but no language will be declared
"supported" until it passes verification with the real AI provider.

## Current development status

**Phase 1 (foundation) is committed. Phase 2's local teach→persist→ask loop is
implemented and verified as described below — local only, not a public beta:**
please do not mistake the local demonstration for a finished multi-user
product.

Status legend: ✅ implemented · 🧪 verified by automated tests ·
🖐️ demonstrated manually from the UI · ⏳ implemented, pending fuller
validation · 🔜 not yet available.

| Area | Status today |
|---|---|
| Project structure, tooling (uv/pnpm), settings by environment | ✅ Implemented |
| Database schema & migrations (pet, personality, concepts, aliases, claims, contributions, memories, AI invocations) | ✅ Implemented 🧪 |
| The one pet: singleton identity enforced by PostgreSQL (`id = 1`), idempotent seed | ✅ Implemented and tested 🧪 |
| Read API: `GET /health`, `GET /api/pet`, OpenAPI at `/api/schema/` | ✅ Implemented 🧪 |
| `AIProvider` abstraction with a deterministic mock (no network, no cost) | ✅ Implemented (tests/development) 🧪 |
| Teach endpoint `POST /api/interactions/teach` (moderation → extraction → backend resolution/dedup/disputes → atomic PostgreSQL write) | ✅ Implemented 🧪 🖐️ local demo 2026-12-29 |
| Ask endpoint `POST /api/ask` (backend decides known/disputed/unknown/ambiguous; "I don't know" without calling the provider) | ✅ Implemented 🧪 🖐️ local demo 2026-12-29 |
| Persistence across page reloads / restarts (knowledge lives in PostgreSQL, not in the session) | ✅ Implemented 🧪 🖐️ local demo 2026-12-29 |
| Cross-language retrieval (taught in Spanish, asked in English) | ✅ Implemented for the ES/EN paths exercised by tests 🧪 · ⏳ real-provider language matrix still to validate |
| Real AI provider: OpenCode Go + Muse Ember 1.1 (Responses API) and a generic OpenAI-compatible lane | ✅ Implemented for local experimentation 🖐️ one manual demo · ⚠️ **experimental — not authorised for public production (P-03 open)** |
| First-layer deterministic moderation (ES/EN lists, PII/URL/spam/manipulation patterns) | ✅ Implemented 🧪 · ⏳ full moderation (P-09) pending — **do not expose publicly yet** |
| Frontend shell with i18n (ES/EN), teach/ask composer and visual pet placeholder | ✅ Implemented (placeholder, not the 3D pet) 🧪 |
| Docker: PostgreSQL for development; production images (API + web/Caddy) prepared and built | ✅ Prepared — **not deployed** |
| Authentication, throttling, review queue for `pending_review` teachings | 🔜 Not yet available — **the write endpoints are local-only for now** |
| 3D pet (Three.js vs React Three Fiber spike, licensed asset) | 🔜 Phase 3 |
| Evolving personality rules and effects | 🔜 Phase 4 |
| Playable experience: care actions, diary, polished conversation | 🔜 Phase 5 |
| Community identity, full moderation, anti-spam | 🔜 Phase 6 |
| Public deployment on our own server, backups, monitoring | 🔜 Phase 7 |

The authoritative project document is
[`PROJECT_SPEC.md`](./PROJECT_SPEC.md) (v0.5); operational decisions are in
[`docs/implementation-decisions.md`](./docs/implementation-decisions.md). The
audits validated this foundation, and their known, tracked hardening
findings are not hidden.

## Running the project locally

Requirements: **Python 3.13** (managed with [uv](https://docs.astral.sh/uv/)),
**Node.js 24 + pnpm** (frontend only), and **Docker** (PostgreSQL in development).

```bash
cp .env.example .env        # then fill in the local secrets:
openssl rand -hex 24        # PostgreSQL password (same value in POSTGRES_PASSWORD and DATABASE_URL)
openssl rand -hex 32        # DJANGO_SECRET_KEY

pnpm install                # frontend dependencies
uv --directory apps/api sync   # Python dependencies (creates apps/api/.venv)
docker compose up -d db     # PostgreSQL on 127.0.0.1:5433 (POSTGRES_PORT)
pnpm db:migrate             # Django migrations
pnpm db:seed                # seed the provisional pet if absent (idempotent)
```

Then, in two terminals (both loopback only):

```bash
pnpm dev:api   # Django at http://127.0.0.1:8001
pnpm dev:web   # Vite at http://localhost:5173
```

Open http://localhost:5173 to see the backend/database/AI-provider status, the
visual placeholder of the pet and the provisional seed traits. Quick checks:

```bash
curl http://127.0.0.1:8001/health
curl http://127.0.0.1:8001/api/pet
curl http://127.0.0.1:8001/api/schema/ -H 'Accept: application/json'   # OpenAPI
```

Notes:

- If port `5433` is taken, change `POSTGRES_PORT` **and** the port inside
  `DATABASE_URL` in `.env` to match.
- AI credentials live only in the backend (`.env`), never in the frontend.
  `.env.example` defaults to `AI_PROVIDER=mock` (no cost, no network). A real
  provider (`opencode-go` / `openai-compatible`) is implemented for **local
  experimentation only**; OpenCode Go is not authorised for public production
  until P-03 is resolved (see `docs/provider-verification.md`).
- The frontend talks to the API same-origin by default (`VITE_API_URL` empty):
  in development Vite proxies `/api` and `/health` to `VITE_PROXY_TARGET`
  (`http://127.0.0.1:8001`), so session/CSRF cookies (`SameSite=Lax`) work
  from `http://localhost:5173`. See `docs/architecture/web-visual.md`.

| Command | What it does |
|---|---|
| `pnpm dev:api` / `pnpm dev:web` | Run Django / Vite in development |
| `pnpm test` | Frontend tests (Vitest) + backend tests (pytest, isolated test DB) |
| `pnpm typecheck` | TypeScript check of the frontend |
| `pnpm build` | Production build of the frontend |
| `pnpm db:migrate` / `pnpm db:seed` | Apply migrations / seed the singleton pet |
| `pnpm api:check` | Django system check |
| `pnpm api:schema` | Regenerate TypeScript types from OpenAPI (needs Django running) |

Production configuration (`docker-compose.prod.yml`, API image with Gunicorn,
web image with Caddy, `Caddyfile`) is prepared for a future own server
(Phase 7) but **nothing is deployed yet**. Real deployment — domain, secrets,
backups and provider terms verification — belongs to that phase.

## Primera demo local

La forma más sencilla de ver y usar la mascota en tu navegador (solo local, nada se expone a Internet):

```bash
cp .env.example .env   # rellena los secretos locales (nunca los subas al repo)
pnpm dev:local
```

Esto arranca PostgreSQL (Docker), aplica migraciones y la semilla idempotente, y pone en marcha:

- **App:** http://localhost:5173
- **API:** http://127.0.0.1:8001/health

En la página puedes **preguntar** y **enseñar** desde el composer (selector ES/EN). Todo lo aprendido queda en PostgreSQL: recarga la página y la mascota seguirá recordándolo (el historial de conversación visible es solo de la sesión). Para detener los servicios, pulsa **Ctrl+C** en la terminal del script: los datos se conservan.

> La demo usa el proveedor configurado en tu `.env`. Con `AI_PROVIDER=mock` las respuestas salen del mock determinista (sin coste); con un proveedor real, cada enseñanza/pregunta puede consumir tu suscripción según su configuración.

### Primer hito funcional verificado (demostración local manual, 29-12-2026)

Secuencia realizada desde la interfaz, en una sola máquina local:

1. Enseñar: «Los coches tienen 4 ruedas» → la mascota respondió: «¡He aprendido algo nuevo! Lo guardaré en mi memoria: coche».
2. Recargar la página.
3. Preguntar: «¿Cuántas ruedas tiene un coche?» → la mascota respondió: «Un coche tiene 4 ruedas».

Qué demuestra: el ciclo completo enseñanza → persistencia en PostgreSQL → recuperación tras recargar → respuesta basada en lo enseñado, sin que la respuesta estuviera en la sesión del navegador.

Qué **no** demuestra (no confundir): no es una beta pública, no es una demostración multiusuario ni de la «memoria global» en producción, y no valida por sí sola la matriz completa de idiomas con el proveedor real. Los endpoints de escritura no tienen autenticación ni throttling todavía: uso exclusivamente local.

Proveedor/modelo de esta demostración (confirmado en los registros locales `ai_invocations` y en la configuración no secreta del entorno, sin mostrar credenciales): **OpenCode Go — `muse-ember-1.1`** para extracción (22:00:51 UTC, estado `ok`) y para generación de la respuesta (22:02:04 UTC, estado `ok`); coste registrado `unknown` (suscripción por allowance, no importe USD por llamada). Go se mantiene como proveedor **experimental**, no autorizado para atender público hasta resolver P-03. El timeout efectivo en esa demo fue `AI_TIMEOUT_MS=30000` en el `.env` local (el defecto del repositorio sigue siendo 20000; ver `docs/provider-verification.md` §5).

## Contributing to the project

Contributions to the *software and the idea* are welcome. How to collaborate
(setup, checks, review process, CLA draft) is detailed in
[`CONTRIBUTING.md`](./CONTRIBUTING.md); how decisions are reviewed and
accepted, in [`GOVERNANCE.md`](./GOVERNANCE.md); community standards, in
[`CODE_OF_CONDUCT.md`](./CODE_OF_CONDUCT.md):

- **Code:** fork, branch from `main`, keep changes consistent with
  [`PROJECT_SPEC.md`](./PROJECT_SPEC.md), and run the checks before a PR:
  `pnpm test`, `pnpm typecheck`, `pnpm build` and `pnpm api:check`.
- **Ideas and design:** open an issue or discussion about personality,
  behaviour, learning, memory or experience — remembering that decisions in
  the spec's pending list (§17) must not be silently invented.
- **Never** commit secrets, real `.env` files, database dumps or personal data.

Teaching the pet knowledge will happen inside the application in future
phases — please don't try to "teach" it by editing code or committing data to
this repository.

## Security and privacy

- Secrets exist only in the backend environment; `.env.example` contains only
  safe example values. `.env` is git-ignored and must never be committed.
- The project is designed to be suitable for a general audience, including
  minors: moderation and privacy come before speed, and conflicts are resolved
  in favour of moderation and privacy. Full moderation arrives with the
  community phases. Teach/ask write endpoints now exist for the local demo
  (`AllowAny`, no authentication or throttling yet): **local use only — do not
  expose them to a network you do not control until throttling, authentication
  and full moderation land.**
- No personal identity is required to participate in this phase, and user data
  produced by the application will not be published to GitHub.
- Please report security problems responsibly and privately — never open a
  public issue containing secrets or exploit details. See
  [`SECURITY.md`](./SECURITY.md) for the reporting procedure.

Known hardening work is tracked honestly by the project rather than hidden.

## License and participation terms

THE WORLD'S PET follows a **public, source-available** model: the code is
visible so anyone can read and study it and participate in the official
project, but it is **not open source** under the OSI definition and no
standard open-source license applies. Reusing the software, deploying
independent instances, distributing copies or derivatives, or
commercializing it requires the project holder's specific authorization.

> **A definitive license has not been published yet.** The intended terms are
> drafted provisionally in
> [`docs/legal/CODE_USE_TERMS.md`](./docs/legal/CODE_USE_TERMS.md) — pending
> professional legal review — and future commercial authorizations would be
> granted case by case (see
> [`docs/legal/COMMERCIAL_LICENSING_POLICY.md`](./docs/legal/COMMERCIAL_LICENSING_POLICY.md)).
> Until then, all rights not expressly granted are reserved.

Contributing code or documentation is intended to happen under a Contributor
License Agreement in which contributors keep their copyright and grant the
project broad non-exclusive permissions (draft:
[`docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md`](./docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md)).

None of this transfers any rights over the pet's future community memory —
whose principles are drafted in
[`docs/legal/MEMORY_POLICY.md`](./docs/legal/MEMORY_POLICY.md) — and nobody
owns the collective memory or the pet's personality. Teaching the pet from
the future application will have its own draft terms
([`docs/legal/APP_CONTRIBUTION_TERMS.md`](./docs/legal/APP_CONTRIBUTION_TERMS.md))
and will never require a CLA or a Pull Request. See also
*GitHub stores the project, not the pet's living memory* above.

## Roadmap

Only steps already backed by the specification ([`PROJECT_SPEC.md` §15](./PROJECT_SPEC.md)):

1. **Phase 2 — Memory prototype:** the local learning pipeline now exists and
   was demonstrated end-to-end (teach in Spanish → reload → ask, answered from
   PostgreSQL). Still pending within Phase 2: the full real-provider language
   matrix (teach ES → ask EN after a full restart), throttling/authentication,
   fuller moderation, and resolving P-03 before any public use of OpenCode Go.
2. **Phase 3 — The 3D pet:** engine spike (Three.js vs React Three Fiber),
   licensed asset and basic animations driven by pet state.
3. **Phase 4 — Personality:** gradual, explainable traits and their effects.
4. **Phase 5 — First playable experience:** care actions, diary of discoveries,
   full Spanish/English interface.
5. **Phase 6 — Community:** visitor identity, recorded contributions,
   anti-spam and complete moderation.
6. **Phase 7 — Deployment:** security, backups and launch on our own server
   with Caddy/HTTPS, gradually.
7. **Phase 8 — Evolution only if demanded:** background processing, semantic
   search or caching, measured by real needs.

## Acknowledgements

Thank you to everyone who will help build this one creature for the whole
world — the people who will teach it, the translators who will carry its voice
into new languages, the designers and developers who will shape its body and
behaviour, and everyone who tests, reviews and debates how it should learn and
grow.

*One world. One pet. A lifetime of collective learning.*
