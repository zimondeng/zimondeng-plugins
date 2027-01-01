# zimondeng-plugins

由 **zimondeng** 维护的多 Agent 插件与技能仓库（Monorepo）。一份源码同时适配主流 Coding Agent 插件/技能生态：

- **Claude Code**：`.claude-plugin/marketplace.json` + `<plugin>/.claude-plugin/plugin.json`
- **OpenAI Codex**：`.agents/plugins/marketplace.json` + `<plugin>/.codex-plugin/plugin.json`
- **Antigravity (`agy`)**：`<plugin>/plugin.json` + `skills/<name>/SKILL.md`
- **Pi (`pi-coding-agent`)**：根目录 `package.json`（`pi.skills`）
- **Grok Build / DSH / Hermes / OpenCode / `skills.sh` / `cc-switch`**：标准 `SKILL.md` + `skills.sh.json`

Marketplace 只做插件索引，每个 Plugin 独立安装、独立维护 SemVer 版本。

## 插件与技能目录

| Plugin | Version | Skills | 适用范围 | Description |
| --- | --- | --- | --- | --- |
| `zimondeng-skills` | `0.5.0` | `setup-project-specs`, `agents-doctor`, `zimo-delegate`, `reframe` | 跨 Agent（Claude / Codex / AGY / Pi / DSH / Grok / Hermes / OpenCode） | 提取与审计项目工程规范；跨 Agent 全局规则体检、技能频率统计与安全归档清理；通过 zimo 把任务交给另一个本机智能体；讲解专业术语并改写描述。 |
| `windows-notify` | `0.2.1` | `claude-notify`（+ `Stop` / `Notification` hooks） | Claude Code（Windows） | Claude Code 完成或需要人工处理时发送 Windows 桌面通知。 |

版本以各插件的 `plugin.json` 为准，不重复写在 `marketplace.json`。

## 多 Agent 安装指南

### 1. Claude Code

```bash
claude plugin marketplace add zimondeng/zimondeng-plugins
claude plugin install zimondeng-skills@zimondeng-plugins
# Windows 桌面通知（可选，仅 Claude Code）
claude plugin install windows-notify@zimondeng-plugins
```

调用技能：

```text
/zimondeng-skills:setup-project-specs
/zimondeng-skills:agents-doctor
/zimondeng-skills:zimo-delegate
/zimondeng-skills:reframe
/windows-notify:setup
```

更新：

```bash
claude plugin marketplace update zimondeng-plugins
claude plugin update zimondeng-skills@zimondeng-plugins
```

### 2. OpenAI Codex

```bash
codex plugin marketplace add zimondeng/zimondeng-plugins
codex plugin add zimondeng-skills@zimondeng-plugins
```

本地调试可直接添加工作区路径：

```bash
codex plugin marketplace add .
codex plugin list
```

### 3. Antigravity (`agy`)

将 `plugins/zimondeng-skills` 安装或链接到 `~/.gemini/config/plugins/zimondeng-skills`（包含标准根目录 `plugin.json` 与 `skills/`），即可自动发现 `setup-project-specs`、`agents-doctor`、`zimo-delegate` 和 `reframe`。

### 4. Pi (`pi-coding-agent`)

```bash
pi install git:github.com/zimondeng/zimondeng-plugins
```

### 5. Grok Build

```bash
grok plugin install zimondeng/zimondeng-plugins --trust
```

### 6. DeepSeek Harness (`dsh`)

```bash
dsh plugin --profile <profile-name> add git+https://github.com/zimondeng/zimondeng-plugins.git
```

### 7. Hermes Agent

```bash
# 直接按需安装单个技能
hermes skills install https://raw.githubusercontent.com/zimondeng/zimondeng-plugins/main/plugins/zimondeng-skills/skills/agents-doctor/SKILL.md --name agents-doctor
hermes skills install https://raw.githubusercontent.com/zimondeng/zimondeng-plugins/main/plugins/zimondeng-skills/skills/setup-project-specs/SKILL.md --name setup-project-specs
hermes skills install https://raw.githubusercontent.com/zimondeng/zimondeng-plugins/main/plugins/zimondeng-skills/skills/zimo-delegate/SKILL.md --name zimo-delegate
```

### 8. `npx skills` (`skills.sh`) & `cc-switch`

```bash
npx skills add zimondeng/zimondeng-plugins
# 或指定单个技能
npx skills add zimondeng/zimondeng-plugins --skill agents-doctor
```

在 `cc-switch` 的 Skill 仓库中添加 `zimondeng/zimondeng-plugins` 即可统一分发到本机已启用的多个 Agent。

## 技能说明

### `agents-doctor`

跨 Coding Agent 环境体检与治理技能（位于 `plugins/zimondeng-skills/skills/agents-doctor/`）：

