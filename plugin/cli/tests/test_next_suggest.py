"""Tests for NEXT-SUGGEST: skill text and `Next:` examples (NEXT-SUGGEST-AC01 to NEXT-SUGGEST-AC03).

The `Next:` line is what Claude Code offers as the prompt suggestion, so the
offer to run a step goes above it and every literal example is one typeable
command.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from tests.flow_support import with_parts
from tests.test_human_next_step import PLUGIN_SKILLS, PORTABLE, REPO, next_rule_texts
from tests.test_next_hint import closing_rule
from tests.test_plugin_files import normalize
from tests.test_skill_spec import section

FINISH_SKILLS = ("spec", "status", "fix", "init", "security")
INTERNAL_SKILLS = ("done", "implement", "plan", "review", "verify")
RULE = "**Tell the human the next step**"
TEMPLATE = "Next: <text>"
CONDITION = re.compile(r"(?i)\b(if|first|after|then)\b")
SPAN = re.compile(r"(`+)(?!`)(.+?)(?<!`)\1(?!`)", re.S)


def copy_paths(skill: str) -> dict[str, Path]:
    """The plugin skill and its portable copy (SKILL_COPIES, test_skill_review.py)."""
    return {
        f"plugin/{skill}": PLUGIN_SKILLS / skill / "SKILL.md",
        f"portable/{skill}": PORTABLE / f"specone-{skill}" / "SKILL.md",
    }


def sentences(text: str) -> list[str]:
    """Splits normalized text at a period outside a code span that ends a sentence."""
    out: list[str] = []
    start, in_code = 0, False
    for index, char in enumerate(text):
        if char == "`":
            in_code = not in_code
        elif char == "." and not in_code and text[index + 1 : index + 2] in ("", " "):
            out.append(text[start : index + 1].strip())
            start = index + 1
    if text[start:].strip():
        out.append(text[start:].strip())
    return out


def run_alone(path: Path) -> str:
    """The "When run alone" paragraph of an internal skill copy, normalized."""
    for block in with_parts(path).split("\n\n"):
        flat = normalize(block)
        if "When run alone" in flat:
            return flat
    raise AssertionError(f"{path}: no 'When run alone' paragraph")


def offer_texts() -> dict[str, str]:
    """The ten texts of AC01 in both copies: five Finish sections, five run-alone texts."""
    out: dict[str, str] = {}
    for skill in FINISH_SKILLS:
        for name, path in copy_paths(skill).items():
            out[name] = normalize(section(path.read_text("utf-8"), "Finish"))
    for skill in INTERNAL_SKILLS:
        for name, path in copy_paths(skill).items():
            out[name] = run_alone(path)
    return out


# --- NEXT-SUGGEST-AC03: the checker for literal `Next:` examples -------------------


def command_problems(rest: str) -> list[str]:
    """Names the broken rules of the text after `Next: ` (empty when it is fine)."""
    rest = rest.strip()
    match = SPAN.fullmatch(rest)
    if match is None or (len(match.group(1)) == 1 and "`" in match.group(2)):
        return ["not one command in one code span"]
    command = match.group(2).strip()
    problems: list[str] = []
    if CONDITION.search(command):
        problems.append("condition word")
    for word in command.split():
        word = word.strip("\"'()")
        if word[:1] in ("/", "~") and word.count("/") >= 2:
            problems.append("absolute path")
            break
    if "${" in command:
        problems.append("variable")
    return problems


def fences(lines: list[str]) -> list[int | None]:
    """For each line, the index of its fence's closing line, or None outside a fence."""
    out: list[int | None] = [None] * len(lines)
    opened: int | None = None
    for index, line in enumerate(lines):
        if line.lstrip().startswith(("```", "~~~")):
            if opened is None:
                opened = index
            else:
                for inner in range(opened + 1, index):
                    out[inner] = index
                opened = None
    return out


def indent(line: str) -> int:
    return len(line) - len(line.lstrip())


