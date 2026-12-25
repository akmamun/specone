"""Repo tests for KNOWLEDGE-FRESH-AC03: the per-spec pattern files are merged once.

On this repository no `.specone/knowledge/apps/<app>/patterns/*.md` is left,
each app's `patterns.md` starts with `# Patterns (<app>)`, `specone validate`
lists no pattern size or heading warning, and specone has no merge command or
merge JSON schema.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from tests.support import run_cli

REPO = Path(__file__).resolve().parents[3]
APPS = REPO / ".specone" / "knowledge" / "apps"
PATTERN_CODES = {"patterns_over_budget", "pattern_heading_bad"}


def app_dirs() -> list[Path]:
    """Returns the app folders under this repo's knowledge."""
    return sorted(path for path in APPS.iterdir() if path.is_dir())


class KnowledgeFreshRepoTest(unittest.TestCase):
    """KNOWLEDGE-FRESH-AC03: this repo's pattern files are merged and checked clean."""

    def test_ac03_no_per_spec_pattern_files_left(self) -> None:
        """KNOWLEDGE-FRESH-AC03: every per-spec pattern file is merged and removed."""
        left = sorted(
            path.relative_to(REPO).as_posix() for path in APPS.glob("*/patterns/*.md")
        )
        self.assertEqual(left, [], f"{len(left)} per-spec pattern files are not merged")

    def test_ac03_each_patterns_md_starts_with_app_heading(self) -> None:
        """KNOWLEDGE-FRESH-AC03: each app's patterns.md starts `# Patterns (<app>)`."""
        dirs = app_dirs()
        self.assertTrue(dirs, "no app folders under .specone/knowledge/apps")
        for app in dirs:
            with self.subTest(app=app.name):
                path = app / "patterns.md"
                self.assertTrue(path.is_file(), f"{app.name}/patterns.md missing")
                lines = [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines()]
                first = next((ln for ln in lines if ln), "")
                self.assertEqual(" ".join(first.split()), f"# Patterns ({app.name})")

    def test_ac03_validate_lists_no_pattern_warnings(self) -> None:
        """KNOWLEDGE-FRESH-AC03: repo validate has no pattern budget or heading issue."""
        code, out, err = run_cli(["--root", str(REPO), "validate", "--json"])
        self.assertIn(code, (0, 1), err)
        payload = json.loads(out)
        found = [
            issue for issue in payload.get("issues", []) if issue.get("code") in PATTERN_CODES
        ]
        self.assertEqual(found, [])

    def test_ac03_no_merge_command_or_schema(self) -> None:
        """KNOWLEDGE-FRESH-AC03: specone gets no merge command and no merge schema."""
        code, _out, _err = run_cli(["knowledge", "merge", "--help"])
        self.assertNotEqual(code, 0, "`specone knowledge merge` must not exist")
        schemas = sorted(p.name for p in (REPO / "docs" / "schemas").glob("*.json"))
        merge = [n for n in schemas if "knowledge" in n and "merge" in n]
        self.assertEqual(merge, [], "no knowledge merge JSON schema")


if __name__ == "__main__":
    unittest.main()
