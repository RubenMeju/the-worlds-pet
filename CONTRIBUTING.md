# Contributing to THE WORLD'S PET

Thank you for helping build the one pet shared by the whole world.

There are two independent ways to participate — please don't mix them up:

- **Teaching the pet** will happen *inside the application* in a future phase.
  It will require **no GitHub account and no Pull Requests**. That feature does
  not exist yet (Phase 2); today there is nothing to teach the pet with.
- **Improving the project** (code, documentation, ideas) happens here on
  GitHub. This guide covers only that.

## Before you start

1. Read [`PROJECT_SPEC.md`](./PROJECT_SPEC.md) (v0.5) — it is the founding
   document. Its principles (§3), agreed technologies (§4) and development
   rules (§18) are not up for unilateral change; pending questions are listed
   in §17 and must not be silently invented.
2. Read [`docs/implementation-decisions.md`](./docs/implementation-decisions.md)
   for operational decisions (versions, tooling, layout).
3. Check the current status honestly: Phase 1 (foundation) is implemented;
   the learning pipeline, real AI provider, 3D pet and deployment are future
   phases (see the status table in [`README.md`](./README.md)).

## Local setup

Requirements: **Python 3.13** via [uv](https://docs.astral.sh/uv/),
**Node.js 24 + pnpm**, and **Docker** (PostgreSQL in development).

```bash
cp .env.example .env        # fill in POSTGRES_PASSWORD, DJANGO_SECRET_KEY, DATABASE_URL
openssl rand -hex 24        # local PostgreSQL password (same value in both variables)
openssl rand -hex 32        # DJANGO_SECRET_KEY
pnpm install
uv --directory apps/api sync
docker compose up -d db     # PostgreSQL on 127.0.0.1:5433
pnpm db:migrate
pnpm db:seed                # seed the provisional pet (idempotent)
pnpm dev:api                # terminal 1: Django on 127.0.0.1:8001
pnpm dev:web                # terminal 2: Vite on localhost:5173
```

Notes:

- AI credentials live only in the backend `.env`, never in the frontend.
  `AI_PROVIDER=mock` is the default (deterministic, no network, no cost).
- If port `5433` is taken, change `POSTGRES_PORT` and the port in
  `DATABASE_URL` together.

## Making changes

1. Fork the repository and create a topic branch from `main`.
2. Keep changes consistent with the surrounding code and the spec:
   - Backend: models/services (domain) stay separate from DRF views;
     the backend is the only writer of memory; the AI layer
     (`apps/api/worldpet/ai.py`) must never access the database or assign
     persistent identities.
   - Frontend: state flows from the backend into `PetViewport` props; the
     rendering layer must stay independent of domain logic.
   - The pet is addressed **always by its fixed identity (`id = 1`)** —
     never "the first pet" (`first()`/`LIMIT 1` are forbidden by design).
3. Add or update tests for behaviour changes.
4. Run the checks before opening a pull request:

   ```bash
   pnpm test          # Vitest (frontend) + pytest (backend, isolated test DB)
   pnpm typecheck     # TypeScript
   pnpm build         # production frontend build
   pnpm api:check     # Django system check
   ```

5. Open the pull request with a clear description of *what* and *why*.
   The maintainer reviews; nothing is merged without review.

## Contributor License Agreement

Code and documentation contributions are intended to be made under the
project's Contributor License Agreement: you keep your copyright and grant the
project the permissions needed to use, modify, incorporate, maintain and
commercially exploit accepted contributions. The current text is a
**conceptual draft** pending professional legal review:
[`docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md`](./docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md).

Until the definitive CLA text and acceptance mechanism are published,
contributions are handled case by case by the maintainer — please don't treat
the draft as already signed, and don't submit work you don't hold rights to.

## Ideas, bugs and discussion

Open an issue for bugs, proposals and questions about behaviour, personality,
learning, memory, architecture or evolution. General ideas you share in an
issue do not become anyone's exclusive property and do not oblige the project
to implement them.

## Hard rules

- **Never** commit secrets, a real `.env`, database dumps/backups or personal
  data. `.env.example` contains only safe example values.
- Do not present the project as OSI open source, and do not reuse its code
  beyond the [code use terms](./docs/legal/CODE_USE_TERMS.md).
- Do not claim a pending spec decision (list in `PROJECT_SPEC.md` §17) is
  settled in code, docs or comments.
- Follow the [Code of Conduct](./CODE_OF_CONDUCT.md); report security issues
  through [`SECURITY.md`](./SECURITY.md), never in public issues.

## Governance

How decisions are reviewed and accepted is described in
[`GOVERNANCE.md`](./GOVERNANCE.md) (interim single-maintainer model).
