# LA MASCOTA DEL MUNDO 🐾

<p align="center">
  <img src="./docs/visual/readme-cover.png" alt="Capture d'écran de l'application LA MASCOTA DEL MUNDO : Meli, la mascotte 3D, et sa boîte de conversation" width="100%">
</p>

> **« Un monde. Une mascotte. Toute une vie d'apprentissage collectif. »**

**Lire en :**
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

> **Langue principale : espagnol.** Ceci est la version canonique du README ;
> en cas de divergence avec une traduction, cette version prévaut.

LA MASCOTA DEL MUNDO (*THE WORLD'S PET*) est une créature numérique unique,
partagée par toute l'humanité. Il n'y a qu'une seule mascotte —une identité, une
mémoire, une histoire et une personnalité— qui grandit grâce aux contributions
de personnes du monde entier.

N'importe qui, n'importe où dans le monde, peut l'aider à apprendre et à grandir.
Une personne peut lui apprendre quelque chose aujourd'hui et une autre, dans un
pays et une langue différents, peut bénéficier du même savoir. Ce que la mascotte
apprend de manière valide fait partie intégrante d'une mémoire collective
globale et persistante unique, qui appartient à la mascotte partagée et non à un
utilisateur individuel.

Ce dépôt contient le code, la documentation et les spécifications nécessaires
pour construire cette créature. Sont implémentées et testées la Phase 1 (base
technique), la boucle locale d'enseignement → persistance → question de la
Phase 2, les comptes et conversations privées de la Phase 3, **Meli** (la
mascotte 3D Pip V4) et les sprints **S0–S4** du produit vivant : conversation
naturelle, mémoire privée, curiosité, soins et directeur d'animation (voir
[État actuel du développement](#état-actuel-du-développement)). La vision
restante —voix autogérée (STT/TTS local), peaufinage de la relation et porte
pré-VPS— est spécifiée dans `PROJECT_SPEC.md` v0.6 et planifiée dans
[`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md). Cela reste
un prototype local, pas une bêta publique.

---

## Vision et philosophie

Presque toutes les mascottes virtuelles appartiennent à une seule personne. LA
MASCOTA DEL MUNDO repose sur l'idée inverse :

- **Il existe exactement une mascotte pour le monde entier.** Pas une mascotte
  par utilisateur, ni par pays, ni par langue : une seule créature avec une
  identité unique et une seule vie partagée.
- **Elle commence en sachant très peu de choses.** Ce n'est pas un chatbot qui
  sait déjà tout ni une peau d'animal parlant sur un assistant générique. Si
  elle n'a pas de connaissance valide sur quelque chose, elle doit le dire
  honnêtement : *« Je ne le sais pas encore. Tu veux bien me l'apprendre ? »*.
- **Elle apprend de la communauté et se souvient.** Ce que les personnes lui
  enseignent —validé, vérifié et accepté— fait partie de sa mémoire durable.
- **Elle grandit avec le temps.** Ses connaissances, ses expériences, sa
  compréhension du monde et sa personnalité évoluent peu à peu grâce à
  l'expérience collective.
- **La mémoire appartient à l'application, pas à un fournisseur d'IA.**
  L'intelligence artificielle aide la mascotte à comprendre et à s'exprimer ; la
  connaissance vit dans notre propre base de données et survit à tout changement
  de fournisseur ou de modèle.
- **Sans propriétaires.** Personne ne possède la personnalité ni la mémoire de
  la mascotte, et personne ne peut imposer de connaissance sans validation. La
  connaissance acceptée ne peut pas être simplement effacée par un utilisateur
  individuel.

L'objectif est de démontrer qu'une communauté peut élever une créature
numérique dont l'évolution mérite d'être suivie : apprenez-lui quelque chose
aujourd'hui, revenez demain et découvrez qu'elle s'en souvient vraiment.

## Ce qui rend LA MASCOTA DEL MUNDO différent

| Ce n'est pas… | LA MASCOTA DEL MUNDO est… |
|---|---|
| Une mascotte par utilisateur | **Une mascotte partagée** pour tous |
| Une collection de mascottes indépendantes | Une identité, une histoire et une personnalité |
| Un chatbot à l'apparence d'animal | Une créature qui doit admettre ce qu'elle ne sait pas |
| Une connaissance enfermée dans un modèle d'IA | Une mémoire collective enregistrée dans notre propre base de données |
| Une connaissance cloisonnée par langue | Une connaissance récupérable d'une langue à l'autre |

L'IA propose ; le backend décide. Aucun message —humain ou artificiel— ne
modifie directement la mémoire de la mascotte. Les contributions sont
interprétées, validées, dédupliquées, vérifiées pour leurs contradictions et
seulement ensuite acceptées dans la mémoire.

## Comment fonctionne la mascotte partagée

Quand quelqu'un arrive, il découvre la mascotte comme centre de l'expérience :

- Il peut **lui parler** et lui poser des questions.
- Il peut **lui apprendre** des choses : *« Une pieuvre a trois cœurs »*,
  *« C'est un chien »*, des mots de sa propre langue, des idées et des
  expériences.
- Il peut **en prendre soin** —la nourrir, la caresser, jouer avec elle— par des
  actions simples qui ne nécessitent jamais d'IA et qui changent son énergie,
  son humeur et son affectivité.
- Il peut voir **ce qu'elle sait**, ce qu'elle est en train de découvrir et ce
  qu'elle ne sait pas encore, et consulter ses souvenirs et son histoire.

Tout ce qu'elle apprend peut être retracé jusqu'à son origine : en termes
généraux, elle peut se souvenir de ce qu'elle a appris en premier, dans quelle
langue on le lui a enseigné et quand, sans exposer de données personnelles de la
personne qui le lui a enseigné.

> **État honnête (mis à jour le 30-12-2026) :** la boucle locale
> d'enseignement → persistance → question est implémentée et démontrée
> manuellement depuis l'interface. Sont également implémentés et testés les
> comptes avec courriel vérifié, les conversations privées, la mémoire privée
> par utilisateur avec transparence et effacement, la suppression de compte,
> **Meli** (la créature Pip V4 avec rig facial et bouche animée en mode texte),
> la conversation naturelle avec un composer unique, la curiosité encadrée de
> Meli, les soins (nourrir/caresser/jouer) et le directeur d'animation. Le
> composer unifié classe l'intention et répond sans IA aux salutations, à l'état
> de l'utilisateur et aux questions sur Meli/Valo. La voix autogérée (S5–S6)
> reste planifiée. C'est un **prototype local sur une seule machine**, pas une
> bêta publique ni un service multiutilisateur déployé : la modération est une
> première couche minimale ES/EN, il n'y a pas encore de file de révision et le
> vrai fournisseur d'IA (OpenCode Go) reste **expérimental et non autorisé pour
> la production publique** tant que ses conditions d'utilisation n'ont pas été
> vérifiées (P-03). Ne l'exposez pas à Internet pour l'instant.

## La mémoire collective mondiale

La mascotte possède **une mémoire globale**, et les règles sont simples :

- **Il n'y a pas de mémoire séparée par utilisateur, pays ou langue.** La
  connaissance acceptée est partagée par tous.
- La mémoire est **persistante** : elle survit aux redémarrages et appartient à
  la vie continue de la mascotte unique.
- Ce qui est enseigné n'importe où dans le monde peut être récupéré ensuite par
  n'importe qui, **même dans une autre langue** : les concepts sont enregistrés
  par identité, et non par le mot utilisé pour les enseigner, de sorte que ce
  qui est enseigné en espagnol peut recevoir une réponse en anglais, en chinois
  ou dans toute autre langue vérifiée.
- La mémoire **grandit et évolue avec le temps**, avec la communauté.
- Tout ce qu'écrit un utilisateur ne devient pas connaissance. Les contributions
  passent par la validation, la modération, la déduplication et la gestion des
  contradictions. Faits, opinions et préférences ne sont jamais mélangés comme
  s'il s'agissait de la même chose.
- Les conversations privées et les données personnelles **ne** sont **pas**
  intégrées en bloc dans la mémoire collective. Seul le texte original des
  contributions réellement utilisées pour enseigner est conservé, lié à ce qui
  l'a déclenché.

Les concepts peuvent avoir plusieurs noms dans la même langue et le même mot
peut désigner des concepts différents (pensez à *banque*) : l'ambiguïté est
attendue et doit être résolue par le contexte ou en posant une question, jamais
en fusionnant silencieusement des concepts différents ni en en choisissant un au
hasard.

### GitHub archive le projet, pas la mémoire vivante de la mascotte

Cette distinction est importante :

**GitHub héberge le projet, pas la mémoire de la mascotte.**

Dans ce dépôt public, vous trouverez :

- Le code source et la documentation
- La spécification du projet et les décisions techniques
- Les règles d'apprentissage, la conception de la modération et les outils
- Tout le nécessaire pour exécuter et faire évoluer le logiciel

L'infrastructure propre du projet stockera :

- La connaissance collective acceptée, les concepts et les relations
- Les contributions et leur provenance
- Les souvenirs et les événements vitaux pertinents
- L'état persistant et la personnalité de la mascotte

La mémoire vivante **ne** sera **pas** enregistrée dans le dépôt Git et les
données des utilisateurs **ne** seront **pas** publiées automatiquement sur
GitHub. Publier le code ne signifie pas que la base de données de production est
publique ou téléchargeable. Toute politique future d'accès, de réutilisation et
de droits sur les contributions de la communauté sera définie séparément et de
manière explicite.

## Comment l'humanité peut contribuer

Il y a trois façons distinctes d'aider à construire la mascotte unique :

### A. Enseigner à la mascotte (dans l'application)

Les personnes peuvent enseigner à la mascotte des connaissances, des langues,
des expériences et des idées sur le monde directement dans l'application. Les
contributions acceptées alimentent la même mémoire collective, de sorte que ce
qu'enseigne une personne profite à toutes.

> Ces contributions de connaissance se produisent **dans l'application** et **ne**
> nécessitent **pas** de créer des Pull Requests sur GitHub. La boucle locale
> fonctionne déjà ; l'enseignement public attend le throttling, l'authentification
> et une modération complète.

### B. Améliorer le projet (code et ingénierie)

Les développeurs peuvent contribuer au code, à l'architecture, à l'interface, à
la performance, à la sécurité, à l'intégration de l'IA et aux fonctionnalités,
en suivant la spécification du projet.

### C. Aider à façonner son évolution (idées et débat)

N'importe qui peut proposer des améliorations à la personnalité, au comportement,
aux capacités, à l'apprentissage, à la mémoire et à l'expérience de la mascotte,
et en débattre sur GitHub via des issues et des discussions.

## Architecture et technologies

Le système est volontairement simple et autogéré :

```mermaid
flowchart LR
    U[Visiteur] --> W[React + TypeScript + Vite<br/>frontend]
    W -->|API REST| A[Django + DRF backend<br/>unique écrivain de la mémoire]
    A --> P[(PostgreSQL<br/>mémoire collective)]
    A -.-> AI[Fournisseur d'IA<br/>propose, ne décide jamais<br/>adaptateur local expérimental<br/>voie publique en attente P-03]
    C[Caddy<br/>HTTPS + proxy inverse en production] --> W
    C --> A
```

| Couche | Technologie | Rôle |
|---|---|---|
| Frontend | React + TypeScript + Vite | L'expérience de la mascotte, i18n prête (espagnol/anglais aujourd'hui), page d'accueil sur un seul écran sans défilement de page sur ordinateur et mobile |
| Backend | Python 3.13 · Django 5.2 LTS · Django REST Framework | API, services de domaine, validation — l'unique écrivain de la mémoire |
| Base de données | PostgreSQL 17 via l'ORM de Django | Concepts, alias, claims, contributions, souvenirs, personnalité — avec migrations versionnées |
| IA | Notre interface `AIProvider` + adaptateurs | Les fournisseurs proposent seulement de la connaissance structurée ; le backend valide et décide |
| Infrastructure | Docker Compose · Gunicorn · Caddy | Configuration locale reproductible aujourd'hui ; serveur Linux propre en production plus tard |

Les services de domaine (apprentissage, récupération de mémoire, personnalité)
sont séparés de la couche HTTP, et la représentation visuelle est séparée de
l'état de la mascotte au moyen de `PetViewport`, afin que le moteur 3D puisse
changer ensuite sans toucher à la logique du jeu.

Les langues cibles à long terme pour la *mémoire et la conversation* sont
stockées comme données BCP 47 dans l'architecture —`en`, `es`, `zh-Hans`,
`zh-Hant`, `hi`, `ar`, `fr`, `bn`, `pt`, `ru`, `ur`, `id`, `de`, `ja`—, mais
aucune langue n'est déclarée « prise en charge » avant de réussir la vérification
avec le vrai fournisseur d'IA. Le README, `CONTRIBUTING.md` et
`CODE_OF_CONDUCT.md` sont disponibles dans les 14 langues cibles.

## État actuel du développement

**La Phase 1 (base), la boucle locale d'enseignement → persistance → question de
la Phase 2, la Phase 3 (comptes, conversations privées et mémoire privée), Meli
(la mascotte 3D Pip V4) et les sprints S0–S4 du produit vivant sont implémentés
et vérifiés comme décrit ci-dessous — uniquement en local, ce n'est pas une bêta
publique :** ne confondez pas le prototype local avec un produit
multiutilisateur terminé. La vision restante (voix autogérée S5–S6 et
relation/peaufinage S7) est spécifiée dans `PROJECT_SPEC.md` et planifiée par
phases sûres dans
[`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md).

Légende des statuts : ✅ implémenté · 🧪 vérifié par des tests automatiques ·
🖐️ démontré manuellement depuis l'interface · ⏳ implémenté, en attente d'une
validation plus large · 🔜 pas encore disponible.

| Domaine | État aujourd'hui |
|---|---|
| Structure du projet, outillage (uv/pnpm), configuration par environnement | ✅ Implémenté |
| Schéma et migrations de base de données (mascotte, personnalité, concepts, alias, claims, contributions, souvenirs, invocations IA, comptes, conversations) | ✅ Implémenté 🧪 |
| La mascotte unique : identité singleton imposée par PostgreSQL (`id = 1`), amorçage idempotent | ✅ Implémenté et testé 🧪 |
| API de lecture : `GET /health`, `GET /api/pet`, OpenAPI sur `/api/schema/` | ✅ Implémenté 🧪 |
| Abstraction `AIProvider` avec mock déterministe (sans réseau, sans coût) | ✅ Implémenté (tests/développement) 🧪 |
| Endpoint d'enseignement `POST /api/interactions/teach` (modération → extraction → résolution/dedup/litiges du backend → écriture atomique dans PostgreSQL) | ✅ Implémenté 🧪 🖐️ démo locale 29-12-2026 |
| Endpoint de question `POST /api/ask` (le backend décide connu/en litige/inconnu/ambigu ; « je ne sais pas » sans appeler le fournisseur) | ✅ Implémenté 🧪 🖐️ démo locale 29-12-2026 |
| Persistance entre rechargements/redémarrages (la connaissance vit dans PostgreSQL, pas dans la session) | ✅ Implémenté 🧪 🖐️ démo locale 29-12-2026 |
| Récupération d'une langue à l'autre (enseigné en espagnol, demandé en anglais) | ✅ Implémenté pour les itinéraires ES/EN exercés par les tests 🧪 · ⏳ matrice de langues avec le vrai fournisseur en attente |
| Vrai fournisseur d'IA : OpenCode Go + Muse Ember 1.1 (Responses API) et fil générique compatible OpenAI | ✅ Implémenté pour l'expérimentation locale 🖐️ une démo manuelle · ⚠️ **expérimental — non autorisé pour la production publique (P-03 ouvert)** |
| Comptes : inscription, vérification/réinitialisation de courriel, sessions, CSRF, throttling par compte | ✅ Implémenté 🧪 |
| Conversations privées par compte (historique, idempotence, isolation de propriété) | ✅ Implémenté 🧪 |
| Modération déterministe de première couche (listes ES/EN, motifs de PII/URL/spam/manipulation) appliquée aux enseignements, questions et transcriptions vocales (quand elles existeront) | ✅ Implémenté 🧪 · ⏳ modération complète (P-09) en attente — **ne pas exposer publiquement pour l'instant** |
| Meli — rig 3D Pip V4 (30 morphs, 37 os, 51 clips), gestes procéduraux et fallback CSS — seule créature à l'exécution, sans sélecteur de créatures/évaluation | ✅ Implémenté 🧪 |
| Bouche qui parle en mode texte (horloge de parole estimée, révélation progressive du texte) | ✅ Implémenté (S1) 🧪 · 🖐️ vérification manuelle en attente |
| Shell frontend avec i18n (ES/EN), pages d'accès, page `/account`, historique des conversations, accueil responsive sur un seul écran et composer unifié | ✅ Implémenté 🧪 |
| Docker : PostgreSQL pour le développement ; images de production préparées (non déployées) | ✅ Préparé — **non déployé** |
| Cache partagé des throttles (`DatabaseCache` hors DEBUG, S0) | ✅ Implémenté 🧪 |
| Suppression de compte (confirmée avec mot de passe ; supprime les données privées, anonymise la provenance globale, révoque les sessions) | ✅ Implémenté (S2a) 🧪 |
| File de révision pour les enseignements `pending_review`, retrait de la connaissance acceptée | 🔜 En attente (porte pré-VPS) — **local uniquement pour l'instant** |
| Conversations par texte ou voix autogérée (STT/TTS locaux, sans cloud, audio éphémère) | 🔜 Planifié (S5–S6) ; le texte est déjà complet |
| Mémoire privée par utilisateur, transparence et effacement (`GET/DELETE /api/me/memories`, panneau UI, isolée de la mémoire collective) | ✅ Implémenté (S2a) 🧪 |
| Conversation naturelle avec un composer unique (intention/portée dans le backend, 0/1 appel IA par tour ; les routes ask/teach héritées restent comme enveloppes) | ✅ Implémenté (S2b) 🧪 |
| Noyau d'apprentissage relationnel (S2d) : prédicats canoniques, `qualifiers`/`polarity` dans les claims, extraction multi-concept avec candidats existants (1 appel IA), fusion/corroboration entre utilisateurs, litiges contextuels, comparaison multi-concept et requêtes inverses | ✅ Implémenté (S2d) 🧪 |
| Connaissance de soi et lore de Meli (identité, Valo, âge terrestre/Valo, propriétaire, nombre d'apprentissages, capacités ; 0 IA), réponses empathiques à l'état de l'utilisateur (« je vais bien aujourd'hui », 0 IA, jamais enregistrées comme connaissance) | ✅ Implémenté (S2c) 🧪 |
| Questions à l'initiative de Meli (S3) : `pending_questions` (une seule active par conversation), détection déterministe des lacunes (quantité, terme inconnu, ambiguïté, alias absent, race privée), modèles de suivi, réponses validées, cooldown/plafonds quotidiens/expiration, `initiative_level` par utilisateur | ✅ Implémenté (S3) 🧪 |
| Directeur d'animation par priorités (`director.ts`), sommeil par inactivité, actions de soin (nourrir/caresser/jouer, 0 IA), décroissance paresseuse de l'humeur/énergie, journal public `/api/pet/history` et concepts `/api/concepts` | ✅ Implémenté (S4) 🧪 |
| Règles évolutives de personnalité et leurs effets | 🔜 Évolution ultérieure (Phase 4 du spec) ; S4 a couvert le directeur et les soins |
| Modération communautaire complète, anti-spam, révision/retrait | 🔜 Phase 6 / S7, porte pré-VPS |
| Déploiement public sur serveur propre, sauvegardes, supervision | 🔜 Phase 7 — uniquement avec le produit terminé (porte pré-VPS) |

Le document faisant autorité pour le projet est
[`PROJECT_SPEC.md`](./PROJECT_SPEC.md) (v0.6) ; les décisions opérationnelles
sont dans [`docs/implementation-decisions.md`](./docs/implementation-decisions.md)
et le plan d'implémentation par phases dans
[`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md). Les audits
ont validé cette base et leurs constats de durcissement connus ne sont pas
cachés.

## Exécuter le projet en local

Prérequis : **Python 3.13** (géré avec [uv](https://docs.astral.sh/uv/)),
**Node.js 24 + pnpm** (frontend uniquement) et **Docker** (PostgreSQL en
développement).

### Démarrage rapide

La façon la plus simple de voir et d'utiliser la mascotte dans votre navigateur
(local uniquement, rien n'est exposé à Internet) :

```bash
cp .env.example .env   # remplissez les secrets locaux (ne les téléversez jamais dans le dépôt)
pnpm dev:local
```

Cela démarre PostgreSQL (Docker), applique les migrations et l'amorçage
idempotent, et met en marche :

- **App :** http://localhost:5173
- **API :** http://127.0.0.1:8001/health

Sur la page, vous pouvez parler à Meli depuis le composer, en prendre soin et,
si vous vous connectez, gérer vos conversations et votre compte. Tout ce qui est
appris reste dans PostgreSQL : rechargez la page et la mascotte s'en souviendra
encore (l'historique de conversation visible n'est que celui de la session).
Pour arrêter les services, appuyez sur **Ctrl+C** dans le terminal du script :
les données sont conservées.

> La démo utilise le fournisseur configuré dans votre `.env`. Avec
> `AI_PROVIDER=mock`, les réponses viennent du mock déterministe (sans coût) ;
> avec un vrai fournisseur, chaque enseignement/question peut consommer votre
> abonnement selon sa configuration.

### Démarrage manuel (deux terminaux)

```bash
cp .env.example .env        # remplissez les secrets locaux :
openssl rand -hex 24        # mot de passe de PostgreSQL (même valeur dans POSTGRES_PASSWORD et DATABASE_URL)
openssl rand -hex 32        # DJANGO_SECRET_KEY

pnpm install                # dépendances du frontend
uv --directory apps/api sync   # dépendances Python (crée apps/api/.venv)
docker compose up -d db     # PostgreSQL sur 127.0.0.1:5433 (POSTGRES_PORT)
pnpm db:migrate             # migrations de Django
pnpm db:seed                # amorce la mascotte provisoire si elle n'existe pas (idempotent)
```

Ensuite, dans deux terminaux (tous deux uniquement en loopback) :

```bash
pnpm dev:api   # Django sur http://127.0.0.1:8001
pnpm dev:web   # Vite sur http://localhost:5173
```

Vérifications rapides :

```bash
curl http://127.0.0.1:8001/health
curl http://127.0.0.1:8001/api/pet
curl http://127.0.0.1:8001/api/schema/ -H 'Accept: application/json'   # OpenAPI
```

Notes :

- Si le port `5433` est occupé, modifiez `POSTGRES_PORT` **et** le port dans
  `DATABASE_URL` dans `.env` pour qu'ils correspondent.
- Les identifiants d'IA vivent uniquement dans le backend (`.env`), jamais dans
  le frontend. `.env.example` utilise `AI_PROVIDER=mock` par défaut (sans coût,
  sans réseau). Un vrai fournisseur (`opencode-go` / `openai-compatible`) est
  implémenté pour **l'expérimentation locale uniquement** ; OpenCode Go n'est
  pas autorisé pour la production publique avant résolution de P-03 (voir
  `docs/provider-verification.md`).
- Le frontend parle à l'API sur la même origine par défaut (`VITE_API_URL`
  vide) : en développement, Vite redirige `/api` et `/health` vers
  `VITE_PROXY_TARGET` (`http://127.0.0.1:8001`), afin que les cookies de
  session/CSRF (`SameSite=Lax`) fonctionnent depuis `http://localhost:5173`.
  Voir `docs/architecture/web-visual.md`.

| Commande | Ce qu'elle fait |
|---|---|
| `pnpm dev:local` | Démarrage local complet (DB, migrations, amorçage, API et web) |
| `pnpm dev:api` / `pnpm dev:web` | Exécuter Django / Vite en développement |
| `pnpm test` | Tests du frontend (Vitest) + backend (pytest, BD de test isolée) |
| `pnpm typecheck` | Vérification des types TypeScript du frontend |
| `pnpm build` | Build de production du frontend |
| `pnpm db:migrate` / `pnpm db:seed` | Appliquer les migrations / amorcer la mascotte singleton |
| `pnpm api:check` | Vérification du système de Django |
| `pnpm api:schema` | Régénérer les types TypeScript depuis OpenAPI (nécessite Django en marche) |
| `uv --directory apps/api run ruff check .` | Lint du backend (aussi en CI) |

La CI exécute les mêmes vérifications dans GitHub Actions
(`.github/workflows/ci.yml`) : tests du backend contre PostgreSQL + ruff +
`pip-audit`, typecheck/tests/build du frontend, dérive d'OpenAPI +
`schema.d.ts` et test de fumée de l'image d'API de production.

La configuration de production (`docker-compose.prod.yml`, image d'API avec
Gunicorn, image web avec Caddy, `Caddyfile`) est prête pour un futur serveur
propre (Phase 7), mais **rien n'est encore déployé**. Avant de démarrer l'API
hors DEBUG, appliquez les migrations, créez la table de cache partagée des
throttles et amorcez la mascotte (`manage.py migrate`,
`manage.py createcachetable`, `manage.py seed_pet`), et fournissez les
variables SMTP/courriel qu'exige `DEBUG=false`. Le déploiement réel —domaine,
secrets, sauvegardes et vérification des conditions du fournisseur— appartient à
la porte pré-VPS de la Phase 7.

### Premier jalon fonctionnel vérifié (démonstration locale manuelle, 29-12-2026)

Séquence réalisée depuis l'interface, sur une seule machine locale :

1. Enseigner : « Les voitures ont 4 roues » → la mascotte a répondu : « J'ai
   appris quelque chose de nouveau ! Je l'enregistrerai dans ma mémoire :
   voiture ».
2. Recharger la page.
3. Demander : « Combien de roues a une voiture ? » → la mascotte a répondu :
   « Une voiture a 4 roues ».

Ce que cela démontre : la boucle complète enseignement → persistance dans
PostgreSQL → récupération après rechargement → réponse basée sur ce qui a été
enseigné, sans que la réponse se trouve dans la session du navigateur.

Ce que cela **ne** démontre **pas** (à ne pas confondre) : ce n'est pas une bêta
publique, ce n'est pas une démonstration multiutilisateur ni de la « mémoire
globale » en production, et cela ne valide pas à soi seul la matrice complète
des langues avec le vrai fournisseur.

Fournisseur/modèle de cette démonstration (confirmé dans les journaux locaux
`ai_invocations` et dans la configuration non secrète de l'environnement, sans
montrer d'identifiants) : **OpenCode Go — `muse-ember-1.1`** pour l'extraction
(22:00:51 UTC, état `ok`) et pour la génération de la réponse (22:02:04 UTC,
état `ok`) ; coût enregistré `unknown` (abonnement par allowance, pas de montant
USD par appel). Go reste un fournisseur **expérimental**, non autorisé à servir
le public avant résolution de P-03. Le timeout effectif dans cette démo était
`AI_TIMEOUT_MS=30000` dans le `.env` local (la valeur par défaut du dépôt reste
20000 ; voir `docs/provider-verification.md` §5).

## Contribuer au projet

Les contributions au *logiciel et à l'idée* sont les bienvenues. Les modalités
de collaboration (configuration, vérifications, processus de révision,
brouillon de CLA) sont détaillées dans [`CONTRIBUTING.fr.md`](./CONTRIBUTING.fr.md) ;
la manière dont les décisions sont révisées et acceptées, dans
[`GOVERNANCE.md`](./GOVERNANCE.md) ; les standards communautaires, dans
[`CODE_OF_CONDUCT.fr.md`](./CODE_OF_CONDUCT.fr.md) :

- **Code :** faites un fork, créez une branche depuis `main`, gardez les
  changements cohérents avec [`PROJECT_SPEC.md`](./PROJECT_SPEC.md) et exécutez
  les vérifications avant une PR : `pnpm test`, `pnpm typecheck`, `pnpm build`
  et `pnpm api:check`.
- **Idées et conception :** ouvrez une issue ou une discussion sur la
  personnalité, le comportement, l'apprentissage, la mémoire ou l'expérience, en
  vous rappelant que les décisions de la liste des points en attente du spec
  (§17) ne doivent pas être inventées en silence.
- **Ne téléversez jamais** de secrets, de vrais fichiers `.env`, de vidages de
  base de données ni de données personnelles.
- Vous souhaitez traduire la documentation ? Consultez
  [`docs/i18n/TRANSLATION_STATUS.md`](./docs/i18n/TRANSLATION_STATUS.md).

Enseigner des connaissances à la mascotte se fait dans l'application ; veuillez
ne pas essayer de « lui enseigner » en modifiant du code ou en téléversant des
données dans ce dépôt.

## Sécurité et vie privée

- Les secrets n'existent que dans l'environnement du backend ; `.env.example` ne
  contient que des valeurs d'exemple sûres. `.env` est ignoré par Git et ne doit
  jamais être téléversé.
- Le projet est conçu pour convenir au grand public, mineurs inclus : la
  modération et la vie privée passent avant la vitesse, et les conflits sont
  résolus en faveur de la modération et de la vie privée. La modération complète
  arrive avec les phases communautaires. Les endpoints d'écriture existent pour
  la démo locale : **usage local uniquement — ne les exposez pas à un réseau que
  vous ne contrôlez pas tant que le throttling, l'authentification et la
  modération complète ne sont pas arrivés.**
- Cette phase ne requiert pas d'identité personnelle pour participer et les
  données utilisateur produites par l'application ne seront pas publiées sur
  GitHub.
- Signalez les problèmes de sécurité de manière responsable et privée — n'ouvrez
  jamais une issue publique contenant des secrets ou des détails d'exploitation.
  Consultez [`SECURITY.md`](./SECURITY.md) pour la procédure.

Le travail de durcissement connu est suivi par le projet avec honnêteté plutôt
que caché.

## Licence et conditions de participation

LA MASCOTA DEL MUNDO suit un modèle **public et à code disponible
(source-available)** : le code est visible afin que n'importe qui puisse le
lire, l'étudier et participer au projet officiel, mais **ce n'est pas open
source** au sens de la définition de l'OSI et aucune licence standard de code
ouvert ne s'applique. Réutiliser le logiciel, déployer des instances
indépendantes, distribuer des copies ou des dérivés, ou le commercialiser
nécessite une autorisation spécifique du titulaire du projet.

> **Aucune licence définitive n'a encore été publiée.** Les conditions prévues
> sont rédigées provisoirement dans
> [`docs/legal/CODE_USE_TERMS.md`](./docs/legal/CODE_USE_TERMS.md) —en attente
> de relecture juridique professionnelle— et les futures autorisations
> commerciales seraient accordées au cas par cas (voir
> [`docs/legal/COMMERCIAL_LICENSING_POLICY.md`](./docs/legal/COMMERCIAL_LICENSING_POLICY.md)).
> D'ici là, tous les droits non expressément accordés sont réservés.

Il est prévu que contribuer du code ou de la documentation se fasse sous un
Contrat de Licence de Contributeur dans lequel les contributeurs conservent
leurs droits d'auteur et accordent au projet de larges autorisations non
exclusives (brouillon :
[`docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md`](./docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md)).

Rien de tout cela ne transfère de droits sur la future mémoire communautaire de
la mascotte —dont les principes sont rédigés dans
[`docs/legal/MEMORY_POLICY.md`](./docs/legal/MEMORY_POLICY.md)— et personne ne
possède la mémoire collective ni la personnalité de la mascotte. Enseigner à la
mascotte depuis la future application aura ses propres conditions brouillon
([`docs/legal/APP_CONTRIBUTION_TERMS.md`](./docs/legal/APP_CONTRIBUTION_TERMS.md))
et ne nécessitera jamais de CLA ni de Pull Request. Voir aussi *GitHub archive le
projet, pas la mémoire vivante de la mascotte* plus haut.

Les documents juridiques sont en anglais et cette version fait foi.

## Feuille de route

Uniquement des étapes déjà étayées par la spécification
([`PROJECT_SPEC.md` §15](./PROJECT_SPEC.md)) et la vision produit v0.6
([`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md)) :

1. **Phase 2 — Prototype de mémoire :** le pipeline local d'apprentissage existe
   déjà et a été démontré de bout en bout (enseigner en espagnol → recharger →
   demander, répondu depuis PostgreSQL). En attente dans la Phase 2 : la matrice
   complète des langues avec un vrai fournisseur (enseigner ES → demander EN
   après un redémarrage complet) et la résolution de P-03 avant toute
   utilisation publique d'OpenCode Go.
2. **Phase 3 — La mascotte 3D :** implémentée avec Three.js vanilla et **Meli**
   (l'unique actif riggé Pip V4, avec une bouche qui parle en mode texte). Le
   directeur d'animation (S4) est également implémenté.
3. **Phase 4 — Personnalité :** traits graduels et explicables et leurs effets ;
   la préférence d'initiative/curiosité par utilisateur (S3) est déjà
   implémentée. L'évolution de la personnalité au-delà de l'amorçage provisoire
   reste en attente.
4. **Phase 5 — Première expérience vivante :** conversation naturelle avec un
   composer unique, mémoire privée par utilisateur, curiosité encadrée, soins et
   journal déjà implémentés (S2b–S4) ; il reste la **voix autogérée** (STT/TTS
   local, audio éphémère, S5–S6), qui commence en ES/EN. Le développement et les
   tests se font sur le PC du promoteur.
5. **Phase 6 — Communauté :** les comptes et conversations privées existent
   déjà ; restent l'anti-spam, la modération complète (questions et
   transcriptions vocales incluses), la file de révision/retrait et le
   peaufinage de la relation (S7).
6. **Phase 7 — Déploiement (porte pré-VPS) :** uniquement lorsque le produit
   sera terminé —sécurité, sauvegardes et restauration, décision de
   fournisseur, dimensionnement de la voix en CPU-only, lancement sur serveur
   propre avec Caddy/HTTPS, de manière progressive.
7. **Phase 8 — Évolution uniquement s'il y a de la demande :** traitement en
   arrière-plan, recherche sémantique ou cache, mesurés par des besoins réels.

Voir [`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md) pour
l'ordre sûr des phases S0→S7 et la porte d'acceptation de chacune.

## Remerciements

Merci à toutes les personnes qui aideront à construire cette créature unique
pour le monde entier —celles qui lui enseigneront, celles qui traduiront sa voix
dans de nouvelles langues, celles qui concevront et développeront son corps et
son comportement, et celles qui testeront, réviseront et débattront de la façon
dont elle doit apprendre et grandir.

*Un monde. Une mascotte. Toute une vie d'apprentissage collectif.*
