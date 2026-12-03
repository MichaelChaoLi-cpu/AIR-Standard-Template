---
name: manage-project-structure
description: Preview or apply Nayoshi's complete standard directory tree, baseline documents, and ignore rules. Use for initialization or layout repair.
---

# Manage Project Structure

Maintain the current Nayoshi layout while preserving existing files. Confirm the
target folder and reuse the communication language from `etc/project-settings.json`
or obtain it through the initialization skill. Working documents are in English.

The layout works as a plain folder. When Git is enabled, use it for `docs/` and
`rsc/`. When DVC is enabled, use separate units for `data/` and `etc/`.
Create every folder in the [standard directory guide](../initialize-project/references/project-layout.json),
including the subdirectories under `data/`, `rsc/`, and `docs/handoffs/`.
The handoff skills fill those folders as work is handed over.

Review the proposed path mapping and dependent scripts before moving existing files.

Use the [scaffold helper](../initialize-project/scripts/scaffold_project.py):

```bash
python3 <skill-dir>/../initialize-project/scripts/scaffold_project.py --root <project> --pretty
python3 <skill-dir>/../initialize-project/scripts/scaffold_project.py --root <project> \
  --apply --conversation-language <language-tag> --pretty
```

The first command is read-only. Both commands use the full standard layout. Keep
local skill directories, `.nayoshi-links/`, `.venv/`, and `.env` Git-ignored. Use the registry and
environment skills for identity and Python setup.
