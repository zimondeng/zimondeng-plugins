# 开发与发布

## 分层

Marketplace → Plugin → Skill / Agent / Hook / MCP

- **Marketplace** 只负责发现、注册和分发：
  - Claude Code / Grok：`.claude-plugin/marketplace.json`
  - Codex：`.agents/plugins/marketplace.json`
  - Pi：根目录 `package.json`（`pi.skills`）
  - `skills.sh` / `npx skills`：根目录 `skills.sh.json`
- **Plugin** 是独立安装和独立版本的单元：
  - Claude Code：`<plugin>/.claude-plugin/plugin.json`
  - Codex：`<plugin>/.codex-plugin/plugin.json`（仅跨端或 Codex 兼容插件添加）
  - Antigravity / 通用 Agent Plugin：`<plugin>/plugin.json`
  - 同一插件的多份 manifest 必须保持 `name` 和 `version` 完全一致（由 `scripts/validate-marketplace.mjs` 强校验）。
- **Skill** 位于 `<plugin>/skills/<name>/SKILL.md`，可选配 `agents/openai.yaml`、`references/`、`scripts/`、`tests/`。
- **Agent、Hook、MCP** 只有在某个插件真正需要时才按官方路径添加。不要预先放空壳，Hook 不得默认执行危险命令。

相对路径 `source` 从仓库根目录解析。

## 为什么用 Monorepo

插件都在这个仓库里时，一条多端索引、一套校验与 CI 就够了；所有 Agent 生态共享同一份 `skills/<name>/SKILL.md` 源码，避免重复维护和版本漂移。

只有某个插件需要独立权限或独立发布节奏时，才拆到独立 Git 仓库。

## 发布流程

1. 同步递增该插件全部 manifest（`.claude-plugin/plugin.json`、以及存在的 `.codex-plugin/plugin.json` 和根目录 `plugin.json`）中的 `version`（SemVer）。不要在 `marketplace.json` 重复写版本。
2. 更新 `CHANGELOG.md`。
3. 运行静态检查、Python 单元测试与官方 CLI 校验。
4. 推送到 `zimondeng/zimondeng-plugins` 的默认分支。

用户侧更新：

```bash
# Claude Code
claude plugin marketplace update zimondeng-plugins
claude plugin update zimondeng-skills@zimondeng-plugins

# Codex
codex plugin marketplace upgrade zimondeng-plugins

# Pi
pi update
```

不在此流程中自动创建 Git tag 或 GitHub Release。
