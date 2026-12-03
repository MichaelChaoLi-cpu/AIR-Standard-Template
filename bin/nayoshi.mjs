#!/usr/bin/env node

import {
  chmodSync,
  cpSync,
  existsSync,
  lstatSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  readdirSync,
  realpathSync,
  renameSync,
  rmSync,
  rmdirSync,
  writeFileSync,
} from "node:fs";
import { dirname, isAbsolute, join, relative, resolve, sep } from "node:path";
import process from "node:process";
import { fileURLToPath } from "node:url";

const CLI_VERSION = "0.2.0";
const PACKAGE_NAME = "nayoshi";
const PACKAGE_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const NAYOSHI_SKILLS = [
  "accept-handoff",
  "initialize-project",
  "inspect-repo",
  "link-folders",
  "manage-data-version",
  "manage-git-version",
  "manage-project-registry",
  "manage-project-structure",
  "manage-stage-control",
  "merge-folders",
  "prepare-handoff",
  "setup-environment",
];
const SKILL_TARGETS = [
  { label: "Codex", parts: [".codex", "skills"] },
  { label: "Claude", parts: [".claude", "skills"] },
];
const RULE_FILES = ["AGENTS.md", "CLAUDE.md"];
const RULE_BEGIN = "<!-- nayoshi:begin -->";
const RULE_END = "<!-- nayoshi:end -->";
const FOLDER_GUIDE = "{{NAYOSHI_FOLDER_GUIDE}}";

class CliError extends Error {}

function printHelp() {
  console.log(`Nayoshi ${CLI_VERSION} skill installer

Usage:
  nayoshi --target <directory> [--force]
  nayoshi --source <checkout> --target <directory> [--force]
  nayoshi --help
  nayoshi --version

Options:
  --source <checkout>  Existing local Nayoshi checkout; intended for development/tests.
  --target <directory> Existing project root. Defaults to the current directory.
  --force              Replace existing Nayoshi skills and refresh their project rules.
  --help               Show this help.
  --version            Show the installed Nayoshi package version.

Examples:
  npx --yes github:MichaelChaoLi-cpu/AIR-Standard-Template#version/latest --target .
  npx --yes github:MichaelChaoLi-cpu/AIR-Standard-Template#version/${CLI_VERSION} --target .
  nayoshi --source ../Nayoshi --target ./my-project
`);
}

function fail(message) {
  throw new CliError(message);
}

function takeValue(args, index, option) {
  const value = args[index + 1];
  if (!value || value.startsWith("--")) {
    fail(`${option} requires a value.`);
  }
  return value;
}

function parseArgs(argv) {
  if (argv.length === 0 || argv.includes("--help")) {
    printHelp();
    process.exit(0);
  }
  if (argv.length === 1 && argv[0] === "--version") {
    console.log(CLI_VERSION);
    process.exit(0);
  }
  if (!argv[0].startsWith("--")) {
    fail(`unexpected command "${argv[0]}". Run "nayoshi --help".`);
  }

  const options = { force: false, source: "", target: process.cwd() };
  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index];
    if (arg === "--force") {
      options.force = true;
    } else if (arg === "--source") {
      options.source = takeValue(argv, index, "--source");
      index += 1;
    } else if (arg.startsWith("--source=")) {
      options.source = arg.slice("--source=".length);
    } else if (arg === "--target") {
      options.target = takeValue(argv, index, "--target");
      index += 1;
    } else if (arg.startsWith("--target=")) {
      options.target = arg.slice("--target=".length);
    } else {
      fail(`unknown option "${arg}". Run "nayoshi --help".`);
    }
  }
  options.target = resolve(options.target);
  options.source = options.source ? resolve(options.source) : PACKAGE_ROOT;
  return options;
}

function canonicalExistingDirectory(path, label) {
  if (!existsSync(path)) {
    fail(`${label} does not exist: ${path}`);
  }
  if (lstatSync(path).isSymbolicLink()) {
    fail(`${label} must not be a symlink: ${path}`);
  }
  const canonical = realpathSync(path);
  if (!lstatSync(canonical).isDirectory()) {
    fail(`${label} is not a directory: ${canonical}`);
  }
  return canonical;
}

function isWithin(path, parent) {
  const rel = relative(parent, path);
  return rel === "" || (!rel.startsWith(`..${sep}`) && rel !== ".." && !isAbsolute(rel));
}

function assertDistinctRoots(sourceRoot, targetRoot) {
  if (isWithin(sourceRoot, targetRoot) || isWithin(targetRoot, sourceRoot)) {
    fail("source and target roots must be distinct and non-nested");
  }
}

function assertNoSymlinks(root) {
  for (const entry of readdirSync(root, { withFileTypes: true })) {
    const child = join(root, entry.name);
    if (entry.isSymbolicLink()) {
      fail(`skill source contains a symlink: ${child}`);
    }
    if (entry.isDirectory()) {
      assertNoSymlinks(child);
    }
  }
}

