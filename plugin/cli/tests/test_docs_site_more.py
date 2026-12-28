"""Tests for DOCS-SITE-MORE: five new docs site pages for new users.

Pages are read as plain text (no Markdown library) and checked for meaning,
not layout: sections are found by heading, whitespace is normalized, and the
lists to check come from the source (CLI commands and help groups, states,
lanes, severities, skill folders). `mkdocs` never runs here.
"""

from __future__ import annotations

import re
import unittest

from specone.cli import command_names, help_groups
from specone.findings import SEVERITIES
from specone.state import LANES, STATES
from tests.test_docs_site import (
    DOCS,
    MKDOCS,
    README_URL,
    REPO,
    anchors,
    link_problems,
    nav,
    read,
)
from tests.test_smoke_docs import FENCE, link_targets

SKILLS = REPO / "plugin" / "skills"
CODEX_SKILLS = REPO / "plugin" / "cli" / "src" / "specone" / "templates" / "skills"
EXAMPLES = DOCS / "examples"
NEW_PAGES = ["quickstart.md", "concepts.md", "commands.md", "faq.md", "comparison.md"]
CHECKED_PAGES = [*NEW_PAGES, "USE_CASES.md"]
WHERE_YOU_TYPE = "https://github.com/visieai/specone#where-you-type-what"
INSTALL_COMMANDS = (
    "/plugin install",
    "/plugin marketplace",
    "claude plugin",
    "uv tool install",
    "pipx install",
    "pip install",
    "git submodule",
    "brew install",
)
QUICKSTART_SECTIONS = [
    "Before you start",
    "1. Install",
    "2. Start a feature",
    "3. Answer and approve",
    "4. Let it build",
    "5. Check the result",
    "Next steps",
]
CONCEPTS = [
    "Spec",
    "Acceptance criterion (AC)",
    "Approval",
    "States",
    "Lanes",
    "Red and green runs",
    "Findings",
    "Review",
    "Verify",
    "Knowledge",
    "The review Action",
]
TODAY_JOBS = [
    "Set up an AI agent",
    "Add a feature",
    "Check my existing spec workflow",
    "Fix a bug",
    "Check my project's security",
    "Block untested work in CI",
    "Review each pull request",
]
NEW_JOBS = ["See status", "Approve in a team"]
JOB_LABELS = ("When", "Steps", "Command", "More")
FAQ = [
    "Do I need Claude Code?",
    "Which AI tools work?",
    "Does specone send my code anywhere?",
    "How do I upgrade?",
    "Can I use it on an existing project?",
    "Can I use it with Spec Kit or Superpowers?",
    "What if I disagree with a review finding?",
    "How do I remove specone?",
]
OTHER_TOOLS = ("Spec Kit", "OpenSpec", "Kiro")
COMPARISON_ROWS = (
    "what it is",
    "license",
    "ai tools",
    "spec files",
    "approval",
    "test per criterion",
    "pr review",
    "cost",
)
LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
ONLY_PERSON = re.compile(r"(?i)only (?:a person|a human|you|the owner|a maintainer)")


def flat(text: str) -> str:
    """Collapses all whitespace to single spaces."""
    return " ".join(text.split())


def heading_text(line: str, level: int) -> str | None:
    """Returns the text of a heading of exactly `level`, or None."""
    match = re.match(rf"^{'#' * level}\s+(.*?)\s*#*\s*$", line)
    return flat(match.group(1)) if match and not line.startswith("#" * (level + 1)) else None


def heading_lines(text: str, level: int = 2) -> list[tuple[int, str]]:
    """Returns (line index, text) of the headings of `level`, fenced blocks skipped."""
    found: list[tuple[int, str]] = []
    fence: str | None = None
    for i, line in enumerate(text.splitlines()):
        mark = FENCE.match(line)
        if mark:
            fence = None if fence and mark.group(1)[0] == fence else (fence or mark.group(1)[0])
            continue
        title = None if fence else heading_text(line, level)
        if title is not None:
            found.append((i, title))
    return found


