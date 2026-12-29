import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { validateLinkedResources } from "./skill-resources.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const errors = [];

function readText(relativePath) {
  const absolutePath = path.join(root, relativePath);
  if (!fs.existsSync(absolutePath)) {
    errors.push(`Missing required file: ${relativePath}`);
    return "";
  }
  return fs.readFileSync(absolutePath, "utf8");
}

function readJson(fileName) {
  const relativePath = path.join("tests", "fixtures", fileName);
  const text = readText(relativePath);
  try {
    return JSON.parse(text);
  } catch (error) {
    errors.push(`Invalid JSON in ${relativePath}: ${error.message}`);
    return null;
  }
}

function parseScalar(value) {
  const trimmed = value.trim();
  if (trimmed.startsWith('"') && trimmed.endsWith('"')) {
    try {
      return JSON.parse(trimmed);
    } catch {
      return trimmed.slice(1, -1);
    }
  }
  if (trimmed.startsWith("'") && trimmed.endsWith("'")) {
    return trimmed.slice(1, -1).replace(/''/g, "'");
  }
  return trimmed;
}

function parseFrontmatter(skillPath, text) {
  const match = text.match(/^---\r?\n([\s\S]*?)\r?\n---/);
  if (!match) {
    errors.push(`${skillPath}: missing valid YAML frontmatter`);
    return null;
  }

  const lines = match[1].split(/\r?\n/);
  const data = {};
  const keys = [];

  for (let index = 0; index < lines.length; index += 1) {
    const line = lines[index];
    if (/^\s/.test(line) || line.trim() === "") {
      continue;
    }
    const field = line.match(/^([A-Za-z][A-Za-z0-9_-]*):(?:\s*(.*))?$/);
    if (!field) {
      errors.push(`${skillPath}: unsupported frontmatter line: ${line}`);
      continue;
    }

    const [, key, rawValue = ""] = field;
    keys.push(key);
    if (["|", ">", "|-", ">-"].includes(rawValue.trim())) {
      const block = [];
      const fold = rawValue.trim().startsWith(">");
      while (index + 1 < lines.length && /^\s+/.test(lines[index + 1])) {
        index += 1;
        block.push(lines[index].replace(/^\s+/, ""));
      }
      data[key] = (fold ? block.join(" ") : block.join("\n")).trim();
    } else {
      data[key] = parseScalar(rawValue);
    }
  }

  return { data, keys };
}

function parseAgentField(text, fieldName) {
  const match = text.match(new RegExp(`^\\s*${fieldName}:\\s*[\"']?([^\"'\\r\\n]+)`, "m"));
  return match?.[1]?.trim() ?? "";
}

function assertContains(relativePath, text, expected, context = "") {
  if (!text.includes(expected)) {
    errors.push(`${relativePath}: missing required text ${JSON.stringify(expected)}${context ? ` (${context})` : ""}`);
  }
}

function validateResourceReferences(skillName, skillText) {
  const referencePattern = /(?:`|\]\()((?:references|assets|scripts|presets)\/[^`\s)]+)/g;
  for (const match of skillText.matchAll(referencePattern)) {
    const rawPath = match[1].replace(/[.,;:]+$/, "");
    if (rawPath.includes("<") || rawPath.includes(">") || rawPath.includes("..")) {
      continue;
    }
    const relativePath = path.join(skillName, rawPath);
    if (!fs.existsSync(path.join(root, relativePath))) {
      errors.push(`${skillName}/SKILL.md: referenced resource does not exist: ${rawPath}`);
    }
  }
}

