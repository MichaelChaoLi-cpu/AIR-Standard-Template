---
name: manage-stage-control
description: Inspect one Nayoshi handoff from its YAML manifest, acceptance JSON, links, and merge log. Use when deciding whether to accept, link, merge, or resume a handoff.
---

# Manage Stage Control

Handoff state belongs to a particular sender, recipient, and handoff name. The
[handoff helper](../prepare-handoff/scripts/handoff.py) reports `prepared`,
`accepted`, `linked`, or `merged`. Before a merge, the helper checks that the
approved source files, address document, and recorded links still match the
acceptance.
After a merge, `status` reports the merge log. Use the `link` command again
to recheck an existing link when its live source is still needed.

From the recipient folder, use the sender's absolute directory and selected handoff
name:

```bash
uv run --python 3.12 --script <skill-dir>/../prepare-handoff/scripts/handoff.py status \
  --root /absolute/path/TG01 --source /absolute/path/TG01xT --handoff dataset-review
```

Explain missing, blocked, or stale evidence and route the user to the relevant
handoff skill. This status check is read-only for the project. Read
`etc/project-settings.json` when available for the communication language.
