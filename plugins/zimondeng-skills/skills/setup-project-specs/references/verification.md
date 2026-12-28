# Verification command validation

Rules in `docs/agent-spec/` may include a `Verification:` command. Before trusting or writing a verification command, extract, classify, and validate it so broken or fabricated commands do not enter the spec.

This document is the single source of truth shared by `init`, `update`, and `audit`.

## Division of labor

`spec_tools.py verify-plan` is strictly read-only. It extracts commands, normalizes and deduplicates them, checks repository sources, classifies risk, and recommends `run` or `skip`. It never executes shell commands.

The agent performs live execution only for commands marked `action: "run"` and records the result state.

```bash
python "<skill-dir>/scripts/spec_tools.py" verify-plan <project-root>
python "<skill-dir>/scripts/spec_tools.py" verify-plan <project-root> --draft <draft-file>...
```

## Extraction and deduplication

- Parse every `### Rule` section's `Verification:` field (inline backticks, plain text lines, and fenced code blocks).
- Recognize `not specified` (or empty) as `not-specified`.
- Normalize consecutive whitespace and deduplicate identical commands across rules, keeping back-references (`file`, `rule`) to every rule that cites the command.

## Repository-source check

A command must be backed by the repository itself:

- `package.json` `scripts` (including `npm test`, `npm run <name>`, `pnpm <name>`, `yarn <name>`, `bun run <name>`)
- `Makefile` targets (`make <target>`)
- `pyproject.toml` / Python project manifests (`pytest`, `ruff`, `mypy`, `flake8`, `python -m unittest`, etc.)
- `pom.xml` / `build.gradle` / `build.gradle.kts` (`mvn`, `./mvnw`, `gradle`, `./gradlew`)
- `Cargo.toml` / `go.mod`
- `.github/workflows/*.yml` or `.yaml`
- Existing repository script paths (for example `./scripts/check.sh`, `node scripts/validate.mjs`, `python tests/test_app.py`)

If the referenced script, target, or file is missing from the repository, mark it `not-in-repo` and do not execute it.

## Risk categories and untrusted-command guard

Every extracted command is classified into one risk category:

| Category | Meaning | Default action |
|---|---|---|
| `safe-check` | Read-only test, lint, typecheck, or `--check` validation command | Auto-run (when repo-backed) |
| `writes` | Mutates files, auto-fixes/formats, cleans, installs deps, migrates/resets DB | Skip and list |
| `deploy-network` | Deploys, publishes, pushes, releases, or calls remote endpoints | Skip and list |
| `long-running` | Dev servers, watch mode, daemons, interactive services | Skip and list |
| `unknown` | Cannot be confidently classified as a read-only check | Skip and list |

**Untrusted-command guard:** Never auto-run any command containing shell pipes (`|`), chaining (`;`, `&&`, `||`), redirections (`>`, `>>`, `<`), backgrounding (`&`), newlines, or command substitution (`$(...)` or backticks). Treat them as `skipped-unsafe`.

For `package.json` scripts, inspect the underlying script body as well; if the script body performs writes, deploys, or starts a dev server, skip it.

## Execution guardrails

- **Default safety strategy:** automatically execute only `safe-check` commands with `action: "run"`. Skip and list all other risk categories (`writes`, `deploy-network`, `long-running`, `unknown`, `not-in-repo`).
- **No environment fabrication:** do not auto-install packages or tools, do not fabricate environment variables, and do not read `.env` or other secret files to make a command pass.
- **Worktree check:** run `git status --porcelain` before and after live execution. If a command unexpectedly creates or modifies files in the worktree, report the newly dirty paths in the summary or audit report. Do not roll back, `git checkout`, or delete them.
- **Timeout:** default **120 seconds** per command. If a command exceeds the timeout, terminate its entire process group and record `timeout`.

## Result states

| State | Meaning |
|---|---|
| `verified` | Executed and exited 0 |
| `command-broken` | Executed and failed due to invalid invocation (missing script/target, unknown flag, bad path, syntax error) |
| `skipped-env` | Command is valid in the repo, but required runtime, tool, dependency, or local service is unavailable in this environment |
| `code-failing` | Command is valid and ran, and failed because current code fails the test/lint/typecheck |
| `timeout` | Exceeded the 120s timeout (process group terminated) |
| `skipped-unsafe` | Skipped due to risk category (`writes`, `deploy-network`, `long-running`, `unknown`) or shell metacharacters |
| `not-in-repo` | Script, target, or file does not exist in the repository |
| `not-specified` | Rule's `Verification:` is `not specified` or empty |

## Handling by mode

### `init` and full refresh

1. Run `verify-plan <project-root> --draft <draft-file>...` on the drafted spec files before asking for confirmation.
2. Execute only `action: "run"` (`safe-check`) commands.
3. Apply pre-write rules before writing final spec files:
   - `command-broken` or `not-in-repo`: do **not** write the broken command into the spec; replace it with `not specified` and explain why in the confirmation summary.
   - `code-failing`: write the command as-is (the command itself is valid) and note in the summary that the current code fails it.
   - `skipped-unsafe`, `skipped-env`, or `timeout`: may be written when repo-backed; mark as「未实跑」with the reason in the summary.
4. Include the verification summary in the confirmation message.

### `update`

Incremental validation only:

1. Identify newly added or modified rules (via `--draft` or updated spec files) and existing rules whose command source (`package.json`, `Makefile`, `pyproject.toml`, `pom.xml`, Gradle, `.github/workflows/*`, repo scripts) was touched by the diff.
2. Run `verify-plan` on those files and execute only `action: "run"` commands for the affected rules.
3. Apply the same pre-write rules as `init` (`command-broken` / `not-in-repo` -> `not specified` + summary note; `code-failing` -> keep + note; skipped -> mark「未实跑」).

### `audit`

Strictly read-only (never edit spec files):

1. Run `verify-plan <project-root>` against the existing spec tree.
2. Execute only `action: "run"` (`safe-check`) commands, checking `git status --porcelain` before and after.
3. Map outcomes to audit report labels:
   - `command-broken`, `not-in-repo` -> **Confirmed issue**
   - `code-failing` -> **Confirmed issue** (command is valid; current code fails it)
   - `skipped-env`, `timeout`, `skipped-unsafe` -> **Insufficient evidence** (state the reason; `skipped-unsafe` is a safety skip, not a spec defect by itself)
   - `verified` -> pass (list in verification summary)
   - `not-specified` -> informational (not an error by itself)