def headings(text: str, level: int = 2) -> list[str]:
    """The heading texts of `level`, in order."""
    return [title for _, title in heading_lines(text, level)]


def section(text: str, title: str, level: int = 2) -> str:
    """Returns the body under the heading `title` (case-insensitive).

    The body ends at the next heading of the same or a higher level; a missing
    heading fails the test.
    """
    lines = text.splitlines()
    marks = heading_lines(text, level)
    for n, (start, found) in enumerate(marks):
        if found.lower() == title.lower():
            end = marks[n + 1][0] if n + 1 < len(marks) else len(lines)
            body = lines[start + 1 : end]
            for i, line in enumerate(body):
                if level > 1 and re.match(rf"^#{{1,{level - 1}}}\s", line):
                    body = body[:i]
                    break
            return "\n".join(body)
    raise AssertionError(f"no {'#' * level} {title!r} heading")


def fenced_blocks(text: str) -> list[list[str]]:
    """Returns the lines inside each fenced code block."""
    blocks: list[list[str]] = []
    current: list[str] | None = None
    fence = ""
    for line in text.splitlines():
        mark = FENCE.match(line)
        if current is None and mark:
            current, fence = [], mark.group(1)
        elif current is not None and mark and mark.group(1)[0] == fence[0]:
            blocks.append(current)
            current = None
        elif current is not None:
            current.append(line)
    return blocks


def without_fences(text: str) -> str:
    """Drops fenced code blocks, keeping the prose and inline code."""
    kept: list[str] = []
    fence = ""
    for line in text.splitlines():
        mark = FENCE.match(line)
        if mark:
            fence = "" if fence and mark.group(1)[0] == fence else (fence or mark.group(1)[0])
            continue
        if not fence:
            kept.append(line)
    return "\n".join(kept)


def inline_code(text: str) -> list[str]:
    """Returns the inline code spans outside fences, whitespace normalized."""
    return [flat(m.group(2)) for m in re.finditer(r"(`+)(.+?)\1", without_fences(text), re.S)]


def code_texts(text: str) -> list[str]:
    """Every inline code span and fenced block of a page."""
    return inline_code(text) + ["\n".join(b) for b in fenced_blocks(text)]


def non_empty(text: str) -> list[str]:
    """The non-empty lines of a text."""
    return [ln for ln in text.splitlines() if ln.strip()]


def link_bases(text: str) -> set[str]:
    """The link targets of a text without their anchors."""
    return {t.strip().split("#")[0] for t in link_targets(text)}


def user_skills() -> list[str]:
    """The plugin skills whose front matter does not set `user-invocable: false`."""
    names = []
    for skill in sorted(SKILLS.glob("*/SKILL.md")):
        front = read(skill).split("---")[1] if read(skill).startswith("---") else ""
        if not re.search(r"(?m)^user-invocable:\s*false\s*$", front):
            names.append(skill.parent.name)
    return names


def label_mark(label: str) -> str:
    """A pattern for a job label: `**When:**` (as a line or list item) or `### When`."""
    return rf"(?m)^\s*(?:[-*]\s+)?(?:\*\*(?:{label}):?\*\*:?|#{{3,4}}\s+(?:{label})\b)"


def line_with(text: str, token: str) -> str | None:
    """The first line holding `token` as a whole word, or None."""
    pattern = re.compile(rf"{re.escape(token)}(?![\w-])")
    return next((ln for ln in text.splitlines() if pattern.search(ln)), None)


