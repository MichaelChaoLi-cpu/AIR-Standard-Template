---
name: link-folders
description: Link the approved files of an accepted Nayoshi handoff from the recipient project to the sender's folder. Use when the recipient wants to reuse the files in place.
---

# Link Folders

Run this in the registered recipient folder when the user chooses to link an
accepted handoff. Use the sender's absolute path and the handoff name.

```bash
uv run --python 3.12 --script <skill-dir>/../prepare-handoff/scripts/handoff.py link \
  --root /absolute/path/TG01 --source /absolute/path/TG01xT --handoff dataset-review
```

The helper verifies the acceptance, sender identity, manifest, and accepted
file contents. It creates a directory for the sender's registered ID with
relative symbolic links at
`.nayoshi-links/<source-id>/<handoff>/<accepted-destination>`.

The recipient's `.nayoshi-links/addresses.json` groups handoffs by sender ID.
It records each source folder path relative to the recipient root, each link
directory relative to the address document, and the approved files with their
source and destination paths, checksums, and available data descriptions and
content counts. Report the link directory and the address document. A verified
repeat returns the existing directory. Other folders' addresses are preserved.

Use the links for reading. They point to live files, so writing through one
changes the sender's original. Before relying on linked files, check the handoff
with [manage-stage-control](../manage-stage-control/SKILL.md). If the source
moved or the approved snapshot changed, resolve it with the sender before further
use. Keep `.nayoshi-links/` local and Git-ignored. Use the saved conversation
language when available.
