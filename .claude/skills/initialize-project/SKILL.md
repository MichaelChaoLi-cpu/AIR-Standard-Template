---
name: initialize-project
description: Initialize or align a Nayoshi working folder by creating its full standard directory tree and registering its folder ID. Guide users through optional Python, Git, and DVC setup one choice at a time.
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
python3 <skill-dir>/scripts/scaffold_project.py --root <target-root> --pretty
python3 <skill-dir>/scripts/scaffold_project.py --root <target-root> \
  --apply --conversation-language <language-tag> --pretty
```

The first command is read-only. Run the `--apply` form only after loading or obtaining the language
setting and after confirming that reported path-type conflicts are resolved. When a valid setting
already exists, `--conversation-language` may be omitted to preserve it. The helper does not run
Git, DVC, or `uv` commands.

## Standard layout and ownership

Create the full [standard directory tree](references/project-layout.json), including
the data, script, and handoff subdirectories. The top-level folders are:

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

The installer puts the same folder-purpose guide in `AGENTS.md` and `CLAUDE.md`.
During setup, check that both guides match the standard tree. If a guide is missing
or outdated, use the directory reference to create or refresh it inside the
`<!-- nayoshi:begin -->` and `<!-- nayoshi:end -->` markers. Keep team content outside
those markers intact. Keep or add the `@AGENTS.md` import in `CLAUDE.md`.
Report incomplete or duplicate markers before changing either file.

## Ignore contract

Merge missing entries into `.gitignore`; never replace the file. At minimum, ensure:

```gitignore
.codex/skills/
.claude/skills/
/.nayoshi-links/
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

## Set up the folder

1. Load or complete the persistent language gate and identify the target root.
2. Inspect the folder and resolve confirmed conflicts.
3. Apply the [standard project structure](../manage-project-structure/SKILL.md) and check
   both folder guides. Preserve existing paths and add missing standard directories.
4. Register the folder through [manage-project-registry](../manage-project-registry/SKILL.md).
   Use the existing registered ID if present. For a new registration, use the user's ID or propose
   the directory basename when it qualifies. The ID has 4–8 ASCII letters or digits and includes
   at least one letter. Store it in `docs/nayoshi-project.json` so it is accessible before any
   optional DVC restoration.

## Ask about optional tools one at a time

After setting up the folder, give the user a brief preview of the three optional questions,
then ask the first unanswered question in this order: **1/3 Python, 2/3 Git, 3/3 DVC**.
Ask only one question at a time in the saved conversation language and wait for the answer.
Reuse an explicit decision to set up, keep, skip, or defer a named tool. If the user
explicitly chooses only certain tools or skips all three, honor that choice. The absence
of Python scripts or a DVC remote is not a decision to skip a step.

If setup is resumed after a pause, use the answers already given in this conversation and
return to the first unanswered step. After a Git answer, continue to DVC if its choice is
still open. Do not report full initialization complete while any of the three choices
remain unanswered.

Finish or defer the current step before asking about the next one. If the user opts in,
make any follow-up question about that tool before moving on. When a step fails, say
what the user can still do and offer to retry, fix the prerequisite, or continue
without that step. If a tool is already set up, say what you found and offer to verify it
or keep it as is. Carry explicit choices into the relevant skill without asking again.

### 1. Python for running scripts

> If this project will run Python scripts, I can use uv to give it its own Python
> and packages. I suggest Python 3.12 for a new project. Should I set that up,
> use a different version, or skip Python for now?

Chinese example:

> 第 1/3 步 · Python。如果项目要运行 Python 脚本，我可以给它准备单独的 Python 环境。
> 你想用建议的 Python 3.12、指定别的版本，还是先跳过？

On opt-in, use [setup-environment](../setup-environment/SKILL.md). For a project with
version or dependency files, reflect the recorded setup in the question and offer to
recreate the missing local environment. Use the existing recorded version by default.
If a choice or download is needed, explain it during this step. Use the project
environment only for project Python work. DVC can be installed separately.

### 2. Git for a history of code and documents

> Git keeps a history of changes to the project's code and documents. We can start
> on this computer and connect a shared repository later. Should I set up Git locally,
> or skip it for now?

Chinese example:

> 第 2/3 步 · Git。Git 可以保存代码和文档的修改历史，先在本机使用也可以。
> 你想现在开启，还是先跳过？

On opt-in, use [manage-git-version](../manage-git-version/SKILL.md) to initialize local
Git. If the user wants a connection, ask for the shared repository link at this step
and reuse any link already given. If they say "later", finish with local Git. First-time
setup creates the place where history will be saved. Saving or sending a first version
requires a separate request.

### 3. DVC for keeping track of data versions

> DVC helps keep track of different versions of your data. Your team can start locally
> and add a shared location for large data files later. Should I set up DVC for this
> folder, or skip it for now?

Chinese example:

> 第 3/3 步 · DVC。DVC 帮你分清数据用的是哪一版，需要协作时也可以接上共享存储。
> 你想现在设置，还是先跳过？

On opt-in, use [manage-data-version](../manage-data-version/SKILL.md). If the DVC tool
must be downloaded, explain that and ask at this step. Use Git integration when
appropriate for the chosen setup, or standalone DVC if there is no Git working tree.
If the user wants to connect storage, ask for the shared folder or storage address
now and reuse any address already given. Connecting a location and uploading data
are separate choices.

Do not make the initial Git commit, push Git, upload DVC data, or rewrite an existing remote unless
the user explicitly authorizes that operation. If remote addresses are not ready, finish local
initialization and report the deferred configuration.

## Completion report

Use [inspect-repo](../inspect-repo/SKILL.md) to check the result. Report the project path,
folder ID, language, and which steps were set up, already present, skipped, or deferred.
Mention any remaining action in the user's chosen language. A folder with all three
optional steps skipped is ready for ordinary file work and handoffs.

## Boundaries

This skill initializes or explicitly repairs the standard project foundation. Routine commits,
branches, tags, and synchronization belong to `manage-git-version`; routine DVC hash updates,
pushes, and pulls belong to `manage-data-version`; read-only auditing belongs to `inspect-repo`.