class MenuMoreTest(unittest.TestCase):
    """DOCS-SITE-MORE-AC01: the menu and the index show the five new pages.

    The menu order itself is checked by test_DOCS_SITE_AC02_menu_order_and_files_exist
    against the amended NAV list in test_docs_site.py.
    """

    def test_DOCS_SITE_MORE_AC01_new_pages_in_menu_as_files(self) -> None:
        # DOCS-SITE-MORE-AC01: each new page is a menu entry and a file under docs/.
        paths = [p for _, ps in nav(read(MKDOCS)) for p in ps]
        for page in NEW_PAGES:
            with self.subTest(page=page):
                self.assertIn(page, paths)
                self.assertTrue((DOCS / page).is_file(), f"docs/{page} missing")

    def test_DOCS_SITE_MORE_AC01_index_sends_new_users_to_quickstart_first(self) -> None:
        # DOCS-SITE-MORE-AC01: the first link after the opening paragraph is quickstart.md.
        text = read(DOCS / "index.md")
        body = text.split("\n", 1)[1] if text.startswith("#") else text
        paragraphs = [p for p in re.split(r"\n\s*\n", body) if p.strip()]
        after = "\n\n".join(paragraphs[1:])
        targets = [t.strip() for t in link_targets(after)]
        self.assertTrue(targets, "no link after the opening paragraph")
        self.assertEqual(targets[0].split("#")[0], "quickstart.md")

    def test_DOCS_SITE_MORE_AC01_index_links_readme_only_for_overview(self) -> None:
        # DOCS-SITE-MORE-AC01: the README link is for the overview, not quick start or commands.
        text = read(DOCS / "index.md")
        readme = [p for p in re.split(r"\n\s*\n", text) if "github.com/visieai/specone#readme" in p]
        self.assertTrue(readme, f"no link to {README_URL}")
        for para in readme:
            words = flat(para).lower()
            self.assertIn("overview", words)
            self.assertNotIn("quick start", words)
            self.assertNotIn("commands", words)

    def test_DOCS_SITE_MORE_AC01_docs_readme_links_new_pages(self) -> None:
        # DOCS-SITE-MORE-AC01: the GitHub index of docs/ links the five new pages.
        targets = link_bases(read(DOCS / "README.md"))
        for page in NEW_PAGES:
            with self.subTest(page=page):
                self.assertIn(page, targets)