function readSourceVersion(sourceRoot) {
  const manifestPath = join(sourceRoot, "package.json");
  if (!existsSync(manifestPath) || lstatSync(manifestPath).isSymbolicLink()) {
    fail("selected source lacks a safe package.json release manifest");
  }
  let manifest;
  try {
    manifest = JSON.parse(readFileSync(manifestPath, "utf8"));
  } catch (error) {
    fail(
      `cannot parse selected source package.json: ${
        error instanceof Error ? error.message : String(error)
      }`,
    );
  }
  if (
    !manifest ||
    typeof manifest !== "object" ||
    manifest.name !== PACKAGE_NAME ||
    typeof manifest.version !== "string"
  ) {
    fail(`selected source package.json must identify package ${PACKAGE_NAME} with a version`);
  }
  if (manifest.version !== CLI_VERSION) {
    fail(
      `installer version ${CLI_VERSION} does not match selected source version ${manifest.version}`,
    );
  }
  return manifest.version;
}

function discoverSkills(sourceRoot) {
  const sources = [];
  for (const target of SKILL_TARGETS) {
    const skillsRoot = join(sourceRoot, ...target.parts);
    if (!existsSync(skillsRoot) || lstatSync(skillsRoot).isSymbolicLink()) {
      fail(`selected source does not contain a safe ${target.parts.join("/")} directory`);
    }
    for (const name of NAYOSHI_SKILLS) {
      const skillRoot = join(skillsRoot, name);
      if (!existsSync(skillRoot) || !lstatSync(skillRoot).isDirectory()) {
        fail(`selected source lacks ${target.label} skill ${name}`);
      }
      assertNoSymlinks(skillRoot);
      if (!existsSync(join(skillRoot, "SKILL.md"))) {
        fail(`${target.label} skill ${name} lacks SKILL.md`);
      }
    }
    sources.push({ ...target, skillsRoot });
  }
  return sources;
}

function ensureDestination(targetRoot, parts) {
  let current = targetRoot;
  for (const part of parts) {
    current = join(current, part);
    if (lstatSync(current, { throwIfNoEntry: false })?.isSymbolicLink()) {
      fail(`refusing to install through symlink: ${current}`);
    }
    mkdirSync(current, { recursive: true });
  }
  return current;
}

function readTextFile(path, label) {
  const stat = lstatSync(path, { throwIfNoEntry: false });
  if (stat && !stat.isFile()) {
    fail(`refusing to use unsafe ${label}: ${path}`);
  }
  if (!stat) {
    return { path, label, original: null };
  }
  const bytes = readFileSync(path);
  const original = bytes.toString("utf8");
  if (!Buffer.from(original, "utf8").equals(bytes)) {
    fail(`${label} is not valid UTF-8: ${path}`);
  }
  return { path, label, original, mode: stat.mode & 0o777 };
}

function textUpdate(file, content) {
  const status = file.original === content ? "unchanged" : file.original === null ? "created" : "updated";
  return { ...file, content, status };
}

function prepareGitignore(targetRoot) {
  const file = readTextFile(join(targetRoot, ".gitignore"), ".gitignore");
  const original = file.original ?? "";
  const lines = new Set(original.split(/\r?\n/).map((line) => line.trim()).filter(Boolean));
  const coverage = {
    ".codex/skills/": [".codex/skills/", "/.codex/skills/", ".codex/", "/.codex/"],
    ".claude/skills/": [".claude/skills/", "/.claude/skills/", ".claude/", "/.claude/"],
    "/.nayoshi-links/": ["/.nayoshi-links/", ".nayoshi-links/"],
  };
  const missing = Object.entries(coverage).filter(
    ([, candidates]) => !candidates.some((candidate) => lines.has(candidate)),
  ).map(([pattern]) => pattern);
  if (missing.length === 0) {
    return textUpdate(file, original);
  }
  const separator = original && !original.endsWith("\n") ? "\n" : "";
  const heading = original.trim() ? "\n# Nayoshi local files\n" : "# Nayoshi local files\n";
  return textUpdate(file, `${original}${separator}${heading}${missing.join("\n")}\n`);
}

function renderFolderGuide(sourceRoot) {
  const path = join(
    sourceRoot, ".codex", "skills", "initialize-project", "references", "project-layout.json",
  );
  const file = readTextFile(path, "project layout");
  const layout = JSON.parse(file.original ?? "null");
  if (!layout || typeof layout !== "object" || Array.isArray(layout)) {
    fail("selected source lacks a valid project layout");
  }
  const folders = Object.entries(layout);
  if (!folders.length || folders.some(([name, purpose]) =>
    !/^(?:\.?[a-z][a-z0-9-]*\/)*\.?[a-z][a-z0-9-]*$/.test(name)
    || typeof purpose !== "string" || !purpose.trim() || /[|\r\n]/.test(purpose)
  )) {
    fail("selected source has an invalid folder name or purpose");
  }
  return [
    "| Folder | What goes here |",
    "|---|---|",
    ...folders.map(([name, purpose]) => `| \`${name}/\` | ${purpose} |`),
  ].join("\n");
}