function validateUnsafeText(relativePath, text) {
  const machinePathPatterns = [
    /(?:^|[^A-Za-z0-9_])[A-Za-z]:\\(?:Users|home|root|tmp)\\/i,
    /\/(?:Users|home|root)\/[A-Za-z0-9_.-]+/,
  ];
  const secretPattern = /(?:api[_-]?key|access[_-]?token|secret|password)\s*[:=]\s*["']?[A-Za-z0-9_/-]{16,}/i;

  for (const pattern of machinePathPatterns) {
    if (pattern.test(text)) {
      errors.push(`${relativePath}: contains a machine-specific absolute path`);
      break;
    }
  }
  if (secretPattern.test(text)) {
    errors.push(`${relativePath}: appears to contain a real credential`);
  }
}

function validateCoreContracts(coreContracts, registryNames) {
  const expectedChains = new Set([
    "routing",
    "engineering-delivery",
    "aigc-video",
  ]);
  const actualChains = new Set(coreContracts.contracts.map((contract) => contract.name));

  for (const chain of expectedChains) {
    if (!actualChains.has(chain)) {
      errors.push(`core-contracts.json: missing ${chain} contract`);
    }
  }

  for (const contract of coreContracts.contracts) {
    if (!expectedChains.has(contract.name)) {
      errors.push(`core-contracts.json: unexpected contract ${contract.name}`);
    }
    for (const check of contract.checks ?? []) {
      const text = readText(check.path);
      if (check.jsonEquals) {
        try {
          const data = JSON.parse(text);
          for (const [key, value] of Object.entries(check.jsonEquals)) {
            if (JSON.stringify(data[key]) !== JSON.stringify(value)) errors.push(`${check.path}: unexpected ${key}`);
          }
        } catch { errors.push(`${check.path}: expected valid JSON`); }
      }
      for (const expected of check.contains ?? []) {
        assertContains(check.path, text, expected, contract.name);
      }
      for (const forbidden of check.absent ?? []) {
        if (text.includes(forbidden)) {
          errors.push(`${check.path}: contains forbidden text ${JSON.stringify(forbidden)} (${contract.name})`);
        }
      }
      const skillName = check.path.split("/")[0];
      if (skillName.startsWith("cs-") && !registryNames.has(skillName)) {
        errors.push(`${check.path}: contract references a non-active skill`);
      }
    }
  }
}

function validateRouteCases(routeCases, registryNames) {
  const allowedModes = new Set(["direct", "entrypoint", "unsupported", "sequence"]);
  const seenIds = new Set();
  const coveredSkills = new Set();

  for (const routeCase of routeCases.cases) {
    if (!routeCase.id || seenIds.has(routeCase.id)) {
      errors.push(`routing-cases.json: case id must be unique: ${routeCase.id ?? "<missing>"}`);
    }
    seenIds.add(routeCase.id);
    if (!routeCase.prompt || !allowedModes.has(routeCase.mode)) {
      errors.push(`routing-cases.json: ${routeCase.id} needs a prompt and valid mode`);
    }
    for (const skillName of routeCase.expectedSkills ?? []) {
      coveredSkills.add(skillName);
      if (!registryNames.has(skillName)) {
        errors.push(`routing-cases.json: ${routeCase.id} references non-active skill ${skillName}`);
      }
    }
    if (routeCase.mode === "unsupported" && (routeCase.expectedSkills ?? []).length > 0) {
      errors.push(`routing-cases.json: unsupported case ${routeCase.id} must not route to an active skill`);
    }
    if (routeCase.mode === "sequence" && (routeCase.expectedSkills ?? []).length < 2) {
      errors.push(`routing-cases.json: sequence case ${routeCase.id} requires at least two ordered skills`);
    }
    for (const evidence of routeCase.evidence ?? []) {
      readText(evidence.path);
    }
    if (![routeCase.expectedBehavior, routeCase.forbiddenBehavior].every(items => Array.isArray(items) && items.length > 0 && items.every(item => typeof item === "string" && item.trim()))) {
      errors.push(`routing-cases.json: ${routeCase.id} needs observable expected and forbidden behavior`);
    }
  }
  for (const skillName of registryNames) {
    if (!coveredSkills.has(skillName)) errors.push(`routing-cases.json: no behavior case for ${skillName}`);
  }
}

const registry = readJson("skill-registry.json");
const coreContracts = readJson("core-contracts.json");
const routeCases = readJson("routing-cases.json");

if (registry && coreContracts && routeCases) {
  const allowedReleaseLevels = new Set(["contract", "core", "script-regression"]);
  const allowedPacks = new Set(["core", "extras"]);
  const declaredPacks = Object.keys(registry.packs ?? {});
  if (declaredPacks.length !== allowedPacks.size || declaredPacks.some((pack) => !allowedPacks.has(pack))) {
    errors.push("skill-registry.json: expected core and extras packs");
  }
  const registryNames = new Set();
  const registryByName = new Map();

  for (const skill of registry.skills ?? []) {
    if (!skill.name || registryNames.has(skill.name)) {
      errors.push(`skill-registry.json: skill names must be unique: ${skill.name ?? "<missing>"}`);
      continue;
    }
    if (!skill.displayName || !allowedReleaseLevels.has(skill.releaseLevel)) {
      errors.push(`skill-registry.json: ${skill.name} needs displayName and a valid releaseLevel`);
    }
    if (!allowedPacks.has(skill.pack)) {
      errors.push(`skill-registry.json: ${skill.name} needs a valid pack (core or extras)`);
    }
    registryNames.add(skill.name);
    registryByName.set(skill.name, skill);
  }

  const activeDirectories = fs
    .readdirSync(root, { withFileTypes: true })
    .filter((entry) => entry.isDirectory() && fs.existsSync(path.join(root, entry.name, "SKILL.md")))
    .map((entry) => entry.name)
    .sort();

  if (activeDirectories.length === 0) {
    errors.push("No active skills found");
  }
  if (activeDirectories.join("|") !== [...registryNames].sort().join("|")) {
    errors.push("skill-registry.json must exactly match active skill directories");
  }

  for (const skillName of activeDirectories) {
    const skillPath = `${skillName}/SKILL.md`;
    const skillText = readText(skillPath);
    const frontmatter = parseFrontmatter(skillPath, skillText);
    const registryItem = registryByName.get(skillName);
    if (!frontmatter || !registryItem) {
      continue;
    }

    const frontmatterKeys = [...frontmatter.keys].sort();
    if (frontmatterKeys.join("|") !== "description|name") {
      errors.push(`${skillPath}: frontmatter must contain only name and description`);
    }
    if (frontmatter.data.name !== skillName) {
      errors.push(`${skillPath}: name must match directory name`);
    }
    if (!/^[a-z0-9-]{1,64}$/.test(frontmatter.data.name ?? "")) {
      errors.push(`${skillPath}: name must be lowercase hyphen-case and no more than 64 characters`);
    }
    const description = frontmatter.data.description ?? "";
    if (!description || description.length > 1024 || /[<>]/.test(description)) {
      errors.push(`${skillPath}: description must be 1-1024 characters and contain no angle brackets`);
    }

    const agentPath = `${skillName}/agents/openai.yaml`;
    const agentText = readText(agentPath);
    const displayName = parseAgentField(agentText, "display_name");
    const shortDescription = parseAgentField(agentText, "short_description");
    const defaultPrompt = parseAgentField(agentText, "default_prompt");
    const implicitPolicy = parseAgentField(agentText, "allow_implicit_invocation");
    if (displayName !== registryItem.displayName) {
      errors.push(`${agentPath}: display_name must match skill-registry.json`);
    }
    if (!shortDescription) {
      errors.push(`${agentPath}: short_description is required`);
    }
    if (!defaultPrompt.includes(`$${skillName}`)) {
      errors.push(`${agentPath}: default_prompt must include $${skillName}`);
    }
    if ((agentText.includes("policy:") || agentText.includes("allow_implicit_invocation")) && !["true", "false"].includes(implicitPolicy)) {
      errors.push(`${agentPath}: policy.allow_implicit_invocation must be true or false`);
    }

    validateResourceReferences(skillName, skillText);
    const linked = validateLinkedResources(path.join(root, skillName));
    errors.push(...linked.errors.map(error => `${skillName}/${error}`));
    validateUnsafeText(skillPath, skillText);
    validateUnsafeText(agentPath, agentText);
  }

  const readme = readText("README.md");
  const readmeEn = readText("README.en.md");
  const inventory = readText("docs/skill-inventory.md");
  const repositoryPlan = readText("docs/repository-plan.md");
  for (const skillName of registryNames) {
    for (const [documentPath, documentText] of [
      ["README.md", readme],
      ["README.en.md", readmeEn],
      ["docs/skill-inventory.md", inventory],
      ["docs/repository-plan.md", repositoryPlan],
    ]) {
      assertContains(documentPath, documentText, skillName, "active skill inventory");
    }
  }

  for (const docRelPath of ["README.md", "README.en.md", "docs/skill-inventory.md", "docs/model-dependencies.md"]) {
    const docText = readText(docRelPath);
    const stripped = docText.replace(/```[^\n]*\n[\s\S]*?```/g, "").replace(/~~~[^\n]*\n[\s\S]*?~~~/g, "");
    const baseDir = path.dirname(path.join(root, docRelPath));
    for (const match of stripped.matchAll(/\[[^\]\n]*\]\(([^)\n]+)\)/g)) {
      const target = match[1].trim().replace(/^<|>$/g, "");
      if (/^(?:[a-z][a-z0-9+.-]*:|#)/i.test(target)) continue;
      const location = target.split(/[?#]/)[0];
      if (!location) continue;
      let decoded;
      try {
        decoded = decodeURIComponent(location);
      } catch {
        errors.push(`${docRelPath}: invalid link encoding: ${target}`);
        continue;
      }
      if (!fs.existsSync(path.resolve(baseDir, decoded))) {
        errors.push(`${docRelPath}: broken relative link: ${target}`);
      }
    }
  }

  const runSkill = readText("cs-run/SKILL.md");
  const routesSection = runSkill.match(/## Active Routes([\s\S]*?)## Retired Routes/);
  if (!routesSection) {
    errors.push("cs-run/SKILL.md: missing Active Routes section");
  } else {
    const routedSkills = [...routesSection[1].matchAll(/\$([a-z0-9-]+)/g)].map((match) => match[1]);
    if (routedSkills.sort().join("|") !== [...registryNames].sort().join("|")) {
      errors.push("cs-run/SKILL.md: Active Routes must list every active skill exactly once");
    }
  }

  const retiredAliases = ["$auto-cutting-ralph", "$auto-cutting-prd", "$auto-render-video", "li-auto-auto-cutting"];
  for (const skillName of activeDirectories) {
    const skillPath = `${skillName}/SKILL.md`;
    const skillText = readText(skillPath);
    for (const [, route] of skillText.matchAll(/\$(cs-[a-z0-9-]+)/g)) {
      if (!registryNames.has(route)) errors.push(`${skillPath}: unknown skill route $${route}`);
    }
    for (const alias of retiredAliases) {
      if (skillText.includes(alias)) {
        errors.push(`${skillPath}: contains retired route alias ${alias}`);
      }
    }
  }

  validateCoreContracts(coreContracts, registryNames);
  validateRouteCases(routeCases, registryNames);
}

if (errors.length > 0) {
  console.error("Skill quality validation failed:\n");
  for (const error of errors) {
    console.error(`- ${error}`);
  }
  process.exit(1);
}

console.log("Skill quality validation passed (static structure, resources and fixtures; model behavior is not executed).");
