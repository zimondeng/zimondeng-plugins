# Changelog

本文件记录仓库与各个 Plugin 的变更。每个 Plugin 的版本以自己的 `plugin.json` 为准。

## Unreleased

### Added

- `zimondeng-skills` 升级至 `0.5.0`：新增仅手动调用的 `reframe` 技能，复制自 Cursor pstack（https://github.com/cursor/plugins/blob/main/pstack/skills/reframe/SKILL.md，提交 `6806285baa693aa11896f68bdb1b9d12d54ff779`），保留原文并附原 MIT 许可证。
- `zimondeng-skills` 升级至 `0.4.0`：新增 `zimo-delegate` 技能，让 Codex、Claude Code、AGY、Grok 等本机智能体通过 `zimo` CLI 的 direct 模式把任务交给另一个本机 worker；默认只读，写任务只报告 worktree 路径与分支，不执行审批或合并。该技能仅供用户手动调用（`disable-model-invocation: true`、`allow_implicit_invocation: false`），Claude Code 使用 `/zimondeng-skills:zimo-delegate`，Codex 使用 `/skills` 或 `$` 选择，AGY 使用 `/zimo-delegate`，Grok Build 在消息中明确指定 `zimo-delegate`（调用方式说明见 README）。

### Changed

- `zimondeng-skills` 升级至 `0.3.0`：优化 `setup-project-specs`，新增 `audit` / `update` 规范与代码冲突归因（`doc drift` / `code regression` / `ambiguous / needs user decision`）、`Verification:` 命令实跑校验机制与只读 `spec_tools.py verify-plan` 子命令，并移除云端/索引检索约定，统一改用离线 `rg` + `ast-grep`。
- 将 Marketplace 名称由 `zimondeng-marketplace` 改为 `zimondeng-plugins`，作者/维护者统一更新为 `zimondeng`。
- 扩展多 Agent 生态发现与安装支持：新增 Codex `.agents/plugins/marketplace.json` 与 `.codex-plugin/plugin.json`、Antigravity 根目录 `plugin.json`、Pi `package.json`（`pi.skills`）与 `skills.sh.json`，并补充 Grok、DSH、Hermes、`cc-switch` 安装指引。
- 扩展 `scripts/validate-marketplace.mjs` 与 GitHub Actions CI，覆盖多端清单一致性校验和技能脚本单元测试。

### Added

- `zimondeng-skills` 升级至 `0.2.0`：新增 `agents-doctor` 技能（含 `references/`、无依赖 `scripts/doctor_tools.py` 及单元测试），覆盖跨 Agent 全局规则审计同步、技能日志使用频率统计与可回滚安全归档流程。
- 注册插件 `zimondeng-skills` 0.1.0，包含技能 `setup-project-specs`。
- 注册插件 `windows-notify` 0.2.1，包含 `Stop`、`Notification` hooks 和 `/windows-notify:setup` 清理命令；修复 Windows PowerShell 5.1 无法解析 UTF-8 中文脚本的问题。

### Removed

- 移除示例插件 `hello-world`。

## hello-world 0.1.0 - 2026-10-14

### Added

- 初始化 Marketplace `zimondeng-marketplace`。
- 添加示例插件 `hello-world`，包含手动技能 `hello`，用于确认安装链路。
