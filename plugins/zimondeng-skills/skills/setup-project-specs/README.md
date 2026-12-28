# setup-project-specs

从仓库里已经存在的文档和源码提取工程约定，写成按需加载的 Markdown 规范。它记录仓库实际怎么写，不记录框架通常怎么写。

规范目录是 `docs/agent-spec/`。脚本只做发现、校验计划生成（只读）、托管块合并和文件检查。约定是否成立与验证命令的实跑由运行该技能的代理完成。

不修改业务源码，不安装工具，不提交，不推送。

## 安装

把整个 `setup-project-specs` 目录拷到技能目录，目录名保持不变。不要只拷 `SKILL.md`。

Claude Code，当前项目：

```text
<项目>/.claude/skills/setup-project-specs/
```

Claude Code，当前用户：

```text
~/.claude/skills/setup-project-specs/
```

然后在目标项目里执行 `/setup-project-specs`，后面跟 `init`、`update` 或 `audit`。`disable-model-invocation: true`，不会自动触发。

Codex 使用同一份 `SKILL.md`。`agents/openai.yaml` 里 `allow_implicit_invocation: false`。放到当前项目的 `.agents/skills/setup-project-specs/`，或用户目录 `~/.agents/skills/setup-project-specs/`。

## 用法

在要写规范的项目根目录里调用，不要对技能仓库自身调用。

`init`（或「初始化」）阅读现有文档和源码，起草规范前用 `verify-plan --draft` 校验 `Verification:` 命令，给出文件计划与校验结果，确认后写入 `docs/agent-spec/`，并在已有的 `CLAUDE.md` 或 `AGENTS.md` 里插入一块指针。两边都有时只改一个，先问。两边都没有时先问要创建哪一个。

`update`（或「增量」）只重开本次 diff 影响到的规范，并对规范与代码的不一致做冲突归因（`doc drift` / `code regression` / `ambiguous / needs user decision`），同时对新增或改动规则以及命令出处受 diff 影响的规则做增量 `Verification:` 命令校验。不整树覆盖。人工区域（`agent-spec:human`）以原文件为准。没有规范目录就停止，不偷偷做一次 init。全量刷新只有用户明确说「全量」或 full refresh 才做。

`audit`（或「审计」）只读。报告分成已确认、可疑、证据不足；对规范与代码冲突给出明确归因，并通过 `verify-plan` 与只读 `safe-check` 实跑校验 `Verification:` 命令（前后记录 `git status --porcelain`）。不改规范、不改指令文件、不改源码。

确认之前不写文件。调用消息里已经同意推荐方案时，不再追问。

## 离线代码搜索（rg + ast-grep）

禁止 `morph search` 及其他会把代码发到云端的搜索。本技能统一使用离线定位：`rg`、`ast-grep` 与本地读文件，细则见 [references/code-search.md](references/code-search.md)。

## Verification 命令校验

`scripts/spec_tools.py verify-plan` 是只读子命令，负责从已有规范或 `--draft` 草稿中提取 `Verification:` 命令、做空白规范化去重、检查仓库出处（`package.json`、`Makefile`、`pyproject.toml`、`pom.xml`/Gradle、CI workflows、仓库脚本）与风险分级（`safe-check` / `writes` / `deploy-network` / `long-running` / `unknown`），并拦截管道、串联和命令替换。

实际执行留在代理侧，规则见 [references/verification.md](references/verification.md)：默认仅自动实跑 `safe-check` 只读命令，其余风险类别跳过并列出；`init`/`update` 中 `command-broken` 或 `not-in-repo` 会改写为 `not specified` 并在摘要说明，`code-failing` 保留命令并注明当前代码未通过。

## 测试

在技能目录或仓库根目录执行：

```bash
python3 plugins/zimondeng-skills/skills/setup-project-specs/tests/test_spec_tools.py
# 或使用 unittest discovery
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s plugins/zimondeng-skills/skills/setup-project-specs/tests
```

单元测试覆盖：
- `_instruction_lines`：`PROJECT-SPECS`、外部工具托管区块及 `Agent skills` 区块不被当作指令证据。
- `verify-plan`：行内/代码块 `Verification:` 提取与 `not specified`、跨规则去重与反引、`--draft` 草稿校验、风险分级（`safe-check` / `writes` / `deploy-network` / `long-running` / `unknown`）、仓库出处识别与 `not-in-repo`、shell 元字符/串联/命令替换拦截、严格只读保证。
- `discover`、`apply-block`、`preserve-human`、`check` 回归测试。

## 已知限制

- `discover` 只看根目录、下一层，以及 `apps`、`packages`、`services` 这类容器目录里的再下一层。更深的清单要另外点名。
- `check` 不判断一条规则对不对，只检查空文件、占位符、断开的路径、引用完整性和重复的托管块。
- 反射、Spring 运行时注入、动态 `import()` 无法靠离线静态搜索覆盖全量，审计与提取结论需明确标出。
- `.vue` 文件不要默认能被 `ast-grep` 整文件解析；模板与事件名用 `rg`，`<script>` 块确认能解析后再用 `ast-grep`。
- 一条样本只算观察，不算项目级规则。小仓库的规范会短。
- 不创建空的 `database.md`、`proposals.md`、`conflicts.md`。没有数据库、没有建议、没有需要记录的冲突，这些文件就不存在。
- 不把 `node_modules`、`target`、`generated` 里的文件当成约定来源。
