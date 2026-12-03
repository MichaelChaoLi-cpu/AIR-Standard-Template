# /// script
# requires-python = ">=3.10"
# dependencies = ["PyYAML==6.0.3"]
# ///
"""Prepare, accept, link, and merge an explicit snapshot of project files."""

import argparse
from contextlib import ExitStack, contextmanager
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import yaml

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "manage-project-registry/scripts"))
from project_registry import REGISTRY, folder_id, json_text, read_json, read_registry, safe_path, write_new


OFFER = "nayoshi-handoff/2"
LEGACY_OFFER = "nayoshi-handoff/1"
RECEIPT = "nayoshi-acceptance/1"
RECORDS = "docs/handoffs"
LINKS = ".nayoshi-links"
LINK_ADDRESSES = "nayoshi-link-addresses/1"
UNITS = {"data", "etc"}
FILE_FIELDS = {"source", "destination", "sha256"}
DATA_FIELDS = {"description", "contents", "size_bytes"}


class ManifestLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str) or key in result:
                raise ValueError("Manifest keys must be unique strings.")
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def timestamp():
    return datetime.now().astimezone()


def file_evidence(path):
    if not path.is_file():
        raise ValueError(f"Missing regular file: {path}")
    with path.open("rb") as stream:
        value = sha256()
        size = 0
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
            size += len(block)
    return value.hexdigest(), size


def digest(path):
    return file_evidence(path)[0]


def text_field(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing {label}.")
    return value.strip()


def record_path(root, kind, name):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", name):
        raise ValueError("Handoff name must be a lowercase slug of at most 64 characters.")
    branch, suffix = ("outgoing", "yaml") if kind == "offer" else ("incoming", "json")
    return safe_path(root, f"{RECORDS}/{branch}/{name}.{suffix}")


def payload_path(root, name):
    validate_payload_name(name)
    return safe_path(root, name)


def check_unique_destinations(files):
    targets = {}
    for entry in files:
        segments = entry["destination"].split("/")
        for end in range(1, len(segments) + 1):
            path = "/".join(segments[:end])
            state = (path, end == len(segments))
            previous = targets.setdefault(path.casefold(), state)
            if previous != state:
                raise ValueError(f"Conflicting destination paths: {previous[0]} and {path}")
    if len({entry["destination"] for entry in files}) != len(files):
        raise ValueError("A file may have only one entry for a given destination.")


def git_head(root):
    try:
        top = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"], cwd=root, capture_output=True, text=True,
        )
        if top.returncode == 0 and Path(top.stdout.strip()).resolve() == root:
            head = subprocess.run(
                ["git", "rev-parse", "--verify", "HEAD"], cwd=root, capture_output=True, text=True,
            )
            if head.returncode == 0:
                return head.stdout.strip()
    except FileNotFoundError:
        pass
    return None


def pointer_versions(root, units):
    versions = {}
    for unit in sorted(units):
        path = safe_path(root, f"{unit}.dvc")
        if path.exists():
            versions[unit] = digest(path)
    return versions


def used_units(files, endpoint):
    return {entry[endpoint].split("/")[0] for entry in files} & UNITS


def is_data_file(source, destination):
    return source.startswith("data/") or destination.startswith("data/")


def prepare(root, args):
    path = record_path(root, "offer", args.handoff)
    sender_id = read_registry(root)["folder_id"]
    recipient_id = folder_id(args.to)
    if sender_id.casefold() == recipient_id.casefold():
        raise ValueError("Source and recipient must have different folder IDs.")
    mappings = [(name, name) for name in args.file] + args.map
    if not mappings:
        raise ValueError("Select at least one file with --file or --map.")
    sources = {source for source, _ in mappings}
    descriptions = {}
    for source, description, contents in args.describe:
        if source not in sources or source in descriptions:
            raise ValueError(f"--describe must name a selected source exactly once: {source!r}")
        descriptions[source] = {
            "description": text_field(description, f"description for {source}"),
            "contents": text_field(contents, f"content quantity for {source}"),
        }

    files = []
    for source, destination in mappings:
        validate_payload_name(destination)
        if is_data_file(source, destination) and source not in descriptions:
            raise ValueError(f"Provide --describe SOURCE DESCRIPTION CONTENTS for data file: {source}")
        checksum, size = file_evidence(payload_path(root, source))
        entry = {"source": source, "destination": destination, "sha256": checksum}
        if source in descriptions:
            entry.update(descriptions[source], size_bytes=size)
        files.append(entry)
    check_unique_destinations(files)
    files.sort(key=lambda entry: entry["destination"])
    offer = {
        "schema": OFFER,
        "handoff": args.handoff,
        "source_id": sender_id,
        "recipient_id": recipient_id,
        "prepared_by": text_field(args.sender, "sender"),
        "prepared_at": timestamp().isoformat(timespec="seconds"),
        "scope": text_field(args.scope, "scope"),
        "resume_steps": text_field(args.resume, "resume steps"),
        "known_issues": args.issue,
        "git_head": git_head(root),
        "dvc_pointer_sha256": pointer_versions(root, used_units(files, "source")),
        "files": files,
    }
    write_new(path, yaml.safe_dump(offer, allow_unicode=True, sort_keys=False))
    return {"state": "prepared", "manifest": str(path), "files": len(files)}


