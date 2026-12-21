"""Tests for the v0.30.0 review gaps (FIX-BATCH-FIVE).

AC01 and AC02 run each command through the real PreToolUse hook; AC03 to
AC05 read the docs and skills with spacing made even.
"""

from __future__ import annotations

import time
import unittest

from tests.git_support import REPO
from tests.test_human_only import (
    MAX_RATIO,
    MAX_SECONDS,
    bash,
    denied,
    short_command_seconds,
    silent,
)

# --- FIX-BATCH-FIVE-AC01: brace lists and $'...' are read as bash does ---------

# Each pair: the obfuscated command and the plain command bash runs.
EXPANDED = [
    ("specone state set A done {--force,}", "specone state set A done --force"),
    ("specone state set A done --forc{e..e}", "specone state set A done --force"),
    ("specone {a..a}pprove A", "specone approve A"),
    ("specone {approve,x} A", "specone approve A"),
    ("eval specone state set A done $'\\x2d\\x2dforce'", "specone state set A done --force"),
    ("specone state set A done $'\\055\\055force'", "specone state set A done --force"),
    ("specone state set A done -$'-force'", "specone state set A done --force"),
    ("specone state set A done --forc$'\\x65'", "specone state set A done --force"),
    ("specone state set A done {$'\\x2d\\x2dforce',}", "specone state set A done --force"),
    ("specone state set A done --f{o{r,x},y}ce", "specone state set A done --force"),
    ("specone findings {waive,x} A F1 --reason -", "specone findings waive A F1 --reason -"),
    ("specone $'\\u0061pprove' A", "specone approve A"),
    ("specone $'\\U00000061pprove' A", "specone approve A"),
    ("specone {a..e..4}pprove A", "specone approve A"),
    ("specone state set A done $'\\55-force'", "specone state set A done --force"),
]

UNCHANGED_ALLOWED = [
    "find . -name x -exec rm {} +",
    "git stash show stash@{0}",
    "echo ${HOME}",
    "echo {a,b}",
    "specone status",
    "echo {a,b}{c,d}{e,f}{g,h}{i,j}{k,l}{m,n}{o,p}{q,r}",
    "specone context A --json {1..3}",
    "specone state set A done $'-\\-force'",  # bash keeps `\-`: the word is `-\-force`
    "specone state set A done $'--force\\t'",
    "specone state set A done $'\\'--force'",  # one-letter escape: the word is `'--force`
]


