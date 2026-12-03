# Nayoshi

汎用プロジェクトのための小さな標準を、Codex と Claude 向けの AI Agent Skills
として提供します。Nayoshi は、プロジェクト構造、ソース履歴、データの版管理、
リポジトリの健全性確認を、責務の明確なスキルに分離します。

**v0.2.0 · Nayoshi**

> 744番地に生まれた。

[English](README.md) · [中文](README-ZH.md)

---

## スキル

| スキル | 目的 |
|---|---|
| `initialize-project` | 標準構造、言語設定、任意の Python 環境、Git、DVC を初期化または整合させる |
| `manage-data-version` | 独立した `data/` と `etc/` 単位の DVC を初期化・操作する |
| `manage-git-version` | DVC payload を Git に混在させず、commit、branch、release、tag、同期を管理する |
| `inspect-repo` | 構造、所有境界、ignore、Git、DVC、任意の Python 状態を完全な読み取り専用で監査する |
| `manage-project-registry` | フォルダー ID と導入済みバージョンを登録する |
| `manage-stage-control` | 指定した引き継ぎの進捗を確認する |
| `manage-project-structure` | 標準フォルダー構成を一式作成または修復する |
| `setup-environment` | uv でプロジェクトの Python 環境を構築・再現する |
| `prepare-handoff` | 引き渡し用の YAML を作成する |
| `accept-handoff` | YAML を確認し、合格した場合に受け入れ JSON を記録する |
| `link-folders` | 引き渡し元にある承認済みファイルをローカルリンクから参照する |
| `merge-folders` | 承認済みファイルを統合し、ログを記録する |

スキルは両方の Agent ディレクトリにインストールされます。

```text
.codex/skills/
.claude/skills/
```

## クイックスタート

要件：Node.js 18 以降。Git、DVC、`uv` は、対応するプロジェクト作業で必要な場合に
のみ使用されます。

既存の対象プロジェクトで、最新の Nayoshi をインストールします。

```bash
npx --yes github:MichaelChaoLi-cpu/AIR-Standard-Template#version/latest --target .
```

バージョン `0.2.0` を指定してインストールします。

```bash
npx --yes github:MichaelChaoLi-cpu/AIR-Standard-Template#version/0.2.0 --target .
```

正常に完了すると、最後に次の二行が表示されます。

```text
Installed version: 0.2.0
生在744番地。
```

インストーラーは次を行います。

- 同梱スキルを Codex と Claude の両方へインストールする。
- Nayoshi が所有しない名前のスキルをすべて保持する。
- 正確なバージョンとスキル一覧を `.codex/nayoshi-install.json` に記録する。
- スキルとリンクのローカルフォルダーを対象の `.gitignore` に追加する。
- プロジェクト直下の `AGENTS.md` と `CLAUDE.md` を作成または更新する。
- stage、commit、push、Git/DVC の初期化、プロジェクト構造の作成は行わない。

Nayoshi は `<!-- nayoshi:begin -->` と `<!-- nayoshi:end -->` の間を更新します。
チーム独自のルールはマーカーの外に記述してください。両方のファイルに各標準
フォルダーの用途を記載します。`CLAUDE.md` は共通の手順を `AGENTS.md` から読み込みます。

すでに Nayoshi を導入済みの場合は、スキルのローカル変更を確認してから最新版に更新します。

```bash
npx --yes github:MichaelChaoLi-cpu/AIR-Standard-Template#version/latest --target . --force
```

更新後は、`0.1.1` で作成した受け入れ記録を `link-folders` で利用できます。
新規プロジェクトでは、Codex または Claude で次のスキルを実行します。

```text
initialize-project
```

フォルダー構成を作成した後、Python、Git、DVC を一つずつ説明し、使うかどうかを尋ねます。
どの手順も省略できます。Git と DVC はローカルで始め、必要になった時点で共有先に接続できます。

## フォルダーの引き継ぎ

各作業フォルダーには、英字を 1 文字以上含む 4〜8 文字の英数字 ID を登録します。
ID は `docs/nayoshi-project.json` に保存されます。

