import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from spec_tools import (
    _instruction_lines,
    apply_block,
    check_specs,
    discover,
    main,
    preserve_human,
    verify_plan,
)


def _snapshot_tree(root: Path) -> dict[str, bytes]:
    snap: dict[str, bytes] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for name in sorted(filenames):
            p = Path(dirpath) / name
            snap[p.relative_to(root).as_posix()] = p.read_bytes()
    return snap


class InstructionLinesTests(unittest.TestCase):
    def test_ignores_managed_and_external_tool_blocks(self):
        text = """
Keep this instruction
<!-- PROJECT-SPECS:START -->
Managed pointer text
<!-- PROJECT-SPECS:END -->
<!-- EXTERNAL-TOOL:START -->
External tool text with "quotes"
<!-- EXTERNAL-TOOL:END -->
# Agent skills
- Skill-managed text
"""
        self.assertEqual(_instruction_lines(text), ["Keep this instruction"])

    def test_agent_skills_block_ends_at_eof(self):
        text = """
Keep this instruction
## Agent skills
Later content owned by the skills tool
"""
        self.assertEqual(_instruction_lines(text), ["Keep this instruction"])

    def test_preserves_text_outside_closed_external_blocks(self):
        text = """
Before the block
<!-- EXTERNAL-TOOL:START -->
ignored
<!-- EXTERNAL-TOOL:END -->
After the block
"""
        self.assertEqual(_instruction_lines(text), ["Before the block", "After the block"])


