---
name: agents-doctor
description: >
  Audit, streamline, and safely maintain user-level coding agent setups:
  slim and sync global instruction files (AGENTS.md / CLAUDE.md / GEMINI.md),
  inventory multi-agent skills with real session-log usage evidence, resolve
  version splits and duplicate injections, and safely archive unused skills
  with full backup and rollback support.
disable-model-invocation: true
---

# Agents Doctor

Diagnose and tidy a multi-agent coding environment across Codex, Claude Code, Antigravity, OpenCode, Grok, Gemini, Hermes, Pi, DSH, and optional managers like `cc-switch`.

This skill separates **read-only diagnosis** from **confirmed execution**. Never delete skill source files outright; archive to a reversible folder and generate a backup manifest before any mutation.

## Modes

The user's request picks the mode. If unspecified, ask once with the recommended default (`audit`).

| Mode | Focus | Reads | Writes |
|---|---|---|---|
| `rules` | Audit, streamline, and sync global `AGENTS.md` / `CLAUDE.md` across agents | `references/rules-audit.md` | Nothing until user approves the diff plan |
| `skills` | Inventory skills, measure real usage from session logs, detect dead links and conflicts | `references/skills-audit.md` | Optional read-only Markdown report only |
| `cleanup` | Execute approved dead-link removal, version unification, override dedup, and skill archiving | `references/safe-cleanup.md` | Only approved items after backup + manifest |
| `full` | End-to-end checkup: `rules` -> `skills` -> `cleanup` with explicit confirmation gates | Load each reference when its phase begins | Only after each phase's confirmation |

Read a reference file only when entering that phase. Do not preload all references up front.

## Core Guardrails

1. **Read-only first**: Complete discovery, evidence gathering, and diff/decision tables before modifying any file or database.
2. **Protect user boundaries**: Security rules, local proxy/network policies, and explicit user conventions must be identified up front, frozen verbatim, and verified byte-for-byte (SHA-256) after edits.
3. **Never confuse injection with usage**: When measuring skill usage from logs, count only real invocations (skill tool calls, explicit `SKILL.md` reads, user slash/dollar triggers). Exclude auto-injected `<skills>` catalogs and system prompts.
4. **Check dependencies before archiving**: Static-scan other skills, plugin overrides, and lockfiles before moving any skill so workflows do not silently break.
5. **Archive, never hard-delete**: Move retired shared skills to an archive directory (for example `~/.agents/skills-archive/`) rather than deleting sources. Back up SQLite databases with the SQLite Backup API (WAL-safe), never plain file copies while a manager is running.
6. **Respect protected trees**: Never modify or delete official built-in skills, `.system` skills, or plugin cache internals. Manage plugin duplicates via host overrides rather than editing cache files.
7. **Report evidence and blind spots**: Cite actual paths, hashes, log date ranges, and sample positive/negative log verifications. State clearly which agents lacked logs or were not runtime-restarted.

## Shared Helper Commands

Run the bundled stdlib-only helper from this skill directory:

```bash
python "<skill-dir>/scripts/doctor_tools.py" discover
python "<skill-dir>/scripts/doctor_tools.py" verify-section <file> "<heading>"
python "<skill-dir>/scripts/doctor_tools.py" check-links <dir1> [dir2 ...]
python "<skill-dir>/scripts/doctor_tools.py" plan-archive --shared <shared-skills-dir> --skills <name1,name2> --agent-dir <dir1> [--agent-dir <dir2> ...]
```

Use `--home <dir>` to override the home directory when testing or inspecting an alternate profile.

## Workflow Summary

### Phase 1: `rules` (Global Instructions Audit & Sync)

1. Read [references/rules-audit.md](references/rules-audit.md) and run `discover`.
2. Audit the primary global instruction file against current frontier-model prompting best practices (cut legacy over-caution and generic style lectures; keep verifiable goals, project/security/network boundaries; add concise independent-judgment, obstacle-recovery, and progress-update rules).
3. Verify any referenced tools or skill invocation syntax per agent (e.g., `$skill` in Codex, `/skill` in Claude Code, plain skill name elsewhere).
4. Present ranked findings, minimal diff, and protected-section hashes. Wait for confirmation.
5. Apply approved edits and adapt/sync across all enabled agents (and `cc-switch.db` `prompts` if present), preserving agent-unique sections.
6. Run `verify-section` on every touched file and DB entry to confirm protected sections match byte-for-byte.

### Phase 2: `skills` (Cross-Agent Inventory & Usage Audit)

1. Read [references/skills-audit.md](references/skills-audit.md) and run `discover` + `check-links`.
2. Merge installed skills across shared hubs, per-agent directories, plugins, and manager DBs. Classify symlinks, junctions, independent copies, broken links, version splits, and shared-dir auto-discovery leaks.
3. Scan local session logs (including compressed rollouts and SQLite stores) with strict anti-false-positive filters. Verify at least one high-frequency positive sample and one zero-hit injection-only negative sample.
4. Group skills into Core, On-Demand/Protected, and Prune Candidates, highlight functional overlaps, and list skills unused in the past 30/60 days alongside log coverage blind spots.
5. Present the decision table (and optionally save a checkable Markdown report). Make no destructive changes.

### Phase 3: `cleanup` (Safe Execution & Rollback)

1. Read [references/safe-cleanup.md](references/safe-cleanup.md) and run `plan-archive` on candidate skills to detect cross-skill references, lockfile entries, and agent copies.
2. Adjust the plan if dependencies exist (defer coupled skills or narrow distribution instead of archiving). Confirm final checklist with the user.
3. Create a timestamped backup directory containing a WAL-safe SQLite backup, config snapshots, replaced copies, `manifest.json`, and an idempotent rollback script with a dry-run preflight mode.
4. Execute in order: remove verified broken links and disabled residual links -> unify divergent versions (archiving unique legacy assets first) -> apply host overrides for plugin duplicates -> move approved independent skills to `skills-archive` and clean links/copies/DB flags/lock records.
5. Re-run `check-links`, validate all modified JSON files and `PRAGMA quick_check` on SQLite, run rollback dry-run preflight, and remind the user to restart background managers to refresh caches.

## Done Criteria

- **Audit modes (`rules` / `skills` read-only)**: Zero files or DB rows mutated (except an explicitly requested report file), all counts cross-check, and log blind spots are disclosed.
- **Execution modes (`rules` apply / `cleanup`)**: Backup + manifest exist, zero newly created broken links, protected sections pass byte-for-byte hash checks, SQLite `PRAGMA quick_check` returns `ok`, JSON configs parse cleanly, and rollback instructions are verified.
