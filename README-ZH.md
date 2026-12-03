# Nayoshi

一套面向通用项目的轻量标准，以 Codex 和 Claude 的 AI Agent Skills 形式提供。Nayoshi
将项目结构、源码历史、数据版本和仓库健康检查拆分为职责明确的独立技能。

**v0.2.0 · Nayoshi**

> 生在744番地。

[English](README.md) · [日本語](README-JP.md)

---

## 技能

| 技能 | 用途 |
|---|---|
| `initialize-project` | 初始化或对齐标准项目结构、语言设定、可选 Python 环境、Git 和 DVC |
| `manage-data-version` | 为独立的 `data/` 和 `etc/` 单元初始化并操作 DVC |
| `manage-git-version` | 管理提交、分支、发布、标签和同步，同时避免把 DVC payload 纳入 Git |
| `inspect-repo` | 严格只读地审计结构、所有权、忽略规则、Git、DVC 和可选 Python 状态 |
| `manage-project-registry` | 登记目录 ID 和已安装版本 |
| `manage-stage-control` | 检查指定交接的状态 |
| `manage-project-structure` | 建立或修复完整的标准目录结构 |
| `setup-environment` | 使用 uv 建立或复现项目环境 |
| `prepare-handoff` | 生成交出 YAML |
| `accept-handoff` | 检阅 YAML 并在通过后写入接收 JSON |
| `link-folders` | 通过本地链接访问交出目录中已核准的文件 |
| `merge-folders` | 合并核准文件并写入日志 |

技能会同时安装到两个 Agent 目录：

```text
.codex/skills/
.claude/skills/
```

## 快速开始

运行要求：Node.js 18 或更高版本。只有对应项目流程需要时，才会使用 Git、DVC 和
`uv`。

在已经存在的目标项目目录中安装最新 Nayoshi 版本：

```bash
npx --yes github:MichaelChaoLi-cpu/AIR-Standard-Template#version/latest --target .
```

精确安装 `0.2.0`：

```bash
npx --yes github:MichaelChaoLi-cpu/AIR-Standard-Template#version/0.2.0 --target .
```

安装成功时，最后两行是：

```text
Installed version: 0.2.0
生在744番地。
```

安装器会：

- 将内置技能安装到 Codex 和 Claude 两个目录；
- 保留所有不属于 Nayoshi 的其他技能；
- 写入 `.codex/nayoshi-install.json`，记录精确版本和技能清单；
- 将本地技能目录和链接目录加入目标项目的 `.gitignore`；
- 创建或更新项目根目录的 `AGENTS.md` 和 `CLAUDE.md`；
- 不执行 stage、commit、push，不初始化 Git/DVC，也不创建项目标准目录。

Nayoshi 更新 `<!-- nayoshi:begin -->` 与 `<!-- nayoshi:end -->` 之间的规则。
团队自己的内容请写在标记外。两份文件都说明各个标准目录的用途。
`CLAUDE.md` 会引用 `AGENTS.md`，让两个 Agent 共用流程。

已有 Nayoshi 的项目可以先检查技能的本地修改，再升级到最新版本：

```bash
npx --yes github:MichaelChaoLi-cpu/AIR-Standard-Template#version/latest --target . --force
```

升级后，`0.1.1` 的接收记录可以直接用于 `link-folders`。如果是新项目，在 Codex 或 Claude 中运行：

```text
initialize-project
```

基础目录建好后，技能会依次解释并询问是否使用 Python、Git 和 DVC。每一步都可以跳过。
Git 和 DVC 都可以先在本地使用，需要协作时再连接共享位置。

## 目录交接

给每个工作目录登记一个稳定 ID，使用 4–8 位英文字母或数字，至少含一个字母。ID 保存在
`docs/nayoshi-project.json`。

1. 在 `TG01xT` 运行 `prepare-handoff` 并选定交付文件，生成
   `docs/handoffs/outgoing/<handoff>.yaml`。
2. 在 `TG01` 运行 `accept-handoff`，传入 `TG01xT` 的绝对路径和交接名。审查通过后，
   接收方才会写入 `docs/handoffs/incoming/<handoff>.json`。
3. 在 `TG01` 选择如何使用核准文件。
   - **链接** · 运行 `link-folders`，通过 `.nayoshi-links/<交出方ID>/<交接名>/` 访问原文件。
     `.nayoshi-links/addresses.json` 是接收方的地址总表，按交出方 ID 记录源目录地址、本地链接目录
     及核准文件清单。Git 会忽略链接和地址表。
   - **合并** · 运行 `merge-folders`，将核准文件复制进 `TG01`，跳过内容相同的文件，
     校验后生成 `docs/handoffs/merged/TG01xT-TG01-YYYYMMDD.md`。链接后也可再合并。

例如 `TG01` 分别接收并链接 `TG01xT` 和 `TG02` 的交接后，会生成以下结构：

```text
.nayoshi-links/
├── addresses.json
├── TG01xT/
│   └── dataset-review/data/processed/dataset.csv
└── TG02/
    └── weekly-report/docs/report.md
```

地址表里的源目录地址以接收方项目根目录为基准，链接目录以 `.nayoshi-links/` 为基准。
每个核准文件条目包含源路径、目标路径和 SHA-256 校验值，并保留已有的数据用途、内容量和字节数。

请把链接当作读取入口。通过链接编辑会修改交出方的原文件。使用链接前，可用
`manage-stage-control` 校验交接。如果交出目录移动或核准文件变化，应重新核对。

