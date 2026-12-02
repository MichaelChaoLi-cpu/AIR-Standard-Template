---
name: initialize-project
description: Initialize or align a Nayoshi working folder with the standard docs/data/rsc/etc layout and a stable folder ID. Enable optional Git, DVC, or uv-based Python setup as requested.
---

# Initialize Project

Initialize the target project without overwriting existing work. This skill coordinates the
standard layout and folder ID. Git, DVC, and the Python environment are independent, optional
setup choices. A plain folder supports initialization, inspection, and handoffs.

## Persistent language gate

The only inspection allowed before establishing the conversation language is checking:

```text
etc/project-settings.json
```

When that file contains a valid `communication.language`, use it immediately and do not ask again.
Also require `documentation.language` to be `en`.

When no valid persisted language exists, ask this question in English and wait for the answer:

```text
Before we initialize the project, which language would you like to use for our conversation?
You may communicate with me in any language. All project working documents will be written in
English so the repository remains consistent for the team.
```

After the user chooses, continue the conversation in that language. Write repository working
documents, headings, templates, comments intended as documentation, and commit messages in
English. Preserve pre-existing non-English content unless the user asks to translate it.

Normalize the answer to a BCP 47 language tag when practical, such as `en`, `zh-CN`, or `ja`, and
persist it as:

```json
{
  "schema_version": 1,
  "communication": {"language": "<language-tag>"},
  "documentation": {"language": "en"}
}
```

The setting is project-wide and works as a local file. If the user changes it later, update the
file. Refresh `etc.dvc` through `manage-data-version` only when DVC tracks `etc/`. Surface
invalid or conflicting existing settings before changing them.

## Inspect before changing

Identify the target project root; do not assume the current directory when the request names or
implies another directory. Inspect existing files, hidden files, Git state, DVC state, ignore
rules, and any `AGENTS.md` or equivalent repository instructions.

Classify the target as empty, partially initialized, or established. For an established project,
show conflicts with this standard and ask before changing ownership, moving files, replacing
configuration, or retracking data. Preserve every unrelated file and every existing user change.

Use the bundled scaffold helper for a deterministic preview and apply step:

```bash
python3 scripts/scaffold_project.py --root <target-root> --pretty
python3 scripts/scaffold_project.py --root <target-root> \
  --apply --conversation-language <language-tag> --pretty
```

The first command is read-only. Run the `--apply` form only after loading or obtaining the language
setting and after confirming that reported path-type conflicts are resolved. When a valid setting
already exists, `--conversation-language` may be omitted to preserve it. The helper does not run
Git, DVC, or `uv` commands.

## Standard layout and ownership

Ensure these top-level directories exist:

```text
docs/    # English documentation, folder registry, and handoff records
data/    # datasets and generated data artifacts
rsc/     # source, reusable resources, and project code
etc/     # project configuration and persisted language settings
.codex/skills/   # locally installed Codex skills; ignored by Git
.claude/skills/  # locally installed Claude skills; ignored by Git
```

When Git is enabled, use it for `docs/`, `rsc/`, and shared project metadata. When DVC is enabled,
track `data/` and `etc/` separately through `data.dvc` and `etc.dvc`. With both tools enabled,
Git also tracks DVC's shared configuration and pointers. A Git-only project keeps data and
configuration payloads local by default. A DVC-only project keeps its pointer files locally.

`etc/` may contain machine-specific or restricted artifacts, but DVC is not a secrets manager.
Never write credentials, tokens, private keys, or unencrypted secrets there. Put secrets in a
local `.env` or the team's approved secret store.

When a new directory needs a visible initial artifact, create a short English `README.md` that
explains its ownership. Do not replace an existing README.

## Ignore contract

Merge missing entries into `.gitignore`; never replace the file. At minimum, ensure:

```gitignore
.codex/skills/
.claude/skills/
.venv/
.env
__pycache__/
*.py[cod]
.pytest_cache/
.ruff_cache/
.DS_Store
```

When using Git and DVC together, let DVC maintain the ignore rules for its units. An ignored file
that is already tracked by Git remains tracked; report that condition.

## Optional Python setup

Do not create a Python environment merely because DVC is implemented in Python. If the project
itself needs Python, use `uv` unless the user explicitly selects another tool.

- Recommend Python `3.12` for a new project.
- Ask before selecting another version when compatibility requirements are unclear.
- Record the selected version in `.python-version` and project metadata.
- Create/synchronize the environment with `uv`; keep `.venv/` ignored.
- Manage dependencies with `uv add`, `uv remove`, and `uv sync`, not ad-hoc `pip install`.
- Preserve an established project's recorded Python version and dependency manager.

Delegate environment creation and reuse to the sibling skill
[setup-environment](../setup-environment/SKILL.md). For a new Python project using the recommended version:

```bash
uv python install 3.12
uv init --bare --python 3.12 --vcs none --no-workspace
uv python pin 3.12
uv sync --python 3.12
```

Skip `uv init` when `pyproject.toml` already exists. The `--vcs none` option keeps Git
initialization under `manage-git-version`; `uv sync` creates the project-local `.venv/`.

For a project that opts into DVC, use the existing DVC installation when available. The DVC
skill can use an isolated `uv` tool installation for a non-Python project.

## Initialization sequence

1. Load or complete the persistent language gate and identify the target root.
2. Inspect the repository and reconcile only confirmed conflicts.
3. Apply the [standard project structure](../manage-project-structure/SKILL.md), using the
   data-heavy layout when applicable. This layout creates the standard subdirectories
   under both `data/` and `rsc/`. Preserve existing paths.
4. Register the folder through [manage-project-registry](../manage-project-registry/SKILL.md).
   Use the existing registered ID if present. For a new registration, use the user's ID or propose
   the directory basename when it qualifies. The ID has 4–8 ASCII letters or digits and includes
   at least one letter. Store it in `docs/nayoshi-project.json` so it is accessible before any
   optional DVC restoration.
   Then use [setup-environment](../setup-environment/SKILL.md) if Python is needed.
5. Initialize Git only if the user opts in. Use `manage-git-version` and configure only
   user-provided remotes.
6. Initialize DVC only if the user opts in. Use `manage-data-version`, with Git integration
   when both tools were selected, or standalone DVC when the folder has no Git repository.
   Leave existing versioning configurations in place. If the user has not selected either tool,
   finish initialization as a plain folder.
7. Verify the result with the same checks defined by `inspect-repo`.

Do not make the initial Git commit, push Git, upload DVC data, or rewrite an existing remote unless
the user explicitly authorizes that operation. If remote addresses are not ready, finish local
initialization and report the deferred configuration.

## Completion report

Report the target root and folder ID, persisted conversation/document languages, created and preserved paths,
Git state, DVC state, Python/uv state if applicable, deferred actions, and any conflict that still
needs a human choice.

## Boundaries

This skill initializes or explicitly repairs the standard project foundation. Routine commits,
branches, tags, and synchronization belong to `manage-git-version`; routine DVC hash updates,
pushes, and pulls belong to `manage-data-version`; read-only auditing belongs to `inspect-repo`.