class VerifyPlanTests(unittest.TestCase):
    def _make_sample_repo(self, root: Path) -> None:
        (root / "package.json").write_text(
            json.dumps(
                {
                    "name": "sample-app",
                    "scripts": {
                        "test": "vitest run",
                        "lint": "eslint .",
                        "format": "prettier --write .",
                        "format:check": "prettier --check .",
                        "dev": "vite",
                        "deploy": "gh-pages -d dist",
                        "custom": "node scripts/custom-task.mjs",
                    },
                    "devDependencies": {
                        "typescript": "^5.0.0",
                        "eslint": "^9.0.0",
                        "prettier": "^3.0.0",
                        "vitest": "^2.0.0",
                    },
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        (root / "Makefile").write_text(
            "test:\n\tpytest -q\n\nclean:\n\trm -rf dist\n",
            encoding="utf-8",
        )
        (root / "pyproject.toml").write_text(
            "[tool.pytest.ini_options]\naddopts = '-q'\n[tool.ruff]\nline-length = 100\n",
            encoding="utf-8",
        )
        (root / ".github" / "workflows").mkdir(parents=True)
        (root / ".github" / "workflows" / "ci.yml").write_text(
            "name: ci\njobs:\n  test:\n    steps:\n      - run: node scripts/validate-all.mjs\n",
            encoding="utf-8",
        )
        (root / "scripts").mkdir()
        (root / "scripts" / "validate-all.mjs").write_text("console.log('ok');\n", encoding="utf-8")
        (root / "scripts" / "custom-task.mjs").write_text("console.log('custom');\n", encoding="utf-8")

    def test_extracts_inline_fenced_and_not_specified_and_dedupes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._make_sample_repo(root)
            spec_dir = root / "docs" / "agent-spec"
            spec_dir.mkdir(parents=True)
            (spec_dir / "backend.md").write_text(
                """<!-- agent-spec:generated -->
# Backend

## Rules

### Rule 1: Run unit tests
Status: Observed
Confidence: Medium

Description:
Run pytest before merging.

Evidence:
- `pyproject.toml`
- `Makefile`

Verification:
`pytest   -q`

### Rule 2: Lint Python
Status: Explicit
Confidence: High

Description:
Check style with ruff.

Evidence:
- `pyproject.toml` "line-length = 100"

Verification:
```bash
# comment ignored
ruff check .
pytest -q
```

### Rule 3: Manual convention
Status: Observed
Confidence: Medium

Description:
No automated check exists.

Evidence:
- `pyproject.toml`
- `Makefile`

Verification:
not specified
""",
                encoding="utf-8",
            )

            before = _snapshot_tree(root)
            plan = verify_plan(root)
            after = _snapshot_tree(root)
            self.assertEqual(before, after, "verify_plan must be strictly read-only")

            cmds = {c["command"]: c for c in plan["commands"]}
            self.assertIn("pytest -q", cmds)
            self.assertIn("ruff check .", cmds)
            self.assertEqual(len(cmds["pytest -q"]["rules"]), 2)
            self.assertEqual(cmds["pytest -q"]["action"], "run")
            self.assertEqual(cmds["pytest -q"]["risk"], "safe-check")
            self.assertEqual(cmds["ruff check ."]["action"], "run")
            self.assertEqual(len(plan["not_specified"]), 1)
            self.assertEqual(plan["not_specified"][0]["rule"], "Rule 3: Manual convention")

    def test_draft_mode_reads_external_draft_files(self):
        with tempfile.TemporaryDirectory() as repo_tmp, tempfile.TemporaryDirectory() as draft_tmp:
            root = Path(repo_tmp)
            self._make_sample_repo(root)
            draft = Path(draft_tmp) / "draft-testing.md"
            draft.write_text(
                """<!-- agent-spec:generated -->
# Testing

## Rules

### Rule 1: Validate repo
Status: Observed
Confidence: Medium

Verification:
node scripts/validate-all.mjs
""",
                encoding="utf-8",
            )
            plan = verify_plan(root, drafts=[draft])
            self.assertEqual(plan["mode"], "draft")
            self.assertEqual(plan["summary"]["run"], 1)
            entry = plan["commands"][0]
            self.assertEqual(entry["command"], "node scripts/validate-all.mjs")
            self.assertEqual(entry["source"]["kind"], "repo-script")
            self.assertEqual(entry["action"], "run")

    def test_risk_classification_and_repo_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._make_sample_repo(root)
            spec_dir = root / "docs" / "agent-spec"
            spec_dir.mkdir(parents=True)
            (spec_dir / "checks.md").write_text(
                """<!-- agent-spec:generated -->
# Checks

## Rules

### Rule 1: Safe npm test
Verification: npm test

### Rule 2: Safe format check
Verification: npm run format:check

### Rule 3: Writes via npm format
Verification: npm run format

### Rule 4: Deploy via npm deploy
Verification: npm run deploy

### Rule 5: Long-running dev server
Verification: npm run dev

### Rule 6: Unknown custom script
Verification: npm run custom

### Rule 7: Missing npm script
Verification: npm run nonexistent

### Rule 8: Makefile safe target
Verification: make test

### Rule 9: Makefile missing target
Verification: make missing-target

### Rule 10: Missing repo script
Verification: node scripts/does-not-exist.mjs
""",
                encoding="utf-8",
            )
            plan = verify_plan(root)
            by_cmd = {c["command"]: c for c in plan["commands"]}

            self.assertEqual((by_cmd["npm test"]["risk"], by_cmd["npm test"]["action"]), ("safe-check", "run"))
            self.assertEqual((by_cmd["npm run format:check"]["risk"], by_cmd["npm run format:check"]["action"]), ("safe-check", "run"))
            self.assertEqual((by_cmd["npm run format"]["risk"], by_cmd["npm run format"]["action"]), ("writes", "skip"))
            self.assertEqual((by_cmd["npm run deploy"]["risk"], by_cmd["npm run deploy"]["action"]), ("deploy-network", "skip"))
            self.assertEqual((by_cmd["npm run dev"]["risk"], by_cmd["npm run dev"]["action"]), ("long-running", "skip"))
            self.assertEqual((by_cmd["npm run custom"]["risk"], by_cmd["npm run custom"]["action"]), ("unknown", "skip"))

            self.assertFalse(by_cmd["npm run nonexistent"]["source"]["found"])
            self.assertEqual(by_cmd["npm run nonexistent"]["action"], "skip")
            self.assertIn("not-in-repo", by_cmd["npm run nonexistent"]["reason"])

            self.assertEqual((by_cmd["make test"]["source"]["kind"], by_cmd["make test"]["action"]), ("Makefile", "run"))
            self.assertFalse(by_cmd["make missing-target"]["source"]["found"])
            self.assertEqual(by_cmd["make missing-target"]["action"], "skip")

            self.assertFalse(by_cmd["node scripts/does-not-exist.mjs"]["source"]["found"])
            self.assertEqual(by_cmd["node scripts/does-not-exist.mjs"]["action"], "skip")

    def test_rejects_shell_metacharacters_and_chaining(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._make_sample_repo(root)
            spec_dir = root / "docs" / "agent-spec"
            spec_dir.mkdir(parents=True)
            (spec_dir / "unsafe.md").write_text(
                """<!-- agent-spec:generated -->
# Unsafe

## Rules

### Rule 1: Pipe
Verification:
```bash
pytest -q | head -n 5
```

### Rule 2: Chaining write
Verification:
```bash
pytest -q && rm -rf dist
```

### Rule 3: Command substitution
Verification:
```bash
pytest $(echo -q)
```

### Rule 4: Redirection
Verification:
```bash
pytest -q > out.txt
```
""",
                encoding="utf-8",
            )
            plan = verify_plan(root)
            self.assertEqual(plan["summary"]["run"], 0)
            self.assertEqual(plan["summary"]["skip"], 4)
            for entry in plan["commands"]:
                self.assertEqual(entry["action"], "skip")
                self.assertIn("untrusted shell syntax", entry["reason"])


class RegressionSmokeTests(unittest.TestCase):
    def test_discover_reports_offline_tools_without_legacy_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text('{"name": "demo"}', encoding="utf-8")
            (root / ".env").write_text("SECRET=1", encoding="utf-8")
            fake_which = lambda name: "/usr/bin/" + name if name == "rg" else None
            info = discover(root, which=fake_which)
            self.assertIn("tools", info)
            self.assertTrue(info["tools"]["rg_on_path"])
            self.assertFalse(info["tools"]["ast_grep_on_path"])
            self.assertIn(".env", info["secret_files_present"])
            self.assertFalse(info["layout"]["monorepo"])

    def test_apply_block_preserve_human_and_check_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.py").write_text("x = 1\n", encoding="utf-8")
            (root / "b.py").write_text("x = 2\n", encoding="utf-8")
            claude = root / "CLAUDE.md"
            claude.write_text("# Notes\nAlways run pytest before commit.\n", encoding="utf-8")

            r1 = apply_block(claude, "docs/agent-spec/index.md", create=False)
            self.assertTrue(r1["changed"])
            r2 = apply_block(claude, "docs/agent-spec/index.md", create=False)
            self.assertFalse(r2["changed"])

            old_doc = "<!-- agent-spec:generated -->\n<!-- agent-spec:human:start -->\nKeep me.\n<!-- agent-spec:human:end -->\n"
            new_doc = "<!-- agent-spec:generated -->\n<!-- agent-spec:human:start -->\nDraft overwrite.\n<!-- agent-spec:human:end -->\n"
            merged = preserve_human(old_doc, new_doc)
            self.assertIn("Keep me.", merged)
            self.assertNotIn("Draft overwrite.", merged)

            spec_dir = root / "docs" / "agent-spec"
            spec_dir.mkdir(parents=True)
            (spec_dir / "index.md").write_text(
                "<!-- agent-spec:generated -->\n# Spec Index\n\n- [Conventions](conventions.md)\n",
                encoding="utf-8",
            )
            (spec_dir / "conventions.md").write_text(
                """<!-- agent-spec:generated -->
# Conventions

## Scope
Root Python files.

## Rules

### Rule 1: Run pytest before commit
Status: Explicit
Confidence: High

Description:
Always run pytest before commit.

Evidence:
- `CLAUDE.md` "Always run pytest before commit."

Preferred pattern:
Run pytest before commit.

Exceptions:
none found

Verification:
not specified
""",
                encoding="utf-8",
            )
            report = check_specs(root)
            self.assertTrue(report["ok"], f"unexpected issues: {report['issues']}")

    def test_cli_verify_plan_smoke(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pyproject.toml").write_text("[tool.pytest.ini_options]\n", encoding="utf-8")
            spec_dir = root / "docs" / "agent-spec"
            spec_dir.mkdir(parents=True)
            (spec_dir / "testing.md").write_text(
                "<!-- agent-spec:generated -->\n### Rule 1: Test\nVerification: pytest\n",
                encoding="utf-8",
            )
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = main(["verify-plan", str(root)])
            self.assertEqual(rc, 0)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["summary"]["run"], 1)
            self.assertEqual(payload["commands"][0]["command"], "pytest")


if __name__ == "__main__":
    unittest.main()