1. `TG01xT` で `prepare-handoff` を実行し、引き渡すファイルを選びます。
   `docs/handoffs/outgoing/<handoff>.yaml` が作成されます。
2. `TG01` で `accept-handoff` を実行し、`TG01xT` の絶対パスと引き継ぎ名を指定します。
   確認に合格した場合のみ、`docs/handoffs/incoming/<handoff>.json` が作成されます。
3. `TG01` で承認済みファイルの利用方法を選びます。
   - **リンク** · `link-folders` を実行し、`.nayoshi-links/<source-id>/<handoff>/` から元の
     ファイルを参照します。受け入れ側の `.nayoshi-links/addresses.json` に、引き渡し元の ID ごとに
     元フォルダーのパス、リンク先のフォルダー、承認済みファイル一覧を記録します。
     リンクとアドレス一覧は Git の追跡対象外です。
   - **統合** · `merge-folders` を実行し、承認済みファイルを `TG01` にコピーします。
     同一内容のファイルはスキップし、検証後に
     `docs/handoffs/merged/TG01xT-TG01-YYYYMMDD.md` を作成します。リンク後の統合も可能です。

たとえば `TG01` が `TG01xT` と `TG02` からの引き継ぎを受け入れてリンクすると、
次の構成になります。

```text
.nayoshi-links/
├── addresses.json
├── TG01xT/
│   └── dataset-review/data/processed/dataset.csv
└── TG02/
    └── weekly-report/docs/report.md
```

アドレス一覧では、引き渡し元のパスは受け入れ側のプロジェクトルート、リンク先のフォルダーは
`.nayoshi-links/` を基準に記録します。承認済みファイルごとに、元と受け入れ先のパス、
SHA-256 チェックサム、記録済みのデータ用途、内容量、バイト数を保持します。

リンクは読み取り用として扱ってください。リンク経由で編集すると引き渡し元のファイルが
変更されます。利用前に `manage-stage-control` で確認し、引き渡し元が移動したり、
承認済みファイルが変更されたりした場合は再確認してください。

データファイルごとに、用途を英語で短く記し、行数と列数などで内容量を示します。
ツールが実際のバイト数を計算し、用途、内容量、バイト数を受け入れ記録に保存します。

同じパスに異なる内容がある場合や、受け入れ後に内容が変わった場合は再確認します。
YAML の処理には `uv` を使います。統合後も元のフォルダーと履歴は保持されます。

### 2 つのフォルダーで引き継ぎを試す

新しいテスト用の作業場所で 2 つのフォルダーを作り、同じバージョンを導入します。

```bash
mkdir TG01xT TG01
npx --yes github:MichaelChaoLi-cpu/AIR-Standard-Template#version/0.2.0 --target ./TG01xT
npx --yes github:MichaelChaoLi-cpu/AIR-Standard-Template#version/0.2.0 --target ./TG01
```

Codex または Claude で各フォルダーを開き、`initialize-project` を実行します。
フォルダー名を ID に使います。初期化時に標準フォルダーがすべて作成されます。
Git と DVC は省略できます。
`TG01xT/data/processed/` に小さな CSV を置き、上記の 3 ステップを実行します。
受け入れ側から元フォルダーの絶対パスにアクセスできる必要があります。受け入れが
成功すると JSON が作成されます。リンクが完了するとローカルフォルダーから承認済みファイルを
参照でき、統合が完了すると日付付きのログが作成されます。

## プロジェクト標準

初期化時に下図のすべてのフォルダーが作成されます。引き継ぎ記録は各手順で生成されます。

```text
TG01/
├── docs/                  # 英語の作業文書
│   ├── nayoshi-project.json
│   └── handoffs/
│       ├── outgoing/      # *.yaml
│       ├── incoming/      # *.json
│       └── merged/        # TG01xT-TG01-YYYYMMDD.md
├── data/                  # データセットと成果物
│   ├── raw/
│   ├── processed/
│   ├── exp/       # 実験の中間成果物と実行記録
│   └── results/
├── rsc/                   # ソースコードと再利用可能なリソース
│   ├── preprocessing/ # データ前処理用スクリプト
│   ├── exp/           # 実験用スクリプト
│   └── analyses/      # 分析と成果物作成用スクリプト
├── etc/                   # プロジェクト設定と言語設定
│   └── project-settings.json
├── AGENTS.md               # 共通手順とフォルダーの用途
├── CLAUDE.md               # 共通手順の参照とフォルダーの用途
├── .codex/skills/
└── .claude/skills/
```