class BashExpansionAC01Test(unittest.TestCase):
    """FIX-BATCH-FIVE-AC01: words are read as the words bash makes of them."""

    longMessage = False

    def test_FIX_BATCH_FIVE_AC01_expanded_forms_refused_like_plain(self) -> None:
        for command, plain in EXPANDED:
            with self.subTest(command=command):
                refused, reason = denied(bash(command))
                self.assertTrue(refused, f"not refused: {command}")
                plain_refused, plain_reason = denied(bash(plain))
                self.assertTrue(plain_refused, f"plain form not refused: {plain}")
                self.assertEqual(
                    reason.split("`")[1], plain_reason.split("`")[1], f"other reason: {command}"
                )

    def test_FIX_BATCH_FIVE_AC01_literal_braces_keep_their_result(self) -> None:
        for command in UNCHANGED_ALLOWED:
            with self.subTest(command=command):
                self.assertTrue(silent(bash(command)), f"refused: {command}")
        # `{--force}` is one literal word in bash: it keeps its present (refused-free) result.
        self.assertTrue(silent(bash("specone state set A done {--force}")))

    def test_FIX_BATCH_FIVE_AC01_too_many_words_refused_with_specone(self) -> None:
        many = "{a,b}" * 9  # 512 words
        refused, reason = denied(bash(f"specone context {many}"))
        self.assertTrue(refused, "too-complex specone command not refused")
        self.assertIn("a command too complex to check", reason)
        self.assertTrue(silent(bash(f"echo {many}")), "too-complex command without specone")

    def test_FIX_BATCH_FIVE_AC01_unsplittable_escape_refused(self) -> None:
        refused, reason = denied(bash("specone state set A done $'\\x2d\\x2dforce' $'\\''"))
        self.assertTrue(refused, "escape with a quote not refused")
        refused, reason = denied(bash("specone status $'\\x41 \"x"))
        self.assertTrue(refused, "unsplittable specone part with an escape not refused")
        self.assertIn("a command too complex to check", reason)

    def test_FIX_BATCH_FIVE_AC01_review_bypasses_refused(self) -> None:
        # FIX-BATCH-FIVE-AC01 review F1-F4: an oversized sequence, `$'` inside
        # quotes, a NUL in `$'...'` and a `\\n` escape never let a command through.
        cases = [
            "echo {1.." + "9" * 5000 + "}; specone approve A",
            'echo "$\'"; specone \\approve A; echo "\'"',
            "$'specone\\0x' approve A",
            ": <<X $'\\n'; specone approve A; echo $'\\nX'",
        ]
        for command in cases:
            with self.subTest(command=command[:60]):
                self.assertTrue(denied(bash(command))[0], f"not refused: {command[:60]}")
        self.assertTrue(silent(bash("echo {1.." + "9" * 5000 + "}")), "no specone, refused")

    def test_FIX_BATCH_FIVE_AC01_rereview_bypasses_refused(self) -> None:
        # FIX-BATCH-FIVE-AC01 re-review: quoted or escaped brace marks, and an
        # apostrophe in a comment or heredoc before a `$'...'`.
        cases = [
            "specone state set A done --note {x'}',--force}",
            "specone state set A done --note {x\\},--force}",
            "# it's\nspecone state set A done --note x $'\\x2d\\x2dforce'",
            "cat <<EOF\ndon't\nEOF\nspecone state set A done --note x $'\\x2d\\x2dforce'",
        ]
        for command in cases:
            with self.subTest(command=command[:60]):
                self.assertTrue(denied(bash(command))[0], f"not refused: {command[:60]}")
        self.assertTrue(silent(bash("specone status $'\\8'")), "`\\8` is literal in bash")

    def test_FIX_BATCH_FIVE_AC01_many_parts_in_time(self) -> None:
        # FIX-BATCH-FIVE-AC01 re-review (SECRET-GUARD-AC03): the budget is shared by the parts.
        command = (("specone context x" + "{1..1}" * 1000 + "; ") * 10)[:64_000]
        started = time.perf_counter()
        refused, _reason = denied(bash(command))
        elapsed = time.perf_counter() - started
        self.assertLess(elapsed, MAX_SECONDS, f"took {elapsed:.2f} s")
        self.assertTrue(refused, "many brace parts not refused")

    def test_FIX_BATCH_FIVE_AC01_many_brace_steps_in_time(self) -> None:
        # FIX-BATCH-FIVE-AC01 review F6 (SECRET-GUARD-AC03): one-item lists in a row.
        command = (("specone context x" + "{1..1}" * 1000 + " ") * 10)[:64_000]
        started = time.perf_counter()
        refused, reason = denied(bash(command))
        elapsed = time.perf_counter() - started
        self.assertLess(elapsed, MAX_SECONDS, f"took {elapsed:.2f} s")
        self.assertTrue(refused and "a command too complex to check" in reason, reason)

    def test_FIX_BATCH_FIVE_AC01_long_brace_command_in_time(self) -> None:
        # FIX-BATCH-FIVE-AC01 (SECRET-GUARD-AC03): 64,000 characters of brace lists.
        unit = "{a,b,c} "
        command = "specone context " + unit * ((64_000 - 20) // len(unit))
        self.assertLessEqual(len(command), 64_000)
        short = short_command_seconds()
        started = time.perf_counter()
        refused, _reason = denied(bash(command))
        elapsed = time.perf_counter() - started
        self.assertLess(elapsed, MAX_SECONDS, f"took {elapsed:.2f} s")
        self.assertLessEqual(elapsed, MAX_RATIO * short, f"{elapsed:.3f} s, short {short:.3f} s")
        self.assertTrue(refused, "long brace command not refused")


# --- FIX-BATCH-FIVE-AC02: Windows launcher names are the CLI -------------------

WINDOWS_REFUSED = [
    (".specone/bin/specone.cmd approve A", "specone approve A"),
    ("specone.exe approve A", "specone approve A"),
    ("SPECONE approve A", "specone approve A"),
    (
        "'.specone\\bin\\SPECONE.CMD' findings waive A F1 --reason -",
        "specone findings waive A F1 --reason -",
    ),
    ("specone.cmd state set A done --force", "specone state set A done --force"),
    ("specone.bat approve A", "specone approve A"),
    ("tools/Specone.Py approve A", "specone approve A"),
]
WINDOWS_ALLOWED = ["specone-helper.cmd approve A", "notspecone.exe approve A"]


class WindowsNamesAC02Test(unittest.TestCase):
    """FIX-BATCH-FIVE-AC02: launcher names count as the CLI, in any case."""

    longMessage = False

    def test_FIX_BATCH_FIVE_AC02_launcher_names_refused_like_plain(self) -> None:
        for command, plain in WINDOWS_REFUSED:
            with self.subTest(command=command):
                refused, reason = denied(bash(command))
                self.assertTrue(refused, f"not refused: {command}")
                _plain, plain_reason = denied(bash(plain))
                self.assertEqual(reason.split("`")[1], plain_reason.split("`")[1])

    def test_FIX_BATCH_FIVE_AC02_other_names_allowed(self) -> None:
        for command in WINDOWS_ALLOWED:
            with self.subTest(command=command):
                self.assertTrue(silent(bash(command)), f"refused: {command}")


# --- FIX-BATCH-FIVE-AC03 to AC05: docs and skills ------------------------------


def flat(rel: str) -> str:
    """The file's text with spacing made even."""
    return " ".join((REPO / rel).read_text(encoding="utf-8").split())


class DocsAC03Test(unittest.TestCase):
    """FIX-BATCH-FIVE-AC03: the models comment and guide name the spec review."""

    def test_FIX_BATCH_FIVE_AC03_models_comment_and_guide(self) -> None:
        # Only the lines about `light` and `default`: the `[models]` comment in
        # init.py and the two `[models]` rows of the guide.
        init = (REPO / "plugin/cli/src/specone/init.py").read_text(encoding="utf-8")
        start = init.index("# Claude Code model aliases")
        comment = init[start : init.index("\ndefault =", start)]
        guide = (REPO / "docs/guide.md").read_text(encoding="utf-8")
        rows = "\n".join(line for line in guide.splitlines() if line.startswith("| `[models]` `"))
        for name, text in (("init.py comment", comment), ("guide rows", rows)):
            flat_text = " ".join(text.replace("#", " ").split())
            for words in ("spec review", "knowledge step", "not read by any step yet"):
                with self.subTest(file=name, words=words):
                    self.assertTrue(words in flat_text, f"{name}: {words!r} missing")


class ReviewNotesAC04Test(unittest.TestCase):
    """FIX-BATCH-FIVE-AC04: review/ARCHITECTURE.md matches v0.30.0."""

    def test_FIX_BATCH_FIVE_AC04_architecture_names_v030_behavior(self) -> None:
        text = flat("review/ARCHITECTURE.md")
        for words in (
            "github_error",
            "2, 4 and 8 seconds",
            "publish.resend",
            "100 pull requests",
            "--batch-check",
            "64 MB",
        ):
            with self.subTest(words=words):
                self.assertTrue(words in text, f"{words!r} missing")
        # The old text named only the rate-limit partial for these reads.
        self.assertFalse(
            "ends the run in `_stopped_before_review` (`github_rate_limit` partial" in text,
            "old stop text",
        )


SPEC_SKILLS = (
    "plugin/skills/spec/SKILL.md",
    "plugin/cli/src/specone/templates/skills/specone-spec/SKILL.md",
)
REVIEW_SKILLS = (
    "plugin/skills/review/SKILL.md",
    "plugin/cli/src/specone/templates/skills/specone-review/SKILL.md",
)


class SkillWordingAC05Test(unittest.TestCase):
    """FIX-BATCH-FIVE-AC05: two skill sentences say what the CLI does."""

    def test_FIX_BATCH_FIVE_AC05_spec_finish_names_cancelled_command(self) -> None:
        for rel in SPEC_SKILLS:
            text = flat(rel)
            finish = text[text.index("## Finish") :]
            with self.subTest(file=rel):
                self.assertFalse(
                    "(`done`, `cancelled`)" in finish, "cancelled still has no command"
                )
                self.assertTrue("`cancelled`" in finish and "<idea>" in finish, "no cancelled step")

    def test_FIX_BATCH_FIVE_AC05_review_step3_starts_with_limit(self) -> None:
        for rel in REVIEW_SKILLS:
            text = flat(rel)
            step3 = text[text.index("3. **Second pass and record**") :]
            opening = step3[: step3.index(" - ")]  # the lead-in before the first bullet
            with self.subTest(file=rel):
                self.assertTrue("blocker and major findings" in opening, opening)


if __name__ == "__main__":
    unittest.main()
