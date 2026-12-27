"""Tests for AGENT-LOOP AC07: another spec's change gets an Amended by line.

The spec skill (new-spec.md, reopen.md step 3) and the review skill's
`drift_ac` "amend" answer (findings.md) add one History line to the other
spec instead of editing its AC text, running `specone amend` on it or
moving it. Text checks read files with whitespace normalized, so line
breaks may differ.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from tests.test_dist import dist_module

CLI_DIR = Path(__file__).resolve().parents[1]
REPO = CLI_DIR.parents[1]
SKILLS = REPO / "plugin" / "skills"
PORTABLE = "plugin/cli/src/specone/templates/skills"
# Source skill file -> its placed copy under templates/skills/.
FILES = {
    "plugin/skills/spec/new-spec.md": f"{PORTABLE}/specone-spec/new-spec.md",
    "plugin/skills/spec/reopen.md": f"{PORTABLE}/specone-spec/reopen.md",
    "plugin/skills/review/findings.md": f"{PORTABLE}/specone-review/findings.md",
}
# docs/spec-format.md form:
# `- <today>: Amended by B[-ACnn]: <A-ACnn>: <what changed>. AC text unchanged.`
LINE_RE = re.compile(r"- <today>: Amended by [^\s:`]+: [^:`]+: [^`]+?\. AC text unchanged\.")


def flat(text: str) -> str:
    """Joins all whitespace runs into single spaces."""
    return " ".join(text.split())


def read(rel: str) -> str:
    path = REPO / rel
    if not path.is_file():
        raise AssertionError(f"{rel} missing")
    return flat(path.read_text(encoding="utf-8"))


def reopen_step3(text: str) -> str:
    """Returns step 3 (**Reopen for a change**) of the flattened reopen.md."""
    start = text.find("3. **Reopen for a change**")
    if start < 0:
        raise AssertionError("reopen.md has no step 3 **Reopen for a change**")
    end = text.find(" 4. ", start)
    return text[start : end if end > 0 else len(text)]


def drift_answer(text: str) -> str:
    """Returns the `drift_ac` "amend" answer of the flattened findings.md."""
    start = text.find('- "amend":')
    if start < 0:
        raise AssertionError('findings.md has no `- "amend":` answer for drift_ac')
    end = text.find('- "revert":', start)
    return text[start : end if end > 0 else len(text)]


class AmendedByLineAC07Test(unittest.TestCase):
    def test_AGENT_LOOP_AC07_skills_add_amended_by_history_line(self) -> None:
        # AGENT-LOOP-AC07: each of the three skill texts adds one History line to
        # the other spec in the docs/spec-format.md form, AC text unchanged.
        for rel in FILES:
            with self.subTest(skill=rel):
                text = read(rel)
                self.assertRegex(text, LINE_RE, f"{rel} does not add an `Amended by` History line")

    def test_AGENT_LOOP_AC07_drift_answer_writes_line_not_specone_amend(self) -> None:
        # AGENT-LOOP-AC07: the drift_ac "amend" answer does not edit the other
        # spec's AC text, run `specone amend <other ID>` or use `--source`.
        answer = drift_answer(read("plugin/skills/review/findings.md"))
        self.assertRegex(answer, LINE_RE, "drift answer has no `Amended by` line")
        self.assertNotIn("specone amend <other ID>", answer)
        self.assertNotIn("--source", answer)
        self.assertNotIn("edit that AC's text", answer)
        self.assertNotIn("owner for approval again", answer)

    def test_AGENT_LOOP_AC07_reopen_step3_own_acs_amend_other_spec_line(self) -> None:
        # AGENT-LOOP-AC07: reopen step 3 keeps `specone amend <ID>` for the spec's
        # own ACs, writes an Amended by line on another spec, and drops `--source`.
        step = reopen_step3(read("plugin/skills/spec/reopen.md"))
        self.assertIn("specone amend <ID> --note -", step)
        self.assertRegex(step, LINE_RE, "reopen step 3 has no `Amended by` line")
        # SYNC-AMEND-AC03: only the spec itself is named as source (`--source <ID>`),
        # never another spec for B's changes.
        self.assertEqual(set(re.findall(r"--source <([^>]*)>", step)), {"ID"})
        self.assertNotRegex(step, r"--source (?!<ID>|to rebuild)")

    def test_AGENT_LOOP_AC07_placed_copies_match_sources(self) -> None:
        # AGENT-LOOP-AC07: the placed copies under templates/skills/ match the
        # render of their sources and carry the Amended by line too.
        dist = dist_module()
        rendered = dist.portable_render(dist.worktree_files(REPO, dist.RENDER_DIRS))
        for copy in FILES.values():
            with self.subTest(copy=copy):
                self.assertIn(copy, rendered, f"{copy} is not rendered")
                on_disk = (REPO / copy).read_bytes() if (REPO / copy).is_file() else None
                self.assertEqual(on_disk, rendered[copy], f"{copy} differs from its source")
                self.assertRegex(read(copy), LINE_RE, f"{copy} has no `Amended by` line")


if __name__ == "__main__":
    unittest.main()
