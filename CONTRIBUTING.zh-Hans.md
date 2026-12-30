# 为 LA MASCOTA DEL MUNDO 做贡献

**阅读语言：**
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

> **主要语言：西班牙语。** 本文件是权威版本；如任何译文存在差异，以本版本为准。

感谢帮助构建这只全世界共享的唯一宠物。

有两种相互独立的参与方式——请不要混淆：

- **教宠物**发生在*应用内部*，而不是 GitHub。它不需要 GitHub 账户或 Pull Request。本地原型已经允许交谈、教学和照料；公开教学仍需等待限流、身份验证和完整审核。
- **改进项目**（代码、文档、想法）在 GitHub 上进行。本指南仅涵盖这一途径。

## 开始之前

1. 阅读 [`PROJECT_SPEC.md`](./PROJECT_SPEC.md)（v0.6）——这是基础文档。其原则（§3）、约定的技术（§4）和开发规则（§18）不会单方面更改；待定问题在 §17，不应在沉默中自行发明。
2. 阅读 [`docs/implementation-decisions.md`](./docs/implementation-decisions.md) 了解运维决策（版本、工具链、结构）。
3. 在 [`README.zh-Hans.md`](./README.zh-Hans.md) 的表格中诚实查看当前状态：S0–S4 阶段（账户、自然对话、私密记忆、求知欲、照料、动画导演）已在本地实现并测试；自管理语音（S5–S6）、完整审核和部署仍待完成。

## 本地配置

依赖：通过 [uv](https://docs.astral.sh/uv/) 管理的 **Python 3.13**、**Node.js 24 + pnpm** 以及 **Docker**（开发环境的 PostgreSQL）。

快速启动（启动数据库、迁移、种子、API 和 Web）：

```bash
cp .env.example .env        # 填写 POSTGRES_PASSWORD、DJANGO_SECRET_KEY 和 DATABASE_URL
pnpm install
uv --directory apps/api sync
pnpm dev:local
```

或者手动启动：

```bash
openssl rand -hex 24        # 本地 PostgreSQL 密码（两个变量使用相同的值）
openssl rand -hex 32        # DJANGO_SECRET_KEY
pnpm db:migrate
pnpm db:seed                # 写入临时宠物种子（幂等）
pnpm dev:api                # 终端 1：Django 位于 127.0.0.1:8001
pnpm dev:web                # 终端 2：Vite 位于 localhost:5173
```

说明：

- AI 凭证只存在于后端的 `.env` 中，绝不在前端。`AI_PROVIDER=mock` 是默认值（确定性、无网络、无成本）。真实提供商仅用于本地实验（P-03）。
- 如果端口 `5433` 被占用，请同时修改 `POSTGRES_PORT` 和 `DATABASE_URL` 中的端口。

## 进行更改

1. fork 仓库并从 `main` 创建主题分支。
2. 使改动与附近代码和规范保持一致：
   - 后端：模型/服务（领域）与 DRF 视图分离；后端是记忆的唯一写入者；AI 层（`apps/api/worldpet/ai.py`）绝不应访问数据库或分配持久身份。
   - 前端：状态从后端流向 `PetViewport` 的 props；渲染层必须继续独立于领域逻辑。
   - 宠物**始终通过其固定身份（`id = 1`）**寻址——绝不使用“第一只宠物”（按设计禁止 `first()`/`LIMIT 1`）。
3. 为行为变更添加或更新测试。
4. 在开启 pull request 前运行检查：

   ```bash
   pnpm test          # Vitest（前端）+ pytest（后端，隔离的测试数据库）
   pnpm typecheck     # TypeScript
   pnpm build         # 前端生产构建
   pnpm api:check     # Django 系统检查
   ```

5. 开启 pull request，并清楚描述*什么*以及*为什么*。维护者会进行审查；未经审查不会合并任何内容。

## 贡献者许可协议

贡献代码和文档预计将在项目的《贡献者许可协议》下进行：你保留自己的著作权，并向项目授予使用、修改、纳入、维护和商业化利用已接受贡献所需的许可。当前文本是**概念草案**，尚待专业法律审查：[`docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md`](./docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md)。

在最终 CLA 文本和接受机制发布之前，贡献由维护者逐案处理——不要把草案当作已签署文件，也不要提交你并不拥有权利的工作。

## 想法、错误与讨论

如遇错误、建议以及关于行为、性格、学习、记忆、架构或演化的问题，请开启 issue。你在 issue 中分享的一般性想法不会成为任何人的专有财产，也不构成项目必须实施的义务。

## 坚定规则

- **绝不**提交密钥、真实的 `.env`、数据库转储/备份或个人数据。`.env.example` 仅包含安全的示例值。
- 不要将项目呈现为 OSI 开源软件，也不要超出[代码使用条款](./docs/legal/CODE_USE_TERMS.md)复用其代码。
- 不要声称规范的任何待定决策（列表见 `PROJECT_SPEC.md` §17）已在代码、文档或注释中得到解决。
- 遵守[行为准则](./CODE_OF_CONDUCT.zh-Hans.md)；通过 [`SECURITY.md`](./SECURITY.md) 报告安全问题，绝不要在公开 issue 中报告。
- 如果你翻译文档，请遵循 [`docs/i18n/TRANSLATION_STATUS.md`](./docs/i18n/TRANSLATION_STATUS.md)，并保持内部链接和命令不变。

## 治理

决策的审查和接受方式见 [`GOVERNANCE.md`](./GOVERNANCE.md)（单一维护者的临时模式）。