def next_example_problems(text: str, name: str) -> list[str]:
    """Checks every literal `Next:` example of one Markdown text (NEXT-SUGGEST-AC03).

    An example is a line, or a code span, that starts with `Next: ` and is not the
    rule's template `Next: <text>`. Each problem names the file, the line and the
    broken rule.
    """
    lines = text.splitlines()
    closing = fences(lines)
    problems: list[str] = []

    def report(line_no: int, rules: list[str], snippet: str) -> None:
        problems.extend(f"{name}:{line_no}: {rule}: {snippet.strip()}" for rule in rules)

    # Line examples, inside or outside a fenced block.
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped.startswith("Next: ") or stripped == TEMPLATE:
            continue
        report(index + 1, command_problems(stripped[len("Next: ") :]), stripped)
        end = closing[index]
        if end is not None:
            after = lines[index + 1 : end]
            if any(rest.strip() for rest in after):
                report(index + 1, ["not the last non-empty line of its fenced block"], stripped)
        elif indent(line) > 0:
            for rest in lines[index + 1 :]:
                if not rest.strip():
                    continue
                if indent(rest) >= indent(line):
                    report(index + 1, ["not the last non-empty line of its example"], stripped)
                break

    # Code-span examples, read per paragraph so a span may wrap a line.
    paragraph: list[tuple[int, str]] = []

    def flush() -> None:
        if not paragraph:
            return
        joined, starts, offset = "", [], 0
        for line_no, line in paragraph:
            starts.append((offset, line_no))
            joined += line + " "
            offset = len(joined)
        for match in SPAN.finditer(joined):
            content = " ".join(match.group(2).split())
            if not content.startswith("Next: ") or content == TEMPLATE:
                continue
            line_no = max(no for start, no in starts if start <= match.start())
            report(line_no, command_problems(content[len("Next: ") :]), match.group(0))
        paragraph.clear()

    for index, line in enumerate(lines):
        fence = closing[index] is not None or line.lstrip().startswith(("```", "~~~"))
        if fence or not line.strip():
            flush()
        else:
            paragraph.append((index + 1, line))
    flush()
    return problems


def example_files() -> list[Path]:
    """Every Markdown file under plugin/skills/, plugin/integrations/ and the portable copies."""
    roots = (PLUGIN_SKILLS, REPO / "plugin" / "integrations", PORTABLE)
    return sorted(path for root in roots for path in root.rglob("*.md"))


class CheckerFixtureTest(unittest.TestCase):
    """NEXT-SUGGEST-AC03: the checker catches one bad example of each rule."""

    def problems(self, text: str) -> list[str]:
        return next_example_problems(text, "fixture.md")

    def assertCaught(self, text: str, rule: str, line: int) -> None:
        found = self.problems(text)
        self.assertTrue(
            any(p.startswith(f"fixture.md:{line}: {rule}") for p in found),
            f"{rule!r} on line {line} not reported: {found}",
        )

    def test_NEXT_SUGGEST_AC03_fixture_good_examples_pass(self) -> None:
        # covers: NEXT-SUGGEST-AC03 (no false alarm on good examples, the template
        # and a code span that wraps a line)
        text = (
            "Rule: `Next: <text>` as the last line.\n\n"
            "   Done.\n   Next: `/specone:spec ABC`\n\n"
            "End with\n``Next: `! git add -A && git commit -m\n"
            '"fix: security fixes 20991231"` ``\nin Claude Code.\n\n'
            "```\nAll green.\nNext: `! .specone/bin/specone approve ABC`\n\n```\n"
        )
        self.assertEqual(self.problems(text), [])

    def test_NEXT_SUGGEST_AC03_fixture_not_one_code_span(self) -> None:
        # covers: NEXT-SUGGEST-AC03 (one command inside one code span)
        self.assertCaught("Next: /specone:spec ABC\n", "not one command in one code span", 1)
        self.assertCaught(
            "x\nNext: `/specone:spec A` `/specone:spec B`\n", "not one command in one code span", 2
        )
        self.assertCaught(
            "End with `Next: Look over the branch and commit it`.\n",
            "not one command in one code span",
            1,
        )

    def test_NEXT_SUGGEST_AC03_fixture_condition_word(self) -> None:
        # covers: NEXT-SUGGEST-AC03 (if, first, after, then; whole words, any case)
        for word in ("if", "First", "AFTER", "then"):
            with self.subTest(word=word):
                self.assertCaught(
                    f"Next: `/specone:verify ABC {word} green`\n", "condition word", 1
                )
        self.assertEqual(self.problems("Next: `/specone:spec thenable`\n"), [])

    def test_NEXT_SUGGEST_AC03_fixture_absolute_path_and_variable(self) -> None:
        # covers: NEXT-SUGGEST-AC03 (no `/a/b` or `~/a/b` word, no `${`)
        self.assertCaught("Next: `! /Users/dev/bin/specone approve ABC`\n", "absolute path", 1)
        self.assertCaught("Next: `! ~/tools/bin/specone approve ABC`\n", "absolute path", 1)
        self.assertCaught("Next: `! ${SPECONE} approve ABC`\n", "variable", 1)

    def test_NEXT_SUGGEST_AC03_fixture_not_last_in_block(self) -> None:
        # covers: NEXT-SUGGEST-AC03 (last non-empty line of a fenced block or an
        # indented reply example)
        self.assertCaught(
            "```\nNext: `/specone:spec ABC`\nThen look at it.\n```\n",
            "not the last non-empty line of its fenced block",
            2,
        )
        self.assertCaught(
            "1. Write:\n\n   Next: `/specone:spec ABC`\n   More text.\n",
            "not the last non-empty line of its example",
            3,
        )


