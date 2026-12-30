# Contribuir para LA MASCOTA DEL MUNDO

**Ler em:**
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

> **Idioma principal: espanhol.** Esta é a versão canônica; se alguma tradução
> divergir, prevalece esta versão.

Obrigado por ajudar a construir a única mascote compartilhada por todo o mundo.

Há duas formas independentes de participar — por favor, não as mistures:

- **Ensinar a mascote** ocorre *dentro da aplicação*, não no GitHub. Não requer
  conta de GitHub nem Pull Requests. O protótipo local já permite conversar,
  ensinar e cuidar; o ensino público aguarda throttling, autenticação e moderação
  completa.
- **Melhorar o projeto** (código, documentação, ideias) ocorre aqui no GitHub.
  Este guia cobre apenas essa via.

## Antes de começar

1. Lê [`PROJECT_SPEC.md`](./PROJECT_SPEC.md) (v0.6) — é o documento fundacional.
   Os seus princípios (§3), tecnologias acordadas (§4) e regras de
   desenvolvimento (§18) não se alteram unilateralmente; as perguntas pendentes
   estão em §17 e não devem ser inventadas em silêncio.
2. Lê [`docs/implementation-decisions.md`](./docs/implementation-decisions.md)
   para as decisões operacionais (versões, tooling, estrutura).
3. Consulta o estado atual com honestidade na tabela de
   [`README.pt.md`](./README.pt.md): as fases S0–S4 (contas, conversação natural,
   memória privada, curiosidade, cuidados, diretor de animação) estão
   implementadas e testadas em local; a voz autogerenciada (S5–S6), a moderação
   completa e a implantação continuam pendentes.

## Configuração local

Requisitos: **Python 3.13** através de [uv](https://docs.astral.sh/uv/),
**Node.js 24 + pnpm** e **Docker** (PostgreSQL em desenvolvimento).

Arranque rápido (arranca base de dados, migrações, semente, API e web):

```bash
cp .env.example .env        # preenche POSTGRES_PASSWORD, DJANGO_SECRET_KEY e DATABASE_URL
pnpm install
uv --directory apps/api sync
pnpm dev:local
```

Ou arranque manual:

```bash
openssl rand -hex 24        # palavra-passe local do PostgreSQL (mesmo valor em ambas as variáveis)
openssl rand -hex 32        # DJANGO_SECRET_KEY
pnpm db:migrate
pnpm db:seed                # semeia a mascote provisória (idempotente)
pnpm dev:api                # terminal 1: Django em 127.0.0.1:8001
pnpm dev:web                # terminal 2: Vite em localhost:5173
```

Notas:

- As credenciais de IA vivem apenas no `.env` do backend, nunca no frontend.
  `AI_PROVIDER=mock` é o valor por omissão (determinista, sem rede, sem custo).
  O provedor real é apenas para experimentação local (P-03).
- Se a porta `5433` estiver ocupada, altera `POSTGRES_PORT` e a porta de
  `DATABASE_URL` ao mesmo tempo.

## Fazer alterações

1. Faz fork do repositório e cria um ramo temático a partir de `main`.
2. Mantém as alterações coerentes com o código próximo e com o spec:
   - Backend: modelos/serviços (domínio) separados das views DRF; o backend é o
     único escritor da memória; a camada de IA (`apps/api/worldpet/ai.py`) nunca
     deve aceder à base de dados nem atribuir identidades persistentes.
   - Frontend: o estado flui do backend para as props de `PetViewport`; a camada
     de renderização deve continuar independente da lógica de domínio.
   - A mascote é endereçada **sempre pela sua identidade fixa (`id = 1`)** —
     nunca «a primeira mascote» (`first()`/`LIMIT 1` estão proibidos por
     desenho).
3. Acrescenta ou atualiza testes para as alterações de comportamento.
4. Executa as verificações antes de abrir um pull request:

   ```bash
   pnpm test          # Vitest (frontend) + pytest (backend, BD de teste isolada)
   pnpm typecheck     # TypeScript
   pnpm build         # build de produção do frontend
   pnpm api:check     # verificação de sistema do Django
   ```

5. Abre o pull request com uma descrição clara de *o quê* e *porquê*. O
   mantenedor revê; nada é fundido sem revisão.

## Acordo de Licença de Colaborador

Pretende-se que as contribuições de código e documentação sejam feitas ao abrigo
do Acordo de Licença de Colaborador do projeto: conservas o teu copyright e
concedes ao projeto as permissões necessárias para usar, modificar, incorporar,
manter e explorar comercialmente as contribuições aceitas. O texto atual é um
**rascunho conceptual** pendente de revisão legal profissional:
[`docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md`](./docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md).

Até serem publicados o texto definitivo do CLA e o mecanismo de aceitação, as
contribuições são geridas caso a caso pelo mantenedor — não trates o rascunho
como assinado e não envies trabalho cujos direitos não possuas.

## Ideias, erros e debate

Abre uma issue para erros, propostas e perguntas sobre comportamento,
personalidade, aprendizagem, memória, arquitetura ou evolução. As ideias gerais
que partilhes numa issue não se tornam propriedade exclusiva de ninguém nem
obrigam o projeto a implementá-las.

## Regras firmes

- **Nunca** envies segredos, um `.env` real, dumps/backups de base de dados nem
  dados pessoais. `.env.example` contém apenas valores de exemplo seguros.
- Não apresentes o projeto como open source OSI nem reutilizes o seu código além
  dos [termos de utilização do código](./docs/legal/CODE_USE_TERMS.md).
- Não afirmes que uma decisão pendente do spec (lista em `PROJECT_SPEC.md` §17)
  está resolvida em código, documentação ou comentários.
- Segue o [Código de Conduta](./CODE_OF_CONDUCT.pt.md); informa problemas de
  segurança através de [`SECURITY.md`](./SECURITY.md), nunca em issues públicas.
- Se traduzires documentação, segue
  [`docs/i18n/TRANSLATION_STATUS.md`](./docs/i18n/TRANSLATION_STATUS.md) e
  mantém os links internos e comandos intactos.

## Governação

Como as decisões são revistas e aceitas é descrito em
[`GOVERNANCE.md`](./GOVERNANCE.md) (modelo interino de mantenedor único).
