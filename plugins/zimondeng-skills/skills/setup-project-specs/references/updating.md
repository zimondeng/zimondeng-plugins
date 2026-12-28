# Updating

Update keeps the spec in step with the code that changed. It is not a second init.

If `docs/agent-spec/` is missing, say so and stop. Do not create it unless the user switches to init or asks for a full refresh.

## Scope

Use the range the user named. If they did not name one, use the current worktree diff (`git status`, `git diff`) when the project is a git checkout. If it is not, ask which paths to consider. Do not scan the whole repository because a range was omitted.

A full refresh is allowed only when the user asks for one in those words (or `全量`). Then follow the init path, and still preserve human regions and text outside the managed block.

## What to reopen

1. Search the spec for the changed paths and symbols.
2. Read those spec sections.
3. Re-collect evidence using the offline search rules in [code-search.md](code-search.md) (`rg`, `ast-grep`, and reading local files). Do not use cloud search such as `morph search`.
4. Decide, per rule: still true, outdated, or newly visible. When a rule disagrees with the changed code, apply the conflict attribution rules in [auditing.md](auditing.md):
   - `doc drift`（规范过时）: propose updating or removing the rule with the new evidence.
   - `code regression`（代码违规）: do **not** silently rewrite a valid spec to match violating code; keep the rule and flag the regression in the summary for the user.
   - `ambiguous / needs user decision`（无法判定，需用户拍板）: present both sides with file paths and wait for the user's decision before changing the rule.
   A new pattern needs the same sample count as init. One edited file does not become a new project rule.
5. Run incremental `Verification:` command validation per [verification.md](verification.md) on:
   - newly added or modified rules (passing `--draft <file>...` to `verify-plan`), and
   - existing rules whose command source (`package.json`, `Makefile`, `pyproject.toml`, `pom.xml`, Gradle, `.github/workflows/*`, or repo scripts) was touched by the diff.
   Replace `command-broken` / `not-in-repo` commands with `not specified` (noting why in the summary); keep `code-failing` commands with a note; mark skipped commands as「未实跑」.
6. Show a diff of the spec files you intend to change, the attribution and verification results, and say which rules you are leaving alone. Wait for confirmation.
7. Run `preserve-human` for every file that has a human region. Write only the confirmed files.
8. Run `apply-block` only when the managed block is missing or still points at the wrong index. It is safe to run when it already matches; it will not append a second block.
9. Run `check`.

Do not delete a rule only because one cited file moved. Update the path if the symbol still exists, or mark the rule outdated if the pattern is gone.

If a file has local edits you cannot merge without dropping a human region or an unmarked paragraph, show both versions and stop.

## Report

State which rules changed, why (including `doc drift` / `code regression` / unresolved conflicts), the new evidence, which rules you removed or marked outdated, incremental `Verification:` validation results, and the files you wrote.
