# Nayoshi

A compact, general-purpose project standard delivered as AI agent skills for Codex and Claude.
Nayoshi keeps project structure, source history, data versions, and repository health checks
separate and explicit.

**v0.2.0 · Nayoshi**

> Born at No. 744.

[中文](README-ZH.md) · [日本語](README-JP.md)

---

## Skills

| Skill | Purpose |
|---|---|
| `initialize-project` | Initialize or align the standard project structure, language settings, optional Python environment, Git, and DVC |
| `manage-data-version` | Initialize and operate DVC for the separate `data/` and `etc/` units |
| `manage-git-version` | Manage commits, branches, releases, tags, and synchronization without absorbing DVC payloads |
| `inspect-repo` | Perform a strictly read-only audit of structure, ownership, ignores, Git, DVC, and optional Python state |
| `manage-project-registry` | Register the folder ID and record the installed release |
| `manage-stage-control` | Check the stage of a specific handoff |
| `manage-project-structure` | Create or repair the full standard directory layout |
| `setup-environment` | Set up or reproduce a project-local uv environment |
| `prepare-handoff` | Write an outgoing YAML manifest |
| `accept-handoff` | Review the manifest and record acceptance in JSON |
| `link-folders` | Access the accepted files in the sender's folder via local links |
| `merge-folders` | Merge the accepted files and write the dated log |

The skills are installed for both agents:

```text
.codex/skills/
.claude/skills/
```

## Quick Start

Requirements: Node.js 18 or newer. Git, DVC, and `uv` are used only when the corresponding
project workflow needs them.

From an existing target project directory, install the latest Nayoshi release:

```bash
npx --yes github:MichaelChaoLi-cpu/AIR-Standard-Template#version/latest --target .
```

Install version `0.2.0` exactly:

```bash
npx --yes github:MichaelChaoLi-cpu/AIR-Standard-Template#version/0.2.0 --target .
```

A successful installation ends with:

```text
Installed version: 0.2.0
生在744番地。
```

The installer:

- installs the bundled skills into both agent directories;
- preserves all skills whose names are not owned by Nayoshi;
- writes `.codex/nayoshi-install.json` with the exact installed version and inventory;
- adds the local skill and link directories to the target `.gitignore`;
- creates or updates project-level `AGENTS.md` and `CLAUDE.md`;
- never stages, commits, pushes, initializes Git/DVC, or creates the project structure.

Nayoshi updates its rules between `<!-- nayoshi:begin -->` and
`<!-- nayoshi:end -->`. Keep team rules outside those markers. Both files describe
the purpose of each standard folder. `CLAUDE.md` imports `AGENTS.md` for the shared workflow.

To upgrade an existing installation to the latest release, review local skill edits
and run:

```bash
npx --yes github:MichaelChaoLi-cpu/AIR-Standard-Template#version/latest --target . --force
```

An existing `0.1.1` acceptance receipt can be used with `link-folders` after the
upgrade. For a new project, invoke this skill in Codex or Claude:

```text
initialize-project
```

After setting up the folder, the skill explains Python, Git, and DVC one at a time.
You can skip any of them. Git and DVC can start locally and connect to shared
storage later.

## Folder Handoffs

Register each working folder with a stable ID of 4–8 ASCII letters or digits, including
at least one letter. The ID lives in `docs/nayoshi-project.json`.

1. In `TG01xT`, run `prepare-handoff` and select the files to transfer. It writes
   `docs/handoffs/outgoing/<handoff>.yaml`.
2. In `TG01`, run `accept-handoff` with the absolute path to `TG01xT` and the handoff name.
   A passing review allows the skill to write `docs/handoffs/incoming/<handoff>.json`.
3. In `TG01`, choose how to use the approved files.
   - **Link** with `link-folders` to access them in place under
     `.nayoshi-links/<source-id>/<handoff>/`. One address document,
     `.nayoshi-links/addresses.json`, groups the source paths, link directories,
     and approved file lists by sender ID. Git ignores the links and address document.
   - **Merge** with `merge-folders` to copy them into `TG01`. It skips identical
     files, verifies the result, and writes
     `docs/handoffs/merged/TG01xT-TG01-YYYYMMDD.md`. You can merge later after linking.

For example, if `TG01` accepts handoffs from both `TG01xT` and `TG02`, linking
them creates this layout in `TG01`:

```text
.nayoshi-links/
├── addresses.json
├── TG01xT/
│   └── dataset-review/data/processed/dataset.csv
└── TG02/
    └── weekly-report/docs/report.md
```

In the address document, source folder paths are relative to the recipient project.
Link directory paths are relative to `.nayoshi-links/`. Each approved file entry
records its source and destination paths, SHA-256 checksum, and any supplied data
description, content quantity, and byte count.

Use linked files for reading. Editing a linked file edits the sender's original.
Check the handoff with `manage-stage-control` before relying on links. If the
sender moves the folder or changes an approved file, review it before further use.