每个数据文件附一条简短的英文用途说明和内容量，例如数据行数与列数。交接工具计算实际字节数，
并把用途、内容量和字节数一并保存在接收记录中。

同名文件内容冲突或接收后内容有变化时，需要重新审查。交接技能通过 `uv` 运行 YAML 工具，
合并保留原目录及其历史。

### 用两个目录试跑交接

在新的测试工作区创建两个目录，并在两边安装同一版本。

```bash
mkdir TG01xT TG01
npx --yes github:MichaelChaoLi-cpu/AIR-Standard-Template#version/0.2.0 --target ./TG01xT
npx --yes github:MichaelChaoLi-cpu/AIR-Standard-Template#version/0.2.0 --target ./TG01
```

分别在 Codex 或 Claude 中打开两个目录并运行 `initialize-project`。用目录名作为各自
的 ID。初始化会建立完整的标准目录，第一次试跑可以跳过 Git 和 DVC。
把一份小 CSV 放进 `TG01xT/data/processed/`，按上面三步完成交接。接收方需要能访问
交出方的绝对路径。接收通过后会生成 JSON，链接成功后可从本地链接目录访问核准文件，
合并成功后会生成带日期的日志。

## 项目标准

初始化时会建好下图中的全部目录。交接记录随各步骤生成。

```text
TG01/
├── docs/                  # 英文工作文档
│   ├── nayoshi-project.json
│   └── handoffs/
│       ├── outgoing/      # *.yaml
│       ├── incoming/      # *.json
│       └── merged/        # TG01xT-TG01-YYYYMMDD.md
├── data/                  # 数据集和项目产物
│   ├── raw/
│   ├── processed/
│   ├── exp/       # 实验中间产物和运行记录
│   └── results/
├── rsc/                   # 源码和可复用资源
│   ├── preprocessing/ # 数据预处理脚本
│   ├── exp/           # 实验脚本
│   └── analyses/      # 分析和产物生成脚本
├── etc/                   # 项目配置和语言设置
│   └── project-settings.json
├── AGENTS.md               # 共享流程和目录用途
├── CLAUDE.md               # 引用共享流程并说明目录用途
├── .codex/skills/
└── .claude/skills/
```

Git 和 DVC 可分别选用。两者都未启用时，项目是普通文件夹，照常支持交接。

- Git · 管理 `docs/`、`rsc/` 和共享项目元数据。数据和配置内容默认保留在本地。
- DVC · 分别管理 `data/` 和 `etc/`。独立模式下，`data.dvc` 和 `etc.dvc` 保存在本地项目目录。
- Git + DVC · Git 同时追踪 DVC 指针和共享配置。

技能目录、`.venv/`、`.env` 和缓存保留在本地。凭据和私钥应存放在团队认可的秘密管理工具中。

## 持久化语言策略

首次初始化项目时，Agent 会用英文询问：

```text
Before we initialize the project, which language would you like to use for our conversation?
You may communicate with me in any language. All project working documents will be written in
English so the repository remains consistent for the team.
```

回答会在可行时转换为标准语言标签，并保存到本地的
`etc/project-settings.json`：

```json
{
  "schema_version": 1,
  "communication": {
    "language": "zh-CN"
  },
  "documentation": {
    "language": "en"
  }
}
```

后续会话直接复用已保存的交流语言，不再重复询问。用户可以用该语言与 Agent
交流，但目标项目的工作文档和 Git commit message 始终使用英文。三份本地化 README
属于 Nayoshi 软件包文档，不改变目标项目的英文文档规则。

## 可选 Python 环境

Nayoshi 不会把所有项目都变成 Python 项目。只有确实需要 Python 时才执行以下规则：

- 默认使用 `uv`；
- 新项目推荐 Python `3.12`；
- 将版本记录在 `.python-version`；
- 使用 `uv` 创建并同步 `.venv/`；
- 使用 `uv add`、`uv remove` 和 `uv sync` 管理依赖。

对于已有项目，项目已经记录的 Python 版本和包管理器优先。

## 安装器命令

```text
nayoshi --target <directory> [--force]
nayoshi --source <checkout> --target <directory> [--force]
nayoshi --help
nayoshi --version
```

| 参数 | 含义 |
|---|---|
| `--target <directory>` | 已存在的项目根目录；默认是当前目录 |
| `--source <checkout>` | 用于开发或测试的本地 Nayoshi checkout |
| `--force` | 替换 Nayoshi 内置技能并刷新它管理的规则段 |
| `--help` | 显示帮助 |
| `--version` | 输出安装器版本 |

安装器会拒绝相互嵌套的源和目标目录、受管理路径上的符号链接，以及不成对或重复的规则标记。
更新失败时会回滚。如果无法恢复原文件，安装器会报告备份位置。

## 开发

从本地 checkout 安装到另一个目标目录：

```bash
node bin/nayoshi.mjs --source . --target ../my-project
```

运行测试并检查 npm 打包内容：

```bash
npm test
npm run test:handoff
npm run pack:check
```

## 版本规则

Nayoshi 使用 `主版本号.次版本号.修订号`。

| 版本号 | 何时递增 |
|---|---|
| 主版本号 | 项目所有权模型或核心流程发生不兼容的重新设计 |
| 次版本号 | 新增、移除技能或加入向后兼容能力 |
| 修订号 | 修正现有技能、文档或安装器行为 |

`version/latest` 指向当前发布分支 `version/0.2.0`。

> 生在744番地。
