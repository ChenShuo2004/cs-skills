import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
test("installer preserves conflicts, backs up updates, verifies files and skips duplicates", () => {
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), "cs-install-test-"));
  const target = path.join(temp, "skills");
  const run = (...args) => spawnSync(process.execPath, [path.join(root, "scripts/install-skills.mjs"), "--target", target, ...args], { encoding: "utf8", windowsHide: true });
  try {
    assert.equal(run("--dry-run", "cs-run").status, 0);
    assert.equal(fs.existsSync(target), false);
    assert.equal(run("unknown-skill").status, 2);
    assert.equal(fs.existsSync(target), false);
    const first = run("cs-run", "cs-writer");
    assert.equal(first.status, 0, first.stderr);
    assert.deepEqual(JSON.parse(first.stdout).skills.map((s) => s.action), ["installed", "installed"]);
    const installed = path.join(target, "cs-run/SKILL.md");
    const before = fs.statSync(installed).mtimeMs;
    const again = run("cs-run", "cs-writer");
    assert.equal(again.status, 0, again.stderr);
    assert.ok(JSON.parse(again.stdout).skills.every((s) => s.action === "unchanged"));
    assert.equal(fs.statSync(installed).mtimeMs, before);
    fs.writeFileSync(installed, "local custom copy");
    fs.writeFileSync(path.join(target, "cs-run/custom.txt"), "custom asset");
    assert.equal(run("--check", "cs-run").status, 1);
    assert.equal(run("cs-run").status, 1);
    assert.equal(fs.readFileSync(installed, "utf8"), "local custom copy");
    const updated = run("--update", "cs-run");
    assert.equal(updated.status, 0, updated.stderr);
    const backup = JSON.parse(updated.stdout).skills[0].backup;
    assert.equal(fs.readFileSync(path.join(backup, "SKILL.md"), "utf8"), "local custom copy");
    assert.equal(fs.readFileSync(path.join(backup, "custom.txt"), "utf8"), "custom asset");
    assert.equal(run("--check", "cs-run", "cs-writer").status, 0);
    // Windows 目录被应用持有时，模拟 EPERM，仍须先备份再同步文件。
    fs.writeFileSync(installed, "locked directory custom copy");
    fs.writeFileSync(path.join(target, "cs-run/extra.txt"), "extra asset");
    const preload = path.join(temp, "locked.cjs");
    fs.writeFileSync(preload, `const fs = require('node:fs'); const rename = fs.renameSync; fs.renameSync = function(from, to) { if (from === ${JSON.stringify(path.join(target, "cs-run"))}) { const error = new Error('locked'); error.code = 'EPERM'; throw error; } return rename.apply(this, arguments); };`);
    const locked = spawnSync(process.execPath, ["--require", preload, path.join(root, "scripts/install-skills.mjs"), "--target", target, "--update", "cs-run"], { encoding: "utf8", windowsHide: true });
    assert.equal(locked.status, 0, locked.stderr);
    const lockedBackup = JSON.parse(locked.stdout).skills[0].backup;
    assert.equal(fs.readFileSync(path.join(lockedBackup, "SKILL.md"), "utf8"), "locked directory custom copy");
    assert.equal(fs.readFileSync(path.join(lockedBackup, "extra.txt"), "utf8"), "extra asset");
    assert.equal(run("--check", "cs-run").status, 0);
    const foreign = path.join(temp, "foreign");
    fs.mkdirSync(foreign);
    fs.symlinkSync(foreign, path.join(target, "cs-sue-xu"), "junction");
    assert.equal(run("--update", "cs-sue-xu").status, 1);
    assert.equal(fs.realpathSync(path.join(target, "cs-sue-xu")), fs.realpathSync(foreign));

    // .DS_Store 不应破坏 --check 校验，且 --all-hosts 应一次同步多个宿主目录。
    fs.writeFileSync(path.join(target, "cs-run/.DS_Store"), "finder-metadata");
    assert.equal(run("--check", "cs-run").status, 0);

    const hostA = path.join(temp, "host-a");
    const hostB = path.join(temp, "host-b");
    const multiEnv = { ...process.env, CS_SKILLS_ALL_TARGETS: [hostA, hostB].join(path.delimiter) };
    const multi = spawnSync(process.execPath, [path.join(root, "scripts/install-skills.mjs"), "--all-hosts", "cs-run"], { encoding: "utf8", env: multiEnv, windowsHide: true });
    assert.equal(multi.status, 0, multi.stderr);
    assert.equal(JSON.parse(multi.stdout).targets.length, 2);
    const multiCheck = spawnSync(process.execPath, [path.join(root, "scripts/install-skills.mjs"), "--all-hosts", "--check", "cs-run"], { encoding: "utf8", env: multiEnv, windowsHide: true });
    assert.equal(multiCheck.status, 0, multiCheck.stderr);

    // --pack 分组安装：默认 core (8)、extras (1)、all (9)，非法 pack 返回 2。
    const packTarget = path.join(temp, "pack-check");
    const runPack = (...args) => spawnSync(process.execPath, [path.join(root, "scripts/install-skills.mjs"), "--target", packTarget, ...args], { encoding: "utf8", windowsHide: true });
    for (const pack of ["unknown", "ip", "core,ip"]) {
      assert.equal(runPack("--dry-run", "--pack", pack).status, 2);
    }
    const defaultCore = JSON.parse(runPack("--dry-run").stdout).skills.map((s) => s.name);
    assert.equal(defaultCore.length, 8);
    assert.ok(defaultCore.includes("cs-film-director"));
    assert.ok(!defaultCore.includes("cs-sue-xu"));
    const extrasPack = JSON.parse(runPack("--dry-run", "--pack", "extras").stdout).skills.map((s) => s.name).sort();
    assert.deepEqual(extrasPack, ["cs-sue-xu"]);
    assert.equal(JSON.parse(runPack("--dry-run", "--pack", "core,extras").stdout).skills.length, 9);
    assert.equal(JSON.parse(runPack("--dry-run", "--pack", "all").stdout).skills.length, 9);
    assert.equal(runPack("cs-sue-xu").status, 0);
    assert.equal(runPack("cs-aigc-video").status, 0);
    const moduleDir = path.join(packTarget, "cs-aigc-video/core/styles/huichang-pixar");
    for (const resource of ["README.md", "assets/style-anchor-grid.jpg", "scripts/build_prompt.py"]) {
      assert.ok(fs.statSync(path.join(moduleDir, resource)).size > 0);
    }
    assert.equal(runPack("huichang-skill").status, 2);
  } finally {
    assert.ok(path.dirname(temp) === os.tmpdir() && path.basename(temp).startsWith("cs-install-test-"));
    const foreignLink = path.join(target, "cs-sue-xu");
    if (fs.lstatSync(foreignLink, { throwIfNoEntry: false })?.isSymbolicLink()) fs.unlinkSync(foreignLink);
    fs.rmSync(temp, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 });
  }
});
