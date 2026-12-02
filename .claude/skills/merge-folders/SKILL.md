---
name: merge-folders
description: Merge the approved file list from a Nayoshi handoff into its recipient project and write a dated merge log. Use only after the recipient has recorded acceptance.
---

# Merge Folders

Work in the recipient folder. Require the accepted handoff name and the sender's
absolute directory. The helper verifies the recipient's JSON against the current
YAML, source files, destination paths, and relevant DVC state before applying the
approved list.

```bash
uv run --python 3.12 --script <skill-dir>/../prepare-handoff/scripts/handoff.py merge \
  --root /absolute/path/TG01 --source /absolute/path/TG01xT --handoff dataset-review
```

Copies are staged and verified. Existing identical files are recorded as skipped.
If the approved inputs changed or a different file occupies a destination, stop
and re-review the delivery through the handoff skills. Keep the sender directory.
Locally tracked DVC units use the recipient's DVC configuration and must be clean
before adding files. The helper updates their pointers and verifies them. In a
plain folder the verified file copy and log complete the merge. Git
commits and remote uploads are handled through the versioning skills.

On success, report the English Markdown log under `docs/handoffs/merged/`.
Its heading uses `<source-folder-name>-<recipient-folder-name>-YYYYMMDD` in the
recipient's local timezone. A repeated merge of the same acceptance returns the
existing log. Use the saved communication language when available.