- `rules`：对照强模型最佳实践精简全局 `AGENTS.md` / `CLAUDE.md`，逐字节冻结安全/网络规则并多端同步（含 `cc-switch.db`）。
- `skills`：全量盘点共享库、各 Agent 目录与插件，基于真实会话日志统计使用频次（过滤系统提示词自动注入假命中），输出 30/60 天未用与重叠清单。
- `cleanup`：先做跨技能引用与锁文件依赖检查，再执行 WAL 安全备份、死链清理、版本统一与只移不删归档，并生成可预检回滚脚本。
- `full`：按 `rules` -> `skills` -> `cleanup` 分阶段推进。

### `setup-project-specs`

初始化、增量更新和审计项目级工程规范（位于 `plugins/zimondeng-skills/skills/setup-project-specs/`），只写入 `docs/agent-spec/**` 及约定的指令文件托管块，不修改业务源码。

### `zimo-delegate`

让当前智能体通过 `zimo` CLI 的 direct 模式（`zimo run --direct --workflow single`）把任务交给另一个本机 worker（agy / codex / claude / grok），位于 `plugins/zimondeng-skills/skills/zimo-delegate/`。默认只读；只有用户明确要求改代码时才派写任务，写任务在 worktree 中进行，只报告 `worktreePath` 和分支 `zimo/<taskId>`。不执行 `zimo approve`、`zimo complete`、`zimo merge authorize`，审批与合并由用户决定。需要本机已安装 zimo（v0.2.0）和 Node ≥ 24。

手动调用，与 `setup-project-specs`、`agents-doctor` 一致：`SKILL.md` 设置了 `disable-model-invocation: true`，`agents/openai.yaml` 设置了 `allow_implicit_invocation: false`，不会自动触发。

- Claude Code：`/zimondeng-skills:zimo-delegate <目标 worker> <任务>`
- Codex：输入 `/skills` 选择 `zimo-delegate`，或在消息中输入 `$` 选择并指定该技能。
- Antigravity（`agy`）：输入 `/zimo-delegate`，后跟目标 worker 和任务。
- Grok Build：在消息中明确要求使用 `zimo-delegate` 技能；该客户端的手动调用方式与是否会自动触发尚未实测。

### `reframe`

从 Cursor pstack 引入的技能（位于 `plugins/zimondeng-skills/skills/reframe/`，[原始来源](https://github.com/cursor/plugins/blob/main/pstack/skills/reframe/SKILL.md)，MIT 许可证见 [plugins/zimondeng-skills/skills/reframe/LICENSE](plugins/zimondeng-skills/skills/reframe/LICENSE)）：讲解用户正在构建的内容所对应的专业术语，借鉴相邻领域的措辞，再用这些术语改写描述。

仅手动调用，不会自动触发：`SKILL.md` 设置了 `disable-model-invocation: true`，`agents/openai.yaml` 设置了 `allow_implicit_invocation: false`。

- Claude Code：`/zimondeng-skills:reframe`
- Codex：输入 `/skills` 选择 `reframe`，或在消息中输入 `$reframe`。
- Antigravity（`agy`）：输入 `/reframe`。
- Grok Build：在消息中明确要求使用 `reframe` 技能；该客户端的手动调用方式尚未实测。

## 目录结构

```text
.claude-plugin/marketplace.json      # Claude Code / Grok Marketplace 索引
.agents/plugins/marketplace.json     # Codex Marketplace 索引
.github/workflows/validate-marketplace.yml
package.json                         # Pi Package 清单（pi.skills）
skills.sh.json                       # skills.sh / npx skills 扫描路径
docs/development.md
plugins/
  zimondeng-skills/
    .claude-plugin/plugin.json       # Claude Code manifest
    .codex-plugin/plugin.json        # Codex manifest
    plugin.json                      # Antigravity / Agent Plugins manifest
    skills/
      setup-project-specs/
      agents-doctor/
      zimo-delegate/
      reframe/
  windows-notify/
    .claude-plugin/plugin.json
    hooks/hooks.json
    commands/setup.md
    scripts/notify.ps1
    skills/claude-notify/SKILL.md
scripts/validate-marketplace.mjs
templates/plugin-template/
CHANGELOG.md
CONTRIBUTING.md
README.md
```

`templates/plugin-template/` 不注册到任何 Marketplace。

## 本地校验与测试

在仓库根目录执行：

```bash
node scripts/validate-marketplace.mjs
python plugins/zimondeng-skills/skills/setup-project-specs/tests/test_spec_tools.py
python plugins/zimondeng-skills/skills/agents-doctor/tests/test_doctor_tools.py
claude plugin validate --strict .
claude plugin validate --strict ./plugins/zimondeng-skills
claude plugin validate --strict ./plugins/windows-notify
```

更多开发与发布规范见 `docs/development.md` 和 `CONTRIBUTING.md`。
