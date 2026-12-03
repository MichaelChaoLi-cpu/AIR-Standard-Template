import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import {
  existsSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  readdirSync,
  rmSync,
  symlinkSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const repoRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const cli = join(repoRoot, "bin", "nayoshi.mjs");
const expectedSkills = [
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

function run(...args) {
  return spawnSync(process.execPath, [cli, ...args], {
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
  });
}

function makeTempRoot() {
  return mkdtempSync(join(tmpdir(), "nayoshi-installer-test-"));
}

function skillNames(root, agent) {
  return readdirSync(join(root, agent, "skills")).sort();
}

test("reports version and GitHub npx installation commands", () => {
  const version = run("--version");
  assert.equal(version.status, 0, version.stderr);
  assert.equal(version.stdout.trim(), "0.2.0");

  const help = run("--help");
  assert.equal(help.status, 0, help.stderr);
  assert.match(help.stdout, /AIR-Standard-Template#version\/latest --target \./);
  assert.match(help.stdout, /AIR-Standard-Template#version\/0\.2\.0 --target \./);
});

test("keeps package and release metadata aligned", () => {
  const manifest = JSON.parse(readFileSync(join(repoRoot, "package.json"), "utf8"));
  assert.equal(manifest.name, "nayoshi");
  assert.equal(manifest.version, "0.2.0");
  assert.equal(manifest.nayoshi.latestRef, "version/latest");
  assert.equal(manifest.bin.nayoshi, "./bin/nayoshi.mjs");
});

test("installs both agent skill sets and preserves unrelated skills", () => {
  const root = makeTempRoot();
  try {
    for (const agent of [".codex", ".claude"]) {
      const other = join(root, agent, "skills", "team-private-skill");
      mkdirSync(other, { recursive: true });
      writeFileSync(join(other, "SKILL.md"), "keep\n", "utf8");
    }

    const result = run("--target", root);
    assert.equal(result.status, 0, result.stderr);
    assert.match(result.stdout, /^AGENTS\.md: created$/m);
    assert.match(result.stdout, /^CLAUDE\.md: created$/m);
    assert.equal(result.stdout.trim().split("\n").at(-2), "Installed version: 0.2.0");
    assert.equal(result.stdout.trim().split("\n").at(-1), "生在744番地。");

    for (const agent of [".codex", ".claude"]) {
      assert.deepEqual(skillNames(root, agent), [...expectedSkills, "team-private-skill"].sort());
      assert.equal(
        readFileSync(join(root, agent, "skills", "team-private-skill", "SKILL.md"), "utf8"),
        "keep\n",
      );
      for (const name of expectedSkills) {
        assert.equal(existsSync(join(root, agent, "skills", name, "SKILL.md")), true);
      }
    }

    const installManifest = JSON.parse(
      readFileSync(join(root, ".codex", "nayoshi-install.json"), "utf8"),
    );
    assert.equal(installManifest.schema, "nayoshi-install/1");
    assert.equal(installManifest.package, "nayoshi");
    assert.equal(installManifest.version, "0.2.0");
    assert.equal(installManifest.releaseBranch, "version/0.2.0");
    assert.equal(installManifest.latestBranch, "version/latest");
    assert.deepEqual(installManifest.skills, expectedSkills);
    assert.deepEqual(installManifest.targets, ["codex", "claude"]);
    assert.equal(installManifest.message, "生在744番地。");

    const gitignore = readFileSync(join(root, ".gitignore"), "utf8");
    assert.match(gitignore, /^\.codex\/skills\/$/m);
    assert.match(gitignore, /^\.claude\/skills\/$/m);
    assert.match(gitignore, /^\/\.nayoshi-links\/$/m);
    const agents = readFileSync(join(root, "AGENTS.md"), "utf8");
    const claude = readFileSync(join(root, "CLAUDE.md"), "utf8");
    assert.match(agents, /^<!-- nayoshi:begin -->\n/);
    assert.match(agents, /initialize-project/);
    assert.match(claude, /^@AGENTS\.md$/m);
    assert.match(claude, /<!-- nayoshi:end -->\n$/);
    for (const path of ["docs", "data", "rsc", "etc"]) {
      assert.equal(existsSync(join(root, path)), false);
    }
  } finally {
    rmSync(root, { force: true, recursive: true });
  }
});

test("updates only Nayoshi rule blocks and keeps a team-defined AGENTS import", () => {
  const root = makeTempRoot();
  try {
    const agents = join(root, "AGENTS.md");
    const claude = join(root, "CLAUDE.md");
    const before = "# Team rules\r\nKeep this exact text.  \r\n\r\n";
    const after = "\r\n\r\n## Lab instructions\r\nKeep the ending too.";
    const claudeRules = "# Lab rules\n\n@./AGENTS.md\n\nKeep local guidance.\n";
    writeFileSync(agents, before + "<!-- nayoshi:begin -->\r\nOld rule\r\n<!-- nayoshi:end -->" + after);
    writeFileSync(claude, claudeRules);

    const first = run("--target", root);
    assert.equal(first.status, 0, first.stderr);
    assert.match(first.stdout, /^AGENTS\.md: updated$/m);
    assert.match(first.stdout, /^CLAUDE\.md: updated$/m);
    const agentsUpdated = readFileSync(agents, "utf8");
    const claudeUpdated = readFileSync(claude, "utf8");
    assert.equal(agentsUpdated.startsWith(before), true);
    assert.equal(agentsUpdated.endsWith(after), true);
    assert.doesNotMatch(agentsUpdated, /Old rule|(?<!\r)\n/);
    assert.equal(claudeUpdated.startsWith(claudeRules), true);
    assert.equal(claudeUpdated.match(/^@(?:\.\/)?AGENTS\.md$/gm)?.length, 1);

    const reinstall = run("--target", root, "--force");
    assert.equal(reinstall.status, 0, reinstall.stderr);
    assert.match(reinstall.stdout, /^AGENTS\.md: unchanged$/m);
    assert.match(reinstall.stdout, /^CLAUDE\.md: unchanged$/m);
    assert.equal(readFileSync(agents, "utf8"), agentsUpdated);
    assert.equal(readFileSync(claude, "utf8"), claudeUpdated);
  } finally {
    rmSync(root, { force: true, recursive: true });
  }
});

test("refuses incomplete or duplicate markers before changing the project", () => {
  const root = makeTempRoot();
  try {
    const agents = join(root, "AGENTS.md");
    const claude = join(root, "CLAUDE.md");
    const original = "# Team rules\n";
    writeFileSync(agents, original, "utf8");
    for (const malformed of [
      "<!-- nayoshi:begin -->\nMissing closing marker\n",
      "<!-- nayoshi:begin -->\n<!-- nayoshi:end -->\n<!-- nayoshi:begin -->\n",
    ]) {
      writeFileSync(claude, malformed, "utf8");
      const result = run("--target", root, "--force");
      assert.equal(result.status, 1);
      assert.match(result.stderr, /CLAUDE\.md has malformed or duplicate Nayoshi markers/);
      assert.equal(readFileSync(agents, "utf8"), original);
      assert.equal(readFileSync(claude, "utf8"), malformed);
      assert.equal(existsSync(join(root, ".gitignore")), false);
      assert.equal(existsSync(join(root, ".codex")), false);
    }
  } finally {
    rmSync(root, { force: true, recursive: true });
  }
});

test("rejects a symlink at a project rule path, including a dangling link", {
  skip: process.platform === "win32",
}, () => {
  const root = makeTempRoot();
  try {
    const deferred = join(root, "not-created.md");
    symlinkSync(deferred, join(root, "CLAUDE.md"));
    const result = run("--target", root);
    assert.equal(result.status, 1);
    assert.match(result.stderr, /unsafe CLAUDE\.md/);
    assert.equal(existsSync(deferred), false);
    assert.equal(existsSync(join(root, "AGENTS.md")), false);
    assert.equal(existsSync(join(root, ".claude")), false);
  } finally {
    rmSync(root, { force: true, recursive: true });
  }
});

test("restores existing skills and project files if writing CLAUDE.md fails", () => {
  const root = makeTempRoot();
  try {
    assert.equal(run("--target", root).status, 0);
    const previous = {
      "AGENTS.md": "# Team rules for both agents\n",
      "CLAUDE.md": "# Team rules for Claude\n",
      ".gitignore": "team-cache/\n",
      ".codex/nayoshi-install.json": '{"version":"0.1.0","local":true}\n',
      ".codex/skills/initialize-project/SKILL.md": "# Local skill edit\n",
    };
    for (const [name, content] of Object.entries(previous)) {
      writeFileSync(join(root, name), content, "utf8");
    }
    const shim = join(root, "fail-write.cjs");
    writeFileSync(shim, [
      'const fs = require("node:fs");',
      'const path = require("node:path");',
      "const rename = fs.renameSync;",
      "fs.renameSync = (source, target) => {",
      '  if (path.basename(target) === "CLAUDE.md" && /^file-\\d+$/.test(path.basename(source))',
      '      && path.basename(path.dirname(source)).startsWith(".nayoshi-install-")) {',
      '    throw new Error("simulated rule write failure");',
      "  }",
      "  return rename(source, target);",
      "};",
      'require("node:module").syncBuiltinESMExports();',
    ].join("\n"), "utf8");
    const result = spawnSync(process.execPath, ["--require", shim, cli, "--target", root, "--force"], {
      encoding: "utf8",
    });
    assert.equal(result.status, 1);
    assert.match(result.stderr, /simulated rule write failure/);
    for (const [name, content] of Object.entries(previous)) {
      assert.equal(readFileSync(join(root, name), "utf8"), content, name);
    }
    assert.equal(readdirSync(root).some((name) => name.startsWith(".nayoshi-install")), false);
  } finally {
    rmSync(root, { force: true, recursive: true });
  }
});

test("requires force only for Nayoshi conflicts", () => {
  const root = makeTempRoot();
  try {
    const firstInstall = run("--target", root);
    assert.equal(firstInstall.status, 0, firstInstall.stderr);
    const managedSkill = join(root, ".codex", "skills", "initialize-project", "SKILL.md");
    const otherSkill = join(root, ".codex", "skills", "another-skill");
    writeFileSync(managedSkill, "local change\n", "utf8");
    mkdirSync(otherSkill);
    writeFileSync(join(otherSkill, "SKILL.md"), "preserve\n", "utf8");

    const blocked = run("--target", root);
    assert.equal(blocked.status, 1);
    assert.match(blocked.stderr, /already exist/);
    assert.equal(readFileSync(managedSkill, "utf8"), "local change\n");

    const forced = run("--target", root, "--force");
    assert.equal(forced.status, 0, forced.stderr);
    assert.notEqual(readFileSync(managedSkill, "utf8"), "local change\n");
    assert.equal(readFileSync(join(otherSkill, "SKILL.md"), "utf8"), "preserve\n");
  } finally {
    rmSync(root, { force: true, recursive: true });
  }
});

test("merges .gitignore without replacing content and is idempotent", () => {
  const root = makeTempRoot();
  try {
    const gitignorePath = join(root, ".gitignore");
    writeFileSync(gitignorePath, "node_modules/\n", "utf8");
    const firstInstall = run("--target", root);
    assert.equal(firstInstall.status, 0, firstInstall.stderr);
    const first = readFileSync(gitignorePath, "utf8");
    assert.match(first, /^node_modules\/$/m);
    assert.equal(first.match(/^\.codex\/skills\/$/gm)?.length, 1);
    assert.equal(first.match(/^\.claude\/skills\/$/gm)?.length, 1);

    const secondInstall = run("--target", root, "--force");
    assert.equal(secondInstall.status, 0, secondInstall.stderr);
    assert.equal(readFileSync(gitignorePath, "utf8"), first);
  } finally {
    rmSync(root, { force: true, recursive: true });
  }
});

test("rejects unsafe .gitignore before installing", () => {
  const root = makeTempRoot();
  try {
    mkdirSync(join(root, ".gitignore"));
    const result = run("--target", root);
    assert.equal(result.status, 1);
    assert.match(result.stderr, /unsafe \.gitignore/);
    assert.equal(existsSync(join(root, ".codex")), false);
    assert.equal(existsSync(join(root, ".claude")), false);
  } finally {
    rmSync(root, { force: true, recursive: true });
  }
});

test("rejects unsafe installer manifests without replacing skills", () => {
  const root = makeTempRoot();
  try {
    assert.equal(run("--target", root).status, 0);
    const managedSkill = join(root, ".codex", "skills", "inspect-repo", "SKILL.md");
    writeFileSync(managedSkill, "local change\n", "utf8");
    const manifest = join(root, ".codex", "nayoshi-install.json");
    rmSync(manifest);
    mkdirSync(manifest);

    const result = run("--target", root, "--force");
    assert.equal(result.status, 1);
    assert.match(result.stderr, /unsafe installer manifest/);
    assert.equal(readFileSync(managedSkill, "utf8"), "local change\n");
  } finally {
    rmSync(root, { force: true, recursive: true });
  }
});

test("rejects source version mismatches and nested targets", () => {
  const root = makeTempRoot();
  const source = join(root, "source");
  const target = join(root, "target");
  try {
    mkdirSync(source);
    mkdirSync(target);
    writeFileSync(
      join(source, "package.json"),
      '{"name":"nayoshi","version":"9.9.9"}\n',
      "utf8",
    );
    const mismatch = run("--source", source, "--target", target);
    assert.equal(mismatch.status, 1);
    assert.match(mismatch.stderr, /installer version 0\.2\.0.*selected source version 9\.9\.9/);

    const nested = join(repoRoot, ".nested-installer-target");
    mkdirSync(nested, { recursive: true });
    try {
      const nestedResult = run("--target", nested);
      assert.equal(nestedResult.status, 1);
      assert.match(nestedResult.stderr, /distinct and non-nested/);
    } finally {
      rmSync(nested, { force: true, recursive: true });
    }
  } finally {
    rmSync(root, { force: true, recursive: true });
  }
});

test("ships English, Chinese, and Japanese documentation", () => {
  const localizedMessages = {
    "README.md": "Born at No. 744.",
    "README-ZH.md": "生在744番地。",
    "README-JP.md": "744番地に生まれた。",
  };
  for (const [name, message] of Object.entries(localizedMessages)) {
    const content = readFileSync(join(repoRoot, name), "utf8");
    assert.match(content, /Nayoshi/);
    assert.match(content, /0\.2\.0/);
    assert.equal(content.includes(message), true);
  }
});