class NextExamplesTest(unittest.TestCase):
    """NEXT-SUGGEST-AC03: every literal `Next:` example is one typeable command."""

    def test_NEXT_SUGGEST_AC03_every_next_example_is_one_command(self) -> None:
        # covers: NEXT-SUGGEST-AC03
        files = example_files()
        self.assertTrue(any(PORTABLE in p.parents for p in files), "no portable copies read")
        problems: list[str] = []
        for path in files:
            problems += next_example_problems(path.read_text("utf-8"), str(path.relative_to(REPO)))
        self.assertEqual(problems, [], "\n".join(problems))

    def test_NEXT_SUGGEST_AC03_rule_lists_then(self) -> None:
        # covers: NEXT-SUGGEST-AC03 (the rule in Tell the human the next step lists
        # `then` with the other condition words, in each skill and its copy)
        texts = next_rule_texts()
        self.assertEqual(len(texts), 10)
        for name, text in texts.items():
            with self.subTest(skill=name):
                rule = closing_rule(text)
                self.assertTrue(rule, "no closing `Next:` rule paragraph")
                for word in ("if", "first", "after", "then"):
                    self.assertRegex(rule, rf"[\"'`“]{word}[\"'`”]", word)


class OfferAboveNextTest(unittest.TestCase):
    """NEXT-SUGGEST-AC01: the offer goes above the `Next:` line, in every skill."""

    def test_NEXT_SUGGEST_AC01_offer_names_its_place_above_next(self) -> None:
        # covers: NEXT-SUGGEST-AC01 (the offer sentence names its place above the
        # `Next:` line, and the `Next:` line stays the last line)
        texts = offer_texts()
        self.assertEqual(len(texts), 20)
        for name, text in texts.items():
            with self.subTest(text=name):
                offers = [s for s in sentences(text) if re.search(r"(?i)\boffer", s)]
                self.assertTrue(offers, "no offer sentence")
                self.assertTrue(
                    any(re.search(r"(?i)\babove\b[^.]*`Next:`", s) for s in offers),
                    f"no offer sentence names its place above the `Next:` line: {offers}",
                )
                self.assertRegex(text, r"(?i)\blast line\b")

    def test_NEXT_SUGGEST_AC01_no_offer_after_next(self) -> None:
        # covers: NEXT-SUGGEST-AC01 (no text tells the agent to ask or offer after it)
        for name, text in offer_texts().items():
            with self.subTest(text=name):
                self.assertNotRegex(text, r"(?i)\bend with\b[^.]*\.\s*Offer to run it\b")
                self.assertNotRegex(text, r"(?i)\bend with\b[^.]*\band offer to run it\b")
                self.assertNotRegex(
                    text,
                    r"(?i)\b(ask|offer)\w*\b[^.]*\b(after|below|under) (the|that) `?Next:`? line",
                )

    def test_NEXT_SUGGEST_AC01_internal_skills_point_to_the_whole_rule(self) -> None:
        # covers: NEXT-SUGGEST-AC01 (run alone, the five internal skills show the one
        # next step as the whole rule says, not only its human-only part)
        for skill in INTERNAL_SKILLS:
            for name, path in copy_paths(skill).items():
                with self.subTest(text=name):
                    text = run_alone(path)
                    pointer = [s for s in sentences(text) if RULE in s]
                    self.assertTrue(pointer, f"no sentence names {RULE}")
                    for sentence in pointer:
                        self.assertFalse(
                            sentence.startswith("A human-only step"),
                            f"points only to the human-only part: {sentence}",
                        )
                    self.assertTrue(
                        any("next step" in s and "specone next --json" in text for s in pointer),
                        f"does not show the next step as the rule says: {pointer}",
                    )


if __name__ == "__main__":
    unittest.main()