class QuickstartTest(unittest.TestCase):
    """DOCS-SITE-MORE-AC02: Quick start goes from installed to a done spec."""

    def setUp(self) -> None:
        self.text = read(DOCS / "quickstart.md")

    def part(self, title: str) -> str:
        return section(self.text, title)

    def test_DOCS_SITE_MORE_AC02_sections_in_order(self) -> None:
        # DOCS-SITE-MORE-AC02: the seven sections, in this order.
        wanted = [t.lower() for t in QUICKSTART_SECTIONS]
        found = [h.lower() for h in headings(self.text) if h.lower() in wanted]
        self.assertEqual(found, wanted)

    def test_DOCS_SITE_MORE_AC02_before_you_start_and_install(self) -> None:
        # DOCS-SITE-MORE-AC02: Python 3.11 or newer and git; Install links install.md.
        before = flat(self.part("Before you start"))
        self.assertRegex(before, r"Python 3\.11")
        self.assertRegex(before, r"(?i)\bgit\b")
        self.assertIn("install.md", link_bases(self.part("1. Install")))

    def test_DOCS_SITE_MORE_AC02_start_a_feature(self) -> None:
        # DOCS-SITE-MORE-AC02: three skill forms; the first run sets the project up, no init step.
        start = self.part("2. Start a feature")
        code = " ".join(inline_code(start))
        for form in ("/specone:spec", "$specone-spec"):
            self.assertIn(form, code)
        self.assertRegex(code, r"(?<![$\w/:-])specone-spec\b")
        self.assertRegex(flat(start), r"(?i)\bsets?\b.{0,40}\bup\b")
        self.assertNotIn("specone init", code)
        self.assertNotIn("/specone:init", code)

    def test_DOCS_SITE_MORE_AC02_answer_and_approve(self) -> None:
        # DOCS-SITE-MORE-AC02: /specone:approve and `specone approve`; only a person runs it.
        part = self.part("3. Answer and approve")
        code = " ".join(inline_code(part))
        self.assertIn("/specone:approve", code)
        self.assertRegex(code, r"(?<![/:\w-])specone approve\b")
        self.assertRegex(flat(part), ONLY_PERSON)

    def test_DOCS_SITE_MORE_AC02_build_shows_no_command_and_check_shows_status(self) -> None:
        # DOCS-SITE-MORE-AC02: step 4 output only; step 5 shows both status forms.
        build = self.part("4. Let it build")
        self.assertEqual([c for c in inline_code(build) if "specone" in c], [])
        typed = [ln for b in fenced_blocks(build) for ln in b if ln.lstrip().startswith("$")]
        self.assertEqual(typed, [], "step 4 shows output only, no typed command")
        code = " ".join(inline_code(self.part("5. Check the result")))
        self.assertIn("/specone:status", code)
        self.assertRegex(code, r"(?<![/:\w-])specone status\b")

    def test_DOCS_SITE_MORE_AC02_output_blocks_quote_a_recorded_run(self) -> None:
        # DOCS-SITE-MORE-AC02: one output block per step 2-5, and every line appears in
        # the recorded file under docs/examples/. DOCS-SITE-TIDY-AC10 amends where the
        # file is named: an HTML comment `<!-- source: docs/examples/<file> -->` right
        # before the block, not the block's first line.
        for title in QUICKSTART_SECTIONS[2:6]:
            with self.subTest(section=title):
                part = self.part(title)
                blocks = fenced_blocks(part)
                self.assertEqual(len(blocks), 1, "want one fenced output block")
                lines = [ln for ln in blocks[0] if ln.strip()]
                self.assertTrue(lines, "empty output block")
                ref = re.search(
                    r"<!--\s*source:\s*(docs/examples/[\w./-]+?)\s*-->\s*\n\s*```", part
                )
                self.assertIsNotNone(ref, "no source comment right before the block")
                recorded = REPO / ref.group(1)  # type: ignore[union-attr]
                self.assertTrue(recorded.is_file(), f"{ref.group(1)} missing")  # type: ignore[union-attr]
                known = {ln.strip() for ln in read(recorded).splitlines()}
                missing = [ln.strip() for ln in lines if ln.strip() not in known]
                self.assertEqual(missing, [], f"lines not in {ref.group(1)}")  # type: ignore[union-attr]

    def test_DOCS_SITE_MORE_AC02_done_files_and_next_steps(self) -> None:
        # DOCS-SITE-MORE-AC02: the files a done spec leaves; Next steps links three pages.
        check = flat(self.part("5. Check the result"))
        for name in ("spec.md", "state.json", "pr.md"):
            self.assertIn(name, check)
        targets = link_bases(self.part("Next steps"))
        for page in ("concepts.md", "USE_CASES.md", "commands.md"):
            self.assertIn(page, targets)


class ConceptsTest(unittest.TestCase):
    """DOCS-SITE-MORE-AC03: Concepts define every term the CLI shows."""

    def setUp(self) -> None:
        self.text = read(DOCS / "concepts.md")

    def test_DOCS_SITE_MORE_AC03_one_section_per_concept(self) -> None:
        # DOCS-SITE-MORE-AC03: one ## section for each concept.
        found = [h.lower() for h in headings(self.text)]
        for name in CONCEPTS:
            with self.subTest(concept=name):
                self.assertEqual(found.count(name.lower()), 1)

    def test_DOCS_SITE_MORE_AC03_lists_read_from_source_each_with_meaning(self) -> None:
        # DOCS-SITE-MORE-AC03: every state, lane and severity is a list item with a meaning.
        for title, names in (("States", STATES), ("Lanes", LANES), ("Findings", SEVERITIES)):
            items = [LIST_ITEM.sub("", ln) for ln in section(self.text, title).splitlines()]
            for name in names:
                with self.subTest(section=title, name=name):
                    pattern = rf"^[*_`]*{re.escape(name)}[*_`]*\W+\w+"
                    self.assertTrue(
                        any(re.match(pattern, it) for it in items), f"{name} has no meaning line"
                    )

    def test_DOCS_SITE_MORE_AC03_sections_short_and_linked(self) -> None:
        # DOCS-SITE-MORE-AC03: at most 12 non-empty lines (named lists aside) and a link.
        lists = {"states": STATES, "lanes": LANES, "findings": SEVERITIES}
        for name in CONCEPTS:
            with self.subTest(concept=name):
                body = section(self.text, name)
                listed = lists.get(name.lower(), ())
                lines = [
                    ln
                    for ln in non_empty(body)
                    if not (
                        LIST_ITEM.match(ln)
                        and any(
                            re.match(rf"^[*_`]*{re.escape(n)}\b", LIST_ITEM.sub("", ln))
                            for n in listed
                        )
                    )
                ]
                self.assertLessEqual(len(lines), 12)
                self.assertTrue(link_targets(body), "no link to the detail page")


