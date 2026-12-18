# agents-doctor

跨 Coding Agent 全局规则体检、技能使用频率审计与安全归档清理技能。

用于系统化整理本机多个 Agent（Codex、Claude Code、Antigravity、OpenCode、Grok、Gemini、Hermes、Pi、DSH 等，以及 `cc-switch` 等管理工具）长期积累的规则膨胀、多端漂移、断链死链、版本分叉和冗余技能注入问题。

## 能力概览

- **`rules`（全局规则体检与多端适配同步）**：对照强模型最佳实践精简全局 `AGENTS.md` / `CLAUDE.md`，逐字节冻结安全/网络等受保护规则，按各 Agent 技能语法与特性差异化同步并写入 `cc-switch.db`。
- **`skills`（全量技能盘点与真实调用统计）**：合并共享库、各 Agent 目录、插件和数据库；解析真实会话日志统计使用频次（严格过滤系统提示词自动注入假命中），识别 30/60 天未用项、功能重叠、版本分叉与死链。
- **`cleanup`（依赖检查 + 备份回滚 + 安全归档）**：先做跨技能引用与锁文件检查，再执行 WAL 安全备份、死链清理、版本统一（保留旧版独有资源）、插件覆盖去重与只移不删的归档，并生成可预检的自动回滚脚本。
- **`full`（全流程体检）**：按 `rules` -> `skills` -> `cleanup` 分阶段推进，每个写入阶段前强制确认。

## 安全原则

- 先只读审计，确认后再修改。
- 严禁硬删除技能源文件，一律归档到 `~/.agents/skills-archive/` 或备份目录。
- 严禁修改官方 builtin、`.system`、插件缓存内部文件。
- 所有受保护规则章节修改前后做 SHA-256 逐字节校验。

## 辅助脚本与测试

技能附带无外部依赖的 Python 3 标准库工具 `scripts/doctor_tools.py`：

```bash
python scripts/doctor_tools.py discover
python scripts/doctor_tools.py verify-section <file> "<heading>"
python scripts/doctor_tools.py check-links <dir1> [dir2 ...]
python scripts/doctor_tools.py plan-archive --shared <shared-dir> --skills <a,b> --agent-dir <dir1>
```

运行单元测试：

```bash
python tests/test_doctor_tools.py
```