For each data file, include a short English description and a content quantity, such
as the number of rows and columns. The handoff tool calculates the exact byte size
and retains the three fields in the acceptance record.

A conflicting file or a change after acceptance requires another review. These
skills use `uv` to run the YAML helper. The directory merge preserves the source
folder and its history.

### Try a handoff with two folders

In a fresh test workspace, create both folders and install the same release in each.

```bash
mkdir TG01xT TG01
npx --yes github:MichaelChaoLi-cpu/AIR-Standard-Template#version/0.2.0 --target ./TG01xT
npx --yes github:MichaelChaoLi-cpu/AIR-Standard-Template#version/0.2.0 --target ./TG01
```

Open each folder in Codex or Claude and invoke `initialize-project`. Use the directory
names as their folder IDs. Initialization creates the full standard layout. Git and DVC can stay disabled.
Put a small CSV in `TG01xT/data/processed/`, then follow the three steps above. The
recipient must have access to the sender’s absolute path. Successful acceptance creates
the JSON. A successful link creates a local directory with the approved files
accessible through it, and a successful merge creates the dated log.

## Project Standard

Initialization creates the directories shown below for every project. The handoff records
appear as each step runs.

```text
TG01/
├── docs/                  # English working documents
│   ├── nayoshi-project.json
│   └── handoffs/
│       ├── outgoing/      # *.yaml
│       ├── incoming/      # *.json
│       └── merged/        # TG01xT-TG01-YYYYMMDD.md
├── data/                  # Datasets and generated outputs
│   ├── raw/
│   ├── processed/
│   ├── exp/       # Intermediate outputs and run records
│   └── results/
├── rsc/                   # Source code and reusable resources
│   ├── preprocessing/ # Data preparation scripts
│   ├── exp/           # Experiment scripts
│   └── analyses/      # Analysis and output generation scripts
├── etc/                   # Configuration and language settings
│   └── project-settings.json
├── AGENTS.md               # Shared workflow and folder purposes
├── CLAUDE.md               # Shared workflow import and folder purposes
├── .codex/skills/
└── .claude/skills/
```

Git and DVC are independent, optional choices. With neither enabled, the project is a plain folder and supports the same handoff workflow.

- Git · Track `docs/`, `rsc/`, and shared project metadata. Keep data and configuration payloads local by default.
- DVC · Track `data/` and `etc/` separately. Standalone mode stores `data.dvc` and `etc.dvc` in the project folder.
- Git + DVC · Git also tracks the DVC pointers and shared DVC configuration.

Skill directories, `.venv/`, `.env`, and caches are local. Keep credentials and private keys in an approved secret store.

## Persistent Language Policy

On the first project initialization, the agent asks this question in English:

```text
Before we initialize the project, which language would you like to use for our conversation?
You may communicate with me in any language. All project working documents will be written in
English so the repository remains consistent for the team.
```

The answer is normalized when practical and stored locally in
`etc/project-settings.json`:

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

Later sessions reuse the persisted conversation language without asking again. Users may talk to
the agent in that language, while target-project working documents and commit messages remain in
English. These localized Nayoshi READMEs are package documentation and do not change that target
project rule.

## Optional Python Environment

Nayoshi does not turn every project into a Python project. When Python is actually required:

- use `uv` by default;
- recommend Python `3.12` for new projects;
- record the version in `.python-version`;
- create and synchronize `.venv/` with `uv`;
- manage dependencies with `uv add`, `uv remove`, and `uv sync`.

An established project's recorded Python version and package manager take precedence.

## Installer CLI

```text
nayoshi --target <directory> [--force]
nayoshi --source <checkout> --target <directory> [--force]
nayoshi --help
nayoshi --version
```

| Option | Meaning |
|---|---|
| `--target <directory>` | Existing project root; defaults to the current directory |
| `--source <checkout>` | Existing local Nayoshi checkout for development or testing |
| `--force` | Replace Nayoshi's bundled skills and refresh its managed rules |
| `--help` | Show command help |
| `--version` | Print the installer version |

The installer rejects nested source and target paths, symlinks at managed paths, and
malformed or duplicate rule markers. It rolls back failed updates and reports the backup
location if it cannot restore the previous files.

## Development

Run the installer from a local checkout into a separate target directory:

```bash
node bin/nayoshi.mjs --source . --target ../my-project
```

Run tests and inspect the npm package payload:

```bash
npm test
npm run test:handoff
npm run pack:check
```

## Versioning

Nayoshi uses `MAJOR.MINOR.PATCH` versioning.

| Segment | Increment when |
|---|---|
| `MAJOR` | The project ownership model or core workflow is redesigned incompatibly |
| `MINOR` | Skills or backward-compatible capabilities are added or removed |
| `PATCH` | Existing skills, documentation, or installer behavior is corrected |

`version/latest` points to the current release, `version/0.2.0`.

> Born at No. 744.
