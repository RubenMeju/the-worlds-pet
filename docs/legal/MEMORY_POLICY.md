# THE WORLD'S PET — Collective Memory Policy (Principles Draft)

> **Status: DRAFT of principles.** Not legal advice and not yet a binding
> policy. It states how the pet's collective memory is *intended* to work and
> be governed. The teaching application does not exist yet (Phase 2+ in
> [`PROJECT_SPEC.md`](../../PROJECT_SPEC.md)); retention periods and detailed
> procedures marked as pending must not be invented — they will be defined
> before any public launch (spec §17, P-10).

## 1. One memory, shared by everyone

There is exactly **one global collective memory** for the one pet. There is no
separate memory per user, country or language. Knowledge accepted into memory
is available to the pet when anyone interacts with it, including across
languages: concepts are stored by identity, not by the word used to teach
them.

The memory is **persistent** and grows over time. It is not stored in the
GitHub repository, and operating the infrastructure that hosts it does not
make any person the owner of the pet's memory or personality.

## 2. How knowledge enters memory

1. A person teaches something from inside the application (future feature).
2. The contribution is validated and moderated; the backend — never the AI
   model directly — decides acceptance.
3. Duplicates are detected and reinforce existing knowledge instead of
   duplicating it; contradictions are preserved as disputes rather than
   silently overwritten; opinions and preferences are never recorded as facts.
4. Accepted knowledge is stored with its provenance: what was taught, in which
   language, when, and its moderation state. For teaching contributions, the
   original text is preserved and linked to what it originated. Ordinary
   questions and conversations are **not** stored indiscriminately or forever.
5. The pet retrieves only the relevant context for each interaction; when it
   does not know something, it should say so rather than invent an answer.

## 3. Types of content are treated differently

- **Knowledge (concepts and claims):** structured, validated and shared.
- **Original texts of teaching contributions:** preserved as provenance,
  linked to the knowledge they originated.
- **Files and other media:** only accepted if and when the application
  supports them, under the same validation and rights rules.
- **Personal data:** minimised by design. Do not submit personal data — yours
  or anyone else's. Sessions are opaque references without identity data.

## 4. Rights of third parties

By submitting a contribution, the contributor is responsible for holding the
necessary rights over it. Content that incorporates third-party works
(texts, images, data from elsewhere) must only be submitted when the
contributor has the right to do so. The project does not claim ownership of
contributors' texts; the future application terms will define the license
needed to operate the memory (see
[`APP_CONTRIBUTION_TERMS.md`](./APP_CONTRIBUTION_TERMS.md)).

*The software's source-available terms and the rights over knowledge in the
memory are separate matters and must never be confused.*

## 5. Correction, contradiction and removal

- **Errors and contradictions** are handled by validation and dispute
  mechanisms, and knowledge can be corrected through the same governed
  process; nothing is accepted merely because an AI model proposed it.
- **Removal:** where a legal obligation or a legitimate right requires it
  (for example, unlawful content or rights of the affected person), the
  corresponding knowledge and linked provenance will be removed through a
  defined procedure. While this policy is a draft, the detailed procedure,
  timelines and verification steps remain **pending definition** — they will
  not be replaced by invented deadlines here.
- **Retention periods** for teaching texts, logs and backups are likewise
  **pending** (spec P-10) and must be defined before any public deployment.

## 6. Relation to the AI provider

The memory lives in the project's own database. AI providers only propose
interpretations or help express answers; they never write memory directly,
never assign persistent concept identities and never receive the whole
database — only the minimum relevant context per interaction.

## Pending definition (expressly not decided here)

- Retention periods and deletion timelines (P-10); age-appropriate safeguards
  and minors' data regime; data-protection roles and jurisdiction.
- The reusable status of memory contents (who may reuse accepted knowledge,
  in what form, and under which future regime).
- Detailed moderation tooling (P-09) and appeal/human-review procedures.
- Any legal right of contributors over accepted knowledge beyond what the
  definitive application terms state.
