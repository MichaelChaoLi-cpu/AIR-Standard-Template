---
name: manage-stage-control
description: Inspect the stage of one Nayoshi handoff from its YAML manifest, acceptance JSON, and verified merge log. Use when deciding whether to accept, merge, or resume a specific handoff.
---

# Manage Stage Control

Handoff state belongs to a particular sender, recipient, and handoff name. The
[handoff helper](../prepare-handoff/scripts/handoff.py) reports `prepared`,
`accepted`, or `merged` from those records. The current scope must still pass its
checks before an unmerged handoff is reported as accepted.

From the recipient folder, use the sender's absolute directory and selected handoff
name:

```bash
uv run --python 3.12 --script <skill-dir>/../prepare-handoff/scripts/handoff.py status \
  --root /absolute/path/TG01 --source /absolute/path/TG01xT --handoff dataset-review
```

Explain missing, blocked, or stale evidence and route the user to the relevant
handoff skill. This status check is read-only for the project. Read
`etc/project-settings.json` when available for the communication language.
