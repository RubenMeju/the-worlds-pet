# Contribuer à LA MASCOTA DEL MUNDO

**Lire en :**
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

> **Langue principale : espagnol.** Ceci est la version canonique ; en cas de
> divergence avec une traduction, cette version prévaut.

Merci d'aider à construire l'unique mascotte partagée par le monde entier.

Il y a deux façons indépendantes de participer — veuillez ne pas les mélanger :

- **Enseigner à la mascotte** se fait *dans l'application*, pas sur GitHub. Cela
  ne nécessite ni compte GitHub ni Pull Requests. Le prototype local permet déjà
  de converser, d'enseigner et de prendre soin ; l'enseignement public attend le
  throttling, l'authentification et une modération complète.
- **Améliorer le projet** (code, documentation, idées) se fait ici sur GitHub.
  Ce guide ne couvre que cette voie.

## Avant de commencer

1. Lisez [`PROJECT_SPEC.md`](./PROJECT_SPEC.md) (v0.6) — c'est le document
   fondateur. Ses principes (§3), technologies convenues (§4) et règles de
   développement (§18) ne se modifient pas unilatéralement ; les questions en
   attente sont au §17 et ne doivent pas être inventées en silence.
2. Lisez [`docs/implementation-decisions.md`](./docs/implementation-decisions.md)
   pour les décisions opérationnelles (versions, outillage, structure).
3. Consultez l'état actuel avec honnêteté dans le tableau de
   [`README.fr.md`](./README.fr.md) : les phases S0–S4 (comptes, conversation
   naturelle, mémoire privée, curiosité, soins, directeur d'animation) sont
   implémentées et testées en local ; la voix autogérée (S5–S6), la modération
   complète et le déploiement restent en attente.

## Configuration locale

Prérequis : **Python 3.13** via [uv](https://docs.astral.sh/uv/),
**Node.js 24 + pnpm** et **Docker** (PostgreSQL en développement).

Démarrage rapide (démarre la base de données, les migrations, l'amorçage, l'API
et le web) :

```bash
cp .env.example .env        # remplissez POSTGRES_PASSWORD, DJANGO_SECRET_KEY et DATABASE_URL
pnpm install
uv --directory apps/api sync
pnpm dev:local
```

Ou démarrage manuel :

```bash
openssl rand -hex 24        # mot de passe local de PostgreSQL (même valeur dans les deux variables)
openssl rand -hex 32        # DJANGO_SECRET_KEY
pnpm db:migrate
pnpm db:seed                # amorce la mascotte provisoire (idempotent)
pnpm dev:api                # terminal 1 : Django sur 127.0.0.1:8001
pnpm dev:web                # terminal 2 : Vite sur localhost:5173
```

Notes :

- Les identifiants d'IA vivent uniquement dans le `.env` du backend, jamais dans
  le frontend. `AI_PROVIDER=mock` est la valeur par défaut (déterministe, sans
  réseau, sans coût). Le vrai fournisseur est uniquement pour l'expérimentation
  locale (P-03).
- Si le port `5433` est occupé, modifiez `POSTGRES_PORT` et le port de
  `DATABASE_URL` en même temps.

## Apporter des modifications

1. Faites un fork du dépôt et créez une branche thématique depuis `main`.
2. Gardez les changements cohérents avec le code voisin et avec le spec :
   - Backend : modèles/services (domaine) séparés des vues DRF ; le backend est
     l'unique écrivain de la mémoire ; la couche IA (`apps/api/worldpet/ai.py`)
     ne doit jamais accéder à la base de données ni attribuer d'identités
     persistantes.
   - Frontend : l'état circule du backend vers les props de `PetViewport` ; la
     couche de rendu doit rester indépendante de la logique de domaine.
   - La mascotte est adressée **toujours par son identité fixe (`id = 1`)** —
     jamais « la première mascotte » (`first()`/`LIMIT 1` sont interdits par
     conception).
3. Ajoutez ou mettez à jour des tests pour les changements de comportement.
4. Exécutez les vérifications avant d'ouvrir une pull request :

   ```bash
   pnpm test          # Vitest (frontend) + pytest (backend, BD de test isolée)
   pnpm typecheck     # TypeScript
   pnpm build         # build de production du frontend
   pnpm api:check     # vérification du système de Django
   ```

5. Ouvrez la pull request avec une description claire de *quoi* et *pourquoi*.
   Le mainteneur révise ; rien n'est fusionné sans révision.

## Contrat de Licence de Contributeur

Il est prévu que les contributions de code et de documentation se fassent sous
le Contrat de Licence de Contributeur du projet : vous conservez votre copyright
et accordez au projet les autorisations nécessaires pour utiliser, modifier,
incorporer, maintenir et exploiter commercialement les contributions acceptées.
Le texte actuel est un **brouillon conceptuel** en attente de relecture
juridique professionnelle :
[`docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md`](./docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md).

Jusqu'à la publication du texte définitif du CLA et du mécanisme d'acceptation,
les contributions sont gérées au cas par cas par le mainteneur — ne considérez
pas le brouillon comme signé et n'envoyez pas de travail dont vous ne possédez
pas les droits.

## Idées, bogues et débat

Ouvrez une issue pour des bogues, des propositions et des questions sur le
comportement, la personnalité, l'apprentissage, la mémoire, l'architecture ou
l'évolution. Les idées générales que vous partagez dans une issue ne deviennent
la propriété exclusive de personne et n'obligent pas le projet à les implémenter.

## Règles fermes

- **Ne téléversez jamais** de secrets, un vrai `.env`, de vidages/sauvegardes de
  base de données ni de données personnelles. `.env.example` ne contient que des
  valeurs d'exemple sûres.
- Ne présentez pas le projet comme open source OSI et ne réutilisez pas son code
  au-delà des [conditions d'utilisation du code](./docs/legal/CODE_USE_TERMS.md).
- N'affirmez pas qu'une décision en attente du spec (liste dans `PROJECT_SPEC.md`
  §17) est résolue dans le code, la documentation ou les commentaires.
- Suivez le [Code de conduite](./CODE_OF_CONDUCT.fr.md) ; signalez les problèmes
  de sécurité via [`SECURITY.md`](./SECURITY.md), jamais dans des issues
  publiques.
- Si vous traduisez la documentation, suivez
  [`docs/i18n/TRANSLATION_STATUS.md`](./docs/i18n/TRANSLATION_STATUS.md) et
  gardez les liens internes et les commandes intacts.

## Gouvernance

La manière dont les décisions sont révisées et acceptées est décrite dans
[`GOVERNANCE.md`](./GOVERNANCE.md) (modèle intérimaire de mainteneur unique).
