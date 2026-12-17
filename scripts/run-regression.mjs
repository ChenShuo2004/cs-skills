import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

function run(command, args, extraEnv = {}) {
  console.log(`\n> ${command} ${args.join(" ")}`);
  const result = spawnSync(command, args, {
    cwd: root,
    env: { ...process.env, PYTHONUTF8: "1", ...extraEnv },
    stdio: "inherit",
    windowsHide: true,
  });

  if (result.error) {
    throw new Error(`Could not run ${command}: ${result.error.message}`);
  }
  if (result.status !== 0) {
    throw new Error(`${command} exited with code ${result.status ?? "unknown"}`);
  }
}

function canRun(command, args) {
  const result = spawnSync(command, args, { cwd: root, stdio: "ignore", windowsHide: true });
  return !result.error && result.status === 0;
}

function resolvePython() {
  const supported = ["-c", "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)"];
  const configured = process.env.CS_SKILLS_PYTHON;
  if (configured) {
    if (path.isAbsolute(configured) && !fs.existsSync(configured)) {
      throw new Error(`CS_SKILLS_PYTHON does not exist: ${configured}`);
    }
    if (!canRun(configured, supported)) {
      throw new Error(`CS_SKILLS_PYTHON must be an executable Python 3.12+ runtime: ${configured}`);
    }
    return { command: configured, prefix: [] };
  }

  for (const candidate of [
    { command: "python", prefix: [] },
    { command: "python3", prefix: [] },
    { command: "py", prefix: ["-3"] },
  ]) {
    if (canRun(candidate.command, [...candidate.prefix, ...supported])) {
      return candidate;
    }
  }

  throw new Error(
    "Python 3.12+ is required for cs-auto-videl regression tests. Install Python or set CS_SKILLS_PYTHON to its executable path, for example: $env:CS_SKILLS_PYTHON = 'C:\\Python312\\python.exe'",
  );
}

function resolvePowerShell() {
  for (const candidate of ["powershell", "pwsh"]) {
    if (canRun(candidate, ["-NoProfile", "-Command", "$PSVersionTable.PSVersion.ToString()"])) {
      return candidate;
    }
  }
  return null;
}

try {
  run(process.execPath, ["scripts/validate-skills.mjs"]);
  run(process.execPath, ["--test", "tests/skill-resources.test.mjs"]);
  run(process.execPath, ["--test", "tests/install-skills.test.mjs"]);
  run(process.execPath, ["--test", "cs-checkpoint-version/tests/checkpoint.test.mjs"]);
  run(process.execPath, ["--test", "cs-codex-image/tests/runtime.test.mjs"]);
  run(process.execPath, ["--test", "cs-code-story-video/tests/pipeline.test.mjs"]);
  run(process.execPath, ["cs-digital-human-product-video-pipeline/tests/validate-product-pack.tests.mjs"]);

  const python = resolvePython();
  run(python.command, [...python.prefix, "-m", "unittest", "discover", "-s", "cs-ppt/tests", "-p", "test_*.py", "-v"]);
  run(python.command, [...python.prefix, "-m", "unittest", "discover", "-s", "cs-code-video/tests", "-p", "test_*.py", "-v"]);
  run(python.command, [...python.prefix, "-m", "unittest", "discover", "-s", "cs-talking-head-pack/tests", "-p", "test_*.py", "-v"]);
  run(python.command, [...python.prefix, "cs-nh-skill/scripts/selftest.py"]);
  run(python.command, [...python.prefix, "cs-aigc-video/core/scripts/selftest.py"]);
  run(python.command, [...python.prefix, "-m", "unittest", "discover", "-s", "cs-video-download/tests", "-p", "test_*.py", "-v"]);
  run(python.command, [...python.prefix, "-m", "unittest", "discover", "-s", "tests", "-p", "test_models.py", "-v"]);
  run(
    python.command,
    [...python.prefix, "-m", "unittest", "discover", "-s", "cs-auto-videl/tests", "-p", "test_*.py", "-v"],
    path.isAbsolute(python.command) ? { CS_SKILLS_PYTHON: python.command } : {},
  );

  run(python.command, [...python.prefix, "-m", "unittest", "discover", "-s", "cs-guoshen/tests", "-v"]);
  if (!canRun(python.command, [...python.prefix, "-c", "import jsonschema"])) {
    throw new Error(
      "Missing Python dependency 'jsonschema' for cs-guoshen framework tests. Install with: python -m pip install -r cs-guoshen/requirements-dev.txt",
    );
  }
  for (const script of ["validate_framework.py", "test_candidates.py", "test_framework.py", "test_resource_paths.py"]) {
    run(python.command, [...python.prefix, `cs-guoshen/scripts/${script}`]);
  }

  const powerShell = resolvePowerShell();
  if (powerShell) {
    run(powerShell, ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "cs-checkpoint-version/tests/cs-checkpoint-version.tests.ps1"]);
  } else if (process.env.CS_SKILLS_REQUIRE_PWSH === "1") {
    throw new Error("PowerShell is required when CS_SKILLS_REQUIRE_PWSH=1.");
  } else {
    console.log("\n[skip] PowerShell not found; cross-platform cs-checkpoint-version Node tests already passed.");
  }

  console.log("\nAll regression checks passed.");
} catch (error) {
  console.error(`\nRegression failed: ${error.message}`);
  process.exit(1);
}
