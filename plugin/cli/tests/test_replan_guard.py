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


def sentences(text: str) -> list[str]:
    """Splits normalized skill text into rough sentences.

    Args:
        text: Whitespace-collapsed text.

    Returns:
        The pieces split after `.`, `:` or `;`.
    """
    return re.split(r"(?<=[.:;]) ", text)


def test_file_route(path: Path) -> str:
    """Returns the Code tasks bullet for a changed test file.

    Args:
        path: A `full-lane.md` copy.

    Returns:
        The normalized bullet text, up to the next bullet.

    Raises:
        AssertionError: When the bullet is missing.
    """
    code = section(read(path), "Code tasks")
    match = re.search(r"^- a test file changed.*?(?=^- |\Z)", code, re.M | re.S)
    if match is None:
        raise AssertionError(f"{path}: no changed-test-file route in Code tasks")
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

    def test_REPLAN_GUARD_AC01_guard_names_agent_files_and_spec_folder(self) -> None:
        # REPLAN-GUARD-AC01 (task review): `.claude/`, `.agents/`,
        # `AGENTS.md`, `CLAUDE.md` and any file in the spec's own folder are
        # sensitive too.
        for label, path in WHEN_STUCK_COPIES.items():
            with self.subTest(copy=label):
                results = agent_results(path)
                for name in (".claude/", ".agents/", "AGENTS.md", "CLAUDE.md"):
                    with self.subTest(copy=label, sensitive=name):
                        self.assertIn(name, results, f"the guard does not name {name}")
                self.assertRegex(
                    results,
                    r"\bspec's own folder\b",
                    "the guard does not name the spec's own folder",
                )

    def test_REPLAN_GUARD_AC01_names_compared_without_case(self) -> None:
        # REPLAN-GUARD-AC01 (Constraints): names are compared without regard
        # to letter case.
        for label, path in WHEN_STUCK_COPIES.items():
            with self.subTest(copy=label):
                results = agent_results(path)
                self.assertRegex(
                    results,
                    r"(?:regard to (?:letter )?case|case[- ]insensitive|ignor\w* (?:letter )?case)",
                    "the guard does not compare names without regard to case",
                )

    def test_REPLAN_GUARD_AC01_plain_relative_path_has_no_dot_parts(self) -> None:
        # REPLAN-GUARD-AC01 (Constraints): a `file` that is absolute or has a
        # `.` or `..` part is not a plain relative path and is asked.
        for label, path in WHEN_STUCK_COPIES.items():
            with self.subTest(copy=label):
                results = agent_results(path)
                self.assertIn("`..`", results, "the guard does not name a `..` part")
                self.assertRegex(
                    results, r"`\.` or `\.\.`", "the guard does not name a `.` or `..` part"
                )
                self.assertRegex(results, r"\babsolute\b", "the guard does not name absolute paths")

    def test_REPLAN_GUARD_AC01_colon_or_owner_prefix_is_asked(self) -> None:
        # REPLAN-GUARD-AC01 (Constraints): a `file` with a colon, or one that
        # starts with `owner approved`, is not a plain relative path and is
        # asked, so an automatic reason never reads as owner approved.
        for label, path in WHEN_STUCK_COPIES.items():
            with self.subTest(copy=label):
                results = agent_results(path)
                self.assertRegex(results, r"\bcolon\b", "the guard does not ask for a colon")
                self.assertRegex(
                    results,
                    r"starting with\s+`owner approved`",
                    "the guard does not ask for a file starting with `owner approved`",
                )

    def test_REPLAN_GUARD_AC02_several_files_at_once_are_asked(self) -> None:
        # REPLAN-GUARD-AC02 (Constraints): an automatic replan adds exactly
        # one file; more than one file outside the plan at once is asked.
        several = r"\b(?:more than one|several|two or more)\b[^.;]*\bfiles?\b"
        for label, path in WHEN_STUCK_COPIES.items():
            with self.subTest(copy=label, part="when-stuck"):
                parts = [s for s in sentences(agent_results(path)) if re.search(several, s)]
                self.assertTrue(
                    any(re.search(r"\bask", s) for s in parts),
                    "the guard does not ask for several files at once",
                )
        for label, path in FULL_LANE_COPIES.items():
            with self.subTest(copy=label, part="full-lane"):
                parts = [s for s in sentences(changed_file_route(path)) if re.search(several, s)]
                self.assertTrue(
                    any(re.search(r"\bask", s) for s in parts),
                    "the changed-file route does not ask for several changed files",
                )

    def test_REPLAN_GUARD_AC01_owner_approved_returns_replan(self) -> None:
        # REPLAN-GUARD-AC01 (Constraints): when the owner approves an asked
        # file, implement returns `replan` with `owner approved: <file>: <answer>`.
        for label, path in WHEN_STUCK_COPIES.items():
            with self.subTest(copy=label):
                results = agent_results(path)
                self.assertIn(
                    "owner approved: <file>: <answer>",
                    results,
                    "no `owner approved: <file>: <answer>` reason",
                )
                self.assertRegex(
                    results,
                    r"\bapproves?\b[^.]*`replan`[^.]*owner approved: <file>: <answer>",
                    "an approved file does not return `replan`",
                )

    def test_REPLAN_GUARD_AC01_changed_test_file_restarts_without_question(self) -> None:
        # REPLAN-GUARD-AC01: a test file the implementer changed is still
        # undone and the implementer restarted ("tests are fixed"), with no
        # question and no `replan`.
        for label, path in FULL_LANE_COPIES.items():
            with self.subTest(copy=label):
                route = test_file_route(path)
                self.assertRegex(route, r"\bundo\b", "a changed test file is not undone")
                self.assertIn("tests are fixed", route, "the implementer is not restarted")
                self.assertRegex(
                    route,
                    r"\b(?:without a question|no question|ask nothing|not asked|never asked)\b",
                    "the test-file route does not say it asks no question",
                )
                self.assertNotIn("`replan`", route, "a changed test file returns `replan`")

    def test_REPLAN_GUARD_AC01_changed_file_route_guard_before_replan(self) -> None:
        # REPLAN-GUARD-AC01 and AC02: in the changed-file route the Replan
        # guard is named before the `replan` return.
        for label, path in FULL_LANE_COPIES.items():
            with self.subTest(copy=label):
                route = changed_file_route(path)
                self.assertIn(GUARD, route, "the changed-file route does not apply the guard")
                self.assertIn("`replan`", route, "the changed-file route has no `replan`")
                self.assertLess(
                    route.index(GUARD),
                    route.index("`replan`"),
                    "the guard is not applied before `replan`",
                )

    def test_REPLAN_GUARD_AC03_plan_adds_one_file_and_creates_heading(self) -> None:
        # REPLAN-GUARD-AC03 (Constraints): step 6 adds exactly the one file,
        # adds no line for an `owner approved:` reason, and creates
        # `## Auto-replans` when it is missing.
        for label, path in PLAN_COPIES.items():
            with self.subTest(copy=label):
                step = plan_step_six(path)
                self.assertRegex(
                    step,
                    r"\b(?:exactly|only) (?:the |that )?one file\b",
                    "step 6 does not add exactly the one file",
                )
                self.assertIn(
                    "owner approved:", step, "step 6 does not name the `owner approved:` reason"
                )
                self.assertRegex(
                    step,
                    r"owner approved:[^.]*\b(?:no line|adds nothing|not add)"
                    r"|\b(?:no line|adds nothing|not add)[^.]*owner approved:",
                    "an `owner approved:` reason still adds a line",
                )
                self.assertTrue(
                    any(
                        re.search(r"\b(?:create|add)", s)
                        and re.search(r"\bheading\b", s)
                        and re.search(r"\b(?:missing|absent|not yet|first|no such)\b", s)
                        for s in sentences(step)
                    ),
                    "step 6 does not create `## Auto-replans` when it is missing",
                )


if __name__ == "__main__":
    unittest.main()
