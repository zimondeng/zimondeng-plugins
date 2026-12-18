# Global Rules Audit & Multi-Agent Sync

Use this reference during `rules` mode or Phase 1 of `full` mode.

## 1. Discovery & Protection Identification

1. Run `python "<skill-dir>/scripts/doctor_tools.py" discover` to locate:
   - Existing global instruction files (`~/.codex/AGENTS.md`, `~/.claude/CLAUDE.md`, `~/.grok/AGENTS.md`, `~/.config/opencode/AGENTS.md`, `~/.gemini/config/AGENTS.md`, `~/.gemini/GEMINI.md`, etc.).
   - Optional manager stores (such as `~/.cc-switch/cc-switch.db` `prompts` table and `settings.json`).
2. Identify **protected sections** before proposing any edits:
   - Network / proxy fallback order and connectivity rules.
   - Security, credential, sandbox, and permission boundaries.
   - Output formats consumed by automation or explicit user conventions (such as Git commit language rules).
3. Record exact baseline hashes of protected sections via:
   ```bash
   python "<skill-dir>/scripts/doctor_tools.py" verify-section <file> "## 6. Network Access"
   ```

## 2. Audit Criteria (Frontier Model Alignment)

Rank findings by how strongly they constrain autonomous execution:

- **P0 (High friction / premature stops)**:
  - Global "bias toward caution over speed" preambles.
  - Blanket "if anything is unclear, stop and ask" rules that prevent checking code, logs, tests, or docs first.
  - Rigid tool-fallback rules that deadlock when a single docs/search tool times out or errors.
- **P1 (Over-prescriptive style dogma)**:
  - Arbitrary line-count rules ("if 200 lines could be 50, rewrite it").
  - Absolute bans on single-use abstractions or defensive error handling.
  - Rigid fixed-step plan templates or roleplay checks.
- **P2 (Redundant prose & slogans)**:
  - Repetitive motivational headers, closing "working if" footers, and duplicated engineering principles across sections.

### High-Value Rules to Keep or Add Concisely

- **Independent judgment**: Resolve uncertainty via code/tests/logs/docs first; make reasonable reversible decisions independently; evaluate user pushback on merits (defend sound reasoning with evidence, investigate if unsure, name exact mistakes if wrong).
- **Outcome & verification loop**: Define success criteria, reproduce bugs when feasible, run relevant checks, adapt based on evidence without repeating failed attempts blindly, report verified results and remaining gaps.
- **Obstacle recovery**: Change approach within task scope when blocked (respecting protected network/security rules); finish independent work and report blockers clearly; ask before substituting a different deliverable.
- **Long-run progress updates**: Briefly report meaningful progress at natural milestones (and roughly every 60 seconds on persistent/autonomous agents like Codex); skip updates when nothing changed.

## 3. Tool & Syntax Verification

Never assume a referenced tool or slash command exists across every agent:

- Verify installed skill names and CLI executables locally.
- Adapt per-agent differences when syncing from the canonical baseline:

| Agent | Typical File & Title | Skill Reference Style | Special Adaptation |
|---|---|---|---|
| Codex | `~/.codex/AGENTS.md` (`# AGENTS.md`) | `` `$skill-name` `` | Keep persistent/60s progress cadence if used |
| Claude Code | `~/.claude/CLAUDE.md` (`# CLAUDE.md`) | `` `/skill-name` `` | Milestone-based progress updates |
| Antigravity | `~/.gemini/config/AGENTS.md` (`# AGENTS.md`) | `` the `skill-name` skill `` | Preserve agent-only sections (e.g. Git commit language) |
| OpenCode / Grok / Others | Agent's `AGENTS.md` (`# AGENTS.md`) | `` the `skill-name` skill `` | Milestone-based progress updates |

## 4. Safe Sync & Verification

1. Present the ranked audit report, minimal diff, and canonical draft. Wait for confirmation.
2. Back up all target files and snapshot `cc-switch.db` via SQLite Backup API before writing.
3. Preserve each file's existing newline convention (`LF` vs `CRLF`) and keep DB text normalized consistently (`LF`).
4. Verify after write:
   - Every disk file matches its corresponding `cc-switch.db` `prompts` row (if managed).
   - Every protected section matches the baseline SHA-256 byte-for-byte.
   - `PRAGMA quick_check` returns `ok`.
   - Remind the user to restart any running tray manager (e.g. `cc-switch`) so UI caches reload.
