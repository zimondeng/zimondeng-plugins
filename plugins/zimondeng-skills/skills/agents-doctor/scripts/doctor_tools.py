#!/usr/bin/env python3
"""Read-only discovery, verification, and archive-planning helpers for agents-doctor."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any

INSTRUCTION_CANDIDATES = (
    ("codex", Path(".codex") / "AGENTS.md"),
    ("claude", Path(".claude") / "CLAUDE.md"),
    ("grok", Path(".grok") / "AGENTS.md"),
    ("opencode", Path(".config") / "opencode" / "AGENTS.md"),
    ("antigravity", Path(".gemini") / "config" / "AGENTS.md"),
    ("gemini", Path(".gemini") / "GEMINI.md"),
    ("hermes", Path(".hermes") / "AGENTS.md"),
    ("pi", Path(".pi") / "agent" / "AGENTS.md"),
)

SKILL_DIR_CANDIDATES = (
    ("shared", Path(".agents") / "skills"),
    ("archive", Path(".agents") / "skills-archive"),
    ("cc-switch", Path(".cc-switch") / "skills"),
    ("codex", Path(".codex") / "skills"),
    ("claude", Path(".claude") / "skills"),
    ("grok", Path(".grok") / "skills"),
    ("opencode", Path(".config") / "opencode" / "skills"),
    ("gemini", Path(".gemini") / "skills"),
    ("antigravity", Path(".gemini") / "config" / "skills"),
    ("hermes", Path(".hermes") / "skills"),
    ("pi", Path(".pi") / "agent" / "skills"),
    ("dsh", Path(".dsh") / "skills"),
    ("kiro", Path(".kiro") / "skills"),
    ("lingma", Path(".lingma") / "skills"),
    ("reasonix", Path(".reasonix") / "skills"),
    ("reqsonix", Path(".reqsonix") / "skills"),
    ("zcode", Path(".zcode") / "skills"),
    ("codebuddy", Path(".codebuddy") / "skills"),
)

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def is_reparse_or_symlink(path: Path) -> bool:
    if path.is_symlink():
        return True
    is_junction = getattr(os.path, "isjunction", None)
    if callable(is_junction):
        try:
            return bool(is_junction(path))
        except OSError:
            return False
    return False


def read_link_target(path: Path) -> str | None:
    try:
        return os.readlink(path)
    except OSError:
        return None


def scan_skill_dir(root: Path) -> dict[str, Any]:
    root_is_link = is_reparse_or_symlink(root)
    info: dict[str, Any] = {
        "path": str(root),
        "is_link": root_is_link,
        "link_target": read_link_target(root) if root_is_link else None,
        "valid_skills": [],
        "broken_links": [],
        "link_count": 0,
    }
    if not root.exists():
        info["exists"] = False
        return info
    info["exists"] = True

    try:
        entries = sorted(root.iterdir(), key=lambda p: p.name.lower())
    except OSError as exc:
        info["error"] = str(exc)
        return info

    for entry in entries:
        if entry.name.startswith("."):
            continue
        linked = is_reparse_or_symlink(entry)
        if linked:
            info["link_count"] += 1
        target = read_link_target(entry) if linked else None
        if linked and not entry.exists():
            info["broken_links"].append(
                {"name": entry.name, "path": str(entry), "target": target}
            )
            continue
        if not entry.is_dir():
            continue
        skill_md = entry / "SKILL.md"
        if not skill_md.is_file():
            continue
        raw = skill_md.read_bytes()
        lf = raw.replace(b"\r\n", b"\n")
        info["valid_skills"].append(
            {
                "name": entry.name,
                "path": str(entry),
                "is_link": linked,
                "link_target": target,
                "resolved": str(entry.resolve()),
                "skill_md_sha256": sha256_bytes(raw),
                "skill_md_lf_sha256": sha256_bytes(lf),
                "skill_md_bytes": len(raw),
            }
        )
    return info


def inspect_cc_switch_db(db_path: Path) -> dict[str, Any]:
    result: dict[str, Any] = {"path": str(db_path), "exists": db_path.is_file()}
    if not db_path.is_file():
        return result
    conn: sqlite3.Connection | None = None
    try:
        uri = f"{db_path.resolve().as_uri()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=5)
        cur = conn.cursor()
        tables = {
            row[0]
            for row in cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        result["tables"] = sorted(tables)
        if "prompts" in tables:
            rows = cur.execute(
                "SELECT id, app_type, enabled, length(content) FROM prompts ORDER BY app_type"
            ).fetchall()
            result["prompts"] = [
                {"id": r[0], "app_type": r[1], "enabled": bool(r[2]), "length": r[3]}
                for r in rows
            ]
        if "skills" in tables:
            result["skills_count"] = cur.execute("SELECT COUNT(*) FROM skills").fetchone()[0]
            cols = [c[1] for c in cur.execute("PRAGMA table_info(skills)").fetchall()]
            enabled_cols = [c for c in cols if c.startswith("enabled_")]
            enabled_counts: dict[str, int] = {}
            for col in enabled_cols:
                enabled_counts[col] = cur.execute(
                    f'SELECT COUNT(*) FROM skills WHERE "{col}" = 1'
                ).fetchone()[0]
            result["enabled_counts"] = enabled_counts
    except sqlite3.Error as exc:
        result["error"] = str(exc)
    finally:
        if conn is not None:
            conn.close()
    return result


def cmd_discover(args: argparse.Namespace) -> int:
    home = Path(args.home).expanduser().resolve() if args.home else Path.home().resolve()
    instructions = []
    for agent, rel in INSTRUCTION_CANDIDATES:
        full = home / rel
        if full.is_file():
            raw = full.read_bytes()
            instructions.append(
                {
                    "agent": agent,
                    "path": str(full),
                    "bytes": len(raw),
                    "lines": len(raw.splitlines()),
                    "crlf": b"\r\n" in raw,
                    "sha256": sha256_bytes(raw),
                }
            )

    skill_dirs = {}
    for name, rel in SKILL_DIR_CANDIDATES:
        full = home / rel
        if full.exists() or is_reparse_or_symlink(full):
            scanned = scan_skill_dir(full)
            skill_dirs[name] = {
                "path": scanned["path"],
                "is_link": scanned["is_link"],
                "link_target": scanned["link_target"],
                "valid_count": len(scanned["valid_skills"]),
                "broken_count": len(scanned["broken_links"]),
                "link_count": scanned["link_count"],
                "broken_links": scanned["broken_links"],
            }

    db_info = inspect_cc_switch_db(home / ".cc-switch" / "cc-switch.db")
    payload = {
        "home": str(home),
        "instructions": instructions,
        "skill_dirs": skill_dirs,
        "cc_switch_db": db_info,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def extract_section(text: str, heading_query: str) -> dict[str, Any]:
    lines = text.splitlines(keepends=True)
    target_norm = heading_query.strip()
    start_idx: int | None = None
    target_level: int | None = None

    for idx, line in enumerate(lines):
        stripped = line.rstrip("\r\n").strip()
        match = HEADING_RE.match(stripped)
        if not match:
            continue
        level = len(match.group(1))
        title = match.group(2).strip()
        if stripped == target_norm or title == target_norm:
            start_idx = idx
            target_level = level
            break

    if start_idx is None or target_level is None:
        return {"found": False, "heading": heading_query}

    end_idx = len(lines)
    for idx in range(start_idx + 1, len(lines)):
        stripped = lines[idx].rstrip("\r\n").strip()
        match = HEADING_RE.match(stripped)
        if match and len(match.group(1)) <= target_level:
            end_idx = idx
            break

    section_raw = "".join(lines[start_idx:end_idx]).encode("utf-8")
    section_lf = section_raw.replace(b"\r\n", b"\n")
    return {
        "found": True,
        "heading": lines[start_idx].rstrip("\r\n"),
        "start_line": start_idx + 1,
        "end_line": end_idx,
        "raw_bytes": len(section_raw),
        "raw_sha256": sha256_bytes(section_raw),
        "lf_bytes": len(section_lf),
        "lf_sha256": sha256_bytes(section_lf),
    }


def cmd_verify_section(args: argparse.Namespace) -> int:
    file_path = Path(args.file)
    if not file_path.is_file():
        print(json.dumps({"error": f"file not found: {file_path}"}, ensure_ascii=False))
        return 1
    text = file_path.read_text(encoding="utf-8")
    result = extract_section(text, args.heading)
    result["file"] = str(file_path)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["found"] else 1


def cmd_check_links(args: argparse.Namespace) -> int:
    broken_links: list[dict[str, Any]] = []
    skills_by_name: dict[str, list[dict[str, Any]]] = {}

    for raw_dir in args.dirs:
        root = Path(raw_dir)
        scanned = scan_skill_dir(root)
        for broken in scanned["broken_links"]:
            broken_links.append({"root": str(root), **broken})
        for skill in scanned["valid_skills"]:
            skills_by_name.setdefault(skill["name"], []).append(
                {
                    "root": str(root),
                    "path": skill["path"],
                    "is_link": skill["is_link"],
                    "resolved": skill["resolved"],
                    "lf_sha256": skill["skill_md_lf_sha256"],
                }
            )

    divergent = {}
    for name, entries in sorted(skills_by_name.items()):
        hashes = sorted({e["lf_sha256"] for e in entries})
        if len(hashes) > 1:
            divergent[name] = {"distinct_hashes": hashes, "entries": entries}

    payload = {
        "scanned_dirs": len(args.dirs),
        "unique_skills": len(skills_by_name),
        "broken_count": len(broken_links),
        "divergent_count": len(divergent),
        "broken_links": broken_links,
        "divergent_skills": divergent,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if args.fail_on_broken and broken_links:
        return 1
    return 0


def cmd_plan_archive(args: argparse.Namespace) -> int:
    shared_dir = Path(args.shared)
    candidates = [s.strip() for s in args.skills.split(",") if s.strip()]
    agent_dirs = [Path(d) for d in (args.agent_dir or [])]

    other_skill_texts: dict[str, str] = {}
    if shared_dir.is_dir():
        candidate_set = set(candidates)
        for entry in sorted(shared_dir.iterdir(), key=lambda p: p.name.lower()):
            if entry.name in candidate_set or entry.name.startswith(".") or not entry.is_dir():
                continue
            skill_md = entry / "SKILL.md"
            if skill_md.is_file():
                try:
                    other_skill_texts[entry.name] = skill_md.read_text(encoding="utf-8")
                except OSError:
                    continue

    plan = []
    for name in candidates:
        source_dir = shared_dir / name
        source_md = source_dir / "SKILL.md"
        source_exists = source_dir.exists()
        source_lf_hash = (
            sha256_bytes(source_md.read_bytes().replace(b"\r\n", b"\n"))
            if source_md.is_file()
            else None
        )

        affected_links = []
        independent_copies = []
        for agent_dir in agent_dirs:
            entry = agent_dir / name
            if not (entry.exists() or is_reparse_or_symlink(entry)):
                continue
            if is_reparse_or_symlink(entry):
                affected_links.append(
                    {"path": str(entry), "target": read_link_target(entry)}
                )
            elif entry.is_dir():
                copy_md = entry / "SKILL.md"
                copy_lf_hash = (
                    sha256_bytes(copy_md.read_bytes().replace(b"\r\n", b"\n"))
                    if copy_md.is_file()
                    else None
                )
                independent_copies.append(
                    {
                        "path": str(entry),
                        "matches_shared": copy_lf_hash is not None and copy_lf_hash == source_lf_hash,
                        "lf_sha256": copy_lf_hash,
                    }
                )

        pattern = re.compile(rf"(?<![A-Za-z0-9_-]){re.escape(name)}(?![A-Za-z0-9_-])")
        referenced_by = [
            other for other, body in other_skill_texts.items() if pattern.search(body)
        ]

        plan.append(
            {
                "skill": name,
                "source_exists": source_exists,
                "source_lf_sha256": source_lf_hash,
                "affected_links": affected_links,
                "independent_copies": independent_copies,
                "referenced_by": referenced_by,
                "recommendation": "defer_or_narrow" if referenced_by else "safe_to_archive",
            }
        )

    print(json.dumps({"shared": str(shared_dir), "candidates": plan}, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Read-only audit helpers for agents-doctor")
    sub = parser.add_subparsers(dest="command", required=True)

    p_discover = sub.add_parser("discover", help="Discover user-level agent files and skill dirs")
    p_discover.add_argument("--home", help="Override home directory (useful for tests)")
    p_discover.set_defaults(func=cmd_discover)

    p_sec = sub.add_parser("verify-section", help="Hash a protected Markdown heading section")
    p_sec.add_argument("file", help="Path to Markdown file")
    p_sec.add_argument("heading", help="Heading text (with or without leading #)")
    p_sec.set_defaults(func=cmd_verify_section)

    p_links = sub.add_parser("check-links", help="Check broken links and SKILL.md hash divergences")
    p_links.add_argument("dirs", nargs="+", help="One or more skill directories to inspect")
    p_links.add_argument(
        "--fail-on-broken", action="store_true", help="Exit non-zero if any broken link is found"
    )
    p_links.set_defaults(func=cmd_check_links)

    p_plan = sub.add_parser("plan-archive", help="Inspect archive impact and cross-skill references")
    p_plan.add_argument("--shared", required=True, help="Shared skills directory")
    p_plan.add_argument("--skills", required=True, help="Comma-separated candidate skill names")
    p_plan.add_argument("--agent-dir", action="append", default=[], help="Agent skill directory to check")
    p_plan.set_defaults(func=cmd_plan_archive)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