Git と DVC は個別に選択できます。どちらも有効にしていない通常のフォルダーでも、同じ手順で引き継げます。

- Git · `docs/`、`rsc/`、共有メタデータを管理します。データと設定の内容は既定でローカルに保持します。
- DVC · `data/` と `etc/` を個別に管理します。単独使用時は `data.dvc` と `etc.dvc` をプロジェクトフォルダーに保持します。
- Git + DVC · DVC のポインターと共有設定も Git で管理します。

スキルディレクトリ、`.venv/`、`.env`、キャッシュはローカルに保持します。認証情報と秘密鍵は承認済みのシークレットストアに保存します。

## 永続化される言語ポリシー

プロジェクトの初回初期化時、Agent は英語で次の質問をします。

```text
Before we initialize the project, which language would you like to use for our conversation?
You may communicate with me in any language. All project working documents will be written in
English so the repository remains consistent for the team.
```

回答は可能な場合に標準言語タグへ正規化され、ローカルの
`etc/project-settings.json` に保存されます。

```json
{
  "schema_version": 1,
  "communication": {
    "language": "ja"
  },
  "documentation": {
    "language": "en"
  }
}
```

以後のセッションは保存済みの会話言語を再利用し、再質問しません。ユーザーはその
言語で Agent と会話できますが、対象プロジェクトの作業文書と Git commit message
は常に英語です。この多言語 README は Nayoshi パッケージの説明文書であり、対象
プロジェクトの英語文書ルールを変更しません。

## 任意の Python 環境

Nayoshi はすべてのプロジェクトを Python プロジェクトにはしません。Python が実際
に必要な場合のみ、次の規則を適用します。

- 既定で `uv` を使用する。
- 新規プロジェクトには Python `3.12` を推奨する。
- バージョンを `.python-version` に記録する。
- `uv` で `.venv/` を作成・同期する。
- `uv add`、`uv remove`、`uv sync` で依存関係を管理する。

既存プロジェクトでは、記録済みの Python バージョンとパッケージ管理ツールを優先
します。

## インストーラー CLI

```text
nayoshi --target <directory> [--force]
nayoshi --source <checkout> --target <directory> [--force]
nayoshi --help
nayoshi --version
```

| オプション | 意味 |
|---|---|
| `--target <directory>` | 既存のプロジェクトルート。既定値は現在のディレクトリ |
| `--source <checkout>` | 開発・テスト用のローカル Nayoshi checkout |
| `--force` | Nayoshi の同梱スキルを置き換え、管理対象のルールを更新する |
| `--help` | ヘルプを表示する |
| `--version` | インストーラーのバージョンを表示する |

インストーラーは、入れ子になったソースと対象フォルダー、管理対象パスのシンボリック
リンク、不完全または重複したルールマーカーを拒否します。更新に失敗した場合は
変更を取り消し、元のファイルを復元できない場合はバックアップの場所を表示します。

## 開発

ローカル checkout から別の対象ディレクトリへインストールします。

```bash
node bin/nayoshi.mjs --source . --target ../my-project
```

テストと npm パッケージ内容の確認：

```bash
npm test
npm run test:handoff
npm run pack:check
```

## バージョニング

Nayoshi は `MAJOR.MINOR.PATCH` を使用します。

| 区分 | 更新する場合 |
|---|---|
| `MAJOR` | プロジェクト所有モデルまたは中核ワークフローを非互換に再設計した場合 |
| `MINOR` | スキルを追加・削除した場合、または後方互換の機能を追加した場合 |
| `PATCH` | 既存スキル、文書、インストーラーの動作を修正した場合 |

`version/latest` は現在のリリースブランチ `version/0.2.0` を指します。

> 744番地に生まれた。
