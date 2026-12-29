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
    "Python 3.12+ is required for the regression suite. Install Python or set CS_SKILLS_PYTHON to its executable path, for example: $env:CS_SKILLS_PYTHON = 'C:\\Python312\\python.exe'",
  );
}

try {
  run(process.execPath, ["scripts/validate-skills.mjs"]);
  run(process.execPath, ["--test", "tests/skill-resources.test.mjs"]);
  run(process.execPath, ["--test", "tests/install-skills.test.mjs"]);

  const python = resolvePython();
  run(python.command, [...python.prefix, "-m", "unittest", "discover", "-s", "cs-ppt/tests", "-p", "test_*.py", "-v"]);
  run(python.command, [...python.prefix, "cs-aigc-video/core/scripts/selftest.py"]);
  run(python.command, [...python.prefix, "-m", "unittest", "discover", "-s", "cs-video-download/tests", "-p", "test_*.py", "-v"]);
  run(python.command, [...python.prefix, "-m", "unittest", "discover", "-s", "tests", "-p", "test_models.py", "-v"]);

  console.log("\nAll regression checks passed.");
} catch (error) {
  console.error(`\nRegression failed: ${error.message}`);
  process.exit(1);
}
