# Contributing to THE WORLD'S PET

**Read in:**
[Español](./CONTRIBUTING.md) ·
[English](./CONTRIBUTING.en.md) ·
[简体中文](./CONTRIBUTING.zh-Hans.md) ·
[繁體中文](./CONTRIBUTING.zh-Hant.md) ·
[हिन्दी](./CONTRIBUTING.hi.md) ·
[العربية](./CONTRIBUTING.ar.md) ·
[Français](./CONTRIBUTING.fr.md) ·
[বাংলা](./CONTRIBUTING.bn.md) ·
[Português](./CONTRIBUTING.pt.md) ·
[Русский](./CONTRIBUTING.ru.md) ·
[اردو](./CONTRIBUTING.ur.md) ·
[Bahasa Indonesia](./CONTRIBUTING.id.md) ·
[Deutsch](./CONTRIBUTING.de.md) ·
[日本語](./CONTRIBUTING.ja.md)

> **Primary language: Spanish.** This is the canonical version; if any
> translation differs, this version prevails.

Thank you for helping build the single pet shared by the whole world.

There are two independent ways to participate — please do not mix them:

- **Teaching the pet** happens *inside the app*, not on GitHub. It does not
  require a GitHub account or Pull Requests. The local prototype already lets
  you converse, teach and care; public teaching awaits throttling,
  authentication and complete moderation.
- **Improving the project** (code, documentation, ideas) happens here on GitHub.
  This guide covers only that path.

## Before you start

1. Read [`PROJECT_SPEC.md`](./PROJECT_SPEC.md) (v0.6) — it is the foundational
   document. Its principles (§3), agreed technologies (§4) and development rules
   (§18) are not changed unilaterally; pending questions are in §17 and must not
   be invented silently.
2. Read [`docs/implementation-decisions.md`](./docs/implementation-decisions.md)
   for operational decisions (versions, tooling, structure).
3. Check the current status honestly in the table at
   [`README.en.md`](./README.en.md): phases S0–S4 (accounts, natural
   conversation, private memory, curiosity, care, animation director) are
   implemented and tested locally; self-managed voice (S5–S6), complete
   moderation and deployment remain pending.

## Local setup

Requirements: **Python 3.13** via [uv](https://docs.astral.sh/uv/), **Node.js 24
+ pnpm** and **Docker** (PostgreSQL in development).

Quick start (starts database, migrations, seed, API and web):

```bash
cp .env.example .env        # fill in POSTGRES_PASSWORD, DJANGO_SECRET_KEY and DATABASE_URL
pnpm install
uv --directory apps/api sync
pnpm dev:local
```

Or manual start:

```bash
openssl rand -hex 24        # local PostgreSQL password (same value in both variables)
openssl rand -hex 32        # DJANGO_SECRET_KEY
pnpm db:migrate
pnpm db:seed                # seed the provisional pet (idempotent)
pnpm dev:api                # terminal 1: Django at 127.0.0.1:8001
pnpm dev:web                # terminal 2: Vite at localhost:5173
```

Notes:

- AI credentials live only in the backend `.env`, never in the frontend.
  `AI_PROVIDER=mock` is the default value (deterministic, no network, no cost).
  The real provider is only for local experimentation (P-03).
- If port `5433` is busy, change `POSTGRES_PORT` and the port in
  `DATABASE_URL` at the same time.

## Making changes

1. Fork the repository and create a topic branch from `main`.
2. Keep changes consistent with nearby code and with the spec:
   - Backend: models/services (domain) separated from DRF views; the backend is
     the sole writer of memory; the AI layer (`apps/api/worldpet/ai.py`) must
     never access the database or assign persistent identities.
   - Frontend: state flows from the backend to `PetViewport` props; the
     rendering layer must remain independent of domain logic.
   - The pet is **always addressed by its fixed identity (`id = 1`)** — never
     "the first pet" (`first()`/`LIMIT 1` are forbidden by design).
3. Add or update tests for behavior changes.
4. Run the checks before opening a pull request:

   ```bash
   pnpm test          # Vitest (frontend) + pytest (backend, isolated test DB)
   pnpm typecheck     # TypeScript
   pnpm build         # frontend production build
   pnpm api:check     # Django system check
   ```

5. Open the pull request with a clear description of *what* and *why*. The
   maintainer reviews; nothing is merged without review.

## Contributor License Agreement

Code and documentation contributions are intended to be made under the
project's Contributor License Agreement: you retain your copyright and grant the
project the necessary permissions to use, modify, incorporate, maintain and
commercially exploit accepted contributions. The current text is a **conceptual
draft** pending professional legal review:
[`docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md`](./docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md).

Until the definitive CLA text and acceptance mechanism are published,
contributions are handled case by case by the maintainer — do not treat the
draft as signed and do not submit work whose rights you do not own.

## Ideas, bugs and debate

Open an issue for bugs, proposals and questions about behavior, personality,
learning, memory, architecture or evolution. General ideas you share in an
issue do not become anyone's exclusive property nor obligate the project to
implement them.

## Firm rules

- **Never** upload secrets, a real `.env`, database dumps/backups or personal
  data. `.env.example` contains only safe example values.
- Do not present the project as OSI open source or reuse its code beyond the
  [code use terms](./docs/legal/CODE_USE_TERMS.md).
- Do not claim that a pending spec decision (list in `PROJECT_SPEC.md` §17) is
  resolved in code, documentation or comments.
- Follow the [Code of Conduct](./CODE_OF_CONDUCT.en.md); report security
  problems through [`SECURITY.md`](./SECURITY.md), never in public issues.
- If you translate documentation, follow
  [`docs/i18n/TRANSLATION_STATUS.md`](./docs/i18n/TRANSLATION_STATUS.md) and keep
  internal links and commands intact.

## Governance

How decisions are reviewed and accepted is described in
[`GOVERNANCE.md`](./GOVERNANCE.md) (interim single-maintainer model).
