#!/usr/bin/env python3
"""Register the stable identity of a Nayoshi project folder."""

import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import tempfile


REGISTRY = "docs/nayoshi-project.json"
SCHEMA = "nayoshi-project/1"


def folder_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9]{4,8}", value):
        raise ValueError("Folder ID must contain 4–8 ASCII letters or digits.")
    if not re.search(r"[A-Za-z]", value):
        raise ValueError("Folder ID must contain at least one letter.")
    return value


def safe_path(root, relative):
    """Resolve a normalized project-relative path without traversing symlinks."""
    if not isinstance(relative, str) or any(ord(char) < 32 for char in relative):
        raise ValueError("Expected a project-relative path.")
    parts = relative.split("/")
    if any(part in {"", ".", ".."} or "\\" in part or ":" in part for part in parts):
        raise ValueError(f"Unsafe relative path: {relative!r}")
    path = root
    for part in PurePosixPath(relative).parts:
        if not path.is_dir() and path.exists():
            raise ValueError(f"Expected a directory at {path.relative_to(root)}")
        path = path / part
        if path.is_symlink():
            raise ValueError(f"Symlink is outside the supported workflow: {path.relative_to(root)}")
    return path


def read_json(path):
    if not path.is_file():
        raise ValueError(f"Missing regular file: {path}")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object: {path}")
    return value


def json_text(value):
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def write_new(path, text):
    """Publish a complete file, leaving existing files untouched."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        incoming = Path(temp) / "record"
        incoming.write_text(text, encoding="utf-8")
        os.link(incoming, path)


def read_registry(root):
    registry = read_json(safe_path(root, REGISTRY))
    if registry.get("schema") != SCHEMA:
        raise ValueError("Unsupported project registry schema.")
    folder_id(registry.get("folder_id"))
    return registry


def installed_version(root):
    manifests = []
    for host in (".codex", ".claude"):
        path = safe_path(root, f"{host}/nayoshi-install.json")
        if path.exists():
            manifest = read_json(path)
            version = manifest.get("version")
            skills = manifest.get("skills")
            if (
                manifest.get("schema") != "nayoshi-install/1"
                or manifest.get("package") != "nayoshi"
                or not isinstance(version, str)
                or not re.fullmatch(r"\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.+-]+)?", version)
                or not isinstance(skills, list)
                or not all(isinstance(skill, str) for skill in skills)
            ):
                raise ValueError(f"Invalid Nayoshi installer manifest: {path}")
            manifests.append({"version": version, "skills": sorted(skills)})
    if len(manifests) == 2 and manifests[0] != manifests[1]:
        raise ValueError("Codex and Claude Nayoshi installer manifests disagree.")
    return manifests[0] if manifests else None


def register(root, requested_id):
    path = safe_path(root, REGISTRY)
    if path.exists():
        record = read_registry(root)
        if requested_id is not None and folder_id(requested_id) != record["folder_id"]:
            raise ValueError(f"Folder ID is already registered as {record['folder_id']}.")
    else:
        record = {"schema": SCHEMA, "folder_id": folder_id(requested_id)}
    installation = installed_version(root)
    if installation is not None:
        record["installation"] = installation
    elif "installation" not in record:
        record["installation"] = None
    content = json_text(record)
    if not path.exists():
        write_new(path, content)
    elif read_json(path) != record:
        with tempfile.TemporaryDirectory(dir=path.parent) as temp:
            incoming = Path(temp) / "record"
            incoming.write_text(content, encoding="utf-8")
            os.replace(incoming, path)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("register", "inspect"))
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--folder-id")
    args = parser.parse_args()
    try:
        root = args.root.resolve(strict=True)
        if not root.is_dir():
            raise ValueError("Project root must be a directory.")
        if args.mode == "register":
            print(json_text(register(root, args.folder_id)), end="")
        else:
            print(json_text(read_registry(root)), end="")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
