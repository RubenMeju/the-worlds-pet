# Security Policy — THE WORLD'S PET

## Reporting a vulnerability

Please report security vulnerabilities **privately**. Never open a public
issue, pull request or discussion containing secrets, exploit details,
personal data or database content.

Preferred channel:

- Use GitHub's **private vulnerability reporting** for this repository
  (Security → Report a vulnerability), if enabled by the maintainer.
- If that channel is unavailable, contact the repository maintainer privately
  through their GitHub profile — again, without posting technical details in
  public first.

Include, if you can: affected component/commit, impact, reproduction steps
and suggested fix. Please do not include real credentials, tokens, `.env`
files or dumps of any database.

## Scope and expectations

- In scope: the code and configuration published in this repository
  (backend, frontend, Docker/Caddy configuration, repository hygiene).
- There is **no deployed production instance yet** (deployment is Phase 7),
  and no bug-bounty program. Reports are handled by the single maintainer on
  a best-effort basis, with coordinated disclosure once a fix is available.
- AI providers are never given direct database access or secrets, and the
  frontend never holds credentials; reports suggesting otherwise are
  especially welcome.

## Hardening rules for everyone

- Secrets live only in the backend environment; `.env` is git-ignored and must
  never be committed. `.env.example` contains only safe example values.
- Never commit database dumps, backups, logs with personal data or private
  conversations.
- Known, tracked hardening findings are documented by the project rather
  than hidden; please consider checking with the maintainer privately before
  reporting a duplicate.

## Supported versions

Only the current `main` branch is maintained. Older states are not patched
separately when `main` can simply be updated.