function prepareAgentRules(sourceRoot, targetRoot, name, folderGuide) {
  const template = readTextFile(join(sourceRoot, "templates", "project", name), `${name} template`);
  let body = template.original?.trimEnd();
  if (!body || body.split(FOLDER_GUIDE).length !== 2 || body.includes(RULE_BEGIN) || body.includes(RULE_END)) {
    fail(`missing or invalid ${name} template in the selected source`);
  }
  body = body.replace(FOLDER_GUIDE, () => folderGuide);
  const file = readTextFile(join(targetRoot, name), name);
  const original = file.original ?? "";
  const begin = original.indexOf(RULE_BEGIN);
  const end = original.indexOf(RULE_END);
  const hasBlock = begin !== -1 || end !== -1;
  let before = original;
  let after = "";
  const newline = original.includes("\r\n") ? "\r\n" : "\n";
  if (hasBlock) {
    before = original.slice(0, begin);
    after = original.slice(end + RULE_END.length);
    if (
      begin === -1 || end < begin + RULE_BEGIN.length
      || original.lastIndexOf(RULE_BEGIN) !== begin || original.lastIndexOf(RULE_END) !== end
      || (before && !before.endsWith("\n"))
      || !/^\r?\n/.test(original.slice(begin + RULE_BEGIN.length))
      || !original.slice(0, end).endsWith("\n")
      || (after && !/^\r?\n/.test(after))
    ) {
      fail(`${name} has malformed or duplicate Nayoshi markers`);
    }
  }
  if (name === "CLAUDE.md" && hasAgentsImport(before + after)) {
    body = body.replace(/^@AGENTS\.md\r?\n(?:\r?\n)?/, "");
  }
  const block = [RULE_BEGIN, body.replace(/\r?\n/g, newline), RULE_END].join(newline);
  if (hasBlock) {
    return textUpdate(file, before + block + after);
  }
  const gap = original ? (original.endsWith("\n") ? newline : newline.repeat(2)) : "";
  return textUpdate(file, original + gap + block + newline);
}

function hasAgentsImport(content) {
  let fence = null;
  for (const line of content.split(/\r?\n/)) {
    const delimiter = line.match(/^ {0,3}(\x60{3,}|~{3,})(.*)$/);
    if (delimiter) {
      const [, marker, rest] = delimiter;
      if (!fence) {
        fence = marker;
      } else if (marker[0] === fence[0] && marker.length >= fence.length && !rest.trim()) {
        fence = null;
      }
    } else if (!fence && /^ {0,3}@(?:\.\/)?AGENTS\.md[ \t]*$/.test(line)) {
      return true;
    }
  }
  return false;
}

