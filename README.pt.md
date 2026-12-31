# LA MASCOTA DEL MUNDO 🐾

<p align="center">
  <img src="./docs/visual/readme-cover.png" alt="Captura de ecrã da aplicação LA MASCOTA DEL MUNDO: Meli, a mascote 3D, e a sua caixa de conversa" width="100%">
</p>

> **«Um mundo. Uma mascote. Toda uma vida de aprendizagem coletiva.»**

**Ler em:**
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

> **Idioma principal: espanhol.** Esta é a versão canônica do README; se
> alguma tradução divergir, prevalece esta versão.

LA MASCOTA DEL MUNDO (*THE WORLD'S PET*) é uma única criatura digital
compartilhada por toda a humanidade. Existe apenas uma mascote —uma identidade,
uma memória, uma história e uma personalidade— que cresce graças às
contribuições de pessoas de todo o mundo.

Qualquer pessoa, em qualquer lugar do mundo, pode ajudá-la a aprender e crescer.
Uma pessoa pode ensinar-lhe algo hoje e outra, num país e idioma diferentes,
pode beneficiar-se do mesmo conhecimento. Aquilo que a mascote aprende de forma
válida passa a fazer parte de uma única memória coletiva global e persistente
que pertence à mascote compartilhada, não a nenhum usuário individual.

Este repositório contém o código, a documentação e as especificações necessários
para construir essa criatura. Estão implementadas e testadas a Fase 1 (base
técnica), o ciclo local de ensino → persistência → pergunta da Fase 2, as contas
e conversas privadas da Fase 3, **Meli** (a mascote 3D Pip V4) e os sprints
**S0–S4** do produto vivo: conversação natural, memória privada, curiosidade,
cuidados e diretor de animação (ver
[Estado atual do desenvolvimento](#estado-atual-do-desenvolvimento)). A visão
restante —voz autogerenciada (STT/TTS local), polimento da relação e portal
pré-VPS— está especificada em `PROJECT_SPEC.md` v0.6 e planejada em
[`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md). Continua a
ser um protótipo local, não uma beta pública.

---

## Visão e filosofia

Quase todas as mascotes virtuais pertencem a uma única pessoa. LA MASCOTA DEL
MUNDO baseia-se na ideia oposta:

- **Existe exatamente uma mascote para todo o mundo.** Não uma mascote por
  usuário, nem por país, nem por idioma: uma única criatura com uma única
  identidade e uma única vida compartilhada.
- **Começa a saber muito pouco.** Não é um chatbot que já sabe tudo nem uma
  pele de animal falante sobre um assistente genérico. Se não tem conhecimento
  válido sobre algo, deve dizê-lo com honestidade: *«Ainda não o sei. Podes
  ensinar-me?»*.
- **Aprende com a comunidade e lembra-se.** Aquilo que as pessoas lhe ensinam —
  validado, comprovado e aceito— passa a fazer parte da sua memória duradoura.
- **Cresce com o tempo.** O seu conhecimento, as suas experiências, a sua
  compreensão do mundo e a sua personalidade evoluem pouco a pouco através da
  experiência coletiva.
- **A memória pertence à aplicação, não a um provedor de IA.** A inteligência
  artificial ajuda a mascote a compreender e a expressar-se; o conhecimento vive
  na nossa própria base de dados e sobrevive a qualquer mudança de provedor ou
  modelo.
- **Sem donos.** Ninguém possui a personalidade nem a memória da mascote, e
  ninguém pode impor conhecimento sem validação. O conhecimento aceito não pode
  ser apagado simplesmente por um usuário individual.

O objetivo é demonstrar que uma comunidade pode criar uma criatura digital cuja
evolução vale a pena acompanhar: ensina-lhe algo hoje, volta amanhã e descobre
que ela realmente se lembra.

## O que torna LA MASCOTA DEL MUNDO diferente

| Não é… | LA MASCOTA DEL MUNDO é… |
|---|---|
| Uma mascote por usuário | **Uma mascote compartilhada** para todos |
| Uma coleção de mascotes independentes | Uma identidade, uma história e uma personalidade |
| Um chatbot com aspeto de animal | Uma criatura que deve admitir o que não sabe |
| Conhecimento encerrado num modelo de IA | Uma memória coletiva guardada na nossa própria base de dados |
| Conhecimento isolado por idioma | Conhecimento recuperável entre idiomas |

A IA propõe; o backend decide. Nenhuma mensagem —humana ou artificial— modifica
diretamente a memória da mascote. As contribuições são interpretadas, validadas,
deduplicadas, verificadas quanto a contradições e só então aceitas na memória.

## Como funciona a mascote compartilhada

Quando alguém chega, conhece a mascote como centro da experiência:

- Pode **falar** com ela e fazer-lhe perguntas.
- Pode **ensinar-lhe** coisas: *«Um polvo tem três corações»*, *«Isto é um
  cão»*, palavras do seu próprio idioma, ideias e experiências.
- Pode **cuidar** dela —alimentá-la, acariciá-la, brincar com ela— com ações
  simples que nunca requerem IA e que alteram a sua energia, o seu ânimo e a
  sua afetividade.
- Pode ver **o que sabe**, o que ainda está a descobrir e o que ainda não sabe,
  e consultar as suas recordações e história.

Tudo o que aprende pode ser rastreado até à sua origem: em termos gerais, pode
lembrar-se do que aprendeu primeiro, em que idioma lho ensinaram e quando, sem
expor dados pessoais de quem lho ensinou.

> **Estado honesto (atualizado em 30-12-2026):** o ciclo local de
> ensino → persistência → pergunta está implementado e demonstrado manualmente
> a partir da interface. Também estão implementadas e testadas as contas com
> correio verificado, as conversas privadas, a memória privada por usuário com
> transparência e eliminação, a eliminação de conta, **Meli** (a criatura Pip V4
> com rig facial e boca animada em modo de texto), a conversação natural com um
> único composer, a curiosidade limitada da Meli, os cuidados
> (alimentar/acariciar/brincar) e o diretor de animação. O composer unificado
> classifica a intenção e responde sem IA a saudações, estado do usuário e
> perguntas sobre a Meli/Valo. A voz autogerenciada (S5–S6) continua planeada.
> Isto é um **protótipo local numa única máquina**, não uma beta pública nem um
> serviço multiusuário implantado: a moderação é uma primeira camada mínima
> ES/EN, ainda não há fila de revisão e o provedor real de IA (OpenCode Go)
> continua **experimental e não autorizado para produção pública** até serem
> verificadas as suas condições de utilização (P-03). Não o exponhas à Internet
> por enquanto.

## A memória coletiva global

A mascote tem **uma memória global**, e as regras são simples:

- **Não há memória separada por usuário, país ou idioma.** O conhecimento aceito
  é partilhado por todos.
- A memória é **persistente**: sobrevive a reinícios e pertence à vida contínua
  da única mascote.
- O que foi ensinado em qualquer lugar do mundo pode ser recuperado depois por
  qualquer pessoa, **inclusive noutro idioma**: os conceitos são guardados por
  identidade, não pela palavra usada para os ensinar, de modo que o que foi
  ensinado em espanhol pode ser respondido em inglês, chinês ou qualquer outro
  idioma verificado.
- A memória **cresce e evolui com o tempo**, com a comunidade.
- Nem tudo o que um usuário escreve se transforma em conhecimento. As
  contribuições passam por validação, moderação, deduplicação e gestão de
  contradições. Factos, opiniões e preferências nunca se misturam como se fossem
  a mesma coisa.
- As conversas privadas e os dados pessoais **não** são incorporados em bloco na
  memória coletiva. Conserva-se apenas o texto original das contribuições
  realmente usadas para ensinar, associado àquilo que o originou.

Os conceitos podem ter vários nomes no mesmo idioma e a mesma palavra pode
significar conceitos distintos (pensa em *banco*): a ambiguidade é esperável e
deve ser resolvida com contexto ou perguntando, nunca fundindo em silêncio
conceitos distintos nem escolhendo um ao acaso.

### O GitHub guarda o projeto, não a memória viva da mascote

Esta distinção é importante:

**O GitHub aloja o projeto, não a memória da mascote.**

Neste repositório público encontrarás:

- Código-fonte e documentação
- A especificação do projeto e as decisões técnicas
- Regras de aprendizagem, desenho de moderação e ferramentas
- Tudo o que é necessário para executar e evoluir o software

A infraestrutura própria do projeto armazenará:

- Conhecimento coletivo aceito, conceitos e relações
- Contribuições e a sua proveniência
- Recordações e acontecimentos vitais relevantes
- O estado persistente e a personalidade da mascote

A memória viva **não** será guardada no repositório Git e os dados de usuário
**não** serão publicados automaticamente no GitHub. Publicar o código não
significa que a base de dados de produção seja pública ou descarregável. Qualquer
política futura de acesso, reutilização e direitos sobre as contribuições da
comunidade será definida à parte e de forma explícita.

## Como pode contribuir a humanidade

Há três formas distintas de ajudar a construir a única mascote:

### A. Ensinar a mascote (na aplicação)

As pessoas podem ensinar à mascote conhecimento, idiomas, experiências e ideias
sobre o mundo diretamente na aplicação. As contribuições aceitas alimentam a
mesma memória coletiva, de modo que aquilo que uma pessoa ensina beneficia
todas.

> Estas contribuições de conhecimento ocorrem **dentro da aplicação** e **não**
> requerem criar Pull Requests no GitHub. O ciclo local já funciona; o ensino
> público aguarda throttling, autenticação e moderação completa.

### B. Melhorar o projeto (código e engenharia)

Os programadores podem contribuir para o código, a arquitetura, a interface, o
desempenho, a segurança, a integração de IA e as funcionalidades, seguindo a
especificação do projeto.

### C. Ajudar a moldar a sua evolução (ideias e debate)

Qualquer pessoa pode propor melhorias à personalidade, ao comportamento, às
capacidades, à aprendizagem, à memória e à experiência da mascote, e debatê-las
no GitHub através de issues e discussões.

## Arquitetura e tecnologias

O sistema é deliberadamente simples e autogerenciado:

```mermaid
flowchart LR
    U[Visitante] --> W[React + TypeScript + Vite<br/>frontend]
    W -->|API REST| A[Django + DRF backend<br/>único escritor da memória]
    A --> P[(PostgreSQL<br/>memória coletiva)]
    A -.-> AI[Provedor de IA<br/>propõe, nunca decide<br/>adaptador local experimental<br/>via pública pendente P-03]
    C[Caddy<br/>HTTPS + proxy inverso em produção] --> W
    C --> A
```

| Camada | Tecnologia | Papel |
|---|---|---|
| Frontend | React + TypeScript + Vite | A experiência da mascote, i18n preparada (espanhol/inglês hoje), home de um único ecrã sem scroll de página em desktop e móvel |
| Backend | Python 3.13 · Django 5.2 LTS · Django REST Framework | API, serviços de domínio, validação — o único escritor da memória |
| Base de dados | PostgreSQL 17 através do ORM do Django | Conceitos, alias, claims, contribuições, recordações, personalidade — com migrações versionadas |
| IA | A nossa interface `AIProvider` + adaptadores | Os provedores apenas propõem conhecimento estruturado; o backend valida e decide |
| Infraestrutura | Docker Compose · Gunicorn · Caddy | Configuração local reproduzível hoje; servidor Linux próprio em produção mais adiante |

Os serviços de domínio (aprendizagem, recuperação de memória, personalidade)
estão separados da camada HTTP, e a representação visual está separada do estado
da mascote através de `PetViewport`, para que o motor 3D possa mudar depois sem
tocar na lógica do jogo.

Os idiomas alvo a longo prazo para a *memória e a conversação* são guardados
como dados BCP 47 na arquitetura —`en`, `es`, `zh-Hans`, `zh-Hant`, `hi`, `ar`,
`fr`, `bn`, `pt`, `ru`, `ur`, `id`, `de`, `ja`—, mas nenhum idioma é declarado
«suportado» até superar a verificação com o provedor real de IA. O README,
`CONTRIBUTING.md` e `CODE_OF_CONDUCT.md` estão disponíveis nos 14 idiomas alvo.

## Estado atual do desenvolvimento

**A Fase 1 (base), o ciclo local de ensino → persistência → pergunta da Fase 2,
a Fase 3 (contas, conversas privadas e memória privada), a Meli (a mascote 3D
Pip V4) e os sprints S0–S4 do produto vivo estão implementados e verificados
como se descreve abaixo — apenas em local, não é uma beta pública:** não
confundas o protótipo local com um produto multiusuário terminado. A visão
restante (voz autogerenciada S5–S6 e relação/polimento S7) está especificada em
`PROJECT_SPEC.md` e planeada por fases seguras em
[`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md).

Legenda de estado: ✅ implementado · 🧪 verificado por testes automáticos ·
🖐️ demonstrado manualmente a partir da interface · ⏳ implementado, pendente de
validação mais ampla · 🔜 ainda não disponível.

| Área | Estado hoje |
|---|---|
| Estrutura do projeto, tooling (uv/pnpm), configuração por ambiente | ✅ Implementado |
| Esquema e migrações da base de dados (mascote, personalidade, conceitos, alias, claims, contribuições, recordações, invocações de IA, contas, conversas) | ✅ Implementado 🧪 |
| A única mascote: identidade singleton imposta pelo PostgreSQL (`id = 1`), semente idempotente | ✅ Implementado e testado 🧪 |
| API de leitura: `GET /health`, `GET /api/pet`, OpenAPI em `/api/schema/` | ✅ Implementado 🧪 |
| Abstração `AIProvider` com mock determinista (sem rede, sem custo) | ✅ Implementado (testes/desenvolvimento) 🧪 |
| Endpoint de ensino `POST /api/interactions/teach` (moderação → extração → resolução/dedup/disputas do backend → escrita atómica no PostgreSQL) | ✅ Implementado 🧪 🖐️ demo local 29-12-2026 |
| Endpoint de pergunta `POST /api/ask` (o backend decide conhecido/disputado/desconhecido/ambíguo; «não o sei» sem chamar o provedor) | ✅ Implementado 🧪 🖐️ demo local 29-12-2026 |
| Persistência entre recargas/reinícios (o conhecimento vive no PostgreSQL, não na sessão) | ✅ Implementado 🧪 🖐️ demo local 29-12-2026 |
| Recuperação entre idiomas (ensinado em espanhol, perguntado em inglês) | ✅ Implementado para as rotas ES/EN exercitadas por testes 🧪 · ⏳ matriz de idiomas com provedor real pendente |
| Provedor real de IA: OpenCode Go + Muse Ember 1.1 (Responses API) e carril genérico compatível com OpenAI | ✅ Implementado para experimentação local 🖐️ uma demo manual · ⚠️ **experimental — não autorizado para produção pública (P-03 aberto)** |
| Contas: registo, verificação/reset de correio, sessões, CSRF, throttling por conta | ✅ Implementado 🧪 |
| Conversas privadas por conta (histórico, idempotência, isolamento de propriedade) | ✅ Implementado 🧪 |
| Moderação determinista de primeira camada (listas ES/EN, padrões de PII/URL/spam/manipulação) aplicada a ensinos, perguntas e transcrições de voz (quando existirem) | ✅ Implementado 🧪 · ⏳ moderação completa (P-09) pendente — **não expor publicamente por enquanto** |
| Meli — rig 3D Pip V4 (30 morphs, 37 ossos, 51 clipes), gestos procedurais e fallback CSS — única criatura em runtime, sem seletor de criaturas/avaliação | ✅ Implementado 🧪 |
| Boca que fala em modo de texto (relógio de fala estimado, revelação progressiva do texto) | ✅ Implementado (S1) 🧪 · 🖐️ verificação manual pendente |
| Shell frontend com i18n (ES/EN), páginas de acesso, página `/account`, histórico de conversas, home responsiva de um único ecrã e composer unificado | ✅ Implementado 🧪 |
| Docker: PostgreSQL para desenvolvimento; imagens de produção preparadas (não implantadas) | ✅ Preparado — **não implantado** |
| Cache partilhada de throttles (`DatabaseCache` fora de DEBUG, S0) | ✅ Implementado 🧪 |
| Eliminação de conta (confirmada com palavra-passe; elimina dados privados, anonimiza proveniência global, revoga sessões) | ✅ Implementado (S2a) 🧪 |
| Fila de revisão para ensinos `pending_review`, retirada de conhecimento aceito | 🔜 Pendente (portal pré-VPS) — **apenas local por enquanto** |
| Conversas por texto ou voz autogerenciada (STT/TTS locais, sem nuvem, áudio efémero) | 🔜 Planeado (S5–S6); o texto já está completo |
| Memória privada por usuário, transparência e eliminação (`GET/DELETE /api/me/memories`, painel UI, isolada da memória coletiva) | ✅ Implementado (S2a) 🧪 |
| Conversação natural com um único composer (intenção/alcance no backend, 0/1 chamada IA por turno; rotas ask/teach legadas continuam como envoltórios) | ✅ Implementado (S2b) 🧪 |
| Núcleo de aprendizagem relacional (S2d): predicados canónicos, `qualifiers`/`polarity` em claims, extração multi-conceito com candidatos existentes (1 chamada IA), fusão/corroboração entre usuários, disputas contextuais, comparação multi-conceito e consultas inversas | ✅ Implementado (S2d) 🧪 |
| Autoconhecimento e lore da Meli (identidade, Valo, idade terrestre/Valo, dono, número de aprendizagens, capacidades; 0 IA), respostas empáticas de estado do usuário («estou bem hoje», 0 IA, nunca guardadas como conhecimento) | ✅ Implementado (S2c) 🧪 |
| Perguntas por iniciativa da Meli (S3): `pending_questions` (uma viva por conversa), deteção determinista de lacunas (quantidade, termo desconhecido, ambiguidade, alias ausente, raça privada), modelos de seguimento, respostas validadas, cooldown/tetos diários/caducidade, `initiative_level` por usuário | ✅ Implementado (S3) 🧪 |
| Diretor de animação por prioridades (`director.ts`), sono por inatividade, ações de cuidado (alimentar/acariciar/brincar, 0 IA), decaimento preguiçoso de ânimo/energia, diário público `/api/pet/history` e conceitos `/api/concepts` | ✅ Implementado (S4) 🧪 |
| Regras evolutivas de personalidade e os seus efeitos | 🔜 Evolução posterior (Fase 4 do spec); S4 cobriu diretor e cuidado |
| Moderação comunitária completa, anti-spam, revisão/retirada | 🔜 Fase 6 / S7, portal pré-VPS |
| Implantação pública em servidor próprio, backups, monitorização | 🔜 Fase 7 — apenas com o produto terminado (portal pré-VPS) |

O documento autoritativo do projeto é
[`PROJECT_SPEC.md`](./PROJECT_SPEC.md) (v0.6); as decisões operacionais estão
em [`docs/implementation-decisions.md`](./docs/implementation-decisions.md) e o
plano de implementação por fases em
[`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md). As
auditorias validaram esta base e as suas constatações de endurecimento
conhecidas não são ocultadas.

## Executar o projeto em local

Requisitos: **Python 3.13** (gerido com [uv](https://docs.astral.sh/uv/)),
**Node.js 24 + pnpm** (apenas frontend) e **Docker** (PostgreSQL em
desenvolvimento).

### Arranque rápido

A forma mais simples de ver e usar a mascote no teu navegador (apenas local,
nada é exposto à Internet):

```bash
cp .env.example .env   # preenche os segredos locais (nunca os envies para o repo)
pnpm dev:local
```

Isto arranca o PostgreSQL (Docker), aplica migrações e a semente idempotente, e
põe em marcha:

- **App:** http://localhost:5173
- **API:** http://127.0.0.1:8001/health

Na página podes falar com a Meli a partir do composer, cuidar dela e, se iniciares
sessão, gerir as tuas conversas e a tua conta. Tudo o que é aprendido fica no
PostgreSQL: recarrega a página e a mascote continuará a lembrar-se (o histórico
de conversa visível é apenas da sessão). Para parar os serviços, prime
**Ctrl+C** no terminal do script: os dados conservam-se.

> A demo usa o provedor configurado no teu `.env`. Com `AI_PROVIDER=mock` as
> respostas saem do mock determinista (sem custo); com um provedor real, cada
> ensino/pergunta pode consumir a tua subscrição segundo a sua configuração.

### Arranque manual (dois terminais)

```bash
cp .env.example .env        # preenche os segredos locais:
openssl rand -hex 24        # palavra-passe do PostgreSQL (mesmo valor em POSTGRES_PASSWORD e DATABASE_URL)
openssl rand -hex 32        # DJANGO_SECRET_KEY

pnpm install                # dependências do frontend
uv --directory apps/api sync   # dependências de Python (cria apps/api/.venv)
docker compose up -d db     # PostgreSQL em 127.0.0.1:5433 (POSTGRES_PORT)
pnpm db:migrate             # migrações do Django
pnpm db:seed                # semeia a mascote provisória se não existir (idempotente)
```

Depois, em dois terminais (ambos apenas em loopback):

```bash
pnpm dev:api   # Django em http://127.0.0.1:8001
pnpm dev:web   # Vite em http://localhost:5173
```

Verificações rápidas:

```bash
curl http://127.0.0.1:8001/health
curl http://127.0.0.1:8001/api/pet
curl http://127.0.0.1:8001/api/schema/ -H 'Accept: application/json'   # OpenAPI
```

Notas:

- Se a porta `5433` estiver ocupada, altera `POSTGRES_PORT` **e** a porta dentro
  de `DATABASE_URL` em `.env` para que coincidam.
- As credenciais de IA vivem apenas no backend (`.env`), nunca no frontend.
  `.env.example` usa `AI_PROVIDER=mock` por omissão (sem custo, sem rede). Um
  provedor real (`opencode-go` / `openai-compatible`) está implementado
  **apenas para experimentação local**; o OpenCode Go não está autorizado para
  produção pública até resolver o P-03 (ver `docs/provider-verification.md`).
- O frontend fala com a API na mesma origem por omissão (`VITE_API_URL` vazio):
  em desenvolvimento o Vite redireciona `/api` e `/health` para
  `VITE_PROXY_TARGET` (`http://127.0.0.1:8001`), para que os cookies de
  sessão/CSRF (`SameSite=Lax`) funcionem a partir de `http://localhost:5173`.
  Ver `docs/architecture/web-visual.md`.

| Comando | O que faz |
|---|---|
| `pnpm dev:local` | Arranque local completo (BD, migrações, semente, API e web) |
| `pnpm dev:api` / `pnpm dev:web` | Executar Django / Vite em desenvolvimento |
| `pnpm test` | Testes do frontend (Vitest) + backend (pytest, BD de teste isolada) |
| `pnpm typecheck` | Verificação de tipos TypeScript do frontend |
| `pnpm build` | Build de produção do frontend |
| `pnpm db:migrate` / `pnpm db:seed` | Aplicar migrações / semear a mascote singleton |
| `pnpm api:check` | Verificação de sistema do Django |
| `pnpm api:schema` | Regenerar tipos TypeScript a partir do OpenAPI (requer Django em execução) |
| `uv --directory apps/api run ruff check .` | Lint do backend (também em CI) |

A CI executa as mesmas verificações no GitHub Actions
(`.github/workflows/ci.yml`): testes do backend contra PostgreSQL + ruff +
`pip-audit`, typecheck/testes/build do frontend, deriva do OpenAPI +
`schema.d.ts` e smoke test da imagem de API de produção.

A configuração de produção (`docker-compose.prod.yml`, imagem de API com
Gunicorn, imagem web com Caddy, `Caddyfile`) está preparada para um futuro
servidor próprio (Fase 7), mas **não há nada implantado ainda**. Antes de
arrancar a API fora de DEBUG, aplica migrações, cria a tabela de cache
partilhada de throttles e semeia a mascote (`manage.py migrate`,
`manage.py createcachetable`, `manage.py seed_pet`), e fornece as variáveis
SMTP/correio que `DEBUG=false` exige. A implantação real —domínio, segredos,
backups e verificação das condições do provedor— pertence ao portal pré-VPS da
Fase 7.

### Primeiro marco funcional verificado (demonstração local manual, 29-12-2026)

Sequência realizada a partir da interface, numa única máquina local:

1. Ensinar: «Os carros têm 4 rodas» → a mascote respondeu: «Aprendi algo
   novo! Vou guardá-lo na minha memória: carro».
2. Recarregar a página.
3. Perguntar: «Quantas rodas tem um carro?» → a mascote respondeu: «Um carro
   tem 4 rodas».

O que demonstra: o ciclo completo ensino → persistência no PostgreSQL →
recuperação após recarregar → resposta baseada no que foi ensinado, sem que a
resposta estivesse na sessão do navegador.

O que **não** demonstra (não confundir): não é uma beta pública, não é uma
demonstração multiusuário nem da «memória global» em produção, e não valida por
si só a matriz completa de idiomas com o provedor real.

Provedor/modelo desta demonstração (confirmado nos registos locais
`ai_invocations` e na configuração não secreta do ambiente, sem mostrar
credenciais): **OpenCode Go — `muse-ember-1.1`** para extração (22:00:51 UTC,
estado `ok`) e para geração da resposta (22:02:04 UTC, estado `ok`); custo
registado `unknown` (subscrição por allowance, não valor USD por chamada). O Go
mantém-se como provedor **experimental**, não autorizado a atender público até
resolver o P-03. O timeout efetivo nessa demo foi `AI_TIMEOUT_MS=30000` no `.env`
local (o defeito do repositório continua a ser 20000; ver
`docs/provider-verification.md` §5).

## Contribuir para o projeto

As contribuições para o *software e para a ideia* são bem-vindas. Como
colaborar (configuração, verificações, processo de revisão, rascunho de CLA)
está detalhado em [`CONTRIBUTING.pt.md`](./CONTRIBUTING.pt.md); como as
decisões são revistas e aceitas, em [`GOVERNANCE.md`](./GOVERNANCE.md); os
padrões comunitários, em [`CODE_OF_CONDUCT.pt.md`](./CODE_OF_CONDUCT.pt.md):

- **Código:** faz fork, cria um ramo a partir de `main`, mantém as alterações
  coerentes com [`PROJECT_SPEC.md`](./PROJECT_SPEC.md) e executa as verificações
  antes de um PR: `pnpm test`, `pnpm typecheck`, `pnpm build` e
  `pnpm api:check`.
- **Ideias e desenho:** abre uma issue ou discussão sobre personalidade,
  comportamento, aprendizagem, memória ou experiência, lembrando que as decisões
  da lista de pendências do spec (§17) não devem ser inventadas em silêncio.
- **Nunca** envies segredos, ficheiros `.env` reais, dumps de base de dados nem
  dados pessoais.
- Queres traduzir a documentação? Consulta
  [`docs/i18n/TRANSLATION_STATUS.md`](./docs/i18n/TRANSLATION_STATUS.md).

Ensinar conhecimento à mascote acontece dentro da aplicação; por favor, não
tentes «ensiná-la» editando código ou enviando dados para este repositório.

## Segurança e privacidade

- Os segredos existem apenas no ambiente do backend; `.env.example` contém
  apenas valores de exemplo seguros. O `.env` está ignorado pelo Git e nunca
  deve ser enviado.
- O projeto está desenhado para ser adequado ao público geral, incluindo
  menores: moderação e privacidade vêm antes da velocidade, e os conflitos
  resolvem-se a favor da moderação e da privacidade. A moderação completa chega
  com as fases comunitárias. Os endpoints de escrita existem para a demo local:
  **uso apenas local — não os exponhas a uma rede que não controlas até chegarem
  throttling, autenticação e moderação completa.**
- Esta fase não requer identidade pessoal para participar e os dados de usuário
  produzidos pela aplicação não serão publicados no GitHub.
- Informa problemas de segurança de forma responsável e privada — nunca abras
  uma issue pública com segredos ou detalhes de exploração. Consulta
  [`SECURITY.md`](./SECURITY.md) para o procedimento.

O trabalho de endurecimento conhecido é rastreado pelo projeto com honestidade
em vez de ser ocultado.

## Licença e termos de participação

LA MASCOTA DEL MUNDO segue um modelo **público e de código disponível
(source-available)**: o código é visível para que qualquer pessoa possa lê-lo,
estudá-lo e participar no projeto oficial, mas **não é open source** segundo a
definição da OSI e não se aplica nenhuma licença padrão de código aberto.
Reutilizar o software, implantar instâncias independentes, distribuir cópias ou
derivados, ou comercializá-lo requer autorização específica do titular do
projeto.

> **Ainda não foi publicada uma licença definitiva.** Os termos previstos estão
> redigidos provisoriamente em
> [`docs/legal/CODE_USE_TERMS.md`](./docs/legal/CODE_USE_TERMS.md) —pendentes de
> revisão legal profissional— e as futuras autorizações comerciais seriam
> concedidas caso a caso (ver
> [`docs/legal/COMMERCIAL_LICENSING_POLICY.md`](./docs/legal/COMMERCIAL_LICENSING_POLICY.md)).
> Até então, todos os direitos não concedidos expressamente ficam reservados.

Pretende-se que contribuir com código ou documentação ocorra ao abrigo de um
Acordo de Licença de Colaborador em que quem contribui conserva os seus direitos
de autor e concede ao projeto permissões amplas não exclusivas (rascunho:
[`docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md`](./docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md)).

Nada disto transfere direitos sobre a futura memória comunitária da mascote
—cujos princípios estão redigidos em
[`docs/legal/MEMORY_POLICY.md`](./docs/legal/MEMORY_POLICY.md)— e ninguém
possui a memória coletiva nem a personalidade da mascote. Ensinar a mascote a
partir da futura aplicação terá os seus próprios termos em rascunho
([`docs/legal/APP_CONTRIBUTION_TERMS.md`](./docs/legal/APP_CONTRIBUTION_TERMS.md))
e nunca requererá um CLA nem um Pull Request. Ver também *O GitHub guarda o
projeto, não a memória viva da mascote* mais acima.

Os documentos legais estão em inglês e essa versão é a autoritativa.

## Roteiro

Apenas passos já sustentados pela especificação
([`PROJECT_SPEC.md` §15](./PROJECT_SPEC.md)) e pela visão de produto v0.6
([`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md)):

1. **Fase 2 — Protótipo de memória:** o pipeline local de aprendizagem já
   existe e foi demonstrado de ponta a ponta (ensinar em espanhol → recarregar →
   perguntar, respondido a partir do PostgreSQL). Pendente dentro da Fase 2: a
   matriz completa de idiomas com provedor real (ensinar ES → perguntar EN após
   um reinício completo) e resolver o P-03 antes de qualquer uso público do
   OpenCode Go.
2. **Fase 3 — A mascote 3D:** implementada com Three.js vanilla e **Meli** (o
   único ativo rigado Pip V4, com boca que fala em modo de texto). O diretor de
   animação (S4) também está implementado.
3. **Fase 4 — Personalidade:** traços graduais e explicáveis e os seus efeitos;
   a preferência de iniciativa/curiosidade por usuário (S3) já está
   implementada. A evolução de personalidade para além da semente provisória
   continua pendente.
4. **Fase 5 — Primeira experiência viva:** conversação natural com um único
   composer, memória privada por usuário, curiosidade limitada, cuidados e
   diário já implementados (S2b–S4); falta a **voz autogerenciada** (STT/TTS
   local, áudio efémero, S5–S6), que começa em ES/EN. O desenvolvimento e os
   testes fazem-se no PC do promotor.
5. **Fase 6 — Comunidade:** as contas e conversas privadas já existem; faltam
   anti-spam, moderação completa (perguntas e transcrições de voz incluídas),
   fila de revisão/retirada e polimento da relação (S7).
6. **Fase 7 — Implantação (portal pré-VPS):** apenas quando o produto estiver
   terminado —segurança, backups e restauro, decisão de provedor,
   dimensionamento de voz em CPU-only, lançamento em servidor próprio com
   Caddy/HTTPS, de forma gradual.
7. **Fase 8 — Evolução apenas se houver procura:** processamento em segundo
   plano, pesquisa semântica ou cache, medidos por necessidades reais.

Ver [`docs/ROADMAP_PRODUCTO_VIVO.md`](./docs/ROADMAP_PRODUCTO_VIVO.md) para a
ordem segura de fases S0→S7 e o portal de aceitação de cada uma.

## Agradecimentos

Obrigado a todas as pessoas que ajudarão a construir esta única criatura para o
mundo inteiro —quem a ensinará, quem traduzirá a sua voz para novos idiomas,
quem desenhará e desenvolverá o seu corpo e o seu comportamento, e quem testará,
reverá e debaterá como deve aprender e crescer.

*Um mundo. Uma mascote. Toda uma vida de aprendizagem coletiva.*
