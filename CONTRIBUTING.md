# 贡献指南

本仓库（`zimondeng-plugins`）是由 `zimondeng` 维护的多 Agent Plugin / Skill Marketplace。Marketplace 只做索引；可安装单元是 Plugin；具体能力放在 Skill（以及真正需要的 Agent、Hook、MCP）里。

## 添加一个 Plugin 或 Skill

1. 新增 Skill 优先放到现有合适的插件（如 `plugins/zimondeng-skills/skills/<skill-name>/`），不必每个 Skill 新建一个 Plugin。
2. 如需新建 Plugin，复制 `templates/plugin-template/` 到 `plugins/<name>/`。
3. 所有 manifest 的 `name` 与各 `marketplace.json` entry 的 `name` 使用同一个 kebab-case 名称，且 `version` 保持完全一致。
4. 版本只写在插件各自的 manifest 中，不要写在 `marketplace.json` entry 里。
5. 跨 Agent 插件同时维护 `.claude-plugin/plugin.json`、`.codex-plugin/plugin.json` 和根目录 `plugin.json`，并在 `.agents/plugins/marketplace.json`、`package.json`、`skills.sh.json` 中登记；单端专属插件（如仅含 Claude Hook 的插件）只注册到对应平台清单。
6. 不要注册 `templates/` 下的目录，不要写本机绝对路径、用户名或密钥。

## 校验

在仓库根目录：

```bash
node scripts/validate-marketplace.mjs
python plugins/zimondeng-skills/skills/setup-project-specs/tests/test_spec_tools.py
python plugins/zimondeng-skills/skills/agents-doctor/tests/test_doctor_tools.py
claude plugin validate --strict .
claude plugin validate --strict ./plugins/<name>
```

`node` 脚本检查本仓库多端清单一致性与静态约束；`claude plugin validate --strict` 与 `codex plugin` 才是对应客户端的官方校验。

## 版本

遵循 SemVer，各 Plugin 独立编号：

- PATCH：兼容修复
- MINOR：向后兼容的新能力
- MAJOR：不兼容变更

发布时同步修改该插件所有 manifest 的 `version`，更新 `CHANGELOG.md`，重新校验。不要在未获授权时打 Git tag 或创建 GitHub Release。

完整说明见 `docs/development.md`。
