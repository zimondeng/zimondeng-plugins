---
name: zimo-delegate
description: >
  仅由用户手动调用，不会自动触发。通过 zimo CLI 的 direct 模式把一个任务交给另一个
  本机智能体（agy、codex、claude、grok）并取回结果；默认只读，只有用户明确要求
  改代码时才派写任务。
disable-model-invocation: true
---

# zimo-delegate

本技能仅在用户手动调用后执行，不会自动触发。让当前智能体通过 `zimo` CLI 调用 zimo-host，再由 zimo-host 把任务派给另一个本机 worker（agy / codex / claude / grok）。本技能只负责派发和汇报，不替用户做审批或合并。

依据：`zimondeng/zimo` v0.2.0（`3df6461`）源码。本机没有实际运行过 zimo，命令行为**未验证**，以实际输出为准。参数和字段细节见 [references/cli-reference.md](references/cli-reference.md)，平台与环境注意事项见 [references/platform-notes.md](references/platform-notes.md)。

## 1. 判断任务类型

| 用户意图 | 目标 worker | 命令要点 | 模式 |
| --- | --- | --- | --- |
| 调研、阅读、评审、解释、对比（默认） | 用户指定的 agy / claude / grok；未指定时按用途选：调研用 grok，评审用 claude，规划用 agy | `--worker <name>` | 只读 |
| 只读任务但用户点名 codex | codex | `--worker codex --role reviewer` | 只读（codex 默认角色 developer 会写文件） |
| 用户**明确要求改代码** | codex（或用户指定的 worker 加 `--role developer`） | `--worker codex` | workspace-write，默认隔离到 worktree |

- 用户没有明确要求改代码时，一律只读。拿不准就问用户。
- 不要把任务派给当前正在执行本技能的同一个智能体，避免嵌套调用。用户点名的目标就是自己时，先告诉用户并请其换一个 worker。

## 2. 预检

```bash
zimo doctor --json
```

检查 JSON 中：

- `node.supported` 为 `true`（需要 Node ≥ 24），`host.ok` 为 `true`。
- `workers[]` 中目标 worker 的 `available` 为 `true`。
- 目标 worker 的 `transport`：不是 `acp` 时，**提醒用户**该 worker 会走原生 CLI 而不是 ACP，但继续执行，不阻止。
- `config.modelRoutes` 已配置时，派发会带模型目标并改走原生 CLI；加了 `--candidate` 也会这样。提醒用户即可。
- `config.allowedWorkspaces` 必须包含目标工作区，否则会报 `WORKSPACE_NOT_ALLOWED`。缺少时，本次命令加 `--allowed-workspace <dir>`，或请用户运行 `zimo init --workspace <dir>`。不要擅自改用户的全局配置。

`zimo` 不存在或预检失败时，停止并报告原因，不要改用别的方式模拟结果。

## 3. 派发

始终显式带 `--direct --workflow single`，这样跳过 zimo 自己的协调者，也不会默认进入需要审批的 plan-then-code 流程。

只读：

```bash
zimo run "<任务>" --direct --workflow single --worker grok --workspace <dir> --json
```

写代码（仅限用户明确要求）：

```bash
zimo run "<任务>" --direct --workflow single --worker codex --workspace <dir> --json
```

- 任务描述较长、含引号或换行时，写入文件并用 `--prompt-file <path>`，不要同时给位置参数。
- 预计耗时较长时加 `--timeout <毫秒>`（默认 600000）。调用方自己的命令超时要大于它。
- 不要加 `--no-worktree`，写任务保持 worktree 隔离。
- `zimo run` 会一直等到 worker 结束。需要放到后台时，把输出重定向到文件；**不要杀掉 zimo 进程**，zimo 退出会取消正在运行的 worker。任务结束前拿不到 `taskId`（它只在最终输出里），此时用不带参数的 `zimo status --json` 按 `goal` 找到对应任务；已知 `taskId` 时用：

```bash
zimo status <taskId> --json
```

## 4. 处理结果

看 JSON 里的 `status`，**不要看退出码**：`WAITING_USER` 的退出码也是 0。

| `status` | 含义 | 做法 |
| --- | --- | --- |
| `SUCCEEDED` | worker 完成 | 汇报 `executionResult.outputText`（为空时用 `executionResult.summary`），注明实际 worker `workerUsed` |
| `WAITING_USER` | 等待人工审批计划 | 停止，把 `taskId`、`approval.approvalId` 和 `approval.planPath` 交给用户 |
| `FAILED` | 执行失败 | 汇报 `error` 或 `executionResult.errorMessage`，不自动重试写任务 |
| `CANCELLED` / `UNKNOWN` | 被取消或状态不明 | 汇报状态，询问用户是否重新派发 |
| `QUEUED` / `STARTING` / `RUNNING` | 尚未结束（多见于轮询） | 继续用 `zimo status <taskId> --json` 轮询 |
| 输出是 `{"error": true, "errorCode": ...}` | CLI 或 Host 报错 | 汇报 `errorCode` 和 `message`，例如 `WORKSPACE_NOT_ALLOWED`、`WORKER_UNAVAILABLE`、`EXECUTION_TIMEOUT` |

轮询时看 `zimo status` 返回的 `task.status` 和 `executions[].status`；`zimo status` 不返回 worker 正文，正文以 `zimo run --json` 的 `executionResult.outputText` 为准，或读取 `artifacts[]` 里列出的产物文件。

## 5. 写任务的交付

写任务成功后，只报告：

- `worktreePath`：改动所在的 worktree 目录
- `worktreeBranch`：分支 `zimo/<taskId>`

并告诉用户改动尚未合回目标分支，是否合并由用户决定。

## 6. 必须停下并询问用户的情况

- 结果为 `WAITING_USER`，或任何需要审批的情况。
- 用户要求合并、验收或清理 worktree。
- 目标 worker 不可用、未授权或预检失败。
- 用户意图不清楚是只读还是改代码。

**禁止**执行 `zimo approve`、`zimo reject`、`zimo complete`、`zimo merge authorize`、`zimo merge process`、`zimo worktree remove`。这些由用户本人决定和执行。
