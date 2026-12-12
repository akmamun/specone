"""Tests for the replan guard (spec: REPLAN-GUARD).

Every test name carries the AC it covers. The skills are plain text, so these
tests read them: the plugin source and the portable `specone-*` copy that
`make skills` renders, one subTest per copy.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from tests.test_plugin_files import normalize
from tests.test_skill_spec import section

CLI_DIR = Path(__file__).resolve().parents[1]
REPO = CLI_DIR.parents[1]
SKILLS = REPO / "plugin" / "skills"
PORTABLE = CLI_DIR / "src" / "specone" / "templates" / "skills"
WHEN_STUCK_COPIES = {
    "plugin": SKILLS / "implement" / "when-stuck.md",
    "portable": PORTABLE / "specone-implement" / "when-stuck.md",
}
FULL_LANE_COPIES = {
    "plugin": SKILLS / "implement" / "full-lane.md",
    "portable": PORTABLE / "specone-implement" / "full-lane.md",
}
PLAN_COPIES = {
    "plugin": SKILLS / "plan" / "SKILL.md",
    "portable": PORTABLE / "specone-plan" / "SKILL.md",
}
# REPLAN-GUARD-AC01: every sensitive kind, as the spec names it.
SENSITIVE = (
    ".specone/",
    ".github/",
    "Makefile",
    "pyproject.toml",
    "setup.py",
    "setup.cfg",
    "requirements*.txt",
    "Pipfile",
    "package.json",
    "go.mod",
    "go.sum",
    "Cargo.toml",
    "Gemfile",
    "pom.xml",
    "build.gradle*",
    "*.lock",
    "*-lock.*",
)
GUARD = "Replan guard"
AUTO_REPLANS = "`## Auto-replans`"


def read(path: Path) -> str:
    """Reads a UTF-8 file.

    Args:
        path: The file.

    Returns:
        Its text.
    """
    return path.read_text(encoding="utf-8")


def agent_results(path: Path) -> str:
    """Returns the Agent results section of a `when-stuck.md`, whitespace collapsed.

    Args:
        path: A `when-stuck.md` copy.

    Returns:
        The normalized section text.
    """
    return normalize(section(read(path), "Agent results"))


def changed_file_route(path: Path) -> str:
    """Returns the Code tasks bullet for a file changed outside the plan.

    Args:
        path: A `full-lane.md` copy.

    Returns:
        The normalized bullet text, up to the next bullet.

    Raises:
        AssertionError: When the bullet is missing.
    """
    code = section(read(path), "Code tasks")
    match = re.search(r"^- a file outside the plan.*?(?=^- |\Z)", code, re.M | re.S)
    if match is None:
        raise AssertionError(f"{path}: no changed-file route in Code tasks")
    return normalize(match.group(0))


def plan_step_six(path: Path) -> str:
    """Returns step 6 (Write `design.md`) of the plan skill, whitespace collapsed.

    Args:
        path: A plan `SKILL.md` copy.

    Returns:
        The normalized step text, up to step 7.

    Raises:
        AssertionError: When step 6 is missing.
    """
    match = re.search(r"^6\. \*\*Write `design\.md`\*\*.*?(?=^7\. )", read(path), re.M | re.S)
    if match is None:
        raise AssertionError(f"{path}: no step 6 Write `design.md`")
    return normalize(match.group(0))


class ReplanGuardTextTest(unittest.TestCase):
    """The skill text that carries the replan guard (REPLAN-GUARD)."""

    def test_REPLAN_GUARD_AC01_guard_names_every_sensitive_kind(self) -> None:
        # REPLAN-GUARD-AC01: when-stuck.md Agent results hold one "Replan
        # guard" block that names every sensitive kind, matched on the file
        # name at any depth, plus the test-file definition from full-lane.md.
        for label, path in WHEN_STUCK_COPIES.items():
            with self.subTest(copy=label):
                results = agent_results(path)
                self.assertIn(GUARD, results, "Agent results have no Replan guard")
                for name in SENSITIVE:
                    with self.subTest(copy=label, sensitive=name):
                        self.assertIn(name, results, f"the guard does not name {name}")
                self.assertRegex(
                    results, r"\bany depth\b", "package and lock names are not matched at any depth"
                )
                self.assertIn(
                    "full-lane.md", results, "the guard does not point to the full-lane test files"
                )
                self.assertRegex(
                    results, r"\btest files?\b", "the guard does not name test files as sensitive"
                )

    def test_REPLAN_GUARD_AC01_sensitive_file_asks_not_replan(self) -> None:
        # REPLAN-GUARD-AC01: a sensitive file is asked like any other
        # `blocked`, and the step does not return `replan` for it.
        for label, path in WHEN_STUCK_COPIES.items():
            with self.subTest(copy=label):
                results = agent_results(path)
                guarded = [s for s in re.split(r"(?<=[.:;]) ", results) if "sensitive" in s]
                self.assertTrue(guarded, "Agent results never say sensitive")
                self.assertTrue(
                    any(re.search(r"\bask", s) for s in guarded),
                    "a sensitive file is not asked to the owner",
                )
                self.assertTrue(
                    any(
                        re.search(r"\b(?:not|never|instead of)\b[^.]*`replan`", s) for s in guarded
                    ),
                    "a sensitive file does not rule out `replan`",
                )

    def test_REPLAN_GUARD_AC01_changed_file_route_uses_guard(self) -> None:
        # REPLAN-GUARD-AC01 and AC02: full-lane.md's changed-file route
        # applies the Replan guard from when-stuck.md before `replan`, and
        # does not repeat the sensitive-file list (one rule, one file).
        for label, path in FULL_LANE_COPIES.items():
            with self.subTest(copy=label):
                route = changed_file_route(path)
                self.assertIn(GUARD, route, "the changed-file route does not apply the guard")
                self.assertIn("when-stuck.md", route, "the route does not point to when-stuck.md")
                whole = read(path)
                for name in ("Cargo.toml", "go.sum", "Pipfile"):
                    self.assertNotIn(
                        name, whole, f"full-lane.md repeats the sensitive list ({name})"
                    )

    def test_REPLAN_GUARD_AC02_once_per_file_and_cap_read_design(self) -> None:
        # REPLAN-GUARD-AC02: the guard reads `## Auto-replans` in design.md;
        # a file already listed, or three entries, asks the owner; a missing
        # list counts as zero.
        for label, path in WHEN_STUCK_COPIES.items():
            with self.subTest(copy=label):
                results = agent_results(path)
                self.assertIn(AUTO_REPLANS, results, "the guard does not read `## Auto-replans`")
                self.assertIn("`design.md`", results, "the guard does not name `design.md`")
                self.assertRegex(results, r"\bthree\b", "the guard has no cap of three")
                self.assertRegex(
                    results,
                    r"\balready (?:lists|names|has)\b",
                    "the guard does not ask for a file already listed",
                )
                self.assertRegex(
                    results,
                    r"\bmissing\b[^.]*\bzero\b",
                    "a missing list does not count as zero",
                )

    def test_REPLAN_GUARD_AC03_plan_records_auto_replan(self) -> None:
        # REPLAN-GUARD-AC03: for an automatic replan, the plan step adds a
        # `- <file>` line under `## Auto-replans`, path relative to the repo
        # root without a leading `./`; an owner-approved replan adds no line.
        for label, path in PLAN_COPIES.items():
            with self.subTest(copy=label):
                step = plan_step_six(path)
                self.assertIn(AUTO_REPLANS, step, "step 6 does not write `## Auto-replans`")
                self.assertIn("`- <file>`", step, "step 6 does not add a `- <file>` line")
                self.assertRegex(
                    step, r"\bautomatic replan\b", "step 6 does not limit it to an automatic replan"
                )
                self.assertRegex(
                    step, r"repository root", "the path is not relative to the repository root"
                )
                self.assertIn("`./`", step, "step 6 does not rule out a leading `./`")
                self.assertRegex(
                    step,
                    r"\bowner\b[^.]*\b(?:no line|adds nothing|not add)",
                    "an owner-approved replan still adds a line",
                )


if __name__ == "__main__":
    unittest.main()