def load_offer(source, name):
    path = record_path(source, "offer", name)
    if not path.is_file():
        raise ValueError(f"Missing handoff manifest: {path}")
    contents = path.read_bytes()
    offer = yaml.load(contents, Loader=ManifestLoader)
    if (
        not isinstance(offer, dict)
        or offer.get("schema") not in (OFFER, LEGACY_OFFER)
        or offer.get("handoff") != name
    ):
        raise ValueError("Unsupported or mismatched handoff manifest.")
    folder_id(offer.get("source_id"))
    folder_id(offer.get("recipient_id"))
    for key in ("prepared_by", "prepared_at", "scope", "resume_steps"):
        text_field(offer.get(key), key)
    issues = offer.get("known_issues")
    if not isinstance(issues, list) or not all(isinstance(issue, str) for issue in issues):
        raise ValueError("known_issues must be a list of strings.")
    files = offer.get("files")
    if not isinstance(files, list) or not files:
        raise ValueError("Handoff file list is empty.")
    for entry in files:
        if not isinstance(entry, dict) or set(entry) not in (FILE_FIELDS, FILE_FIELDS | DATA_FIELDS):
            raise ValueError("Invalid handoff file entry.")
        validate_payload_name(entry["source"])
        validate_payload_name(entry["destination"])
        if not isinstance(entry["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]):
            raise ValueError("Invalid file checksum.")
        if DATA_FIELDS <= entry.keys():
            text_field(entry["description"], "file description")
            text_field(entry["contents"], "file content quantity")
            if type(entry["size_bytes"]) is not int or entry["size_bytes"] < 0:
                raise ValueError("File size must be a non-negative integer.")
        elif offer["schema"] == OFFER and is_data_file(entry["source"], entry["destination"]):
            raise ValueError(f"Missing data description and quantity: {entry['source']}")
    check_unique_destinations(files)
    return offer, sha256(contents).hexdigest()


def validate_payload_name(name):
    if not isinstance(name, str) or any(ord(char) < 32 for char in name):
        raise ValueError("Expected a project-relative file path.")
    parts = name.casefold().split("/")
    if (
        len(parts) < 2
        or name.split("/", 1)[0] not in {"docs", "data", "rsc", "etc"}
        or parts[:2] == ["docs", "handoffs"]
        or name.casefold() in {REGISTRY, "etc/project-settings.json"}
        or any(not part or part.startswith(".") or part.endswith(".dvc") for part in parts)
        or "\\" in name or ":" in name
    ):
        raise ValueError(f"Path is outside the shareable project files: {name!r}")


def destination_state(root, name, directory_entries):
    path = root
    for part in name.split("/"):
        if not path.exists():
            return None
        if path not in directory_entries:
            names = {}
            for child in path.iterdir():
                names.setdefault(child.name.casefold(), []).append(child.name)
            directory_entries[path] = names
        matches = directory_entries[path].get(part.casefold(), [])
        if matches and matches != [part]:
            raise ValueError(f"Case collision for destination {name!r} at {part!r}.")
        path /= part
        if path.is_symlink():
            raise ValueError(f"Symlink conflict at destination {name!r}.")
        if not path.is_dir() and path != root / name:
            if path.exists():
                raise ValueError(f"File blocks a directory needed for {name!r}.")
            return None
    return digest(path) if path.exists() else None


def dvc_command(root, *args, check=True, input_text=None):
    local = safe_path(root, ".venv/bin")
    tool = shutil.which("dvc", path=f"{local}{os.pathsep}{os.environ.get('PATH', '')}")
    if tool is None:
        raise ValueError("DVC is required to merge into a tracked unit. Install it or activate its environment.")
    result = subprocess.run(
        [tool, *args], cwd=root, capture_output=True, text=True, input=input_text,
    )
    if check and result.returncode:
        raise ValueError(f"DVC {args[0]} failed for the recipient project.")
    return result


def destination_pointers(root, plan):
    units = used_units([entry for entry in plan if entry["action"] == "add"], "destination")
    dvc_dir = safe_path(root, ".dvc")
    pointers = pointer_versions(root, units)
    if not dvc_dir.is_dir():
        if pointers:
            raise ValueError("Recipient has a DVC pointer but no local DVC repository.")
        return {}
    if not units:
        return {}
    paths = [
        entry["destination"] for entry in plan
        if entry["action"] == "add" and entry["destination"].split("/")[0] in units
    ]
    ignore = dvc_command(
        root, "check-ignore", "--stdin", check=False, input_text="\n".join(paths) + "\n",
    )
    if ignore.returncode == 0 and ignore.stdout.strip():
        raise ValueError(f"Destination paths excluded by DVC: {ignore.stdout.strip()}")
    if ignore.returncode != 1 or ignore.stdout.strip():
        raise ValueError("Could not verify DVC ignore coverage for the destination paths.")
    config = dvc_command(root, "config", "core.autostage", check=False)
    if config.returncode == 0 and config.stdout.strip().lower() == "true":
        raise ValueError("Disable DVC core.autostage before merging so the Git index is preserved.")
    for unit in sorted(units):
        if unit not in pointers:
            raise ValueError(f"Track the recipient's {unit}/ before accepting this handoff.")
        status = dvc_command(root, "status", "--json", f"{unit}.dvc")
        if json.loads(status.stdout) != {}:
            raise ValueError(f"Recipient's {unit}/ has pending DVC changes or missing data.")
    return pointers


def inspect_source(root, source, name):
    offer, manifest_hash = load_offer(source, name)
    source_id = read_registry(source)["folder_id"]
    recipient_id = read_registry(root)["folder_id"]
    if (
        source_id.casefold() == recipient_id.casefold()
        or offer["source_id"].casefold() != source_id.casefold()
        or offer["recipient_id"].casefold() != recipient_id.casefold()
    ):
        raise ValueError("The source or recipient folder ID does not match the handoff.")
    if offer.get("dvc_pointer_sha256") != pointer_versions(source, used_units(offer["files"], "source")):
        raise ValueError("Source DVC versions changed after preparation.")
    for entry in offer["files"]:
        checksum, size = file_evidence(payload_path(source, entry["source"]))
        if checksum != entry["sha256"]:
            raise ValueError(f"Source file changed after preparation: {entry['source']}")
        if "size_bytes" in entry and size != entry["size_bytes"]:
            raise ValueError(f"Source file size does not match manifest: {entry['source']}")
    return {
        "handoff": name,
        "source_id": source_id,
        "recipient_id": recipient_id,
        "source_folder": source.name,
        "recipient_folder": root.name,
        "manifest_sha256": manifest_hash,
        "files": offer["files"],
    }


def inspect_snapshot(root, source, name):
    snapshot = inspect_source(root, source, name)
    plan = []
    directory_entries = {}
    for entry in snapshot.pop("files"):
        previous = destination_state(root, entry["destination"], directory_entries)
        if previous is not None and previous != entry["sha256"]:
            raise ValueError(f"Conflicting destination content: {entry['destination']}")
        plan.append({**entry, "action": "skip-identical" if previous else "add"})
    return {**snapshot, "recipient_dvc_before": destination_pointers(root, plan), "plan": plan}


@contextmanager
def handoff_lock(root):
    path = root / ".nayoshi-handoff.lock"
    try:
        path.mkdir()
    except FileExistsError as exc:
        raise ValueError("Recipient is locked by another Nayoshi operation.") from exc
    try:
        yield
    finally:
        path.rmdir()


def accept(root, source, args):
    receipt_path = record_path(root, "receipt", args.handoff)
    with handoff_lock(root):
        snapshot = inspect_snapshot(root, source, args.handoff)
        receipt = {
            "schema": RECEIPT,
            "state": "accepted",
            "reviewer": text_field(args.reviewer, "reviewer"),
            "accepted_at": timestamp().isoformat(timespec="seconds"),
            **snapshot,
        }
        write_new(receipt_path, json_text(receipt))
    return {"state": "accepted", "receipt": str(receipt_path)}


def load_receipt(root, name):
    path = record_path(root, "receipt", name)
    if not path.is_file():
        raise ValueError("An accepted handoff receipt is required before merging or linking.")
    contents = path.read_bytes()
    receipt = json.loads(contents)
    if (
        not isinstance(receipt, dict)
        or receipt.get("schema") != RECEIPT
        or receipt.get("state") != "accepted"
        or receipt.get("handoff") != name
    ):
        raise ValueError("A valid accepted handoff receipt is required.")
    text_field(receipt.get("reviewer"), "reviewer")
    text_field(receipt.get("accepted_at"), "acceptance time")
    return receipt, sha256(contents).hexdigest()


def find_log(root, receipt_hash):
    directory = safe_path(root, f"{RECORDS}/merged")
    if directory.is_dir():
        marker = f"<!-- nayoshi-receipt {receipt_hash} -->"
        for path in sorted(directory.glob("*.md")):
            if not path.is_symlink() and path.is_file():
                with path.open(encoding="utf-8") as stream:
                    if stream.readline().strip() == marker:
                        return path
    return None


def make_log(root, snapshot, receipt_hash, pointers):
    now = timestamp()
    name = f"{snapshot['source_folder']}-{snapshot['recipient_folder']}-{now:%Y%m%d}"
    expected = (snapshot["source_folder"], snapshot["recipient_folder"])
    for part in expected:
        if any(ord(char) < 32 or char in "\\:" for char in part):
            raise ValueError("Folder names must be usable in the merge log filename.")
    details = [
        f"<!-- nayoshi-receipt {receipt_hash} -->",
        f"# {name}",
        "",
        f"Completed at {now.isoformat(timespec='seconds')}",
        f"Handoff ID: {snapshot['handoff']}",
        f"Source and recipient IDs: {snapshot['source_id']} → {snapshot['recipient_id']}",
        f"Accepted manifest SHA-256: {snapshot['manifest_sha256']}",
        "",
        "## Files",
        "",
        *[f"- {entry['action']}: {entry['source']} → {entry['destination']} ({entry['sha256']})"
          for entry in snapshot["plan"]],
        "",
        "## Verification",
        "",
        "All accepted destination files matched their SHA-256 checksums.",
        "Unresolved conflicts: 0.",
        *[f"- {unit}.dvc SHA-256: {checksum}" for unit, checksum in pointers.items()],
        "",
    ]
    for index in range(1, 10000):
        suffix = "" if index == 1 else f"-{index:02d}"
        path = safe_path(root, f"{RECORDS}/merged/{name}{suffix}.md")
        if not path.exists():
            return path, "\n".join(details)
    raise ValueError("No available filename for the merge log.")


def make_parents(path, root, created):
    pending = []
    for parent in path.parents:
        if parent == root or parent.is_dir():
            break
        pending.append(parent)
    for parent in reversed(pending):
        parent.mkdir()
        created.append(parent)


def apply_merge(root, source, snapshot, receipt_hash):
    changed = [entry for entry in snapshot["plan"] if entry["action"] == "add"]
    pointers = snapshot["recipient_dvc_before"]
    with tempfile.TemporaryDirectory(prefix=".nayoshi-merge-", dir=root) as directory:
        staging = Path(directory)
        for index, entry in enumerate(changed):
            incoming = staging / str(index)
            shutil.copy2(payload_path(source, entry["source"]), incoming)
            if digest(incoming) != entry["sha256"]:
                raise ValueError(f"Source changed during copy: {entry['source']}")
        name = snapshot["handoff"]
        if (
            load_receipt(root, name)[1] != receipt_hash
            or snapshot != inspect_snapshot(root, source, name)
        ):
            raise ValueError("Handoff changed during staging. Review it again.")
        with ExitStack() as rollback:
            created = []
            rollback.callback(remove_empty_directories, created)
            for index, entry in enumerate(changed):
                incoming = staging / str(index)
                target = payload_path(root, entry["destination"])
                make_parents(target, root, created)
                os.link(incoming, target)
                rollback.callback(target.unlink)
            if pointers:
                save_dvc_metadata(root, staging, pointers, rollback)
                dvc_command(root, "add", "--no-relink", *sorted(pointers))
                after = pointer_versions(root, pointers)
                for unit in pointers:
                    result = dvc_command(root, "status", "--json", f"{unit}.dvc")
                    if json.loads(result.stdout) != {} or not after.get(unit) or after[unit] == pointers[unit]:
                        raise ValueError(f"DVC verification failed for recipient {unit}/.")
            for entry in snapshot["plan"]:
                if digest(payload_path(root, entry["destination"])) != entry["sha256"]:
                    raise ValueError(f"Destination verification failed: {entry['destination']}")
            log_path, log_text = make_log(root, snapshot, receipt_hash, pointer_versions(root, pointers))
            make_parents(log_path, root, created)
            write_new(log_path, log_text)
            rollback.pop_all()
    return log_path


def remove_empty_directories(created):
    for path in reversed(created):
        if path.is_dir() and not any(path.iterdir()):
            path.rmdir()


def save_dvc_metadata(root, staging, pointers, rollback):
    for name in [".gitignore", *(f"{unit}.dvc" for unit in pointers)]:
        path = safe_path(root, name)
        if path.exists():
            backup = staging / name
            shutil.copy2(path, backup)
            rollback.callback(os.replace, backup, path)
        else:
            rollback.callback(path.unlink, missing_ok=True)


def merge(root, source, name):
    with handoff_lock(root):
        receipt, receipt_hash = load_receipt(root, name)
        existing_log = find_log(root, receipt_hash)
        if existing_log is not None:
            return {"state": "merged", "log": str(existing_log), "already_merged": True}
        snapshot = inspect_snapshot(root, source, name)
        if any(receipt.get(key) != value for key, value in snapshot.items()):
            raise ValueError("Acceptance is stale or has changed. Review the handoff again.")
        path = apply_merge(root, source, snapshot, receipt_hash)
    return {"state": "merged", "log": str(path)}


def accepted_source(root, source, name, receipt):
    snapshot = inspect_source(root, source, name)
    files = snapshot.pop("files")
    if any(receipt.get(key) != value for key, value in snapshot.items()):
        raise ValueError("Acceptance is stale or has changed. Review the handoff again.")
    plan = receipt.get("plan")
    if not isinstance(plan, list) or not all(isinstance(entry, dict) for entry in plan):
        raise ValueError("Acceptance has an invalid file list.")
    if [{key: value for key, value in entry.items() if key != "action"} for entry in plan] != files:
        raise ValueError("Accepted file list has changed. Review the handoff again.")
    return files


def link_entries(link_root, source, files):
    for entry in files:
        parent, _, name = entry["destination"].rpartition("/")
        path = safe_path(link_root, parent) / name
        target = os.path.relpath(payload_path(source, entry["source"]), path.parent)
        yield path, target


def load_link_addresses(path, recipient_id):
    if not path.exists():
        return {"schema": LINK_ADDRESSES, "recipient_id": recipient_id, "folders": {}}
    addresses = read_json(path)
    if (
        addresses.get("schema") != LINK_ADDRESSES
        or addresses.get("recipient_id") != recipient_id
        or not isinstance(addresses.get("folders"), dict)
    ):
        raise ValueError(f"Invalid link address book: {path}")
    return addresses


def save_link_addresses(path, addresses):
    contents = json_text(addresses)
    if not path.exists():
        write_new(path, contents)
        return
    with tempfile.TemporaryDirectory(dir=path.parent) as staging:
        pending = Path(staging) / path.name
        pending.write_text(contents, encoding="utf-8")
        os.replace(pending, path)


def handoff_link(root, source, name, receipt, receipt_hash, *, create=False):
    source_id = folder_id(receipt.get("source_id"))
    recipient_id = folder_id(receipt.get("recipient_id"))
    relative_directory = f"{source_id}/{name}"
    link_root = safe_path(root, f"{LINKS}/{relative_directory}")
    address_path = safe_path(root, f"{LINKS}/addresses.json")
    addresses = load_link_addresses(address_path, recipient_id)
    folders = addresses["folders"]
    if any(key != source_id and key.casefold() == source_id.casefold() for key in folders):
        raise ValueError(f"Folder ID conflicts with an existing link address: {source_id}")
    source_path = os.path.relpath(source, root)
    folder = folders.get(source_id, {
        "source_path": source_path,
        "link_directory": source_id,
        "handoffs": {},
    })
    if not isinstance(folder, dict) or not isinstance(folder.get("handoffs"), dict):
        raise ValueError(f"Invalid link address for folder {source_id}: {address_path}")
    handoffs = folder["handoffs"]
    if not create and name not in handoffs and not link_root.exists():
        return None
    if folder.get("source_path") != source_path or folder.get("link_directory") != source_id:
        raise ValueError(f"Folder ID {source_id} is already registered at a different link address.")
    files = accepted_source(root, source, name, receipt)
    entry = {
        "link_directory": relative_directory,
        "receipt_sha256": receipt_hash,
        "manifest_sha256": receipt["manifest_sha256"],
        "files": files,
    }
    result = {"state": "linked", "directory": str(link_root), "record": str(address_path)}
    if name in handoffs:
        if handoffs[name] != entry:
            raise ValueError(f"Link address conflicts with this acceptance: {link_root}")
        if link_root.is_dir():
            for path, target in link_entries(link_root, source, files):
                if not path.is_symlink() or os.readlink(path) != target:
                    raise ValueError(f"Link is missing or changed: {path}")
            if create:
                result["already_linked"] = True
            return result
        if not create:
            raise ValueError(f"Missing link directory: {link_root}")
    if link_root.exists():
        raise ValueError(f"Link directory conflicts with this acceptance: {link_root}")
    with ExitStack() as rollback:
        created = []
        rollback.callback(remove_empty_directories, created)
        make_parents(link_root, root, created)
        link_root.mkdir()
        created.append(link_root)
        for path, target in link_entries(link_root, source, files):
            make_parents(path, root, created)
            path.symlink_to(target)
            rollback.callback(path.unlink)
        if load_receipt(root, name)[1] != receipt_hash:
            raise ValueError("Acceptance changed while creating links. Review the handoff again.")
        handoffs[name] = entry
        folders[source_id] = folder
        save_link_addresses(address_path, addresses)
        rollback.pop_all()
    return result


def link(root, source, name):
    with handoff_lock(root):
        receipt, receipt_hash = load_receipt(root, name)
        return handoff_link(root, source, name, receipt, receipt_hash, create=True)


def status(root, source, name):
    if not record_path(root, "receipt", name).exists():
        return {"state": "prepared", **inspect_snapshot(root, source, name)}
    receipt, receipt_hash = load_receipt(root, name)
    existing_log = find_log(root, receipt_hash)
    if existing_log is not None:
        return {"state": "merged", "log": str(existing_log)}
    linked = handoff_link(root, source, name, receipt, receipt_hash)
    if linked is not None:
        return linked
    snapshot = inspect_snapshot(root, source, name)
    if any(receipt.get(key) != value for key, value in snapshot.items()):
        raise ValueError("Acceptance is stale. Review the handoff again.")
    return {"state": "accepted", **snapshot}


def directory(path, label):
    if path.is_symlink():
        raise ValueError(f"{label} cannot be a symlink.")
    path = path.resolve(strict=True)
    if not path.is_dir():
        raise ValueError(f"{label} must be an existing directory.")
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for name in ("prepare", "review", "accept", "link", "merge", "status"):
        command = modes.add_parser(name)
        command.add_argument("--root", required=True, type=Path)
        command.add_argument("--handoff", required=True)
        if name != "prepare":
            command.add_argument("--source", required=True, type=Path)
        if name == "accept":
            command.add_argument("--reviewer", required=True)
        if name == "prepare":
            for flag in ("--to", "--sender", "--scope", "--resume"):
                command.add_argument(flag, required=True)
            command.add_argument("--issue", action="append", default=[])
            command.add_argument("--file", action="append", default=[])
            command.add_argument("--map", action="append", nargs=2, default=[], metavar=("FROM", "TO"))
            command.add_argument(
                "--describe", action="append", nargs=3, default=[],
                metavar=("SOURCE", "DESCRIPTION", "CONTENTS"),
                help="Describe what a selected data file is for and state its content quantity.",
            )
    args = parser.parse_args()
    try:
        root = directory(args.root, "Project root")
        if args.mode == "prepare":
            result = prepare(root, args)
        else:
            if not args.source.is_absolute():
                raise ValueError("Provide an absolute --source path.")
            source = directory(args.source, "Source folder")
            if source == root or source in root.parents or root in source.parents:
                raise ValueError("The source and recipient must be distinct, non-nested folders.")
            if args.mode == "review":
                result = {"state": "review-passed", **inspect_snapshot(root, source, args.handoff)}
            elif args.mode == "accept":
                result = accept(root, source, args)
            elif args.mode == "link":
                result = link(root, source, args.handoff)
            elif args.mode == "merge":
                result = merge(root, source, args.handoff)
            else:
                result = status(root, source, args.handoff)
        print(json_text(result), end="")
    except (OSError, ValueError, yaml.YAMLError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