function installSkills(sources, targetRoot, force, sourceVersion, updates) {
  const destinations = sources.map((source) => ({
    ...source,
    destination: ensureDestination(targetRoot, source.parts),
  }));
  const conflicts = [];
  for (const target of destinations) {
    for (const name of NAYOSHI_SKILLS) {
      const destination = join(target.destination, name);
      const stat = lstatSync(destination, { throwIfNoEntry: false });
      if (stat) {
        if (stat.isSymbolicLink()) {
          fail(`refusing to replace symlinked ${target.label} skill: ${name}`);
        }
        conflicts.push({ target, name });
      }
    }
  }
  if (conflicts.length > 0 && !force) {
    fail("Nayoshi skills already exist. Re-run with --force to replace only Nayoshi skills.");
  }

  const manifestPath = join(targetRoot, ".codex", "nayoshi-install.json");
  const manifestPayload = {
    schema: "nayoshi-install/1",
    package: PACKAGE_NAME,
    version: sourceVersion,
    releaseBranch: `version/${sourceVersion}`,
    latestBranch: "version/latest",
    skills: [...NAYOSHI_SKILLS],
    targets: SKILL_TARGETS.map((target) => target.label.toLowerCase()),
    message: "生在744番地。",
  };
  const manifest = textUpdate(
    readTextFile(manifestPath, "installer manifest"),
    `${JSON.stringify(manifestPayload, null, 2)}\n`,
  );
  const files = [manifest, ...updates].filter((file) => file.status !== "unchanged");

  const transactionRoot = mkdtempSync(join(targetRoot, ".nayoshi-install-"));
  const incomingRoot = join(transactionRoot, "incoming");
  const backupRoot = join(transactionRoot, "backup");
  const installed = [];
  const backedUp = [];
  let keepBackup = false;

  try {
    for (const [index, file] of files.entries()) {
      file.incoming = join(transactionRoot, `file-${index}`);
      file.backup = join(backupRoot, `file-${index}`);
      writeFileSync(file.incoming, file.content, "utf8");
      if (file.mode !== undefined) {
        chmodSync(file.incoming, file.mode);
      }
    }

    for (const [targetIndex, target] of destinations.entries()) {
      for (const name of NAYOSHI_SKILLS) {
        const incoming = join(incomingRoot, String(targetIndex), name);
        mkdirSync(dirname(incoming), { recursive: true });
        cpSync(join(target.skillsRoot, name), incoming, {
          errorOnExist: true,
          force: false,
          recursive: true,
        });
        assertNoSymlinks(incoming);
      }
    }

    for (const conflict of conflicts) {
      const targetIndex = destinations.indexOf(conflict.target);
      const backup = join(backupRoot, String(targetIndex), conflict.name);
      mkdirSync(dirname(backup), { recursive: true });
      renameSync(join(conflict.target.destination, conflict.name), backup);
      backedUp.push({ ...conflict, backup });
    }
    for (const [targetIndex, target] of destinations.entries()) {
      for (const name of NAYOSHI_SKILLS) {
        renameSync(join(incomingRoot, String(targetIndex), name), join(target.destination, name));
        installed.push({ target, name });
      }
    }

    for (const file of files) {
      if (readTextFile(file.path, file.label).original !== file.original) {
        fail(`${file.label} changed during installation: ${file.path}`);
      }
      if (file.original !== null) {
        mkdirSync(backupRoot, { recursive: true });
        renameSync(file.path, file.backup);
        file.backedUp = true;
      }
      renameSync(file.incoming, file.path);
      file.installed = true;
    }
  } catch (error) {
    try {
      for (const file of files.reverse()) {
        if (file.installed) rmSync(file.path, { force: true });
        if (file.backedUp) renameSync(file.backup, file.path);
      }
      for (const item of installed.reverse()) {
        rmSync(join(item.target.destination, item.name), { force: true, recursive: true });
      }
      for (const item of backedUp.reverse()) {
        renameSync(item.backup, join(item.target.destination, item.name));
      }
    } catch (rollbackError) {
      keepBackup = true;
      fail(`could not restore the installation; backups retained at ${transactionRoot}: ${rollbackError.message}`);
    }
    throw error;
  } finally {
    if (!keepBackup) rmSync(transactionRoot, { force: true, recursive: true });
  }

  return { manifest: manifestPath, replaced: conflicts.length };
}

function withInstallLock(targetRoot, install) {
  const lock = join(targetRoot, ".nayoshi-install.lock");
  try {
    mkdirSync(lock);
  } catch (error) {
    if (error.code === "EEXIST") fail(`another installer holds the lock: ${lock}`);
    throw error;
  }
  try {
    return install();
  } finally {
    rmdirSync(lock);
  }
}

function main() {
  const options = parseArgs(process.argv.slice(2));
  const targetRoot = canonicalExistingDirectory(options.target, "target project");
  const sourceRoot = canonicalExistingDirectory(options.source, "Nayoshi source");
  assertDistinctRoots(sourceRoot, targetRoot);
  const sourceVersion = readSourceVersion(sourceRoot);
  const sources = discoverSkills(sourceRoot);
  const folderGuide = renderFolderGuide(sourceRoot);
  const { installation, gitignore, rules } = withInstallLock(targetRoot, () => {
    const gitignore = prepareGitignore(targetRoot);
    const rules = RULE_FILES.map((name) => prepareAgentRules(sourceRoot, targetRoot, name, folderGuide));
    const updates = [gitignore, ...rules];
    const installation = installSkills(sources, targetRoot, options.force, sourceVersion, updates);
    return { installation, gitignore, rules };
  });

  console.log("Nayoshi Codex and Claude skills installed.");
  console.log(
    `Source:    ${sourceRoot === PACKAGE_ROOT ? `bundled:${sourceVersion}` : `local:${sourceRoot}`}`,
  );
  console.log(`Target:    ${targetRoot}`);
  console.log(`Installed: ${NAYOSHI_SKILLS.length} skill(s) for each agent`);
  console.log(`Replaced:  ${installation.replaced}`);
  console.log(`Manifest:  ${installation.manifest}`);
  console.log(`Git ignore: ${gitignore.status} (${gitignore.path})`);
  for (const rule of rules) {
    console.log(`${rule.label}: ${rule.status}`);
  }
  console.log(`Installed version: ${sourceVersion}`);
  console.log("生在744番地。");
}

try {
  main();
} catch (error) {
  console.error(`Error: ${error instanceof Error ? error.message : String(error)}`);
  process.exitCode = 1;
}