class UseCasesTest(unittest.TestCase):
    """DOCS-SITE-MORE-AC04: use cases describe each job in the same shape."""

    def setUp(self) -> None:
        self.text = read(DOCS / "USE_CASES.md")
        titles = headings(self.text)
        lowered = [t.lower() for t in titles]
        self.assertIn("not for", lowered)
        self.jobs = titles[: lowered.index("not for")]

    def labelled(self, body: str, label: str) -> str:
        """The text from `label` up to the next job label."""
        start = re.search(label_mark(label), body)
        if start is None:
            raise AssertionError(f"no {label!r} label")
        rest = body[start.end() :]
        end = re.search(label_mark("|".join(JOB_LABELS)), rest)
        return rest[: end.start()] if end else rest

    def test_DOCS_SITE_MORE_AC04_nine_jobs(self) -> None:
        # DOCS-SITE-MORE-AC04: the seven jobs of today plus See status and Approve in a team.
        joined = [j.lower() for j in self.jobs]
        for job in TODAY_JOBS + NEW_JOBS:
            with self.subTest(job=job):
                self.assertTrue(any(job.lower() in j for j in joined), f"no {job!r} section")

    def test_DOCS_SITE_MORE_AC04_same_four_labels_and_more_links(self) -> None:
        # DOCS-SITE-MORE-AC04: When, Steps, Command, More in each job; More has a link.
        for job in self.jobs:
            with self.subTest(job=job):
                body = section(self.text, job)
                for label in JOB_LABELS:
                    self.labelled(body, label)
                self.assertTrue(link_targets(self.labelled(body, "More")), "More has no link")

    def test_DOCS_SITE_MORE_AC04_steps_three_to_seven(self) -> None:
        # DOCS-SITE-MORE-AC04: each Steps list has 3 to 7 items.
        for job in self.jobs:
            with self.subTest(job=job):
                steps = self.labelled(section(self.text, job), "Steps")
                items = [ln for ln in steps.splitlines() if LIST_ITEM.match(ln)]
                self.assertTrue(3 <= len(items) <= 7, f"{len(items)} steps")

    def test_DOCS_SITE_MORE_AC04_no_fenced_block_copied_from_guide(self) -> None:
        # DOCS-SITE-MORE-AC04: no job repeats a guide.md fenced block word for word.
        guide = {flat("\n".join(b)) for b in fenced_blocks(read(DOCS / "guide.md"))} - {""}
        copied = [flat("\n".join(b)) for b in fenced_blocks(self.text)]
        self.assertEqual([b for b in copied if b in guide], [])

    def test_DOCS_SITE_MORE_AC04_host_speckit_wording_stays(self) -> None:
        # DOCS-SITE-MORE-AC04: `specone validate --require-tests` after `specone adopt`.
        text = flat(self.text.replace("`", ""))
        self.assertRegex(text, r"specone adopt\b.{0,300}?specone validate --require-tests")


