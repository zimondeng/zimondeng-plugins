# 平台与环境注意事项（zimo-delegate）

依据 `zimondeng/zimo` v0.2.0（`3df6461`）源码。以下各项都没有在真实环境中实测，**未验证**。

## 运行前提

- Node ≥ 24（根 `package.json` `engines`）。`zimo doctor --json` 的 `node.supported` 可确认。
- zimo 通过 GitHub Release 自包含包分发，安装脚本见 zimo 仓库 `docs/install.md`。调研时 `zimondeng/zimo` 的 Releases 列表为空，安装脚本当前能否直接安装**未验证**。
- 每次 `zimo` 命令都会启动一个 `zimo-host` 子进程，通过 stdio JSON-RPC 通信，命令结束即关闭；不需要常驻守护进程。

## 沙盒

调用方如果运行在沙盒中（例如 Codex 的沙盒），需要满足：

- 能写入 zimo 状态目录（默认 `~/.zimo`，可用 `ZIMO_HOME` 或 `--zimo-home` 改），其中包含 SQLite 状态库和 worktree。
- 能执行 `git worktree`（写任务需要）。
- worker 能联网访问各自的模型服务。

各家沙盒默认是否放行，**未验证**。失败时把错误原样报告给用户，不要尝试绕过沙盒。

## 工作区授权

Host 只接受 `allowedWorkspaces` 内的目录（`main.rs` `workspace()`），否则返回 `WORKSPACE_NOT_ALLOWED`。`zimo run` 不会自动授权当前目录。可在命令中加 `--allowed-workspace <dir>`，或由用户运行 `zimo init --workspace <dir>`。

## Windows

- zimo 发布矩阵包含 win32-x64，安装脚本 `scripts/install.ps1` 生成 `zimo.cmd`、`zimo.ps1` 和 `zimo`。
- `process.rs` `binary()` 在 Windows 上只接受扩展名为 `.exe`、`.js`、`.mjs`、`.cjs` 的 worker；以 `.cmd` 形式安装的 worker 可能被判为不可用（`available: false`）。ACP 适配器是 `.js`，由 node 启动，不受此限制。
- 在 PowerShell 中，含引号的任务描述容易出错，优先用 `--prompt-file`。
- Windows 实际运行**未验证**。

## 超时与长任务

- `--timeout` 单位是毫秒，默认 600000。
- 调用方命令超时或进程被终止时，zimo 随之退出并取消 worker。长任务放到后台运行时，保留 zimo 进程，用 `zimo status <taskId> --json` 轮询。

## 各智能体加载本技能

本技能随 `zimondeng-plugins` 的 `zimondeng-skills` 插件分发。安装方式见该仓库 README。各客户端能否正确发现本技能，**未验证**。
