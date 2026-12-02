---
name: setup-environment
description: Create, reproduce, or verify an optional project-local Python environment with uv. Use when a Nayoshi project needs Python or another teammate needs its recorded environment.
---

# Set Up Environment

Run in the project root. Inspect `pyproject.toml`, `.python-version`, and `uv.lock`.
Use the existing project's recorded Python version and dependency declarations. A
new Python project uses Python 3.12 by default.

For a new project, create only the missing metadata and record its Python version:

```bash
uv init --bare --python 3.12 --vcs none --no-workspace
uv python pin 3.12
uv sync --python 3.12
```

Skip `uv init` when `pyproject.toml` exists. Adjust the example to an explicitly
selected compatible version. If reproducing an existing lockfile, run
`uv sync --locked` with the recorded Python version. Verify with
`uv run --no-sync python --version`. Keep the created `.venv/` local. When the
project uses Git, track the Python pin, project metadata, and lockfile. Use
`uv add` or `uv remove` for requested dependency changes. Skip environment setup
for projects without Python work.
