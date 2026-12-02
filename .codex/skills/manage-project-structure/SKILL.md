---
name: manage-project-structure
description: Preview or apply Nayoshi's standard project directories, baseline documents, and ignore rules. Use for initialization or layout repair, including a data-heavy project.
---

# Manage Project Structure

Maintain the current Nayoshi layout while preserving existing files. Confirm the
target folder and reuse the communication language from `etc/project-settings.json`
or obtain it through the initialization skill. Working documents are in English.

The layout works as a plain folder. When Git is enabled, use it for `docs/` and
`rsc/`. When DVC is enabled, use separate units for `data/` and `etc/`.
For a data-heavy project, use this layout:

| Directory | Contents |
|---|---|
| `data/raw/` | Original source data, kept unmodified |
| `data/processed/` | Reusable derived data |
| `data/exp/` | Intermediate experiment outputs and run records |
| `data/results/` | Final deliverables |
| `rsc/preprocessing/` | Data preparation scripts |
| `rsc/exp/` | Experiment scripts |
| `rsc/analyses/` | Analysis and deliverable generation scripts |

Review the proposed path mapping and dependent scripts before moving existing files.

Use the [scaffold helper](../initialize-project/scripts/scaffold_project.py):

```bash
python3 <skill-dir>/../initialize-project/scripts/scaffold_project.py --root <project> --pretty
python3 <skill-dir>/../initialize-project/scripts/scaffold_project.py --root <project> \
  --apply --conversation-language <language-tag> --pretty
```

Add `--data-layout` to both commands for the data-heavy layout. The first command is
read-only. Keep local skill directories, `.venv/`, and `.env` Git-ignored. Use the
registry and environment skills for identity and Python setup.
