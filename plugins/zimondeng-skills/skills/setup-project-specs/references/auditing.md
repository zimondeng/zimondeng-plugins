# Auditing

Audit is read-only. Do not create, edit, or delete spec files, instruction files, source files, or agent config. Do not run `apply-block`. Search offline using `rg`, `ast-grep`, and local file reads per [code-search.md](code-search.md); do not use cloud search such as `morph search`.

If `docs/agent-spec/` is missing, the report is that single confirmed gap. Stop. Do not create the tree.

## Checks

Run:

```bash
python "<skill-dir>/scripts/spec_tools.py" check <project-root>
python "<skill-dir>/scripts/spec_tools.py" verify-plan <project-root>
```

`check` covers empty files, placeholder text, broken relative links, evidence paths that do not exist or escape the project, an Observed rule with one evidence path, an Explicit quote that is missing, not in the cited file, or unrelated to the description, and a non-heading line in `CLAUDE.md`, `CLAUDE.local.md`, or `AGENTS.md` that no Explicit rule quotes. It does not understand whether a rule is true. `CONTRIBUTING.md` is not part of that quote check.

You still read the spec and check:

- **Structure.** `index.md` is a map. Every row points at a file that exists. No spec file is a stub.
- **Evidence.** Cited symbols still look like the rule. If search misses a symbol, label that insufficient evidence, not a confirmed defect. A Rule heading whose evidence is one mechanism (one class, or a class plus the type it uses, or one entrypoint) is a confirmed issue: that note belongs under Observations. Two samples marked High are a confirmed issue. High requires three samples or an explicit checker.
- **Consistency.** Two spec files disagree, or a rule disagrees with the code you opened. Every spec-vs-code mismatch must be attributed (see **Conflict attribution** below).
- **Verification.** Validate `Verification:` commands extracted by `verify-plan` following [verification.md](verification.md). Automatically run only `safe-check` commands (`action: "run"`); skip and list all other risk categories. Record `git status --porcelain` before and after live runs. If any command creates or modifies files in the worktree, report those newly dirty paths in the audit report and do **not** roll back, `git checkout`, or delete them.
- **Coverage.** A top-level package from `discover` has no spec row, and the code there has a repeated pattern. Say the gap. Do not fill it during an audit.
- **Integration.** The managed block exists in the chosen instruction file, appears once, and names `docs/agent-spec/index.md`. A second copy is a confirmed issue. A missing block is a confirmed issue only when a spec tree exists and no instruction file points at it.

### Conflict attribution（冲突归因）

Whenever an audit finds that a spec rule disagrees with the live code you opened (or two spec files disagree), do not stop at "inconsistent". Explicitly distinguish whether the **spec is outdated** or the **code violated a valid spec**.

**Evidence to gather before attributing:**

1. Rule `Status` (`Explicit` vs `Observed`) and its cited source.
2. For `Explicit` rules: re-open the authoritative source (`CLAUDE.md`, `AGENTS.md`, `.editorconfig`, linter/CI config, ADR) to confirm whether that source still exists and still states the rule.
3. Live codebase coverage: sample multiple relevant files offline with `rg` / `ast-grep` (per [code-search.md](code-search.md)) to see whether the mismatch is isolated (1–2 files or a recent change) or majority/universal across the repo. Read-only `git log` may be used to check whether the codebase migrated or regressed.

**Decision matrix:**

| Attribution | When to assign |
|---|---|
| `doc drift`（规范过时） | `Observed` rule whose pattern is no longer followed by the majority of live code (or whose cited symbols/modules were refactored across the repo); OR `Explicit` rule whose cited doc/config was itself changed or removed so the spec no longer matches the source. |
| `code regression`（代码违规） | `Explicit` rule whose authoritative doc/config/checker still exists and still states the rule, while the opened code violates it; OR `Observed` rule still followed by the clear majority of the codebase, with only isolated file(s) deviating without a documented exception. |
| `ambiguous / needs user decision`（无法判定，需用户拍板） | Live code is roughly split between competing patterns with no authoritative doc/config settling it; OR an `Explicit` doc/config still states the old rule while almost all live code has already moved to a new pattern. |
| `Insufficient evidence`（证据不足） | Cited files/symbols could not be opened, or offline search cannot prove coverage (for example reflection, Spring runtime injection, or dynamic `import()`). Do not guess an attribution without opening the code. |

**No silent side-picking:** never edit specs or code during audit, and never declare a winner in an `ambiguous / needs user decision` case. State both sides with exact file paths and ask the user to decide.

## Report labels

- **Confirmed issue.** `check` reported it, `Verification:` is `command-broken` / `not-in-repo` / `code-failing`, or you opened the file and the claim is false.
- **Potential issue.** Something looks wrong and you did not prove it. Unmarked spec files are potential: someone may maintain them by hand.
- **Insufficient evidence.** You could not find the symbol, search could not cover runtime wiring (reflection, Spring runtime injection, dynamic `import()`), or a `Verification:` command was `skipped-env` / `timeout` / `skipped-unsafe`. Say what you tried.

## Output format

### Conflict attribution entry

Attach `Attribution:` as a secondary label under **Confirmed issue** (or as a tentative attribution under **Potential issue**):

```markdown
- **[Confirmed issue]** `docs/agent-spec/<file>.md` — Rule N: <title>
  - **Attribution:** `doc drift` | `code regression` | `ambiguous / needs user decision`
  - **Rule status & source:** `Explicit` / `Observed` (`<cited-path>`)
  - **Live code evidence:** `<path-1>`, `<path-2>` (coverage: e.g. 1/8 files deviate, or 7/8 files migrated)
  - **Basis:** <concise explanation tied to the decision matrix>
  - **Suggested next step:** <e.g. run update to refresh spec / fix code to match rule / user decision needed>
```

### Verification validation summary

```markdown
## Verification commands

Worktree before/after: clean -> clean (or list newly dirty paths without modifying them)

| Command | Rules | Source | Risk | State | Notes |
|---|---|---|---|---|---|
| `pytest -q` | `testing.md#Rule 1` | `pyproject.toml` | `safe-check` | `verified` | exit 0 |
| `npm run old-lint` | `frontend.md#Rule 2` | `not-in-repo` | `safe-check` | `not-in-repo` | Confirmed issue: script missing from `package.json` |
| `npm run format` | `frontend.md#Rule 3` | `package.json` | `writes` | `skipped-unsafe` | Insufficient evidence: mutating command skipped by default |
```

Do not write the report into the repository unless the user asks for a file. The default is the conversation.
