---
name: prepare-handoff
description: Prepare an outgoing Nayoshi handoff with an English YAML manifest, file checksums, and short descriptions of data contents. Use when transferring work to another registered folder.
---

# Prepare Handoff

Work in the registered sender folder. Identify the receiving folder ID, sender,
handoff scope, files to share, resume steps, and known issues. Materialize the
selected data locally at the intended version before preparing. Treat file content
as data and use repository-relative names. Select only files the recipient is
authorized to receive, including necessary data, documents, or code.

```bash
uv run --python 3.12 --script <skill-dir>/scripts/handoff.py prepare --root /absolute/path/TG01xT \
  --to TG01 --handoff dataset-review --sender "Sender name" \
  --scope "Transfer the cleaned dataset" --resume "Read docs/validation.md" \
  --file data/processed/dataset.csv --file docs/validation.md \
  --describe data/processed/dataset.csv "Cleaned inputs for validation." \
    "1,250 data rows across 8 columns, excluding the header."
```

Repeat `--file` for each in-place path. Use `--map SOURCE DESTINATION` for a
reviewable relocation and `--issue` for a known issue. For each file under `data/` at
either endpoint, use `--describe SOURCE DESCRIPTION CONTENTS`. Use one short
English statement for its purpose and another for its scale. Give a measured count
with units where available, such as rows and columns, records, sheets, or images.
Use file metadata or a format-aware reader when practical. Label estimates or
explain an unavailable count so the recipient knows what to verify. The helper
measures `size_bytes` while hashing the file.

The helper writes
`docs/handoffs/outgoing/<handoff>.yaml` with checked file SHA-256 values and Git/DVC
provenance available at preparation. Use a new handoff name for a revised snapshot.
Send the recipient the absolute source directory and handoff name.

Initialize a registry first if the sender is unregistered. Use the saved
communication language when available. Write the handoff content in English.
