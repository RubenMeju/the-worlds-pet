# 為 LA MASCOTA DEL MUNDO 貢獻

**閱讀語言：**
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

> **主要語言：西班牙文。** 本文件是正式版本；若任何譯本有所差異，以本版本為準。

感謝你幫助建構這隻由全世界共享的唯一寵物。

有兩種彼此獨立的參與方式——請不要將它們混為一談：

- **教導寵物**發生在*應用程式內部*，而不是 GitHub。不需要 GitHub 帳號或 Pull Request。本機原型已經可以對話、教學與照護；公開教學仍有待節流、驗證與完整審核。
- **改善專案**（程式碼、文件、想法）在 GitHub 上進行。本指南僅涵蓋這個途徑。

## 開始之前

1. 閱讀 [`PROJECT_SPEC.md`](./PROJECT_SPEC.md)（v0.6）——它是奠基文件。其原則（§3）、已商定的技術（§4）與開發規則（§18）不得單方面變更；待決問題列於 §17，不應在未經討論的情況下自行臆造。
2. 閱讀 [`docs/implementation-decisions.md`](./docs/implementation-decisions.md) 了解操作決策（版本、工具鏈、結構）。
3. 在 [`README.md`](./README.zh-Hant.md) 的表格中誠實查閱目前狀態：S0–S4 階段（帳號、自然對話、私人記憶、好奇心、照護、動畫總監）已在本機實作並測試；自主管理的語音（S5–S6）、完整審核與部署仍待完成。

## 本機設定

需求：透過 [uv](https://docs.astral.sh/uv/) 使用 **Python 3.13**、**Node.js 24 + pnpm** 與 **Docker**（開發用 PostgreSQL）。

快速啟動（啟動資料庫、遷移、初始資料、API 與 Web）：

```bash
cp .env.example .env        # 填入 POSTGRES_PASSWORD、DJANGO_SECRET_KEY 與 DATABASE_URL
pnpm install
uv --directory apps/api sync
pnpm dev:local
```

或手動啟動：

```bash
openssl rand -hex 24        # 本機 PostgreSQL 密碼（兩個變數中需填入相同值）
openssl rand -hex 32        # DJANGO_SECRET_KEY
pnpm db:migrate
pnpm db:seed                # 建立 provisional 寵物初始資料（冪等）
pnpm dev:api                # 終端 1：Django 於 127.0.0.1:8001
pnpm dev:web                # 終端 2：Vite 於 localhost:5173
```

注意事項：

- AI 憑證只存在於後端的 `.env`，絕不會放在前端。`AI_PROVIDER=mock` 是預設值（確定性、無網路、無成本）。真正的供應商僅供本機實驗（P-03）。
- 若連接埠 `5433` 已被占用，請同時變更 `POSTGRES_PORT` 與 `DATABASE_URL` 中的連接埠。

## 進行變更

1. 建立儲存庫的 fork，並從 `main` 建立主題分支。
2. 讓變更與鄰近程式碼及規格保持一致：
   - 後端：模型/服務（領域）與 DRF 檢視分離；後端是記憶的唯一寫入者；AI 層（`apps/api/worldpet/ai.py`）絕不得存取資料庫或指派持久身分。
   - 前端：狀態從後端流向 `PetViewport` 的 props；渲染層必須保持與領域邏輯獨立。
   - 一律以**其固定身分（`id = 1`）定址寵物**——絕不使用「第一隻寵物」（依設計，`first()`/`LIMIT 1` 是被禁止的）。
3. 為行為變更新增或更新測試。
4. 在開啟 pull request 之前執行檢查：

   ```bash
   pnpm test          # Vitest（前端）+ pytest（後端，隔離的測試資料庫）
   pnpm typecheck     # TypeScript
   pnpm build         # 前端正式建置
   pnpm api:check     # Django 系統檢查
   ```

5. 以清楚的*做了什麼*與*為什麼*說明開啟 pull request。維護者會進行審查；未經審查不會合併任何內容。

## 貢獻者授權協議

程式碼與文件貢獻預計會在專案的《貢獻者授權協議》下進行：你保留著作權，並授予專案使用、修改、納入、維護與商業化利用已接受貢獻所需的許可。目前的文本是**概念草案**，尚待專業法律審查：[`docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md`](./docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md)。

在最終 CLA 文本與接受機制發布之前，貢獻由維護者逐案處理——請不要將草案視為已簽署，也不要提交你並不擁有權利的作品。

## 想法、錯誤與討論

就錯誤、提案以及關於行為、性格、學習、記憶、架構或演變的問題開啟 issue。你在 issue 中分享的一般想法不會成為任何人的專有財產，也不構成專案必須實作的義務。

## 嚴格規則

- **絕不**提交密鑰、真實的 `.env`、資料庫傾印/備份或個人資料。`.env.example` 僅包含安全的範例值。
- 不要將專案呈現為 OSI 開源，也不要在[程式碼使用條款](./docs/legal/CODE_USE_TERMS.md)之外再利用其程式碼。
- 不要聲稱規格中待決的決策（列於 `PROJECT_SPEC.md` §17）已在程式碼、文件或註解中解決。
- 遵守[行為準則](./CODE_OF_CONDUCT.zh-Hant.md)；透過 [`SECURITY.md`](./SECURITY.md) 回報安全性問題，絕不在公開 issue 中回報。
- 若你翻譯文件，請遵循 [`docs/i18n/TRANSLATION_STATUS.md`](./docs/i18n/TRANSLATION_STATUS.md)，並保持內部連結與指令不變。

## 治理

決策如何審查與接受載於 [`GOVERNANCE.md`](./GOVERNANCE.md)（單一維護者的過渡模式）。