class CommandsPageTest(unittest.TestCase):
    """DOCS-SITE-MORE-AC05: the Commands page lists every command, checked against the code."""

    def setUp(self) -> None:
        self.text = read(DOCS / "commands.md")

    def test_DOCS_SITE_MORE_AC05_sections_and_where_you_type_link(self) -> None:
        # DOCS-SITE-MORE-AC05: Skills and CLI commands sections; the README table is linked.
        section(self.text, "Skills")
        section(self.text, "CLI commands")
        self.assertIn(WHERE_YOU_TYPE, [t.strip() for t in link_targets(self.text)])

    def test_DOCS_SITE_MORE_AC05_one_line_per_user_skill(self) -> None:
        # DOCS-SITE-MORE-AC05: /specone:<name>, plus $specone-<name> only with a Codex skill.
        skills = section(self.text, "Skills")
        for name in user_skills():
            with self.subTest(skill=name):
                line = line_with(skills, f"/specone:{name}")
                self.assertIsNotNone(line, f"skill {name} has no line")
                has_codex = (CODEX_SKILLS / f"specone-{name}").is_dir()
                self.assertEqual(f"$specone-{name}" in str(line), has_codex)

    def test_DOCS_SITE_MORE_AC05_approve_and_waive_give_terminal_command(self) -> None:
        # DOCS-SITE-MORE-AC05: no Codex skill, so the terminal command; only a person starts it.
        skills = section(self.text, "Skills")
        terminal = {"approve": r"specone approve", "waive": r"specone (?:findings|audit) waive"}
        for name, command in terminal.items():
            with self.subTest(skill=name):
                line = flat(str(line_with(skills, f"/specone:{name}")))
                self.assertRegex(line, command)
                self.assertRegex(line, ONLY_PERSON)

    def test_DOCS_SITE_MORE_AC05_cli_groups_from_help_groups(self) -> None:
        # DOCS-SITE-MORE-AC05: three groups in help order, one line per registered command.
        cli = section(self.text, "CLI commands")
        titles = ["You use", "You decide", "Used by the skills"]
        found = [h.lower() for h in headings(cli, 3) if h.lower() in [t.lower() for t in titles]]
        self.assertEqual(found, [t.lower() for t in titles])
        for title, names in zip(titles, help_groups(command_names()), strict=True):
            group = section(cli, title, 3)
            for name in names:
                with self.subTest(group=title, command=name):
                    self.assertIsNotNone(line_with(group, f"specone {name}"), f"no line: {name}")

    def test_DOCS_SITE_MORE_AC05_links_cli_json_and_lists_no_flags(self) -> None:
        # DOCS-SITE-MORE-AC05: flags and JSON output live on cli-json.md.
        self.assertIn("cli-json.md", link_bases(self.text))
        flags = set(re.findall(r"(?<![\w-])--[a-z][\w-]*", self.text)) - {"--json", "--help"}
        self.assertEqual(flags, set())


