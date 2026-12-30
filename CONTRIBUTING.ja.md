# LA MASCOTA DEL MUNDO への貢献

**読む:**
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

> **主言語：スペイン語。** これは正典版であり、いずれかの翻訳に相違がある
> 場合は本版が優先されます。

世界中で共有される唯一のペットを築く手助けをしてくださり、ありがとう
ございます。

参加には二つの独立した方法があります——混ぜないでください：

- **ペットに教えること**は*アプリケーション内で*行われ、GitHub ではありません。
  GitHub アカウントも Pull Request も必要ありません。ローカルなプロトタイプは
  すでに会話、教育、お世話を可能にしています；公開での教育はスロットリング、
  認証、完全なモデレーションを待っています。
- **プロジェクトを改善すること**（コード、ドキュメント、アイデア）はここ
  GitHub で行われます。このガイドはその経路のみを扱います。

## 始める前に

1. [`PROJECT_SPEC.md`](./PROJECT_SPEC.md)（v0.6）を読んでください——これは
   基礎文書です。その原則（§3）、合意された技術（§4）、開発ルール（§18）は
   一方的に変更されません；未解決の質問は §17 にあり、黙って発明してはなり
   ません。
2. 運用上の決定（バージョン、ツール、構成）については
   [`docs/implementation-decisions.md`](./docs/implementation-decisions.md) を
   読んでください。
3. 現在の状況を正直に確認してください：
   [`README.ja.md`](./README.ja.md) の表では、フェーズ S0–S4（アカウント、
   自然な会話、プライベート記憶、好奇心、お世話、アニメーションディレク
   ター）はローカルで実装・検証済みです；自己ホスト型音声（S5–S6）、完全な
   モデレーション、デプロイは引き続き未対応です。

## ローカル設定

要件：**Python 3.13**（[uv](https://docs.astral.sh/uv/) 経由）、
**Node.js 24 + pnpm**、**Docker**（開発用 PostgreSQL）。

クイックスタート（データベース、マイグレーション、シード、API、Web を起動）：

```bash
cp .env.example .env        # POSTGRES_PASSWORD、DJANGO_SECRET_KEY、DATABASE_URL を記入
pnpm install
uv --directory apps/api sync
pnpm dev:local
```

または手動起動：

```bash
openssl rand -hex 24        # ローカル PostgreSQL パスワード（両方の変数で同じ値）
openssl rand -hex 32        # DJANGO_SECRET_KEY
pnpm db:migrate
pnpm db:seed                # 暫定ペットをシード（冪等）
pnpm dev:api                # ターミナル1：127.0.0.1:8001 の Django
pnpm dev:web                # ターミナル2：localhost:5173 の Vite
```

注記：

- AI の認証情報はバックエンドの `.env` にのみ存在し、フロントエンドには
  決して置かれません。`AI_PROVIDER=mock` がデフォルト値です（決定論的、ネット
  ワークなし、コストなし）。実際のプロバイダーはローカル実験専用です（P-03）。
- ポート `5433` が使用中の場合、`POSTGRES_PORT` と `DATABASE_URL` のポートを
  同時に変更してください。

## 変更を行う

1. リポジトリをフォークし、`main` からテーマ別のブランチを作成します。
2. 変更を近隣のコードと仕様に整合させます：
   - バックエンド：モデル/サービス（ドメイン）を DRF ビューから分離；
     バックエンドは記憶の唯一の書き手；AI レイヤー
     （`apps/api/worldpet/ai.py`）はデータベースにアクセスしたり、永続的な
     識別子を割り当てたりしてはなりません。
   - フロントエンド：状態はバックエンドから `PetViewport` の props に流れます；
     描画レイヤーはドメインロジックから独立したままでなければなりません。
   - ペットは**常に固定の識別子（`id = 1`）で**参照されます——決して「最初の
     ペット」ではありません（`first()`/`LIMIT 1` は設計上禁止されています）。
3. 振る舞いの変更にはテストを追加または更新します。
4. pull request を開く前にチェックを実行します：

   ```bash
   pnpm test          # Vitest（フロントエンド）+ pytest（バックエンド、隔離されたテストDB）
   pnpm typecheck     # TypeScript
   pnpm build         # フロントエンドの本番ビルド
   pnpm api:check     # Django システムチェック
   ```

5. *何を*、*なぜ*を明確に説明する説明文付きで pull request を開きます。
   メンテナーがレビューします；レビューなしでマージされるものはありません。

## 貢献者ライセンス契約

コードとドキュメントへの貢献は、プロジェクトの貢献者ライセンス契約の下で
行われることを意図しています：あなたは著作権を保持し、受け入れられた貢献を
使用、変更、組み込み、維持、商業的に活用するために必要な許可をプロジェクト
に付与します。現在のテキストは専門的な法的レビュー待ちの**概念草案**です：
[`docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md`](./docs/legal/CONTRIBUTOR_LICENSE_AGREEMENT.md)。

CLA の最終テキストと受け入れメカニズムが公開されるまで、貢献はメンテナーに
よってケースバイケースで扱われます——草案を署名済みとみなさず、権利を所有
していない作業を提出しないでください。

## アイデア、バグ、議論

バグ、提案、振る舞い、人格、学習、記憶、アーキテクチャ、進化に関する質問に
ついて issue を開いてください。issue で共有された一般的なアイデアは誰かの
独占的財産になることも、プロジェクトがそれを実装する義務を負うこともあり
ません。

## 厳格なルール

- シークレット、実際の `.env`、データベースのダンプ/バックアップ、個人データ
  を**絶対に**アップロードしないでください。`.env.example` には安全なサンプル値
  だけが含まれています。
- プロジェクトを OSI オープンソースとして提示したり、そのコードを
  [コード利用条件](./docs/legal/CODE_USE_TERMS.md)を超えて再利用したりしないで
  ください。
- 仕様の未決事項（`PROJECT_SPEC.md` §17 のリスト）がコード、ドキュメント、
  コメントで解決されたと主張しないでください。
- [行動規範](./CODE_OF_CONDUCT.ja.md)に従ってください；セキュリティ問題は
  [`SECURITY.md`](./SECURITY.md) を通じて報告し、公開 issue では決して報告し
  ないでください。
- ドキュメントを翻訳する場合は、
  [`docs/i18n/TRANSLATION_STATUS.md`](./docs/i18n/TRANSLATION_STATUS.md) に従い、
  内部リンクとコマンドをそのまま保ってください。

## ガバナンス

決定のレビューと受け入れ方法は
[`GOVERNANCE.md`](./GOVERNANCE.md) に記述されています（暫定的な単一メンテナー
モデル）。
