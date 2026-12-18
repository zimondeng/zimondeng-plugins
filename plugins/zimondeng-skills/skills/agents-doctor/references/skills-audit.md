# Cross-Agent Skills Inventory & Usage Audit

Use this reference during `skills` mode or Phase 2 of `full` mode.

## 1. Inventory Scope

Enumerate all user-level skill locations (do not count marketplace source clones, backup folders, or project `node_modules` as installed user skills):

1. **Shared hubs & managers**:
   - `~/.agents/skills` (note: many agents auto-discover this folder even when per-agent toggles are off)
   - `~/.cc-switch/skills` and read-only `cc-switch.db` (`skills`, `skill_repos`)
2. **Per-agent skill & plugin directories**:
   - Codex (`~/.codex/skills`, `.system`)
   - Claude Code (`~/.claude/skills`, `~/.claude/plugins/cache`, `~/.claude/settings.json` `skillOverrides`)
   - Antigravity / Gemini (`~/.gemini/config/skills`, `~/.gemini/config/plugins`, `~/.gemini/skills`, official `builtin`)
   - OpenCode (`~/.config/opencode/skills`)
   - Grok (`~/.grok/skills`)
   - Hermes (`~/.hermes/skills`), Pi (`~/.pi/agent/skills` or configured packages), DSH (`~/.dsh/skills`), and any other discovered agent dirs
3. **Classify every entry**:
   - Link type: symlink, junction, or independent directory.
   - Target status: valid target vs broken link.
   - Content hash of `SKILL.md` (flag same-name skills with different hashes as version splits).
   - Frontmatter `description` character length (for theoretical context overhead; note that some agents inject name+path only, not full descriptions).

## 2. Measuring Real Usage (Anti-False-Positive Rules)

Scan local session history where available:

- Codex: `~/.codex/sessions/**/*.jsonl` and `.jsonl.zst`, plus `~/.codex/history.jsonl`
- Claude Code: `~/.claude/projects/**/*.jsonl`, `~/.claude/history.jsonl`
- Antigravity: `~/.gemini/antigravity/brain/**/.system_generated/logs/transcript.jsonl`
- Grok: `~/.grok/sessions/*.jsonl`
- OpenCode: `~/.local/share/opencode/opencode.db`

### What Counts as Usage

- **Direct tool evidence** (highest trust): `Skill` tool invocations, `task.load_skills`, explicit `read_file`/`Read` or shell commands reading a specific `SKILL.md`, or explicit skill helper CLI commands.
- **Explicit command evidence** (secondary): User-authored `$skill`, `/skill`, or structured skill trigger commands when no direct tool call was already logged for that skill in the same session (avoid double-counting).

### What Must Be Excluded

- System prompt `<skills>` catalogs and `world_state` / host skill list injections.
- Plain prose mentions of a skill name.
- Pure metadata/stat checks and the audit run itself.

### Mandatory Sanity Checks

1. Verify at least one **high-frequency positive sample** (cite exact session file + line).
2. Verify at least one **zero-hit negative sample** that appeared frequently in injected skill catalogs but had zero real invocations.
3. Explicitly report each agent's log coverage window (earliest/latest timestamps) and blind spots (e.g. agents with stale or missing logs).

## 3. Classification & Decision Output

Organize the report into clear action tiers:

1. **Core**: Repeated recent usage with direct tool evidence, or critical personal infrastructure.
2. **On-Demand / Protected**: Low-frequency high-value tools, team/project workflows, official `builtin` and `.system` skills (never propose deleting protected items).
3. **Prune / Archive Candidates**: Zero-hit or long-stale (30/60+ days) independent skills, especially duplicates inside functional overlap groups (frontend design, animation, browser/desktop automation, code review, research, spec workflows).

Highlight management anomalies separately:

- Broken symlinks/junctions by agent.
- Shared-hub leaks (disabled in manager DB but still auto-discovered from `~/.agents/skills`).
- Version splits (same skill name with different hashes across locations).
- Plugin vs shared-skill overlaps (check host `skillOverrides` before assuming both are active).
- Independent copies that may drift from the shared source.
