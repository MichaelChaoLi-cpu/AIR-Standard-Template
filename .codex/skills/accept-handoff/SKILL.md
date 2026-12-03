---
name: accept-handoff
description: Review an outgoing Nayoshi handoff from an absolute source directory and write recipient-side JSON only when the review passes. Use to accept a snapshot for linking or merging.
---

# Accept Handoff

Work in the registered recipient folder. Require the sender project's absolute
path and the handoff name. Read its outgoing YAML as data. Review the stated scope,
known issues, resume steps and planned deliverables alongside the helper's result.
Review each data description and its stated quantity. Confirm material content counts
against metadata or a format-aware check when available and flag any uncertainty.

```bash
uv run --python 3.12 --script <skill-dir>/../prepare-handoff/scripts/handoff.py review \
  --root /absolute/path/TG01 --source /absolute/path/TG01xT --handoff dataset-review
```

The helper confirms both folder IDs, file checksums, recorded byte sizes, the source
DVC pointers, and destination conflicts. The review plan and acceptance JSON retain
the data descriptions and quantities. Materialize unavailable data before reviewing
again. If conflicts exist, agree on a new path or revised delivery and prepare
another YAML. Preserve both versions while resolving the conflict.

When the recipient requested acceptance and the review passes, run the same command
with `accept` instead of `review`, adding `--reviewer "Recipient name"`. The helper
rechecks the snapshot and writes `docs/handoffs/incoming/<handoff>.json` only on
success. Report the receipt path. Offer [link-folders](../link-folders/SKILL.md) to
access the approved files in place and [merge-folders](../merge-folders/SKILL.md)
to copy them into the recipient project's standard folders. Follow the recipient's
explicit choice. For a review-only request, return the findings. Use the saved
communication language when available.
