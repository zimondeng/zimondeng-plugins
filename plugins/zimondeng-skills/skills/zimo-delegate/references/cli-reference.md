# zimo CLI 参考（zimo-delegate）

依据 `zimondeng/zimo` v0.2.0（`3df6461`）源码整理。所有命令均未在本机实际运行，**未验证**。

## 命令与参数

| 命令 / 参数 | 作用 | 源码位置 |
| --- | --- | --- |
| `zimo doctor --json` | 输出环境、host、worker 探测结果 | `packages/runner/src/cli/zimo.ts` `handleDoctor` |
| `zimo run "<prompt>" --direct --workflow single --worker <name> --workspace <dir> --json` | 直接派发单个任务并等待结束 | `cli/zimo.ts` `handleRun`；`cli/direct-orchestrator.ts` `runDirectTask` |
| `--direct` | 不使用协调者 LLM，直接驱动 Host | `handleRun` 的 `useDirect` |
| `--workflow single` | 单任务，不走 plan-then-code | `direct-orchestrator.ts` `shouldPlanThenCode` |
| `--worker <agy\|codex\|claude\|grok>` | 指定目标 worker | `cli/entry.ts` 帮助文本 |
| `--role <planner\|developer\|reviewer\|researcher>` | 指定角色；developer 为 workspace-write，其余为 read-only | `direct-orchestrator.ts` `defaultModeForRole` |
| `--prompt-file <path>` | 从文件读取任务，不能与位置参数同时使用 | `handleRun` |
| `--timeout <ms>` | 派发超时，毫秒；默认 600000，CLI 等待时另加 15000 宽限 | `handleRun`；`host-client.ts` `dispatchWaitMs`；`constants.ts` |
| `--workspace <dir>` | 任务工作区，默认当前目录 | `handleRun` |
| `--allowed-workspace <dir>` | 全局参数，临时追加授权工作区，可重复 | `entry.ts` `VALUE_FLAGS`；`cli/zimo.ts` |
| `--no-worktree` / `--worktree` | 关闭或强制 worktree；本技能不使用 `--no-worktree` | `handleRun` |
| `--candidate <n>` | 选择 `modelRoutes` 中第 n 个候选；会带模型目标 | `agent/model-routing.ts` |
| `--json` | 输出 JSON | 全局参数 |
| `zimo status <taskId> --json` | 查询任务、执行、审批、产物、worktree、交付与合并状态 | `handleStatus` → `query_task` |
| `zimo worktree list --json` | 列出 zimo 管理的 worktree | `handleWorktree` |
| `zimo init --workspace <dir>` | 写入配置并授权工作区（由用户执行） | `cli/zimo.ts` init 分支 |

没有 `--mode` 参数，模式由角色决定。没有 `zimo result` 命令，`read_result` 只是 Host 内部 RPC。

## 何时进入 direct 模式

`handleRun` 中满足任一条件即 direct：带 `--direct`、带 `--continue-task`、带 `--workflow`，或未配置 Runner LLM 且带 `--worker`。只写 `--worker` 而配置了 Runner LLM 时会走协调者，所以必须显式写 `--direct`。

不带 `--workflow`、`--no-plan`、`--worker` 时默认 plan-then-code：planner 只读出计划后请求审批，状态变为 `WAITING_USER`。

## 角色与模式

`inferRoleFromWorker`：agy → planner，codex → developer，claude → reviewer，grok → researcher。`defaultModeForRole`：developer → `workspace-write`，其他 → `read-only`。

## ACP 与原生 CLI

`packages/host-rust/src/process.rs` `transport()`：

- 默认 `preferAcp` 不为 false 时，agy、grok 走 ACP；codex、claude 需要 `ZIMO_ACP_CODEX` / `ZIMO_ACP_CLAUDE` 指向适配器脚本，Runner 会自动解析随包的 `@agentclientprotocol/codex-acp` 和 `claude-agent-acp`。
- 派发带模型目标（`target` 不为空）时强制 `native-cli`。配置了 `modelRoutes` 或使用 `--candidate` 会产生模型目标。

## `zimo doctor --json` 字段

- `node.version`、`node.supported`
- `host.ok`，失败时 `host.error`
- `config.allowedWorkspaces`、`config.modelRoutes`
- `workers[]`：`name`、`available`、`transport`（`acp` / `native-cli` / `mock`）、`authStatus`、`binaryPath`、`reason`

## `zimo run --json` 结果字段（`DirectRunResult`）

- `workflow`、`runId`、`taskId`、`status`
- `workerUsed`、`roleUsed`、`target`、`fallbackNotice`
- `executionResult`：`dispatchId`、`status`、`outcome`、`outputText`、`summary`（正文前 500 字）、`errorMessage`、`exitCode`、各产物引用
- `worktreePath`、`worktreeBranch`、`baseCommit`、`targetBranch`
- `approval`：`approvalId`、`planVersion`、`planPath` 等；`planSummary`
- `error`

`status` 取值：执行状态 `QUEUED`、`STARTING`、`RUNNING`、`SUCCEEDED`、`FAILED`、`CANCELLED`、`UNKNOWN`；plan-then-code 等待审批时为任务状态 `WAITING_USER`。

退出码：`status === "FAILED"` 时为 1，其余（包括 `WAITING_USER`）为 0；参数错误为 2；RPC 错误为 1，`--json` 时输出 `{"error": true, "errorCode", "message", "details"}`。

## `zimo status <taskId> --json` 字段（`QueryTaskResult`）

`task`（含 `status`、`workspace`、`goal`）、`executions[]`（`dispatchId`、`worker`、`role`、`mode`、`status`、`errorMessage`）、`approvals[]`、`latestApproval`、`artifacts[]`（含 `kind`、`locator`）、`worktree`（`path`、`branch`、`targetBranch`、`effectiveWorkspace`）、`delivery`、`integration`。不包含 worker 正文。

## 审批、worktree 与合并

- 新建任务 `plan_version` 默认为 0；workspace-write 只在 `plan_version > 0` 或要求审批时才需要已批准计划（`worker.rs`）。因此 direct single 写任务本身不需要审批。
- 写任务默认隔离：`$ZIMO_HOME/worktrees/<repo-hash-12>/<taskId>`，分支 `zimo/<taskId>`（`worktree.rs` `isolate`）。
- 交付要求 worker 已提交改动，否则 `inspect_delivery` 报 `uncommitted_changes`（`delivery.rs`）。
- 合并需要 `merge_authorizations` 中的授权，否则停在 `AWAITING_AUTH`（`delivery.rs` `enqueue`）。`decide_approval` 与 `merge_authorize` 是特权 RPC，只由 `zimo approve` / `zimo merge authorize` 以 `--privileged-cli` 调用；CLI 不检查是否为真人操作。
- `zimo run` 结束时关闭 Host；Host 在 stdin 关闭时取消仍在运行的 worker（`main.rs` `pump`）。
