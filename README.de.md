# LA MASCOTA DEL MUNDO 🐾

<p align="center">
  <img src="./docs/visual/readme-cover.png" alt="Screenshot der App LA MASCOTA DEL MUNDO: Meli, das 3D-Haustier, mit ihrem Chatfenster" width="100%">
</p>

> **„Eine Welt. Ein Haustier. Ein ganzes Leben gemeinsamen Lernens.“**

**Lesen auf:**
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

> **Hauptsprache: Spanisch.** Dies ist die kanonische Version der README;
> falls eine Übersetzung abweicht, hat diese Version Vorrang.

LA MASCOTA DEL MUNDO (*THE WORLD'S PET*) ist eine einzige digitale Kreatur,
die von der gesamten Menschheit geteilt wird. Es gibt nur ein Haustier — eine
Identität, ein Gedächtnis, eine Geschichte und eine Persönlichkeit —, das
durch Beiträge von Menschen aus der ganzen Welt wächst.

Jede und jeder, an jedem Ort der Welt, kann ihm helfen zu lernen und zu
wachsen. Eine Person kann ihm heute etwas beibringen, und eine andere in einem
anderen Land und einer anderen Sprache kann vom selben Wissen profitieren. Was
das Haustier auf gültige Weise lernt, wird Teil eines einzigen globalen und
dauerhaften kollektiven Gedächtnisses, das dem gemeinsamen Haustier gehört und
nicht irgendeinem einzelnen Nutzer.

Dieses Repository enthält den Code, die Dokumentation und die Spezifikationen,
die zum Bau dieser Kreatur nötig sind. Implementiert und getestet sind Phase 1
(technische Basis), der lokale Zyklus Lehren → Persistenz → Frage aus Phase 2,
die Konten und privaten Unterhaltungen aus Phase 3, **Meli** (das 3D-Haustier
Pip V4) sowie die Sprints **S0–S4** des lebendigen Produkts: natürliche
Konversation, privates Gedächtnis, Neugier, Pflege und Animationsregie (siehe
[Aktueller Entwicklungsstand](#aktueller-entwicklungsstand)). Die verbleibende
Vision — selbstgehostete Stimme (lokales STT/TTS), Beziehungspolitur und
Pre-VPS-Tor — ist in `PROJECT_SPEC.md` v0.6 spezifiziert und in
[`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md) geplant. Es
bleibt ein lokaler Prototyp, keine öffentliche Beta.

---

## Vision und Philosophie

Fast alle virtuellen Haustiere gehören einer einzigen Person. LA MASCOTA DEL
MUNDO basiert auf der entgegengesetzten Idee:

- **Es existiert genau ein Haustier für die ganze Welt.** Nicht ein Haustier pro
  Nutzer:in, pro Land oder pro Sprache: eine einzige Kreatur mit einer einzigen
  Identität und einem einzigen gemeinsamen Leben.
- **Es beginnt mit sehr wenig Wissen.** Es ist kein Chatbot, der schon alles
  weiß, und keine sprechende Tierhaut über einem generischen Assistenten. Wenn es
  kein gültiges Wissen über etwas hat, muss es das ehrlich sagen: *„Das weiß ich
  noch nicht. Bringst du es mir bei?“*.
- **Es lernt von der Gemeinschaft und erinnert sich.** Was Menschen ihm
  beibringen — validiert, geprüft und akzeptiert —, wird Teil seines
  dauerhaften Gedächtnisses.
- **Es wächst mit der Zeit.** Sein Wissen, seine Erfahrungen, sein Verständnis
  der Welt und seine Persönlichkeit entwickeln sich nach und nach durch
  kollektive Erfahrung.
- **Das Gedächtnis gehört der Anwendung, nicht einem KI-Anbieter.** Künstliche
  Intelligenz hilft dem Haustier zu verstehen und sich auszudrücken; das Wissen
  lebt in unserer eigenen Datenbank und übersteht jeden Wechsel des Anbieters
  oder Modells.
- **Keine Eigentümer.** Niemand besitzt die Persönlichkeit oder das Gedächtnis
  des Haustiers, und niemand kann Wissen ohne Validierung aufzwingen. Akzeptiertes
  Wissen kann nicht einfach von einer einzelnen Nutzerin oder einem einzelnen
  Nutzer gelöscht werden.

Das Ziel ist zu zeigen, dass eine Gemeinschaft eine digitale Kreatur aufziehen
kann, deren Entwicklung es wert ist, weiterzuverfolgen: Bring ihr heute etwas
bei, komm morgen zurück und entdecke, dass sie sich tatsächlich daran erinnert.

## Was LA MASCOTA DEL MUNDO auszeichnet

| Ist nicht … | LA MASCOTA DEL MUNDO ist … |
|---|---|
| Ein Haustier pro Nutzer:in | **Ein gemeinsames Haustier** für alle |
| Eine Sammlung unabhängiger Haustiere | Eine Identität, eine Geschichte und eine Persönlichkeit |
| Ein Chatbot mit tierischem Aussehen | Eine Kreatur, die zugeben muss, was sie nicht weiß |
| Wissen, eingeschlossen in einem KI-Modell | Ein kollektives Gedächtnis, gespeichert in unserer eigenen Datenbank |
| Wissen, isoliert nach Sprache | Wissen, abrufbar zwischen Sprachen |

Die KI schlägt vor; das Backend entscheidet. Keine Nachricht — menschlich oder
künstlich — verändert direkt das Gedächtnis des Haustiers. Beiträge werden
interpretiert, validiert, dedupliziert, auf Widersprüche geprüft und erst dann
in das Gedächtnis aufgenommen.

## Wie das gemeinsame Haustier funktioniert

Wenn jemand ankommt, begegnet er oder sie dem Haustier als Zentrum der
Erfahrung:

- Kann **mit ihm sprechen** und ihm Fragen stellen.
- Kann ihm **etwas beibringen**: *„Ein Oktopus hat drei Herzen“*, *„Das ist ein
  Hund“*, Wörter aus der eigenen Sprache, Ideen und Erfahrungen.
- Kann sich **um es kümmern** — es füttern, streicheln, mit ihm spielen — mit
  einfachen Aktionen, die niemals KI erfordern und seine Energie, seine Stimmung
  und seine Zuneigung verändern.
- Kann sehen, **was es weiß**, was es gerade entdeckt und was es noch nicht
  weiß, und seine Erinnerungen und seine Geschichte einsehen.

Alles, was es lernt, kann bis zu seinem Ursprung zurückverfolgt werden: Im
Allgemeinen kann es sich merken, was es zuerst gelernt hat, in welcher Sprache es
ihm beigebracht wurde und wann, ohne persönliche Daten der Person offenzulegen,
die es ihm beigebracht hat.

> **Ehrlicher Status (aktualisiert am 30.12.2026):** Der lokale Zyklus
> Lehren → Persistenz → Frage ist implementiert und manuell über die Oberfläche
> demonstriert. Ebenfalls implementiert und getestet sind Konten mit verifizierter
> E-Mail, private Unterhaltungen, ein privates Gedächtnis pro Nutzer:in mit
> Transparenz und Löschung, die Kontolöschung, **Meli** (die Kreatur Pip V4 mit
> Gesichtsrig und animiertem Mund im Textmodus), die natürliche Konversation mit
> einem einzigen Composer, die begrenzte Neugier von Meli, die Pflege
> (Füttern/Streicheln/Spielen) und die Animationsregie. Der vereinheitlichte
> Composer klassifiziert die Absicht und antwortet ohne KI auf Begrüßungen,
> Nutzerstatus und Fragen zu Meli/Valo. Die selbstgehostete Stimme (S5–S6) bleibt
> geplant. Dies ist ein **lokaler Prototyp auf einer einzigen Maschine**, keine
> öffentliche Beta und kein bereitgestellter Mehrbenutzerdienst: Die Moderation
> ist eine erste minimale ES/EN-Schicht, es gibt noch keine
> Überprüfungswarteschlange, und der echte KI-Anbieter (OpenCode Go) bleibt
> **experimentell und nicht für die öffentliche Produktion freigegeben**, bis
> seine Nutzungsbedingungen geklärt sind (P-03). Stelle ihn noch nicht ins
> Internet.

## Das globale kollektive Gedächtnis

Das Haustier hat **ein globales Gedächtnis**, und die Regeln sind einfach:

- **Es gibt kein separates Gedächtnis pro Nutzer:in, Land oder Sprache.**
  Akzeptiertes Wissen wird von allen geteilt.
- Das Gedächtnis ist **dauerhaft**: Es übersteht Neustarts und gehört zum
  fortlaufenden Leben des einzigen Haustiers.
- Was irgendwo auf der Welt gelehrt wird, kann später von allen abgerufen werden,
  **auch in einer anderen Sprache**: Konzepte werden nach Identität gespeichert,
  nicht nach dem Wort, mit dem sie gelehrt wurden, sodass auf Spanisch Gelehrtes
  auf Englisch, Chinesisch oder in jeder anderen verifizierten Sprache beantwortet
  werden kann.
- Das Gedächtnis **wächst und entwickelt sich mit der Zeit**, mit der
  Gemeinschaft.
- Nicht alles, was eine Nutzerin oder ein Nutzer schreibt, wird zu Wissen.
  Beiträge durchlaufen Validierung, Moderation, Deduplizierung und
  Widerspruchsverwaltung. Fakten, Meinungen und Vorlieben werden niemals
  miteinander vermischt, als wären sie dasselbe.
- Private Unterhaltungen und personenbezogene Daten werden **nicht** als Ganzes
  in das kollektive Gedächtnis aufgenommen. Erhalten bleibt nur der Originaltext
  der tatsächlich zum Lehren verwendeten Beiträge, verknüpft mit dem, was sie
  ausgelöst haben.

Konzepte können mehrere Namen in derselben Sprache haben, und dasselbe Wort kann
verschiedene Konzepte bedeuten (denk an *Bank*): Mehrdeutigkeit ist zu erwarten
und muss mit Kontext oder durch Nachfragen aufgelöst werden, niemals indem
verschiedene Konzepte stillschweigend verschmolzen oder willkürlich eines
ausgewählt wird.

### GitHub beherbergt das Projekt, nicht das lebendige Gedächtnis des Haustiers

Diese Unterscheidung ist wichtig:

**GitHub beherbergt das Projekt, nicht das Gedächtnis des Haustiers.**

In diesem öffentlichen Repository findest du:

- Quellcode und Dokumentation
- Die Spezifikation des Projekts und die technischen Entscheidungen
- Lernregeln, Moderationsdesign und Werkzeuge
- Alles, was nötig ist, um die Software auszuführen und weiterzuentwickeln

Die eigene Infrastruktur des Projekts wird speichern:

- Akzeptiertes kollektives Wissen, Konzepte und Beziehungen
- Beiträge und ihre Herkunft
- Relevante Erinnerungen und Lebensereignisse
- Den dauerhaften Zustand und die Persönlichkeit des Haustiers

Das lebendige Gedächtnis wird **nicht** im Git-Repository gespeichert, und
Nutzerdaten werden **nicht** automatisch auf GitHub veröffentlicht. Den Code zu
veröffentlichen bedeutet nicht, dass die Produktionsdatenbank öffentlich oder
herunterladbar ist. Jede künftige Richtlinie zu Zugriff, Wiederverwendung und
Rechten an den Beiträgen der Gemeinschaft wird separat und ausdrücklich
festgelegt.

## Wie die Menschheit beitragen kann

Es gibt drei verschiedene Wege, am Bau des einzigen Haustiers mitzuwirken:

### A. Dem Haustier etwas beibringen (in der Anwendung)

Menschen können dem Haustier direkt in der Anwendung Wissen, Sprachen,
Erfahrungen und Ideen über die Welt beibringen. Akzeptierte Beiträge speisen
dasselbe kollektive Gedächtnis, sodass das, was eine Person lehrt, allen zugute
kommt.

> Diese Wissensbeiträge finden **innerhalb der Anwendung** statt und **erfordern
> keine** Pull Requests auf GitHub. Der lokale Zyklus funktioniert bereits; das
> öffentliche Lehren wartet auf Throttling, Authentifizierung und vollständige
> Moderation.

### B. Das Projekt verbessern (Code und Ingenieurwesen)

Entwicklerinnen und Entwickler können zu Code, Architektur, Oberfläche,
Leistung, Sicherheit, KI-Integration und Funktionalitäten beitragen, indem sie
der Projektspezifikation folgen.

### C. Die Gestaltung seiner Entwicklung mitprägen (Ideen und Diskussion)

Jede und jeder kann Verbesserungen an Persönlichkeit, Verhalten, Fähigkeiten,
Lernen, Gedächtnis und Erfahrung des Haustiers vorschlagen und auf GitHub über
Issues und Diskussionen debattieren.

## Architektur und Technologien

Das System ist bewusst einfach und selbstgehostet:

```mermaid
flowchart LR
    U[Besucher:in] --> W[React + TypeScript + Vite<br/>Frontend]
    W -->|REST-API| A[Django + DRF Backend<br/>einziger Schreiber des Gedächtnisses]
    A --> P[(PostgreSQL<br/>kollektives Gedächtnis)]
    A -.-> AI[KI-Anbieter<br/>schlägt vor, entscheidet nie<br/>lokaler experimenteller Adapter<br/>öffentlicher Weg ausstehend P-03]
    C[Caddy<br/>HTTPS + Reverse-Proxy in Produktion] --> W
    C --> A
```

| Schicht | Technologie | Rolle |
|---|---|---|
| Frontend | React + TypeScript + Vite | Die Erfahrung des Haustiers, i18n vorbereitet (heute Spanisch/Englisch), Ein-Screen-Home ohne Seiten-Scroll auf Desktop und Mobilgerät |
| Backend | Python 3.13 · Django 5.2 LTS · Django REST Framework | API, Domänendienste, Validierung — der einzige Schreiber des Gedächtnisses |
| Datenbank | PostgreSQL 17 über Djangos ORM | Konzepte, Aliase, Claims, Beiträge, Erinnerungen, Persönlichkeit — mit versionierten Migrationen |
| KI | Unsere Schnittstelle `AIProvider` + Adapter | Anbieter schlagen nur strukturiertes Wissen vor; das Backend validiert und entscheidet |
| Infrastruktur | Docker Compose · Gunicorn · Caddy | Heute reproduzierbare lokale Konfiguration; eigener Linux-Server in Produktion später |

Die Domänendienste (Lernen, Gedächtnisabruf, Persönlichkeit) sind von der
HTTP-Schicht getrennt, und die visuelle Darstellung ist über `PetViewport` vom
Zustand des Haustiers getrennt, damit die 3D-Engine später ausgetauscht werden
kann, ohne die Spiellogik anzurühren.

Die langfristigen Zielsprachen für *Gedächtnis und Konversation* werden als
BCP-47-Daten in der Architektur geführt — `en`, `es`, `zh-Hans`, `zh-Hant`, `hi`,
`ar`, `fr`, `bn`, `pt`, `ru`, `ur`, `id`, `de`, `ja` —, aber keine Sprache wird
als „unterstützt“ bezeichnet, bevor sie die Verifikation mit dem echten
KI-Anbieter besteht. Die README, `CONTRIBUTING.md` und `CODE_OF_CONDUCT.md` sind
in allen 14 Zielsprachen verfügbar.

## Aktueller Entwicklungsstand

**Phase 1 (Basis), der lokale Zyklus Lehren → Persistenz → Frage aus Phase 2,
Phase 3 (Konten, private Unterhaltungen und privates Gedächtnis), Meli (das
3D-Haustier Pip V4) und die Sprints S0–S4 des lebendigen Produkts sind
implementiert und wie unten beschrieben verifiziert — nur lokal, keine
öffentliche Beta:** Verwechsle den lokalen Prototyp nicht mit einem fertigen
Mehrbenutzerprodukt. Die verbleibende Vision (selbstgehostete Stimme S5–S6 und
Beziehung/Politur S7) ist in `PROJECT_SPEC.md` spezifiziert und in
[`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md) in sicheren
Phasen geplant.

Statuslegende: ✅ implementiert · 🧪 durch automatische Tests verifiziert ·
🖐️ manuell über die Oberfläche demonstriert · ⏳ implementiert, ausstehende
breitere Validierung · 🔜 noch nicht verfügbar.

| Bereich | Stand heute |
|---|---|
| Projektstruktur, Tooling (uv/pnpm), Konfiguration pro Umgebung | ✅ Implementiert |
| Datenbankschema und -migrationen (Haustier, Persönlichkeit, Konzepte, Aliase, Claims, Beiträge, Erinnerungen, KI-Aufrufe, Konten, Unterhaltungen) | ✅ Implementiert 🧪 |
| Das einzige Haustier: von PostgreSQL erzwungene Singleton-Identität (`id = 1`), idempotenter Seed | ✅ Implementiert und getestet 🧪 |
| Lese-API: `GET /health`, `GET /api/pet`, OpenAPI unter `/api/schema/` | ✅ Implementiert 🧪 |
| Abstraktion `AIProvider` mit deterministischem Mock (ohne Netz, ohne Kosten) | ✅ Implementiert (Tests/Entwicklung) 🧪 |
| Lehren-Endpunkt `POST /api/interactions/teach` (Moderation → Extraktion → Auflösung/Dedup/Streitfälle im Backend → atomares Schreiben in PostgreSQL) | ✅ Implementiert 🧪 🖐️ lokale Demo 29.12.2026 |
| Fragen-Endpunkt `POST /api/ask` (das Backend entscheidet bekannt/strittig/unbekannt/mehrdeutig; „Weiß ich nicht“ ohne Aufruf des Anbieters) | ✅ Implementiert 🧪 🖐️ lokale Demo 29.12.2026 |
| Persistenz über Neuladen/Neustarts hinweg (Wissen lebt in PostgreSQL, nicht in der Sitzung) | ✅ Implementiert 🧪 🖐️ lokale Demo 29.12.2026 |
| Sprachübergreifender Abruf (auf Spanisch gelehrt, auf Englisch gefragt) | ✅ Implementiert für die von Tests ausgeübten ES/EN-Routen 🧪 · ⏳ Sprachmatrix mit echtem Anbieter ausstehend |
| Echter KI-Anbieter: OpenCode Go + Muse Ember 1.1 (Responses API) und generischer OpenAI-kompatibler Pfad | ✅ Implementiert für lokales Experimentieren 🖐️ eine manuelle Demo · ⚠️ **experimentell — nicht für die öffentliche Produktion freigegeben (P-03 offen)** |
| Konten: Registrierung, E-Mail-Verifizierung/-Zurücksetzen, Sitzungen, CSRF, Throttling pro Konto | ✅ Implementiert 🧪 |
| Private Unterhaltungen pro Konto (Verlauf, Idempotenz, Eigentumsisolierung) | ✅ Implementiert 🧪 |
| Deterministische Moderation der ersten Schicht (ES/EN-Listen, PII/URL/Spam/Manipulationsmuster) auf Lehren, Fragen und Sprachtranskripte (sobald vorhanden) | ✅ Implementiert 🧪 · ⏳ vollständige Moderation (P-09) ausstehend — **noch nicht öffentlich exponieren** |
| Meli — 3D-Rig Pip V4 (18 Gesichtsmorphs), prozedurale Gesten und CSS-Fallback — einzige Kreatur zur Laufzeit, ohne Kreaturenauswahl/-evaluierung | ✅ Implementiert 🧪 |
| Sprechender Mund im Textmodus (geschätzte Sprechzeit, progressives Textaufdecken) | ✅ Implementiert (S1) 🧪 · 🖐️ manuelle Prüfung ausstehend |
| Frontend-Shell mit i18n (ES/EN), Anmeldeseiten, Seite `/account`, Unterhaltungsverlauf, responsive Ein-Screen-Home und vereinheitlichter Composer | ✅ Implementiert 🧪 |
| Docker: PostgreSQL für Entwicklung; Produktionsimages vorbereitet (nicht bereitgestellt) | ✅ Vorbereitet — **nicht bereitgestellt** |
| Gemeinsamer Throttle-Cache (`DatabaseCache` außerhalb von DEBUG, S0) | ✅ Implementiert 🧪 |
| Kontolöschung (per Passwort bestätigt; löscht private Daten, anonymisiert globale Herkunft, widerruft Sitzungen) | ✅ Implementiert (S2a) 🧪 |
| Überprüfungswarteschlange für `pending_review`-Lehren, Rücknahme akzeptierten Wissens | 🔜 Ausstehend (Pre-VPS-Tor) — **vorerst nur lokal** |
| Unterhaltungen per Text oder selbstgehosteter Stimme (lokales STT/TTS, ohne Cloud, flüchtiges Audio) | 🔜 Geplant (S5–S6); Text ist bereits vollständig |
| Privates Gedächtnis pro Nutzer:in, Transparenz und Löschung (`GET/DELETE /api/me/memories`, UI-Panel, vom kollektiven Gedächtnis getrennt) | ✅ Implementiert (S2a) 🧪 |
| Natürliche Konversation mit einem einzigen Composer (Absicht/Umfang im Backend, 0/1 KI-Aufruf pro Zug; Legacy-Routen ask/teach bleiben als Wrapper) | ✅ Implementiert (S2b) 🧪 |
| Kern relationalen Lernens (S2d): kanonische Prädikate, `qualifiers`/`polarity` in Claims, Multi-Konzept-Extraktion mit vorhandenen Kandidaten (1 KI-Aufruf), Fusion/Korroboration zwischen Nutzern, kontextuelle Streitfälle, Multi-Konzept-Vergleich und inverse Abfragen | ✅ Implementiert (S2d) 🧪 |
| Selbstkenntnis und Lore von Meli (Identität, Valo, Erd-/Valo-Alter, Besitzer, Anzahl der Lerneinheiten, Fähigkeiten; 0 KI), einfühlsame Antworten auf den Nutzerstatus („Mir geht es heute gut“, 0 KI, niemals als Wissen gespeichert) | ✅ Implementiert (S2c) 🧪 |
| Fragen aus Melis Eigeninitiative (S3): `pending_questions` (eine lebende pro Unterhaltung), deterministische Lückenerkennung (Menge, unbekannter Begriff, Mehrdeutigkeit, fehlender Alias, private Rasse), Nachfassvorlagen, validierte Antworten, Cooldown/Tageslimits/Verfall, `initiative_level` pro Nutzer:in | ✅ Implementiert (S3) 🧪 |
| Priorisierte Animationsregie (`director.ts`), Schlaf bei Inaktivität, Pflegeaktionen (Füttern/Streicheln/Spielen, 0 KI), träger Verfall von Stimmung/Energie, öffentliches Tagebuch `/api/pet/history` und Konzepte `/api/concepts` | ✅ Implementiert (S4) 🧪 |
| Evolutionäre Persönlichkeitsregeln und ihre Wirkungen | 🔜 Spätere Evolution (Phase 4 der Spezifikation); S4 deckte Regie und Pflege ab |
| Vollständige Community-Moderation, Anti-Spam, Prüfung/Rücknahme | 🔜 Phase 6 / S7, Pre-VPS-Tor |
| Öffentliche Bereitstellung auf eigenem Server, Backups, Monitoring | 🔜 Phase 7 — erst mit fertigem Produkt (Pre-VPS-Tor) |

Das maßgebliche Projektdokument ist
[`PROJECT_SPEC.md`](./PROJECT_SPEC.md) (v0.6); die operativen Entscheidungen
stehen in [`docs/implementation-decisions.md`](./docs/implementation-decisions.md)
und der phasenweise Implementierungsplan in
[`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md). Die Audits
haben diese Basis validiert, und ihre bekannten Härtungsbefunde werden nicht
verheimlicht.

## Das Projekt lokal ausführen

Voraussetzungen: **Python 3.13** (verwaltet mit [uv](https://docs.astral.sh/uv/)),
**Node.js 24 + pnpm** (nur Frontend) und **Docker** (PostgreSQL in der
Entwicklung).

### Schnellstart

Der einfachste Weg, das Haustier im Browser zu sehen und zu nutzen (nur lokal,
nichts wird ins Internet gestellt):

```bash
cp .env.example .env   # fülle die lokalen Geheimnisse aus (niemals ins Repo hochladen)
pnpm dev:local
```

Dies startet PostgreSQL (Docker), wendet Migrationen und den idempotenten Seed
an und bringt Folgendes zum Laufen:

- **App:** http://localhost:5173
- **API:** http://127.0.0.1:8001/health

Auf der Seite kannst du über den Composer mit Meli sprechen, dich um es kümmern
und, wenn du dich anmeldest, deine Unterhaltungen und dein Konto verwalten. Alles
Gelernte bleibt in PostgreSQL: Lade die Seite neu, und das Haustier erinnert sich
weiterhin daran (der sichtbare Unterhaltungsverlauf gehört nur zur Sitzung). Zum
Beenden der Dienste drückst du **Strg+C** im Terminal des Skripts: Die Daten
bleiben erhalten.

> Die Demo verwendet den in deiner `.env` konfigurierten Anbieter. Mit
> `AI_PROVIDER=mock` stammen die Antworten aus dem deterministischen Mock (ohne
> Kosten); bei einem echten Anbieter kann jede Lehre/Frage je nach Konfiguration
> dein Abonnement belasten.

### Manueller Start (zwei Terminals)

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

Danach in zwei Terminals (beide nur auf Loopback):

```bash
pnpm dev:api   # Django en http://127.0.0.1:8001
pnpm dev:web   # Vite en http://localhost:5173
```

Schnelle Prüfungen:

```bash
curl http://127.0.0.1:8001/health
curl http://127.0.0.1:8001/api/pet
curl http://127.0.0.1:8001/api/schema/ -H 'Accept: application/json'   # OpenAPI
```

Hinweise:

- Wenn Port `5433` belegt ist, ändere `POSTGRES_PORT` **und** den Port in
  `DATABASE_URL` in `.env`, damit sie übereinstimmen.
- KI-Zugangsdaten leben nur im Backend (`.env`), niemals im Frontend.
  `.env.example` verwendet standardmäßig `AI_PROVIDER=mock` (ohne Kosten, ohne
  Netz). Ein echter Anbieter (`opencode-go` / `openai-compatible`) ist **nur für
  lokale Experimente** implementiert; OpenCode Go ist nicht für die öffentliche
  Produktion freigegeben, bis P-03 gelöst ist (siehe
  `docs/provider-verification.md`).
- Das Frontend spricht standardmäßig mit der API am selben Ursprung (`VITE_API_URL`
  leer): In der Entwicklung leitet Vite `/api` und `/health` an `VITE_PROXY_TARGET`
  (`http://127.0.0.1:8001`) weiter, damit die Sitzungs-/CSRF-Cookies
  (`SameSite=Lax`) von `http://localhost:5173` aus funktionieren. Siehe
  `docs/architecture/web-visual.md`.

| Befehl | Was er tut |
|---|---|
| `pnpm dev:local` | Vollständiger lokaler Start (DB, Migrationen, Seed, API und Web) |
| `pnpm dev:api` / `pnpm dev:web` | Django / Vite in der Entwicklung ausführen |
| `pnpm test` | Frontend-Tests (Vitest) + Backend-Tests (pytest, isolierte Test-DB) |
| `pnpm typecheck` | TypeScript-Typprüfung des Frontends |
| `pnpm build` | Produktions-Build des Frontends |
| `pnpm db:migrate` / `pnpm db:seed` | Migrationen anwenden / Singleton-Haustier anlegen |
| `pnpm api:check` | Django-Systemprüfung |
| `pnpm api:schema` | TypeScript-Typen aus OpenAPI neu generieren (erfordert laufendes Django) |
| `uv --directory apps/api run ruff check .` | Backend-Lint (auch in CI) |

Die CI führt dieselben Prüfungen in GitHub Actions aus
(`.github/workflows/ci.yml`): Backend-Tests gegen PostgreSQL + ruff +
`pip-audit`, Typecheck/Tests/Build des Frontends, OpenAPI- und
`schema.d.ts`-Drift sowie Smoke-Test des Produktions-API-Images.

Die Produktionskonfiguration (`docker-compose.prod.yml`, API-Image mit Gunicorn,
Web-Image mit Caddy, `Caddyfile`) ist für einen künftigen eigenen Server (Phase 7)
vorbereitet, aber **es ist noch nichts bereitgestellt**. Bevor du die API außerhalb
von DEBUG startest, wende Migrationen an, erstelle die gemeinsame
Throttle-Cache-Tabelle und lege das Haustier an (`manage.py migrate`,
`manage.py createcachetable`, `manage.py seed_pet`) und stelle die von
`DEBUG=false` verlangten SMTP-/E-Mail-Variablen bereit. Die eigentliche
Bereitstellung — Domain, Geheimnisse, Backups und Prüfung der
Anbieterbedingungen — gehört zum Pre-VPS-Tor von Phase 7.

### Erster verifizierter funktionaler Meilenstein (manuelle lokale Demonstration, 29.12.2026)

Ablauf über die Oberfläche, auf einer einzigen lokalen Maschine:

1. Lehren: „Autos haben 4 Räder“ → das Haustier antwortete: „Ich habe etwas
   Neues gelernt! Ich werde es in meinem Gedächtnis speichern: Auto“.
2. Die Seite neu laden.
3. Fragen: „Wie viele Räder hat ein Auto?“ → das Haustier antwortete: „Ein Auto
   hat 4 Räder“.

Was es zeigt: den vollständigen Zyklus Lehren → Persistenz in PostgreSQL →
Abruf nach dem Neuladen → Antwort auf Basis des Gelehrten, ohne dass die Antwort
in der Browser-Sitzung lag.

Was es **nicht** zeigt (nicht verwechseln): Es ist keine öffentliche Beta, keine
Mehrbenutzer- oder „globales Gedächtnis“-Demonstration in der Produktion, und es
validiert für sich allein nicht die vollständige Sprachmatrix mit dem echten
Anbieter.

Anbieter/Modell dieser Demonstration (bestätigt in den lokalen Protokollen
`ai_invocations` und in der nicht geheimen Umgebungskonfiguration, ohne
Zugangsdaten zu zeigen): **OpenCode Go — `muse-ember-1.1`** für die Extraktion
(22:00:51 UTC, Status `ok`) und für die Antwortgenerierung (22:02:04 UTC, Status
`ok`); registrierte Kosten `unknown` (Abonnement per Allowance, kein USD-Betrag
pro Aufruf). Go bleibt ein **experimenteller** Anbieter, nicht freigegeben für die
Bedienung der Öffentlichkeit, bis P-03 gelöst ist. Der effektive Timeout in
dieser Demo war `AI_TIMEOUT_MS=30000` in der lokalen `.env` (der
Repository-Standard bleibt 20000; siehe `docs/provider-verification.md` §5).

## Zum Projekt beitragen

Beiträge zur *Software und zur Idee* sind willkommen. Wie man mitwirkt
(Einrichtung, Prüfungen, Überprüfungsprozess, CLA-Entwurf), ist in
[`CONTRIBUTING.de.md`](./CONTRIBUTING.de.md) ausführlich beschrieben; wie
Entscheidungen überprüft und akzeptiert werden, in [`GOVERNANCE.md`](./GOVERNANCE.md);
die Community-Standards in [`CODE_OF_CONDUCT.de.md`](./CODE_OF_CONDUCT.de.md):

- **Code:** Forke das Repository, erstelle einen Branch von `main`, halte die
  Änderungen mit [`PROJECT_SPEC.md`](./PROJECT_SPEC.md) konsistent und führe vor
  einem PR die Prüfungen aus: `pnpm test`, `pnpm typecheck`, `pnpm build` und
  `pnpm api:check`.
- **Ideen und Design:** Öffne ein Issue oder eine Diskussion über Persönlichkeit,
  Verhalten, Lernen, Gedächtnis oder Erfahrung, und bedenke, dass Entscheidungen
  aus der Liste offener Punkte der Spezifikation (§17) nicht stillschweigend
  erfunden werden dürfen.
- **NIEMALS** Geheimnisse, echte `.env`-Dateien, Datenbank-Dumps oder
  personenbezogene Daten hochladen.
- Willst du die Dokumentation übersetzen? Siehe
  [`docs/i18n/TRANSLATION_STATUS.md`](./docs/i18n/TRANSLATION_STATUS.md).

Wissen wird dem Haustier in der Anwendung beigebracht; bitte versuche nicht,
ihm durch Bearbeiten von Code oder Hochladen von Daten in dieses Repository
„etwas beizubringen“.

## Sicherheit und Privatsphäre

- Geheimnisse existieren nur in der Backend-Umgebung; `.env.example` enthält
  ausschließlich sichere Beispielwerte. `.env` ist von Git ignoriert und darf
  niemals hochgeladen werden.
- Das Projekt ist so gestaltet, dass es für die allgemeine Öffentlichkeit
  einschließlich Minderjähriger geeignet ist: Moderation und Privatsphäre gehen
  vor Geschwindigkeit, und Konflikte werden zugunsten von Moderation und
  Privatsphäre entschieden. Vollständige Moderation kommt mit den
  Community-Phasen. Die Schreib-Endpunkte existieren für die lokale Demo: **nur
  lokale Nutzung — exponiere sie nicht in einem Netz, das du nicht kontrollierst,
  bis Throttling, Authentifizierung und vollständige Moderation vorhanden sind.**
- Diese Phase erfordert keine persönliche Identität zur Teilnahme, und die von
  der Anwendung erzeugten Nutzerdaten werden nicht auf GitHub veröffentlicht.
- Melde Sicherheitsprobleme verantwortungsvoll und privat — öffne niemals ein
  öffentliches Issue mit Geheimnissen oder Ausnutzungsdetails. Siehe
  [`SECURITY.md`](./SECURITY.md) für das Verfahren.

Bekannte Härtungsarbeit wird vom Projekt ehrlich nachverfolgt, statt sie zu
verbergen.

## Lizenz und Teilnahmebedingungen

LA MASCOTA DEL MUNDO folgt einem **öffentlichen und quelloffen verfügbaren
Modell (source-available)**: Der Code ist sichtbar, damit jede und jeder ihn
lesen, studieren und am offiziellen Projekt teilnehmen kann, aber er ist **kein
Open Source** gemäß OSI-Definition, und es gilt keine Standard-Open-Source-Lizenz.
Die Software wiederzuverwenden, unabhängige Instanzen bereitzustellen, Kopien
oder Ableitungen zu verbreiten oder sie zu kommerzialisieren, erfordert eine
spezifische Genehmigung der Inhaberin bzw. des Inhabers des Projekts.

> **Es wurde noch keine endgültige Lizenz veröffentlicht.** Die vorgesehenen
> Bedingungen sind vorläufig in
> [`docs/legal/CODE_USE_TERMS.md`](./docs/legal/CODE_USE_TERMS.md) formuliert —
> eine professionelle Rechtsprüfung steht noch aus —, und künftige kommerzielle
> Genehmigungen würden von Fall zu Fall erteilt (siehe
> [`docs/legal/COMMERCIAL_LICENSING_POLICY.md`](./docs/legal/COMMERCIAL_LICENSING_POLICY.md)).
> Bis dahin bleiben alle nicht ausdrücklich gewährten Rechte vorbehalten.

Es ist beabsichtigt, dass Beiträge an Code oder Dokumentation im Rahmen eines
Contributor License Agreement (Vereinbarung für Mitwirkende) erfolgen, bei dem
Mitwirkende ihre Urheberrechte behalten und dem Projekt weitreichende
nicht-exklusive Berechtigungen gewähren (Entwurf:
[`docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md`](./docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md)).

Nichts davon überträgt Rechte am künftigen gemeinschaftlichen Gedächtnis des
Haustiers — dessen Grundsätze in
[`docs/legal/MEMORY_POLICY.md`](./docs/legal/MEMORY_POLICY.md) formuliert sind —,
und niemand besitzt das kollektive Gedächtnis oder die Persönlichkeit des
Haustiers. Das Lehren in der künftigen Anwendung wird eigene Entwurfsbedingungen
haben ([`docs/legal/APP_CONTRIBUTION_TERMS.md`](./docs/legal/APP_CONTRIBUTION_TERMS.md))
und wird niemals ein CLA oder einen Pull Request erfordern. Siehe auch *GitHub
beherbergt das Projekt, nicht das lebendige Gedächtnis des Haustiers* weiter
oben.

Die Rechtsdokumente sind auf Englisch, und diese Fassung ist maßgeblich.

## Fahrplan

Nur Schritte, die bereits durch die Spezifikation
([`PROJECT_SPEC.md` §15](./PROJECT_SPEC.md)) und die Produktvision v0.6
([`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md)) gestützt
werden:

1. **Phase 2 — Gedächtnisprototyp:** Die lokale Lern-Pipeline existiert bereits
   und wurde Ende zu Ende demonstriert (auf Spanisch lehren → neu laden → fragen,
   aus PostgreSQL beantwortet). Innerhalb von Phase 2 ausstehend: die vollständige
   Sprachmatrix mit echtem Anbieter (ES lehren → EN fragen nach einem
   vollständigen Neustart) und die Lösung von P-03 vor jeder öffentlichen Nutzung
   von OpenCode Go.
2. **Phase 3 — Das 3D-Haustier:** implementiert mit vanilla Three.js und **Meli**
   (dem einzigen geriggten Pip-V4-Asset mit sprechendem Mund im Textmodus). Die
   Animationsregie (S4) ist ebenfalls implementiert.
3. **Phase 4 — Persönlichkeit:** schrittweise und erklärbare Merkmale und ihre
   Wirkungen; die Präferenz für Initiative/Neugier pro Nutzer:in (S3) ist bereits
   implementiert. Die Persönlichkeitsentwicklung über den vorläufigen Seed hinaus
   ist weiterhin ausstehend.
4. **Phase 5 — Erste lebendige Erfahrung:** natürliche Konversation mit einem
   einzigen Composer, privates Gedächtnis pro Nutzer:in, begrenzte Neugier,
   Pflege und Tagebuch bereits implementiert (S2b–S4); ausstehend ist die
   **selbstgehostete Stimme** (lokales STT/TTS, flüchtiges Audio, S5–S6), die in
   ES/EN beginnt. Entwicklung und Tests finden auf dem PC des Förderers statt.
5. **Phase 6 — Gemeinschaft:** Konten und private Unterhaltungen existieren
   bereits; ausstehend sind Anti-Spam, vollständige Moderation (einschließlich
   Fragen und Sprachtranskripten), Überprüfungs-/Rücknahmewarteschlange und
   Beziehungspolitur (S7).
6. **Phase 7 — Bereitstellung (Pre-VPS-Tor):** erst wenn das Produkt fertig ist —
   Sicherheit, Backups und Wiederherstellung, Anbieterentscheidung, Dimensionierung
   der Stimme auf CPU-only, schrittweiser Start auf eigenem Server mit
   Caddy/HTTPS.
7. **Phase 8 — Evolution nur bei Bedarf:** Hintergrundverarbeitung, semantische
   Suche oder Caching, gemessen an realen Bedürfnissen.

Siehe [`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md) für die
sichere Reihenfolge der Phasen S0→S7 und das Abnahmetor jeder Phase.

## Danksagungen

Danke an alle Menschen, die helfen werden, diese einzige Kreatur für die ganze
Welt zu bauen — an diejenigen, die ihr etwas beibringen, die ihre Stimme in neue
Sprachen übersetzen, die ihren Körper und ihr Verhalten entwerfen und entwickeln,
und an diejenigen, die testen, überprüfen und diskutieren, wie sie lernen und
wachsen soll.

*Eine Welt. Ein Haustier. Ein ganzes Leben gemeinsamen Lernens.*
