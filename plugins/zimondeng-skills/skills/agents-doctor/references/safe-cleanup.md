# Safe Cleanup, Version Unification & Rollback

Use this reference during `cleanup` mode or Phase 3 of `full` mode.

## 1. Dependency Check Before Moving Anything

Before archiving or removing any skill, run:

```bash
python "<skill-dir>/scripts/doctor_tools.py" plan-archive \
  --shared "<home>/.agents/skills" \
  --skills "skill-a,skill-b" \
  --agent-dir "<home>/.codex/skills" \
  --agent-dir "<home>/.claude/skills"
```

Additionally inspect:

- Other `SKILL.md` files for cross-skill references (e.g., an animation skill referencing a review skill, or a workflow entrypoint referencing downstream skills).
- Host override files (e.g., `~/.claude/settings.json` `skillOverrides`).
- Install lockfiles (e.g., `~/.agents/.skill-lock.json`).
- Shared root symlinks (e.g., one agent's `skills/` directory linked wholesale to another agent's `skills/` directory).

If a zero-hit skill is referenced by an active workflow or recently maintained, **defer archiving** and only narrow per-agent distribution instead.

## 2. Mandatory Backup & Rollback Bundle

Create a timestamped directory (for example `<manager-dir>/backups/skill-cleanup-YYYYMMDD/`):

1. **SQLite backup**: Use Python's `sqlite3.Connection.backup()` (WAL-safe) instead of copying `.db` bytes directly.
2. **Config snapshots**: Back up every JSON/TOML file before editing (`settings.json`, `.skill-lock.json`, etc.).
3. **Directory copies**: Copy any independent skill directory that will be replaced or removed.
4. **Manifest**: Write `manifest.json` containing every removed link (path, type, target), every moved directory (source, archive path), every config key before/after, and every DB flag before/after.
5. **Rollback script**: Emit a rollback script supporting dry-run preflight (checking for unexpected post-cleanup drift) and `--apply` restore.

## 3. Execution Order

1. **Dead links & disabled residuals**:
   - Re-verify each target is truly missing before deleting a broken symlink/junction.
   - Only remove the link itself; never delete target directories or shared sources.
   - If an agent's root `skills/` folder links to another agent's `skills/` folder, disconnect only the root link rather than deleting entries inside the shared target.
2. **Version unification**:
   - Diff both directory trees completely (not just `SKILL.md`).
   - Archive unique assets from the older copy (e.g., site-specific `learnings/` or scripts) into `<archive>/<skill>-<old-ver>-assets/` before updating.
   - Preserve each host's expected directory style (copy vs link) and any host marker files.
3. **Duplicate elimination**:
   - Keep `.system` and official plugin versions untouched.
   - Prefer host-native overrides (`skillOverrides`) for plugin overlaps instead of editing plugin caches.
   - If a shared user copy collides with a `.system` skill via auto-discovery, move the user copy to `skills-archive` rather than deleting it.
4. **Archiving retired skills**:
   - Move `<shared-skills>/<name>` -> `<shared-archive>/<name>`.
   - Remove per-agent links pointing to it and matching independent copies (backing up any copy whose hash differs from the archived source).
   - Set all `enabled_*` columns to `0` in manager DB (keep rows for easy re-enable) and clean lockfile entries.

## 4. Mandatory Post-Execution Verification

Do not declare completion until all checks pass:

1. `check-links` reports **0 newly introduced broken links** across all scanned agent directories.
2. Every archived skill exists intact in `skills-archive` and is absent from the active shared hub.
3. Every unified version has matching `SKILL.md` hashes across all target locations, and archived legacy assets pass per-file SHA-256 checks.
4. All edited JSON files parse cleanly; SQLite `PRAGMA quick_check` returns `ok`.
5. Protected directories (`.system`, official `builtin`, plugin caches, explicitly excluded workflows) have zero writes.
6. Rollback script dry-run preflight exits 0.
7. Remind the user to restart background managers (like `cc-switch`) and open a fresh agent session to verify runtime discovery.
