# THE WORLD'S PET 🐾

<p align="center">
  <img src="./docs/visual/readme-cover.png" alt="Screenshot of the THE WORLD'S PET app: Meli, the 3D pet, with its chat box" width="100%">
</p>

> **«One world. One pet. A lifetime of collective learning.»**

**Read in:**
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

> **Primary language: Spanish.** This is the canonical version of the README;
> if any translation differs, this version prevails.

THE WORLD'S PET is a single digital creature shared by all of humanity. There is
only one pet —one identity, one memory, one history and one personality— that
grows thanks to the contributions of people from all over the world.

Anyone, anywhere in the world, can help it learn and grow. One person can teach
it something today and another person, in a different country and a different
language, can benefit from that same knowledge tomorrow. What the pet learns
validly becomes part of a single global, persistent collective memory that
belongs to the shared pet, not to any individual user.

This repository contains the code, documentation and specifications needed to
build that creature. Phase 1 (technical foundation), the local Phase 2
teaching → persistence → question cycle, the Phase 3 accounts and private
conversations, **Meli** (the 3D pet Pip V4) and sprints **S0–S4** of the living
product are implemented and tested: natural conversation, private memory,
curiosity, care and the animation director (see
[Current development status](#current-development-status)). The remaining
vision —self-managed voice (local STT/TTS), relationship polish and the pre-VPS
gate— is specified in `PROJECT_SPEC.md` v0.6 and planned in
[`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md). It is still
a local prototype, not a public beta.

---

## Vision and philosophy

Almost all virtual pets belong to a single person. THE WORLD'S PET is based on
the opposite idea:

- **There is exactly one pet for the whole world.** Not one pet per user, per
  country or per language: a single creature with a single identity and a
  single shared life.
- **It starts out knowing very little.** It is not a chatbot that already knows
  everything nor a talking animal skin on a generic assistant. If it has no
  valid knowledge about something, it must say so honestly: *"I don't know that
  yet. Will you teach me?"*.
- **It learns from the community and remembers.** What people teach it —
  validated, checked and accepted— becomes part of its lasting memory.
- **It grows over time.** Its knowledge, experiences, understanding of the
  world and personality evolve little by little through collective experience.
- **Memory belongs to the application, not to an AI provider.** Artificial
  intelligence helps the pet understand and express itself; knowledge lives in
  our own database and survives any change of provider or model.
- **No owners.** No one owns the pet's personality or memory, and no one can
  impose knowledge without validation. Accepted knowledge cannot simply be
  erased by an individual user.

The goal is to demonstrate that a community can raise a digital creature whose
evolution is worth following: teach it something today, come back tomorrow and
discover that it truly remembers it.

## What makes THE WORLD'S PET different

| It is not… | THE WORLD'S PET is… |
|---|---|
| One pet per user | **One shared pet** for everyone |
| A collection of independent pets | One identity, one history and one personality |
| A chatbot that looks like an animal | A creature that must admit what it does not know |
| Knowledge locked inside an AI model | A collective memory stored in our own database |
| Knowledge isolated by language | Knowledge retrievable across languages |

The AI proposes; the backend decides. No message —human or artificial— directly
modifies the pet's memory. Contributions are interpreted, validated,
deduplicated, checked for contradictions and only then accepted into memory.

## How the shared pet works

When someone arrives, they meet the pet as the center of the experience:

- They can **talk** to it and ask it questions.
- They can **teach** it things: *"An octopus has three hearts"*, *"This is a
  dog"*, words from their own language, ideas and experiences.
- They can **take care** of it —feed it, pet it, play with it— with simple
  actions that never require AI and that change its energy, mood and
  affectivity.
- They can see **what it knows**, what it is still discovering and what it does
  not know yet, and consult its memories and history.

Everything it learns can be traced back to its origin: in general terms, it can
remember what it learned first, in which language it was taught and when,
without exposing personal data of the person who taught it.

> **Honest status (updated 2026-12-30):** the local cycle
> teaching → persistence → question is implemented and demonstrated manually
> from the interface. Also implemented and tested are accounts with verified
> email, private conversations, private per-user memory with transparency and
> deletion, account deletion, **Meli** (the Pip V4 creature with facial rig and
> animated mouth in text mode), natural conversation with a single composer,
> Meli's bounded curiosity, care (feed/pet/play) and the animation director.
> The unified composer classifies intent and responds without AI to greetings,
> user status and questions about Meli/Valo. Self-managed voice (S5–S6) remains
> planned. This is a **local prototype on a single machine**, not a public beta
> or a deployed multi-user service: moderation is a minimal first ES/EN layer,
> there is no review queue yet and the real AI provider (OpenCode Go) remains
> **experimental and not authorized for public production** until its terms of
> use are verified (P-03). Do not expose it to the Internet yet.

## The global collective memory

The pet has **one global memory**, and the rules are simple:

- **There is no separate memory per user, country or language.** Accepted
  knowledge is shared by everyone.
- Memory is **persistent**: it survives restarts and belongs to the continuous
  life of the single pet.
- What is taught anywhere in the world can later be retrieved by anyone,
  **even in another language**: concepts are stored by identity, not by the
  word used to teach them, so what was taught in Spanish can be answered in
  English, Chinese or any other verified language.
- Memory **grows and evolves over time**, with the community.
- Not everything a user writes becomes knowledge. Contributions go through
  validation, moderation, deduplication and contradiction management. Facts,
  opinions and preferences are never mixed as if they were the same thing.
- Private conversations and personal data are **not** incorporated wholesale
  into collective memory. Only the original text of contributions actually
  used for teaching is preserved, linked to what it originated.

Concepts can have several names in the same language and the same word can
mean different concepts (think of *bank*): ambiguity is expected and must be
resolved with context or by asking, never silently merging different concepts
nor choosing one at random.

### GitHub stores the project, not the pet's living memory

This distinction matters:

**GitHub hosts the project, not the pet's memory.**

In this public repository you will find:

- Source code and documentation
- The project specification and technical decisions
- Learning rules, moderation design and tools
- Everything needed to run and evolve the software

The project's own infrastructure will store:

- Accepted collective knowledge, concepts and relationships
- Contributions and their provenance
- Memories and relevant life events
- The pet's persistent state and personality

Living memory will **not** be stored in the Git repository and user data
will **not** be published automatically on GitHub. Publishing the code does not
mean the production database is public or downloadable. Any future policy of
access, reuse and rights over community contributions will be defined
separately and explicitly.

## How humanity can contribute

There are three distinct ways to help build the single pet:

### A. Teach the pet (in the app)

People can teach the pet knowledge, languages, experiences and ideas about the
world directly in the app. Accepted contributions feed the same collective
memory, so what one person teaches benefits everyone.

> These knowledge contributions happen **inside the app** and **do not**
> require creating Pull Requests on GitHub. The local cycle already works;
> public teaching awaits throttling, authentication and complete moderation.

### B. Improve the project (code and engineering)

Developers can contribute to the code, architecture, interface, performance,
security, AI integration and features, following the project specification.

### C. Help shape its evolution (ideas and discussion)

Anyone can propose improvements to the pet's personality, behavior,
capabilities, learning, memory and experience, and discuss them on GitHub
through issues and discussions.

## Architecture and technologies

The system is deliberately simple and self-managed:

```mermaid
flowchart LR
    U[Visitor] --> W[React + TypeScript + Vite<br/>frontend]
    W -->|REST API| A[Django + DRF backend<br/>sole writer of memory]
    A --> P[(PostgreSQL<br/>collective memory)]
    A -.-> AI[AI provider<br/>proposes, never decides<br/>experimental local adapter<br/>public route pending P-03]
    C[Caddy<br/>HTTPS + reverse proxy in production] --> W
    C --> A
```

| Layer | Technology | Role |
|---|---|---|
| Frontend | React + TypeScript + Vite | The pet experience, i18n ready (Spanish/English today), single-screen home without page scroll on desktop and mobile |
| Backend | Python 3.13 · Django 5.2 LTS · Django REST Framework | API, domain services, validation — the sole writer of memory |
| Database | PostgreSQL 17 via Django ORM | Concepts, aliases, claims, contributions, memories, personality — with versioned migrations |
| AI | Our `AIProvider` interface + adapters | Providers only propose structured knowledge; the backend validates and decides |
| Infrastructure | Docker Compose · Gunicorn · Caddy | Reproducible local configuration today; our own Linux server in production later |

The domain services (learning, memory retrieval, personality) are separated
from the HTTP layer, and visual representation is separated from the pet's state
through `PetViewport`, so the 3D engine can later be changed without touching
the game logic.

The long-term target languages for *memory and conversation* are stored as
BCP 47 data in the architecture —`en`, `es`, `zh-Hans`, `zh-Hant`, `hi`, `ar`,
`fr`, `bn`, `pt`, `ru`, `ur`, `id`, `de`, `ja`—, but no language is declared
"supported" until it passes verification with the real AI provider. The README,
`CONTRIBUTING.md` and `CODE_OF_CONDUCT.md` are available in all 14 target
languages.

## Current development status

**Phase 1 (foundation), the local Phase 2 teaching → persistence → question
cycle, Phase 3 (accounts, private conversations and private memory), Meli (the
3D pet Pip V4) and sprints S0–S4 of the living product are implemented and
verified as described below — local only, not a public beta:** do not confuse
the local prototype with a finished multi-user product. The remaining vision
(self-managed voice S5–S6 and relationship/polish S7) is specified in
`PROJECT_SPEC.md` and planned in safe phases in
[`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md).

Status legend: ✅ implemented · 🧪 verified by automated tests · 🖐️ demonstrated
manually from the interface · ⏳ implemented, pending broader validation · 🔜 not
available yet.

| Area | Status today |
|---|---|
| Project structure, tooling (uv/pnpm), per-environment configuration | ✅ Implemented |
| Database schema and migrations (pet, personality, concepts, aliases, claims, contributions, memories, AI invocations, accounts, conversations) | ✅ Implemented 🧪 |
| The single pet: singleton identity enforced by PostgreSQL (`id = 1`), idempotent seed | ✅ Implemented and tested 🧪 |
| Read API: `GET /health`, `GET /api/pet`, OpenAPI at `/api/schema/` | ✅ Implemented 🧪 |
| `AIProvider` abstraction with deterministic mock (no network, no cost) | ✅ Implemented (tests/development) 🧪 |
| Teaching endpoint `POST /api/interactions/teach` (moderation → extraction → backend resolution/dedup/disputes → atomic write to PostgreSQL) | ✅ Implemented 🧪 🖐️ local demo 2026-12-29 |
| Question endpoint `POST /api/ask` (the backend decides known/disputed/unknown/ambiguous; "I don't know" without calling the provider) | ✅ Implemented 🧪 🖐️ local demo 2026-12-29 |
| Persistence across reloads/restarts (knowledge lives in PostgreSQL, not in the session) | ✅ Implemented 🧪 🖐️ local demo 2026-12-29 |
| Cross-language retrieval (taught in Spanish, asked in English) | ✅ Implemented for the ES/EN routes exercised by tests 🧪 · ⏳ language matrix with real provider pending |
| Real AI provider: OpenCode Go + Muse Ember 1.1 (Responses API) and generic OpenAI-compatible track | ✅ Implemented for local experimentation 🖐️ one manual demo · ⚠️ **experimental — not authorized for public production (P-03 open)** |
| Accounts: registration, email verification/reset, sessions, CSRF, per-account throttling | ✅ Implemented 🧪 |
| Private per-account conversations (history, idempotency, ownership isolation) | ✅ Implemented 🧪 |
| Deterministic first-layer moderation (ES/EN lists, PII/URL/spam/manipulation patterns) applied to teachings, questions and voice transcripts (when they exist) | ✅ Implemented 🧪 · ⏳ complete moderation (P-09) pending — **do not expose publicly yet** |
| Meli — Pip V4 3D rig (18 facial morphs), procedural gestures and CSS fallback — single creature at runtime, no creature selector/evaluation | ✅ Implemented 🧪 |
| Text-mode speaking mouth (estimated speech clock, progressive text reveal) | ✅ Implemented (S1) 🧪 · 🖐️ manual check pending |
| Frontend shell with i18n (ES/EN), login pages, `/account` page, conversation history, responsive single-screen home and unified composer | ✅ Implemented 🧪 |
| Docker: PostgreSQL for development; production images prepared (not deployed) | ✅ Prepared — **not deployed** |
| Shared throttle cache (`DatabaseCache` outside DEBUG, S0) | ✅ Implemented 🧪 |
| Account deletion (confirmed with password; deletes private data, anonymizes global provenance, revokes sessions) | ✅ Implemented (S2a) 🧪 |
| Review queue for `pending_review` teachings, withdrawal of accepted knowledge | 🔜 Pending (pre-VPS gate) — **local only for now** |
| Conversations by text or self-managed voice (local STT/TTS, no cloud, ephemeral audio) | 🔜 Planned (S5–S6); text is already complete |
| Per-user private memory, transparency and deletion (`GET/DELETE /api/me/memories`, UI panel, isolated from collective memory) | ✅ Implemented (S2a) 🧪 |
| Natural conversation with a single composer (intent/scope in backend, 0/1 AI call per turn; legacy ask/teach routes remain as wrappers) | ✅ Implemented (S2b) 🧪 |
| Relational learning core (S2d): canonical predicates, `qualifiers`/`polarity` in claims, multi-concept extraction with existing candidates (1 AI call), cross-user merging/corroboration, contextual disputes, multi-concept comparison and inverse queries | ✅ Implemented (S2d) 🧪 |
| Meli self-knowledge and lore (identity, Valo, Earth/Valo age, owner, number of learnings, capabilities; 0 AI), empathetic user-status responses ("I feel good today", 0 AI, never stored as knowledge) | ✅ Implemented (S2c) 🧪 |
| Meli-initiated questions (S3): `pending_questions` (one live per conversation), deterministic gap detection (quantity, unknown term, ambiguity, missing alias, private breed), follow-up templates, validated answers, cooldown/daily caps/expiry, `initiative_level` per user | ✅ Implemented (S3) 🧪 |
| Priority-based animation director (`director.ts`), inactivity sleep, care actions (feed/pet/play, 0 AI), lazy mood/energy decay, public diary `/api/pet/history` and `/api/concepts` concepts | ✅ Implemented (S4) 🧪 |
| Evolving personality rules and their effects | 🔜 Later evolution (spec Phase 4); S4 covered director and care |
| Complete community moderation, anti-spam, review/withdrawal | 🔜 Phase 6 / S7, pre-VPS gate |
| Public deployment on our own server, backups, monitoring | 🔜 Phase 7 — only with the finished product (pre-VPS gate) |

The authoritative project document is
[`PROJECT_SPEC.md`](./PROJECT_SPEC.md) (v0.6); operational decisions are in
[`docs/implementation-decisions.md`](./docs/implementation-decisions.md) and
the phased implementation plan in
[`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md). Audits
validated this foundation and its known hardening findings are not hidden.

## Run the project locally

Requirements: **Python 3.13** (managed with [uv](https://docs.astral.sh/uv/)),
**Node.js 24 + pnpm** (frontend only) and **Docker** (PostgreSQL in development).

### Quick start

The easiest way to see and use the pet in your browser (local only, nothing is
exposed to the Internet):

```bash
cp .env.example .env   # fill in local secrets (never commit them to the repo)
pnpm dev:local
```

This starts PostgreSQL (Docker), applies migrations and the idempotent seed, and
starts:

- **App:** http://localhost:5173
- **API:** http://127.0.0.1:8001/health

On the page you can talk to Meli from the composer, take care of it and, if you
log in, manage your conversations and your account. Everything learned is stored
in PostgreSQL: reload the page and the pet will still remember it (the visible
conversation history is session-only). To stop the services, press **Ctrl+C** in
the script's terminal: data is preserved.

> The demo uses the provider configured in your `.env`. With `AI_PROVIDER=mock`
> responses come from the deterministic mock (no cost); with a real provider,
> each teaching/question may consume your subscription according to its
> configuration.

### Manual start (two terminals)

```bash
cp .env.example .env        # fill in local secrets:
openssl rand -hex 24        # PostgreSQL password (same value in POSTGRES_PASSWORD and DATABASE_URL)
openssl rand -hex 32        # DJANGO_SECRET_KEY

pnpm install                # frontend dependencies
uv --directory apps/api sync   # Python dependencies (creates apps/api/.venv)
docker compose up -d db     # PostgreSQL at 127.0.0.1:5433 (POSTGRES_PORT)
pnpm db:migrate             # Django migrations
pnpm db:seed                # seed the provisional pet if it does not exist (idempotent)
```

Then, in two terminals (both loopback only):

```bash
pnpm dev:api   # Django at http://127.0.0.1:8001
pnpm dev:web   # Vite at http://localhost:5173
```

Quick checks:

```bash
curl http://127.0.0.1:8001/health
curl http://127.0.0.1:8001/api/pet
curl http://127.0.0.1:8001/api/schema/ -H 'Accept: application/json'   # OpenAPI
```

Notes:

- If port `5433` is busy, change `POSTGRES_PORT` **and** the port inside
  `DATABASE_URL` in `.env` so they match.
- AI credentials live only in the backend (`.env`), never in the frontend.
  `.env.example` uses `AI_PROVIDER=mock` by default (no cost, no network). A real
  provider (`opencode-go` / `openai-compatible`) is implemented for **local
  experimentation only**; OpenCode Go is not authorized for public production
  until P-03 is resolved (see `docs/provider-verification.md`).
- The frontend talks to the API on the same origin by default (`VITE_API_URL`
  empty): in development Vite proxies `/api` and `/health` to
  `VITE_PROXY_TARGET` (`http://127.0.0.1:8001`), so session/CSRF cookies
  (`SameSite=Lax`) work from `http://localhost:5173`. See
  `docs/architecture/web-visual.md`.

| Command | What it does |
|---|---|
| `pnpm dev:local` | Full local startup (DB, migrations, seed, API and web) |
| `pnpm dev:api` / `pnpm dev:web` | Run Django / Vite in development |
| `pnpm test` | Frontend tests (Vitest) + backend tests (pytest, isolated test DB) |
| `pnpm typecheck` | Frontend TypeScript type check |
| `pnpm build` | Frontend production build |
| `pnpm db:migrate` / `pnpm db:seed` | Apply migrations / seed the singleton pet |
| `pnpm api:check` | Django system check |
| `pnpm api:schema` | Regenerate TypeScript types from OpenAPI (requires Django running) |
| `uv --directory apps/api run ruff check .` | Backend lint (also in CI) |

CI runs the same checks in GitHub Actions
(`.github/workflows/ci.yml`): backend tests against PostgreSQL + ruff +
`pip-audit`, frontend typecheck/tests/build, OpenAPI drift +
`schema.d.ts` and a smoke test of the production API image.

The production configuration (`docker-compose.prod.yml`, API image with
Gunicorn, web image with Caddy, `Caddyfile`) is prepared for a future own server
(Phase 7), but **nothing is deployed yet**. Before starting the API outside
DEBUG, apply migrations, create the shared throttle cache table and seed the pet
(`manage.py migrate`, `manage.py createcachetable`, `manage.py seed_pet`), and
provide the SMTP/email variables required by `DEBUG=false`. The actual deployment
—domain, secrets, backups and provider terms verification— belongs to the
pre-VPS gate of Phase 7.

### First verified functional milestone (manual local demonstration, 2026-12-29)

Sequence performed from the interface, on a single local machine:

1. Teach: "Cars have 4 wheels" → the pet responded: "I learned something new!
   I'll save it in my memory: car".
2. Reload the page.
3. Ask: "How many wheels does a car have?" → the pet responded: "A car has 4
   wheels".

What it demonstrates: the full cycle teaching → persistence in PostgreSQL →
retrieval after reload → answer based on what was taught, without the answer
being in the browser session.

What it **does not** demonstrate (do not confuse): it is not a public beta, it
is not a multi-user or production "global memory" demonstration, and it does not
by itself validate the full language matrix with the real provider.

Provider/model of this demonstration (confirmed in the local `ai_invocations`
logs and in the non-secret environment configuration, without showing
credentials): **OpenCode Go — `muse-ember-1.1`** for extraction
(22:00:51 UTC, status `ok`) and for answer generation (22:02:04 UTC,
status `ok`); recorded cost `unknown` (subscription by allowance, not a USD
amount per call). Go remains an **experimental** provider, not authorized to
serve the public until P-03 is resolved. The effective timeout in that demo was
`AI_TIMEOUT_MS=30000` in the local `.env` (the repository default remains
20000; see `docs/provider-verification.md` §5).

## Contributing to the project

Contributions to the *software and the idea* are welcome. How to collaborate
(setup, checks, review process, CLA draft) is detailed in
[`CONTRIBUTING.en.md`](./CONTRIBUTING.en.md); how decisions are reviewed and
accepted, in [`GOVERNANCE.md`](./GOVERNANCE.md); community standards, in
[`CODE_OF_CONDUCT.en.md`](./CODE_OF_CONDUCT.en.md):

- **Code:** fork, create a branch from `main`, keep changes consistent with
  [`PROJECT_SPEC.md`](./PROJECT_SPEC.md) and run the checks before a PR:
  `pnpm test`, `pnpm typecheck`, `pnpm build` and `pnpm api:check`.
- **Ideas and design:** open an issue or discussion about personality,
  behavior, learning, memory or experience, remembering that spec open-question
  list decisions (§17) must not be invented silently.
- **Never** upload secrets, real `.env` files, database dumps or personal data.
- Want to translate the documentation? See
  [`docs/i18n/TRANSLATION_STATUS.md`](./docs/i18n/TRANSLATION_STATUS.md).

Teaching knowledge to the pet happens inside the app; please do not try to
"teach it" by editing code or uploading data to this repository.

## Security and privacy

- Secrets exist only in the backend environment; `.env.example` contains only
  safe example values. `.env` is ignored by Git and must never be uploaded.
- The project is designed to be suitable for general audiences, including
  minors: moderation and privacy come before speed, and conflicts are resolved
  in favor of moderation and privacy. Complete moderation arrives with the
  community phases. Write endpoints exist for the local demo: **local use only
  — do not expose them to a network you do not control until throttling,
  authentication and complete moderation arrive.**
- This phase does not require personal identity to participate and user data
  produced by the app will not be published on GitHub.
- Report security problems responsibly and privately — never open a public
  issue with secrets or exploitation details. See
  [`SECURITY.md`](./SECURITY.md) for the procedure.

Known hardening work is tracked honestly by the project instead of being hidden.

## License and participation terms

THE WORLD'S PET follows a **public and source-available** model: the code is
visible so anyone can read it, study it and participate in the official
project, but **it is not open source** under the OSI definition and no standard
open-source license applies. Reusing the software, deploying independent
instances, distributing copies or derivatives, or commercializing it requires
specific authorization from the project holder.

> **No definitive license has been published yet.** The intended terms are
> provisionally drafted in
> [`docs/legal/CODE_USE_TERMS.md`](./docs/legal/CODE_USE_TERMS.md) —pending
> professional legal review— and future commercial authorizations would be
> granted on a case-by-case basis (see
> [`docs/legal/COMMERCIAL_LICENSING_POLICY.md`](./docs/legal/COMMERCIAL_LICENSING_POLICY.md)).
> Until then, all rights not expressly granted are reserved.

Contributing code or documentation is intended to happen under a Contributor
License Agreement in which contributors retain their copyright and grant the
project broad non-exclusive permissions (draft:
[`docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md`](./docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md)).

None of this transfers rights over the pet's future community memory —whose
principles are drafted in
[`docs/legal/MEMORY_POLICY.md`](./docs/legal/MEMORY_POLICY.md)— and no one owns
the collective memory or the pet's personality. Teaching the pet from the
future app will have its own draft terms
([`docs/legal/APP_CONTRIBUTION_TERMS.md`](./docs/legal/APP_CONTRIBUTION_TERMS.md))
and will never require a CLA or a Pull Request. See also *GitHub stores the
project, not the pet's living memory* above.

The legal documents are in English and that version is authoritative.

## Roadmap

Only steps already backed by the specification
([`PROJECT_SPEC.md` §15](./PROJECT_SPEC.md)) and the v0.6 product vision
([`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md)):

1. **Phase 2 — Memory prototype:** the local learning pipeline already exists
   and was demonstrated end to end (teach in Spanish → reload → ask, answered
   from PostgreSQL). Pending within Phase 2: the full language matrix with a
   real provider (teach ES → ask EN after a full restart) and resolving P-03
   before any public use of OpenCode Go.
2. **Phase 3 — The 3D pet:** implemented with vanilla Three.js and **Meli**
   (the only rigged Pip V4 asset, with a speaking mouth in text mode). The
   animation director (S4) is also implemented.
3. **Phase 4 — Personality:** gradual and explainable traits and their effects;
   per-user initiative/curiosity preference (S3) is already implemented.
   Personality evolution beyond the provisional seed is still pending.
4. **Phase 5 — First living experience:** natural conversation with a single
   composer, per-user private memory, bounded curiosity, care and diary already
   implemented (S2b–S4); **self-managed voice** remains (local STT/TTS,
   ephemeral audio, S5–S6), starting in ES/EN. Development and testing are done
   on the promoter's PC.
5. **Phase 6 — Community:** accounts and private conversations already exist;
   anti-spam, complete moderation (including questions and voice transcripts),
   review/withdrawal queue and relationship polish (S7) remain.
6. **Phase 7 — Deployment (pre-VPS gate):** only when the product is finished
   —security, backups and restore, provider decision, CPU-only voice sizing,
   launch on our own server with Caddy/HTTPS, gradually.
7. **Phase 8 — Evolution only if there is demand:** background processing,
   semantic search or caching, measured by real needs.

See [`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md) for the
safe phase order S0→S7 and the acceptance gate for each one.

## Acknowledgments

Thanks to all the people who will help build this single creature for the whole
world —those who will teach it, those who will translate its voice into new
languages, those who will design and develop its body and behavior, and those
who will test, review and debate how it should learn and grow.

*One world. One pet. A lifetime of collective learning.*
