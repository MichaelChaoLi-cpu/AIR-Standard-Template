---
name: manage-project-registry
description: Register or inspect a Nayoshi working folder's stable ID and exact installed skill release. Use during initialization, upgrade reconciliation, or identity checks before a handoff.
---

# Manage Project Registry

Store the project identity in `docs/nayoshi-project.json`. Track it when Git is enabled. Use the user's
4–8 character ASCII alphanumeric ID with at least one letter. The directory basename
can be proposed when it qualifies. Preserve the registered spelling and keep the ID
when the directory moves. Distinct participants must have distinct IDs ignoring case.

Run the bundled script with the normal system Python:

```bash
python3 <skill-dir>/scripts/project_registry.py register --root <project> --folder-id TG01
python3 <skill-dir>/scripts/project_registry.py inspect --root <project>
```

An existing registration can be refreshed by omitting `--folder-id`. Record the exact
version and skill inventory from the installer manifest available to either host.
A manual installation without a manifest has unknown release provenance. Inspecting
the registry never modifies it. A registration refresh neither installs skills nor
starts a handoff.
