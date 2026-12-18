#!/usr/bin/env python3
"""Unit tests for agents-doctor helper script."""

from __future__ import annotations

import io
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import doctor_tools  # noqa: E402


def run_cli(*argv: str) -> tuple[int, dict]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = doctor_tools.main(list(argv))
    return code, json.loads(buf.getvalue())


def write_skill(root: Path, name: str, body: str) -> Path:
    d = root / name
    d.mkdir(parents=True, exist_ok=True)
    skill_md = d / "SKILL.md"
    skill_md.write_text(f"---\nname: {name}\ndescription: test {name}\n---\n\n{body}\n", encoding="utf-8")
    return d


class DoctorToolsTests(unittest.TestCase):
    def test_verify_section_exact_hash_and_missing(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            md = Path(td) / "AGENTS.md"
            md.write_text(
                "# AGENTS.md\n\n## 5. Docs\n\nUse docs.\n\n## 6. Network Access\n\nProxy first.\n\n## 7. Next\n\nDone.\n",
                encoding="utf-8",
            )
            code, data = run_cli("verify-section", str(md), "## 6. Network Access")
            self.assertEqual(code, 0)
            self.assertTrue(data["found"])
            self.assertEqual(data["start_line"], 7)
            self.assertEqual(data["end_line"], 10)

            code2, data2 = run_cli("verify-section", str(md), "6. Network Access")
            self.assertEqual(code2, 0)
            self.assertEqual(data["lf_sha256"], data2["lf_sha256"])

            code3, data3 = run_cli("verify-section", str(md), "## 99. Missing")
            self.assertEqual(code3, 1)
            self.assertFalse(data3["found"])

    def test_discover_finds_instructions_skills_and_cc_switch_db(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            (home / ".codex").mkdir()
            (home / ".codex" / "AGENTS.md").write_text("# AGENTS.md\n\nHello\n", encoding="utf-8")
            (home / ".hermes" / "skills").mkdir(parents=True)
            write_skill(home / ".hermes" / "skills", "alpha-skill", "Alpha body")
            write_skill(home / ".agents" / "skills", "alpha-skill", "Alpha body")

            db_dir = home / ".cc-switch"
            db_dir.mkdir()
            db_path = db_dir / "cc-switch.db"
            conn = sqlite3.connect(db_path)
            conn.execute(
                "CREATE TABLE prompts (id TEXT, app_type TEXT, content TEXT, enabled INTEGER)"
            )
            conn.execute(
                "INSERT INTO prompts VALUES ('p1', 'codex', '# AGENTS.md', 1)"
            )
            conn.execute(
                "CREATE TABLE skills (id TEXT, name TEXT, enabled_codex INTEGER, enabled_hermes INTEGER)"
            )
            conn.execute("INSERT INTO skills VALUES ('s1', 'alpha-skill', 1, 1)")
            conn.commit()
            conn.close()

            code, data = run_cli("discover", "--home", str(home))
            self.assertEqual(code, 0)
            agents = {item["agent"] for item in data["instructions"]}
            self.assertIn("codex", agents)
            self.assertEqual(data["skill_dirs"]["hermes"]["valid_count"], 1)
            self.assertEqual(data["cc_switch_db"]["skills_count"], 1)
            self.assertEqual(data["cc_switch_db"]["enabled_counts"]["enabled_hermes"], 1)

    def test_check_links_detects_divergence_and_broken_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            dir_a = base / "a"
            dir_b = base / "b"
            write_skill(dir_a, "browser", "version 2.3.0")
            write_skill(dir_b, "browser", "version 2.2.1")

            broken_created = False
            try:
                os.symlink(base / "does-not-exist", dir_b / "dead-skill", target_is_directory=True)
                broken_created = True
            except OSError:
                broken_created = False

            code, data = run_cli("check-links", str(dir_a), str(dir_b))
            self.assertEqual(code, 0)
            self.assertEqual(data["divergent_count"], 1)
            self.assertIn("browser", data["divergent_skills"])

            if broken_created:
                code_fail, data_fail = run_cli(
                    "check-links", "--fail-on-broken", str(dir_a), str(dir_b)
                )
                self.assertEqual(code_fail, 1)
                self.assertEqual(data_fail["broken_count"], 1)

    def test_plan_archive_detects_cross_skill_reference_and_copy_divergence(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            shared = base / "shared"
            agy = base / "agy"
            write_skill(shared, "unused-safe", "Standalone skill")
            write_skill(shared, "review-animations", "Review motion")
            write_skill(shared, "animate", "For critique use review-animations.")
            write_skill(agy, "unused-safe", "Standalone skill")
            write_skill(agy, "review-animations", "Drifted copy")

            code, data = run_cli(
                "plan-archive",
                "--shared",
                str(shared),
                "--skills",
                "unused-safe,review-animations",
                "--agent-dir",
                str(agy),
            )
            self.assertEqual(code, 0)
            by_name = {item["skill"]: item for item in data["candidates"]}

            self.assertEqual(by_name["unused-safe"]["recommendation"], "safe_to_archive")
            self.assertTrue(by_name["unused-safe"]["independent_copies"][0]["matches_shared"])

            self.assertEqual(by_name["review-animations"]["recommendation"], "defer_or_narrow")
            self.assertEqual(by_name["review-animations"]["referenced_by"], ["animate"])
            self.assertFalse(by_name["review-animations"]["independent_copies"][0]["matches_shared"])


if __name__ == "__main__":
    unittest.main()
