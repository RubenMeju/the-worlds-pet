# Zu LA MASCOTA DEL MUNDO beitragen

**Lesen auf:**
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

> **Hauptsprache: Spanisch.** Dies ist die kanonische Version; falls eine
> Übersetzung abweicht, hat diese Version Vorrang.

Danke, dass du hilfst, das einzige von der ganzen Welt geteilte Haustier zu
bauen.

Es gibt zwei unabhängige Wege der Teilnahme — bitte vermische sie nicht:

- **Dem Haustier etwas beibringen** geschieht *innerhalb der Anwendung*, nicht
  auf GitHub. Es erfordert kein GitHub-Konto und keine Pull Requests. Der lokale
  Prototyp erlaubt bereits Konversation, Lehren und Pflege; das öffentliche
  Lehren wartet auf Throttling, Authentifizierung und vollständige Moderation.
- **Das Projekt verbessern** (Code, Dokumentation, Ideen) geschieht hier auf
  GitHub. Diese Anleitung behandelt nur diesen Weg.

## Bevor du beginnst

1. Lies [`PROJECT_SPEC.md`](./PROJECT_SPEC.md) (v0.6) — es ist das
   grundlegende Dokument. Seine Prinzipien (§3), vereinbarten Technologien (§4)
   und Entwicklungsregeln (§18) werden nicht einseitig geändert; offene Fragen
   stehen in §17 und dürfen nicht stillschweigend erfunden werden.
2. Lies [`docs/implementation-decisions.md`](./docs/implementation-decisions.md)
   für die operativen Entscheidungen (Versionen, Tooling, Struktur).
3. Prüfe den aktuellen Stand ehrlich in der Tabelle der
   [`README.de.md`](./README.de.md): Die Phasen S0–S4 (Konten, natürliche
   Konversation, privates Gedächtnis, Neugier, Pflege, Animationsregie) sind
   lokal implementiert und getestet; die selbstgehostete Stimme (S5–S6), die
   vollständige Moderation und die Bereitstellung stehen noch aus.

## Lokale Einrichtung

Voraussetzungen: **Python 3.13** über [uv](https://docs.astral.sh/uv/),
**Node.js 24 + pnpm** und **Docker** (PostgreSQL in der Entwicklung).

Schnellstart (startet Datenbank, Migrationen, Seed, API und Web):

```bash
cp .env.example .env        # fülle POSTGRES_PASSWORD, DJANGO_SECRET_KEY und DATABASE_URL aus
pnpm install
uv --directory apps/api sync
pnpm dev:local
```

Oder manueller Start:

```bash
openssl rand -hex 24        # lokales PostgreSQL-Passwort (gleicher Wert in beiden Variablen)
openssl rand -hex 32        # DJANGO_SECRET_KEY
pnpm db:migrate
pnpm db:seed                # legt das vorläufige Haustier an (idempotent)
pnpm dev:api                # Terminal 1: Django auf 127.0.0.1:8001
pnpm dev:web                # Terminal 2: Vite auf localhost:5173
```

Hinweise:

- KI-Zugangsdaten leben nur in der `.env` des Backends, niemals im Frontend.
  `AI_PROVIDER=mock` ist der Standardwert (deterministisch, ohne Netz, ohne
  Kosten). Der echte Anbieter ist nur für lokale Experimente gedacht (P-03).
- Wenn Port `5433` belegt ist, ändere `POSTGRES_PORT` und den Port in
  `DATABASE_URL` gleichzeitig.

## Änderungen vornehmen

1. Forke das Repository und erstelle einen thematischen Branch von `main`.
2. Halte die Änderungen konsistent mit dem umliegenden Code und der
   Spezifikation:
   - Backend: Modelle/Dienste (Domäne) getrennt von den DRF-Views; das Backend
     ist der einzige Schreiber des Gedächtnisses; die KI-Schicht
     (`apps/api/worldpet/ai.py`) darf niemals auf die Datenbank zugreifen oder
     persistente Identitäten vergeben.
   - Frontend: Der Zustand fließt vom Backend zu den Props von `PetViewport`;
     die Rendering-Schicht muss von der Domänenlogik unabhängig bleiben.
   - Das Haustier wird **immer über seine feste Identität (`id = 1`)**
     adressiert — niemals „das erste Haustier“ (`first()`/`LIMIT 1` sind
     konstruktionsbedingt verboten).
3. Füge Tests für Verhaltensänderungen hinzu oder aktualisiere sie.
4. Führe die Prüfungen vor dem Öffnen eines Pull Requests aus:

   ```bash
   pnpm test          # Vitest (Frontend) + pytest (Backend, isolierte Test-DB)
   pnpm typecheck     # TypeScript
   pnpm build         # Produktions-Build des Frontends
   pnpm api:check     # Django-Systemprüfung
   ```

5. Öffne den Pull Request mit einer klaren Beschreibung von *was* und *warum*.
   Die Betreuungsperson prüft; nichts wird ohne Prüfung zusammengeführt.

## Contributor License Agreement

Es ist beabsichtigt, dass Code- und Dokumentationsbeiträge unter dem Contributor
License Agreement des Projekts erfolgen: Du behältst dein Urheberrecht und
gewährst dem Projekt die nötigen Berechtigungen, akzeptierte Beiträge zu nutzen,
zu ändern, einzubinden, zu pflegen und kommerziell zu verwerten. Der aktuelle
Text ist ein **konzeptioneller Entwurf**, der noch einer professionellen
Rechtsprüfung bedarf:
[`docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md`](./docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md).

Bis der endgültige CLA-Text und der Annahmemechanismus veröffentlicht sind,
werden Beiträge von der Betreuungsperson von Fall zu Fall gehandhabt — behandle
den Entwurf nicht als unterzeichnet und reiche keine Arbeit ein, deren Rechte du
nicht besitzt.

## Ideen, Fehler und Diskussion

Öffne ein Issue für Fehler, Vorschläge und Fragen zu Verhalten, Persönlichkeit,
Lernen, Gedächtnis, Architektur oder Evolution. Allgemeine Ideen, die du in einem
Issue teilst, werden nicht zum ausschließlichen Eigentum von jemandem und
verpflichten das Projekt nicht, sie umzusetzen.

## Feste Regeln

- **NIEMALS** Geheimnisse, eine echte `.env`, Datenbank-Dumps/-Backups oder
  personenbezogene Daten hochladen. `.env.example` enthält nur sichere
  Beispielwerte.
- Stelle das Projekt nicht als OSI-Open-Source dar und verwende seinen Code nicht
  über die [Nutzungsbedingungen des Codes](./docs/legal/CODE_USE_TERMS.md) hinaus.
- Behaupte nicht, dass eine offene Entscheidung der Spezifikation (Liste in
  `PROJECT_SPEC.md` §17) in Code, Dokumentation oder Kommentaren gelöst ist.
- Befolge den [Verhaltenskodex](./CODE_OF_CONDUCT.de.md); melde
  Sicherheitsprobleme über [`SECURITY.md`](./SECURITY.md), niemals in öffentlichen
  Issues.
- Wenn du Dokumentation übersetzt, befolge
  [`docs/i18n/TRANSLATION_STATUS.md`](./docs/i18n/TRANSLATION_STATUS.md) und halte
  interne Links und Befehle unverändert.

## Governance

Wie Entscheidungen geprüft und akzeptiert werden, ist in
[`GOVERNANCE.md`](./GOVERNANCE.md) beschrieben (interimistisches Modell mit einer
einzigen Betreuungsperson).
