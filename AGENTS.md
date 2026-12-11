# CS Skills 仓库协作规则

- 工作范围是本仓库。先看 `git status`、目标 Skill 的 `SKILL.md` 和相关 `references/`，保留他人的未提交改动。
- `SKILL.md` 是 Agent 工作流的来源；`README.md` 和 `README.en.md` 是读者入口。不要把营销描述写成尚未实现的能力，也不要用过期的图片或数字代替当前目录事实。
- 本库按 `pack` 分组维护（`core` 14 个默认安装、`ip` 3 个可选、`extras` 4 个可选，共 21 个）。新增、删除或重命名 Skill 时，同步 `tests/fixtures/skill-registry.json`（含 `pack`）、`cs-run/SKILL.md`、`models/registry.json`、`docs/model-dependencies.md`、两份 README、`docs/skill-inventory.md`、`docs/repository-plan.md`、`tests/fixtures/routing-cases.json` 与 `CHANGELOG.md`。
- 每个 Skill 至少包含有效的 `SKILL.md` 和 `agents/openai.yaml`。复杂规则放在 `references/`，系列皮肤放在 `presets/`，确定性操作优先放在 `scripts/`。
- 修改安装脚本后运行 `./scripts/test-install.sh` 与 `node --test tests/install-skills.test.mjs`；修改 README 后检查相对链接；提交前运行 `git diff --check`。只暂存本次改动的文件。
- Git 提交、GitHub 精确推送、PR、远端 SHA 核验与 Web/App 部署收尾统一使用 `$cs-ending-time`（已合并原 `cs-github-push`）。不要把本地提交、远端推送和部署称为同一结果。
- 避免内耗与重复验证：没有新假设不重跑同一检查；可逆小改动先做再验；关键事实已核验且满足需求即可交付。