class FaqComparisonTest(unittest.TestCase):
    """DOCS-SITE-MORE-AC06: FAQ answers common questions; Comparison is fair and sourced."""

    def test_DOCS_SITE_MORE_AC06_faq_questions_short_and_linked(self) -> None:
        # DOCS-SITE-MORE-AC06: each question a ## heading, at most 6 lines, a link.
        text = read(DOCS / "faq.md")
        for question in FAQ:
            with self.subTest(question=question):
                answer = section(text, question)
                self.assertLessEqual(len(non_empty(answer)), 6)
                self.assertTrue(link_targets(answer), "no link")

    def test_DOCS_SITE_MORE_AC06_faq_install_links_without_copies(self) -> None:
        # DOCS-SITE-MORE-AC06: tools, upgrade, remove link install.md sections; no copied table.
        text = read(DOCS / "faq.md")
        real = anchors(DOCS / "install.md")
        wanted = {
            "Which AI tools work?": None,
            "How do I upgrade?": "upgrade",
            "How do I remove specone?": "remove",
        }
        for question, anchor in wanted.items():
            with self.subTest(question=question):
                answer = section(text, question)
                links = [t.strip() for t in link_targets(answer) if t.startswith("install.md#")]
                ids = {t.split("#", 1)[1] for t in links}
                self.assertTrue(ids & real, "no link to an install.md section")
                if anchor:
                    self.assertIn(anchor, ids)
                self.assertEqual(fenced_blocks(answer), [])
                self.assertFalse(any(ln.lstrip().startswith("|") for ln in answer.splitlines()))

    def test_DOCS_SITE_MORE_AC06_comparison_table(self) -> None:
        # DOCS-SITE-MORE-AC06: one table, four tool columns, the named rows.
        text = read(DOCS / "comparison.md")
        rows = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("|")]
        separators = [r for r in rows if re.fullmatch(r"\|?[\s:|-]+\|?", r) and "-" in r]
        self.assertEqual(len(separators), 1, "want exactly one table")
        cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows if r not in separators]
        header = [c.lower() for c in cells[0]]
        for tool in ("specone", *OTHER_TOOLS):
            self.assertIn(tool.lower(), header)
        firsts = " ".join(c[0].lower() for c in cells[1:])
        for row in COMPARISON_ROWS:
            with self.subTest(row=row):
                self.assertIn(row, firsts)

    def test_DOCS_SITE_MORE_AC06_others_and_sources_dated(self) -> None:
        # DOCS-SITE-MORE-AC06: each other tool named, with a docs URL and a read date.
        text = read(DOCS / "comparison.md")
        others = flat(section(text, "What the others do that specone does not"))
        sources = section(text, "Sources")
        for tool in OTHER_TOOLS:
            with self.subTest(tool=tool):
                self.assertIn(tool, others)
                line = line_with(sources, tool)
                self.assertIsNotNone(line, f"no source for {tool}")
                self.assertRegex(str(line), r"https://\S+")
                self.assertRegex(str(line), r"\b\d{4}-\d{2}-\d{2}\b")
        self.assertRegex(flat(text), r"(?i)as of \d{4}-\d{2}-\d{2}\b")

    def test_DOCS_SITE_MORE_AC06_readme_links_comparison(self) -> None:
        # DOCS-SITE-MORE-AC06: the README section links docs/comparison.md, relative.
        part = section(read(REPO / "README.md"), "How specone fits with other spec tools")
        self.assertIn("docs/comparison.md", link_bases(part))


class NewPagesCommandsTest(unittest.TestCase):
    """DOCS-SITE-MORE-AC07: real commands, working links and no install commands."""

    def test_DOCS_SITE_MORE_AC07_commands_and_skills_exist(self) -> None:
        # DOCS-SITE-MORE-AC07: only inline code and fenced blocks are checked, not prose.
        commands = set(command_names())
        codex = {p.name for p in CODEX_SKILLS.iterdir() if p.is_dir()}
        plugin = {p.name for p in SKILLS.iterdir() if p.is_dir()}
        unknown: list[str] = []
        for page in CHECKED_PAGES:
            for code in code_texts(read(DOCS / page)):
                for word in re.findall(r"(?<![\w/$:.-])specone[ \t]+([a-z][a-z-]*)", code):
                    if word not in commands:
                        unknown.append(f"{page}: specone {word}")
                for word in re.findall(r"(?<![\w/.:-])\$?specone-([a-z][a-z-]*)", code):
                    if f"specone-{word}" not in codex:
                        unknown.append(f"{page}: specone-{word}")
                for word in re.findall(r"/specone:([a-z][a-z-]*)", code):
                    if word not in plugin:
                        unknown.append(f"{page}: /specone:{word}")
        self.assertEqual(unknown, [])

    def test_DOCS_SITE_MORE_AC07_no_install_command(self) -> None:
        # DOCS-SITE-MORE-AC07: install is reached only through links to install.md.
        found = [
            f"{page}: {command}"
            for page in CHECKED_PAGES
            for code in code_texts(read(DOCS / page))
            for command in INSTALL_COMMANDS
            if command in flat(code)
        ]
        self.assertEqual(found, [])

    def test_DOCS_SITE_MORE_AC07_links_follow_site_rules(self) -> None:
        # DOCS-SITE-MORE-AC07: the DOCS-SITE-AC03 link rules hold on each checked page.
        problems = [p for page in CHECKED_PAGES for p in link_problems(page)]
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
