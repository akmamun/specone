"""Tests for DOCS-SITE-TIDY: a shorter README and an easier docs site.

Pages and `mkdocs.yml` are read as plain text (no Markdown or YAML library)
and checked for meaning, not layout: sections are found by heading and
whitespace is normalized. `mkdocs` never runs here; the strict build runs in
the docs workflow (AC12).
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from tests.test_docs_site import (
    DOCS,
    MKDOCS,
    NAV,
    REPO,
    anchors,
    block,
    link_problems,
    nav_entries,
    nav_pages,
    read,
)
from tests.test_docs_site_more import fenced_blocks, flat, headings, non_empty, section
from tests.test_smoke_docs import SCHEME, broken_links, link_targets

README = REPO / "README.md"
INSTALL = DOCS / "install.md"
SECURITY = DOCS / "security.md"
QUICKSTART = DOCS / "quickstart.md"
GUIDE = DOCS / "guide.md"
CONCEPTS = DOCS / "concepts.md"
COMMANDS = DOCS / "commands.md"
INDEX = DOCS / "index.md"
SITE = "https://visieai.github.io/specone/"
BLOB = "https://github.com/visieai/specone/blob/main/"
PLUGIN_LINE = "/plugin install specone --marketplace visieai/specone#dist"
TEAM = "docs/guide.md#in-a-team-someone-else-approves-the-spec-engineers-build"
HUMAN_ONLY = "troubleshooting.md#is-a-human-only-command-or-written-only-by-the-specone-cli"
SECRET_WORDS = "keys, " + "cred" + "entials and token files"
OVERCLAIMS = ("every vulnerability", "all vulnerabilities", "fully secure")
FEATURES = (
    "content.code.copy",
    "navigation.sections",
    "navigation.footer",
    "navigation.top",
    "search.suggest",
    "search.highlight",
    "toc.follow",
    "content.action.edit",
)
TOOLS_HEADER = [
    "Tool",
    "`--tools` name",
    "Skills folder",
    "How to start",
    "Support",
    "Status",
]
ADMONITION = re.compile(r'(?m)^!!! (\w+)(?: "([^"]*)")?\s*$')


def readme() -> str:
    """The README text."""
    return read(README)


def part(title: str, text: str | None = None) -> str:
    """The body of a `##` section of the README (or of `text`)."""
    return section(readme() if text is None else text, title)


def with_heading(title: str) -> str:
    """The README from `## title` to the next `##` heading, heading included."""
    return f"## {title}\n" + part(title)


def bases(text: str) -> set[str]:
    """Link targets, stripped."""
    return {t.strip() for t in link_targets(text)}


def bullets(text: str) -> list[str]:
    """Top-level `- ` list items, each with its wrapped lines, flattened."""
    return [flat(m) for m in re.findall(r"(?m)^- .*(?:\n[ \t]+\S.*)*", text)]


def table_rows(text: str) -> list[str]:
    """Lines that are Markdown table rows."""
    return [ln for ln in text.splitlines() if ln.lstrip().startswith("|")]


def body_rows(text: str) -> list[list[str]]:
    """Cells of each table row after the header and the `|---|` line."""
    return [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in table_rows(text)[2:]]


def in_order(text: str, needles: list[str]) -> list[str]:
    """Returns the needles not found after the previous one (empty when in order)."""
    missing: list[str] = []
    at = 0
    for needle in needles:
        found = text.find(needle, at)
        if found < 0:
            missing.append(needle)
        else:
            at = found + len(needle)
    return missing


def sentence_count(text: str) -> int:
    """Sentences in prose: runs ending in `.`, `!` or `?` before a space or the end."""
    words = flat(re.sub(r"`[^`]*`", "code", text))
    return len([s for s in re.split(r"(?<=[.!?])\s+", words) if re.search(r"\w", s)])


class ReadmeSecurityAndPrivacyAC01(unittest.TestCase):
    """DOCS-SITE-TIDY-AC01: no What's new; one Security and privacy section."""

    def test_DOCS_SITE_TIDY_AC01_no_whats_new_and_changelog_linked(self) -> None:
        # DOCS-SITE-TIDY-AC01: no "What's new in v<version>" heading or link.
        text = readme()
        self.assertFalse([h for h in headings(text) if h.startswith("What's new")])
        self.assertNotIn("#whats-new-in-v", text)
        self.assertIn("CHANGELOG.md", bases(part("Learn more")))

    def test_DOCS_SITE_TIDY_AC01_one_security_and_privacy_section(self) -> None:
        # DOCS-SITE-TIDY-AC01: three sections become one of at most 8 lines with the facts.
        found = headings(readme())
        for gone in ("Optional settings", "Security and performance", "Privacy"):
            self.assertNotIn(gone, found)
        body = part("Security and privacy")
        self.assertLessEqual(len(non_empty(body)), 8)
        words = flat(body)
        for pattern in (
            r"safety net, not a sandbox",
            r"no runtime dependencies",
            r"pushes only after your yes",
            r"never merges or deploys",
            r"no telemetry",
            r"at most once a day",
            r"`specone audit` asks OSV",
            r"review Action sends the diff to your LLM provider",
        ):
            with self.subTest(pattern=pattern):
                self.assertRegex(words, pattern)
        links = bases(body)
        for link in (
            "docs/install.md#secret-files",
            "docs/security.md",
            "SECURITY.md",
            "docs/security.md#performance",
            "docs/install.md#network-use",
            "docs/install.md#one-person-uv-or-pipx",
            "docs/guide.md#optional-settings",
        ):
            with self.subTest(link=link):
                self.assertIn(link, links)

    def test_DOCS_SITE_TIDY_AC01_update_check_switch_is_where_the_link_points(self) -> None:
        # DOCS-SITE-TIDY-AC01: the "turn it off" link lands where both switches are.
        one = section(read(INSTALL), "One person: uv or pipx")
        self.assertIn("SPECONE_NO_UPDATE_CHECK=1", one)
        self.assertIn("[updates] check = false", one)

    def test_DOCS_SITE_TIDY_AC01_old_anchors_repointed(self) -> None:
        # DOCS-SITE-TIDY-AC01: no README link to the three removed anchors.
        targets = bases(readme())
        for old in ("#privacy", "#optional-settings", "#security-and-performance"):
            self.assertNotIn(old, targets)

    def test_DOCS_SITE_TIDY_AC01_contents_short_and_real(self) -> None:
        # DOCS-SITE-TIDY-AC01: Contents is at most 3 source lines; each link names a heading.
        lines = readme().splitlines()
        start = next(i for i, ln in enumerate(lines) if ln.startswith("**Contents:**"))
        end = next(i for i in range(start, len(lines)) if not lines[i].strip())
        contents = "\n".join(lines[start:end])
        self.assertLessEqual(end - start, 3)
        ids = anchors(README)
        for target in link_targets(contents):
            with self.subTest(target=target):
                self.assertTrue(target.startswith("#"), target)
                self.assertIn(target[1:], ids)


class ReadmeCommandsAC02(unittest.TestCase):
    """DOCS-SITE-TIDY-AC02: Commands keeps the table and the pinned lines."""

    def setUp(self) -> None:
        self.body = part("Commands")
        self.flat = flat(self.body)

    def test_DOCS_SITE_TIDY_AC02_table_and_anchors_stay(self) -> None:
        # DOCS-SITE-TIDY-AC02: "Where you type what" and its table; the anchors still land.
        self.assertIn("### Where you type what", self.body)
        self.assertGreater(len(table_rows(section(self.body, "Where you type what", 3))), 2)
        ids = anchors(README)
        self.assertIn("where-you-type-what", ids)
        self.assertIn("commands", ids)

    def test_DOCS_SITE_TIDY_AC02_pinned_lines_stay(self) -> None:
        # DOCS-SITE-TIDY-AC02: Codex skills, the help groups, `--by` and the commands.md link.
        for skill in ("spec", "fix", "status", "help", "security", "init"):
            self.assertIn(f"`$specone-{skill}`", self.flat)
        self.assertRegex(self.flat, r"\*\*you use\*\* \(`init`, `status`, `validate`, `audit`\)")
        self.assertIn("**you decide** (`approve`)", self.flat)
        self.assertIn("**used by the skills**", self.flat)
        self.assertRegex(self.flat, r'`--by "<name>"` to approve under another name')
        self.assertIn("docs/commands.md", {t.split("#")[0] for t in bases(self.body)})

    def test_DOCS_SITE_TIDY_AC02_subsections_and_launcher_gone(self) -> None:
        # DOCS-SITE-TIDY-AC02: no In your AI tool / In a terminal and CI, one table only.
        self.assertNotIn("### In your AI tool", self.body)
        self.assertNotIn("### In a terminal and CI", self.body)
        self.assertNotIn("| Codex | Claude Code |", self.body)
        self.assertNotIn(".specone/bin/specone", self.body)
        self.assertLessEqual(len(non_empty(self.body)) + 1, 20)

    def test_DOCS_SITE_TIDY_AC02_commands_md_gains_launcher_and_resume(self) -> None:
        # DOCS-SITE-TIDY-AC02: commands.md names the launcher and how a stopped run goes on.
        text = read(COMMANDS)
        self.assertIn("`.specone/bin/specone`", text)
        self.assertIn("`.specone/bin/specone.cmd`", text)
        skills = flat(section(text, "Skills"))
        self.assertRegex(skills, r"(?i)a stopped run .{0,60}goes on with the same command")


class ReadmeSecurityCheckAC03(unittest.TestCase):
    """DOCS-SITE-TIDY-AC03: a short README section; details in docs/security.md."""

    def test_DOCS_SITE_TIDY_AC03_short_readme_section(self) -> None:
        # DOCS-SITE-TIDY-AC03: after Quick start and Commands, at most 8 lines, the facts.
        found = headings(readme())
        self.assertLess(found.index("Quick start"), found.index("Security check"))
        self.assertLess(found.index("Commands"), found.index("Security check"))
        whole = with_heading("Security check")
        self.assertLessEqual(len(whole.rstrip("\n").splitlines()), 8)
        words = flat(whole)
        for needle in (
            "/specone:security [folder]",
            "$specone-security",
            "ask for the skill `specone-security`",
            "whole project or one folder",
            "dependency check is always project-wide",
            "read-only by tool limits in Claude Code",
            "by instruction in Codex",
            "checked against OSV",
            "**What it does not check:**",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, words)
        self.assertIn("docs/security.md#run-the-security-check", bases(whole))

    def test_DOCS_SITE_TIDY_AC03_security_md_run_section(self) -> None:
        # DOCS-SITE-TIDY-AC03: the new section comes before What the audit checks, links
        # within the page, and holds the example block.
        text = read(SECURITY)
        found = headings(text)
        self.assertIn("Run the security check", found)
        self.assertLess(found.index("Run the security check"), found.index("What the audit checks"))
        body = section(text, "Run the security check")
        links = bases(body)
        self.assertIn("#what-the-audit-checks", links)
        self.assertIn("#known-gaps", links)
        self.assertIn("https://github.com/visieai/specone#check-every-pull-request", links)
        self.assertEqual(len(fenced_blocks(body)), 1)

    def test_DOCS_SITE_TIDY_AC03_no_overclaim(self) -> None:
        # DOCS-SITE-TIDY-AC03: neither file overclaims.
        for path in (README, SECURITY):
            lower = read(path).lower()
            for words in OVERCLAIMS:
                with self.subTest(path=path.name, words=words):
                    self.assertNotIn(words, lower)


class ReadmeQuickStartAC04(unittest.TestCase):
    """DOCS-SITE-TIDY-AC04: a shorter Quick start and Why spec-driven."""

    def setUp(self) -> None:
        self.body = part("Quick start")
        self.flat = flat(self.body)

    def test_DOCS_SITE_TIDY_AC04_kept_lines_in_order(self) -> None:
        # DOCS-SITE-TIDY-AC04: the pinned quick start lines, in this order.
        order = [
            "Python, Node and Go projects are each tested end to end in CI on fixture projects",
            "### Claude Code",
            PLUGIN_LINE,
            "/specone:spec ",
            "The first run sets up the project, with at most one question",
            "### Any other agent",
            "docs/install.md#one-person-uv-or-pipx",
            "uv tool install",
            "specone init --tools codex",
            "$specone-spec Add CSV export for the current report",
            "use the skill specone-spec",
            "Per-agent notes",
            "docs/install.md#supported-ai-tools",
            "$specone-help all",
            "**Upgrading?**",
            "**No AI tool?**",
            "docs/install.md#team-git-submodule",
        ]
        self.assertEqual(in_order(self.flat, order), [])
        self.assertEqual(self.body.count("/plugin install"), 1)
        self.assertEqual(self.body.count("uv tool install"), 1)

    def test_DOCS_SITE_TIDY_AC04_step_two_and_three_are_short(self) -> None:
        # DOCS-SITE-TIDY-AC04: at most 2 sentences after the init block; step 3 is one.
        after = self.body.split("specone init --tools codex", 1)[1].split("```", 1)[1]
        step2 = re.split(r"(?m)^\s*3\.\s", after, maxsplit=1)
        self.assertEqual(len(step2), 2, "no step 3")
        self.assertLessEqual(sentence_count(step2[0]), 2)
        step3 = re.split(r"\n\s*\n", step2[1], maxsplit=1)[0]
        self.assertEqual(sentence_count(step3), 1)
        self.assertRegex(flat(step2[0]), r"(?i)plain `specone init` finds")
        self.assertRegex(flat(step2[0]), r"(?i)commit what it created")

    def test_DOCS_SITE_TIDY_AC04_one_line_links_install_ways(self) -> None:
        # DOCS-SITE-TIDY-AC04: one line links team, pinned version, Windows and uninstall.
        wanted = {
            "docs/install.md#team-git-submodule",
            "docs/install.md#pin-a-version",
            "docs/install.md#windows",
            "docs/install.md#remove",
        }
        paragraphs = [p for p in re.split(r"\n\s*\n", self.body) if wanted <= bases(p)]
        self.assertEqual(len(paragraphs), 1)

    def test_DOCS_SITE_TIDY_AC04_cut_parts_gone_and_short(self) -> None:
        # DOCS-SITE-TIDY-AC04: no other-ways heading, team/pin bullets, table or paste note.
        self.assertNotIn("### Other ways to install", self.body)
        self.assertNotIn("A team?", self.body)
        self.assertNotIn("Stay on one release?", self.body)
        self.assertEqual(table_rows(self.body), [])
        self.assertNotIn("To approve, paste", self.body)
        self.assertLessEqual(len(self.body.split()), 230)

    def test_DOCS_SITE_TIDY_AC04_moved_detail_has_one_home(self) -> None:
        # DOCS-SITE-TIDY-AC04: install.md Quick install and quickstart.md step 2.
        quick = flat(section(read(INSTALL), "Quick install"))
        for needle in (
            "detected stacks and test commands",
            "warnings",
            "specone stack detect --write --confirmed",
            "TODO notes in `.specone/knowledge/`",
            "skills folder included",
            BLOB + "plugin/cli/src/specone/templates/AGENTS.md",
            "at its end",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, quick)
        start = flat(section(read(QUICKSTART), "2. Start a feature"))
        for pattern in (
            r"plain words.{0,80}usually picks it up",
            r"`/specone:spec` to be sure",
            r"Codex.{0,80}plain words work.{0,40}advanced steps",
            r"Codex lists the skill under `/skills`",
        ):
            with self.subTest(pattern=pattern):
                self.assertRegex(start, pattern)
        self.assertIn("claude-code-plugin", anchors(INSTALL))

    def test_DOCS_SITE_TIDY_AC04_why_spec_driven_short(self) -> None:
        # DOCS-SITE-TIDY-AC04: at most 5 bullets, right before How specone fits; the dropped
        # points move to guide.md "The idea".
        found = headings(readme())
        why = found.index("Why spec-driven")
        self.assertEqual(found[why + 1], "How specone fits with other spec tools")
        self.assertLessEqual(len(bullets(part("Why spec-driven"))), 5)
        idea = flat(section(read(GUIDE), "The idea"))
        self.assertRegex(idea, r'"what".{0,40}before.{0,20}"how"')
        self.assertRegex(idea, r"steps.{0,80}not one prompt")


class ReadmeWordsAC05(unittest.TestCase):
    """DOCS-SITE-TIDY-AC05: at most 1,200 words, every pinned line kept."""

    def setUp(self) -> None:
        self.text = readme()
        self.flat = flat(self.text)

    def test_DOCS_SITE_TIDY_AC05_at_most_1200_words(self) -> None:
        # DOCS-SITE-TIDY-AC05: counted as DOCS-PLAIN counts, code and tables included.
        words = len(self.text.split())
        self.assertLessEqual(words, 1200, f"README.md has {words} words")

    def test_DOCS_SITE_TIDY_AC05_security_claims_lines(self) -> None:
        # DOCS-SITE-TIDY-AC05: the SECURITY-CLAIMS lines stay with their exact meaning.
        self.assertIn("Only you should approve.", self.flat)
        self.assertRegex(self.flat, r"The pull request diff .{0,120} is the control")
        self.assertRegex(
            self.flat,
            r"\*\*Secrets stay out:\*\*[^.]*in the tools that have it, a hook refuses agent "
            r"calls that name " + re.escape(SECRET_WORDS),
        )
        secrets = self.flat.split("**Secrets stay out:**", 1)[1]
        self.assertRegex(
            secrets, r"^[^\n]{0,400}not a sandbox \(\[details\]\(docs/install\.md#secret-files\)"
        )
        self.assertIn("CLI refuses to mark a spec done without its proof", self.flat)
        self.assertIn("pull request diff shows a changed proof file", self.flat)
        for gone in (
            "Only you can approve.",
            "agents never open keys",
            "a done guard the agent cannot skip",
        ):
            self.assertNotIn(gone, self.flat)

    def test_DOCS_SITE_TIDY_AC05_other_pins(self) -> None:
        # DOCS-SITE-TIDY-AC05: badges, Why, Status, Requirements, suggestions, approve,
        # tools, comparison, CI checks, the task table, Versions and the docs site link.
        self.assertIn("badge.svg?event=merge_group", self.text)
        self.assertIn("python-3.11", self.text)
        self.assertIn("**Why:**", self.text)
        self.assertRegex(self.text, r"\*\*Status:\*\* version \d+\.\d+\.\d+,")
        requirements = flat(part("Requirements"))
        for needle in ("Python 3.11 or newer", "2.1.275 or later", "2.1.287"):
            self.assertIn(needle, requirements)
        self.assertIn("setup turns on prompt suggestions in Claude Code", self.flat)
        self.assertIn("/specone:approve", self.text)
        self.assertIn("](#supported-ai-tools)", self.text)
        self.assertIn("docs/comparison.md", bases(part("How specone fits with other spec tools")))
        checks = flat(part("Check every pull request"))
        for needle in ("--audit-schedule", "60 days", "pauses"):
            self.assertIn(needle, checks)
        self.assertIn("What you can do", headings(self.text))
        tasks = body_rows(part("What you can do"))
        self.assertTrue(tasks, "the task table has no rows")
        for task, command in tasks:
            with self.subTest(task=task):
                self.assertRegex(task, r"\]\(docs/[\w-]+\.md[#)]")
                self.assertRegex(command, r"^`(/specone:|specone )[^`]+`$")
        self.assertIn("Versions", headings(self.text))
        self.assertIn(SITE, bases(self.text))

    def test_DOCS_SITE_TIDY_AC05_linked_headings_stay(self) -> None:
        # DOCS-SITE-TIDY-AC05: the README anchors that docs pages link stay.
        ids = anchors(README)
        for anchor in (
            "quick-start",
            "where-you-type-what",
            "commands",
            "supported-ai-tools",
            "check-every-pull-request",
            "how-specone-fits-with-other-spec-tools",
            "versions",
        ):
            with self.subTest(anchor=anchor):
                self.assertIn(anchor, ids)


class HomePageAC06(unittest.TestCase):
    """DOCS-SITE-TIDY-AC06: what, install and first command on the home page."""

    def setUp(self) -> None:
        self.text = read(INDEX)

    def test_DOCS_SITE_TIDY_AC06_parts_in_order(self) -> None:
        # DOCS-SITE-TIDY-AC06: opening paragraph, Quick start link, the plugin line, the
        # other-agents sentence, one /specone:spec line, the Install and Commands links, the
        # "Choose a task" table with a link in every row, then the README link.
        body = self.text.split("\n", 1)[1] if self.text.startswith("#") else self.text
        paragraphs = [p for p in re.split(r"\n\s*\n", body) if p.strip()]
        # MINOR-CLEANUP-AC03: its one link is the red-and-green limit of the CLI's check.
        extra = [t for t in link_targets(paragraphs[0]) if t != "concepts.md#red-and-green-runs"]
        self.assertFalse(extra, "the opening paragraph has a link")
        rest = "\n\n".join(paragraphs[1:])
        self.assertEqual(next(t.strip() for t in link_targets(rest)), "quickstart.md")
        order = [
            "](quickstart.md",
            PLUGIN_LINE,
            "](install.md",
            "specone init --tools <name>",
            "/specone:spec ",
            "](install.md",
            "](commands.md",
            "## Choose a task",
            "https://github.com/visieai/specone#readme",
        ]
        self.assertEqual(in_order(self.text, order), [])
        tasks = body_rows(section(self.text, "Choose a task"))
        self.assertTrue(tasks, "the task table has no rows")
        for row in tasks:
            with self.subTest(row=row[0]):
                self.assertTrue(link_targets(row[-1]))
        self.assertEqual(self.text.count("/specone:spec "), 1)
        self.assertIn(PLUGIN_LINE, read(INSTALL))
        self.assertIn(PLUGIN_LINE, readme())
        readme_para = [p for p in paragraphs if "specone#readme" in p]
        self.assertEqual(len(readme_para), 1)
        self.assertIn("overview", readme_para[0].lower())
        self.assertNotIn("](install.md", readme_para[0])

    def test_DOCS_SITE_TIDY_AC06_no_list_no_edit_sentence(self) -> None:
        # DOCS-SITE-TIDY-AC06: no "On this site" list, no edit-in-a-pull-request sentence.
        self.assertNotIn("On this site", self.text)
        # Links go first: a menu name such as "Review pull requests" is not such a sentence.
        prose = re.sub(r"\[[^\]]*\]\([^)]*\)", "", self.text)
        self.assertNotIn("pull request", flat(prose).lower())
        self.assertLessEqual(len(non_empty(self.text)), 40)
        shared = set(headings(self.text)) & set(headings(readme()))
        self.assertEqual(shared, set())


class MenuAC07(unittest.TestCase):
    """DOCS-SITE-TIDY-AC07: Get started first, short labels, 5 top-level items."""

    def test_DOCS_SITE_TIDY_AC07_menu_is_the_nav_list(self) -> None:
        # DOCS-SITE-TIDY-AC07: labels and paths, in order; 5 top-level items.
        entries = nav_entries(read(MKDOCS))
        self.assertEqual(entries, NAV)
        self.assertEqual([title for title, _ in entries][:2], ["Home", "Get started"])
        self.assertEqual(len(entries), 5)

    def test_DOCS_SITE_TIDY_AC07_every_entry_labeled_and_a_file(self) -> None:
        # DOCS-SITE-TIDY-AC07: `- Label: path`; every relative path is a file under docs/.
        for _, kids in nav_entries(read(MKDOCS)):
            for label, path in kids:
                with self.subTest(path=path):
                    self.assertTrue(label, f"{path} has no label")
                    if not SCHEME.match(path):
                        self.assertTrue((DOCS / path).is_file())


class FeaturesAC08(unittest.TestCase):
    """DOCS-SITE-TIDY-AC08: built-in features, admonition and the edit link."""

    def setUp(self) -> None:
        self.text = read(MKDOCS)

    def test_DOCS_SITE_TIDY_AC08_theme_features(self) -> None:
        # DOCS-SITE-TIDY-AC08: the eight features are listed.
        features = [ln.strip().removeprefix("- ") for ln in block(self.text, "features", 2)]
        for feature in FEATURES:
            with self.subTest(feature=feature):
                self.assertIn(feature, features)

    def test_DOCS_SITE_TIDY_AC08_edit_uri_and_extensions(self) -> None:
        # DOCS-SITE-TIDY-AC08: edit_uri; only admonition added, no other pymdownx.
        self.assertRegex(self.text, r"(?m)^edit_uri: edit/main/docs/\s*$")
        top = [
            ln.strip().removeprefix("- ").rstrip(":")
            for ln in block(self.text, "markdown_extensions")
            if re.match(r"^  - ", ln)
        ]
        self.assertEqual(
            sorted(top),
            sorted(["toc", "tables", "pymdownx.highlight", "pymdownx.superfences", "admonition"]),
        )
        self.assertIn("name: mermaid", self.text)
        self.assertIn("pymdownx.superfences.fence_code_format", self.text)

    def test_DOCS_SITE_TIDY_AC08_plugins_fonts_hosts_and_pins(self) -> None:
        # DOCS-SITE-TIDY-AC08: search only, font false, no new host, same docs packages.
        self.assertEqual([ln.strip() for ln in block(self.text, "plugins")], ["- search"])
        self.assertRegex(self.text, r"(?m)^  font: false\b")
        hosts = set(re.findall(r"https?://([^/\s\"']+)", self.text))
        self.assertLessEqual(hosts, {"visieai.github.io", "github.com"})
        names = set(re.findall(r"(?m)^([a-z0-9][a-z0-9._-]*)==", read(DOCS / "requirements.txt")))
        mkdocs = {n for n in names if n.startswith("mkdocs")}
        self.assertEqual(
            mkdocs, {"mkdocs", "mkdocs-get-deps", "mkdocs-material", "mkdocs-material-extensions"}
        )


class AdmonitionsAC09(unittest.TestCase):
    """DOCS-SITE-TIDY-AC09: two existing callouts become admonitions."""

    def body(self, path: Path, kind: str, title: str) -> str:
        """The indented body right under `!!! kind "title"` (no blank line between)."""
        lines = read(path).splitlines()
        head = f'!!! {kind} "{title}"'
        self.assertIn(head, lines)
        i = lines.index(head)
        self.assertTrue(lines[i + 1].startswith("    ") and lines[i + 1].strip(), "blank line")
        body = []
        for line in lines[i + 1 :]:
            if not line.startswith("    "):
                break
            body.append(line)
        return flat("\n".join(body))

    def test_DOCS_SITE_TIDY_AC09_install_note(self) -> None:
        # DOCS-SITE-TIDY-AC09: the Only in Claude Code paragraph, same text.
        body = self.body(INSTALL, "note", "Only in Claude Code")
        # The paragraph's wording after "the native plugin," follows HOST-FILE-TOOLS
        # (merged into the same release); AC09 moves the text, it does not freeze it.
        self.assertTrue(body.startswith("the native plugin, the hook"))
        self.assertIn("instructions, not enforced", body)
        self.assertNotIn("**Only in Claude Code:**", read(INSTALL))

    def test_DOCS_SITE_TIDY_AC09_security_warning(self) -> None:
        # DOCS-SITE-TIDY-AC09: the What the hook does not stop paragraph, same text.
        body = self.body(SECURITY, "warning", "What the hook does not stop")
        self.assertTrue(body.startswith("it stops the forms agents normally type"))
        self.assertIn("It is not a sandbox.", body)
        self.assertIn("does not prove a human did", body)
        self.assertNotIn("\nWhat the hook does not stop:", read(SECURITY))

    def test_DOCS_SITE_TIDY_AC09_at_most_three_per_page(self) -> None:
        # DOCS-SITE-TIDY-AC09: no site page has more than 3 admonitions.
        for page in nav_pages():
            with self.subTest(page=page):
                self.assertLessEqual(len(ADMONITION.findall(read(DOCS / page))), 3)


class OutputTitlesAC10(unittest.TestCase):
    """DOCS-SITE-TIDY-AC10: Quick start output blocks are titled CLI output."""

    def test_DOCS_SITE_TIDY_AC10_titled_blocks_with_source_comment(self) -> None:
        # DOCS-SITE-TIDY-AC10: steps 2-5 open with the title; the source is a comment.
        text = read(QUICKSTART)
        self.assertNotIn("// CLI output, from", text)
        for title in (
            "2. Start a feature",
            "3. Answer and approve",
            "4. Let it build",
            "5. Check the result",
        ):
            with self.subTest(section=title):
                body = section(text, title)
                opens = re.findall(r"(?m)^```.*$", body)
                self.assertEqual(opens[0], '```text title="CLI output"')
                ref = re.search(r"<!-- source: (docs/examples/\S+) -->\s*\n```text title=", body)
                self.assertIsNotNone(ref)
                known = {ln.strip() for ln in read(REPO / ref.group(1)).splitlines()}  # type: ignore[union-attr]
                for line in fenced_blocks(body)[0]:
                    if line.strip():
                        self.assertIn(line.strip(), known)


class ToolsTableAC11(unittest.TestCase):
    """DOCS-SITE-TIDY-AC11: the Install tools table fits a phone."""

    def test_DOCS_SITE_TIDY_AC11_six_columns_and_owner_list(self) -> None:
        # DOCS-SITE-TIDY-AC11: 6 columns; one Owner steps line per tool, same words.
        tools = section(read(INSTALL), "Supported AI tools")
        rows = [r for r in table_rows(tools) if r.startswith("| Tool | `--tools`")]
        self.assertEqual(len(rows), 1)
        header = [c.strip() for c in rows[0].strip().strip("|").split("|")]
        self.assertEqual(header, TOOLS_HEADER)
        body_rows = table_rows(tools.split(rows[0], 1)[1].split("\n\n", 1)[0])[1:]
        names = [r.strip().strip("|").split("|")[0].strip() for r in body_rows]
        items = bullets(section(tools, "Owner steps and the guard hook", 3))
        for name in names:
            with self.subTest(tool=name):
                self.assertEqual(len([i for i in items if i.startswith(f"- **{name}:**")]), 1)
        joined = " ".join(items)
        for words in (
            "slash command or `!`, suggested; guarded",
            "paste the code span starting with `!`",
            "run the command in a terminal without `!`",
            "not guarded",
        ):
            self.assertIn(words, joined)


class StrictBuildAC12(unittest.TestCase):
    """DOCS-SITE-TIDY-AC12: links and anchors the strict build checks stay valid."""

    def test_DOCS_SITE_TIDY_AC12_site_links_and_readme_links(self) -> None:
        # DOCS-SITE-TIDY-AC12: every site page link and README link resolves.
        problems = [p for page in nav_pages() for p in link_problems(page)]
        self.assertEqual(problems, [])
        self.assertEqual(broken_links(REPO, ["README.md"]), [])


class ExampleAndHowAC13(unittest.TestCase):
    """DOCS-SITE-TIDY-AC13: a short example and How it works."""

    def test_DOCS_SITE_TIDY_AC13_example_is_one_block(self) -> None:
        # DOCS-SITE-TIDY-AC13: one text block, then the approval line, suggestions, link.
        whole = with_heading("Example: one feature, from idea to pull request")
        blocks = fenced_blocks(whole)
        self.assertEqual(len(blocks), 1)
        self.assertIn("```text", whole)
        code = "\n".join(blocks[0])
        for needle in (
            "/specone:spec ",
            "Recommended:",
            "> yes",
            "/specone:approve PWRESET",
            "red run",
            "green run",
            "review",
            "verify",
            "Push",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, code)
        after = flat(whole.split("```", 2)[2])
        self.assertEqual(
            in_order(
                after,
                [
                    "Only you should approve.",
                    "setup turns on prompt suggestions in Claude Code",
                    "docs/quickstart.md",
                ],
            ),
            [],
        )
        self.assertNotIn("specs/features/pwreset", whole)
        self.assertNotIn("```markdown", whole)
        self.assertNotIn("review Action", whole)
        self.assertLessEqual(len(whole.split()), 170)

    def test_DOCS_SITE_TIDY_AC13_how_it_works_is_one_paragraph(self) -> None:
        # DOCS-SITE-TIDY-AC13: no table or code block; one short paragraph, then Secrets.
        body = part("How it works")
        self.assertEqual(table_rows(body), [])
        self.assertEqual(fenced_blocks(body), [])
        paragraphs = [p for p in re.split(r"\n\s*\n", body) if p.strip()]
        self.assertEqual(len(paragraphs), 2)
        first = paragraphs[0]
        self.assertLessEqual(len(first.split()), 50)
        self.assertRegex(flat(first), r"(?i)frozen")
        self.assertRegex(flat(first), r"(?i)failing, then passing")
        self.assertIn("docs/guide.md#the-idea", bases(first))
        self.assertIn("docs/concepts.md", bases(first))
        self.assertTrue(paragraphs[1].startswith("**Secrets stay out:**"))

    def test_DOCS_SITE_TIDY_AC13_cut_facts_have_homes(self) -> None:
        # DOCS-SITE-TIDY-AC13: quickstart files, guide stages and Tab, AC format, concepts.
        check = flat(section(read(QUICKSTART), "5. Check the result"))
        for name in (
            "`spec.md`",
            "`design.md`",
            "full lane only",
            "`state.json`",
            "`review.sarif`",
            "`changes/`",
            "`pr.md`",
        ):
            self.assertIn(name, check)
        self.assertNotIn("three files", check)
        guide = read(GUIDE)
        self.assertIn("```mermaid", section(guide, "The idea"))
        self.assertIn("Tab", section(guide, "What you do"))
        self.assertRegex(
            flat(section(guide, "What the agent does")),
            r"(?i)each step runs in a fresh agent until it needs your decision",
        )
        self.assertIn("acceptance-criteria", anchors(DOCS / "spec-format.md"))
        self.assertTrue((REPO / "review" / "README.md").is_file())
        concepts = read(CONCEPTS)
        self.assertIn(HUMAN_ONLY, bases(section(concepts, "Approval")))
        self.assertRegex(
            flat(section(concepts, "Red and green runs")),
            r"(?i)the review and you judge whether a test really checks its AC",
        )


class OtherSectionsAC14(unittest.TestCase):
    """DOCS-SITE-TIDY-AC14: the other README sections and one link list."""

    def test_DOCS_SITE_TIDY_AC14_requirements(self) -> None:
        # DOCS-SITE-TIDY-AC14: at most 4 bullets; no gh line, no network line.
        body = part("Requirements")
        self.assertLessEqual(len(bullets(body)), 4)
        self.assertIn("No other Python packages", flat(body))
        self.assertNotIn("`gh`", body)
        self.assertNotIn("network", body.lower())
        self.assertIn("`gh`", section(read(INSTALL), "Network use"))

    def test_DOCS_SITE_TIDY_AC14_how_specone_fits(self) -> None:
        # DOCS-SITE-TIDY-AC14: at most 6 lines; layout and format sentences moved.
        body = part("How specone fits with other spec tools")
        self.assertLessEqual(len(non_empty(body)), 6)
        links = {t.split("#")[0] for t in bases(body)}
        self.assertIn("docs/comparison.md", links)
        self.assertIn("docs/install.md", links)
        self.assertNotIn("specs/features/<id-lower>", body)
        self.assertNotIn("industry standard", body)
        self.assertIn("| Spec files |", read(DOCS / "comparison.md"))
        self.assertIn("no standards body", read(DOCS / "spec-format.md"))
        self.assertRegex(
            flat(section(read(CONCEPTS), "Approval")), r"(?i)frozen by (that |its )?hash"
        )

    def test_DOCS_SITE_TIDY_AC14_check_every_pull_request(self) -> None:
        # DOCS-SITE-TIDY-AC14: three bullets with their links; the validate line is in install.md.
        items = bullets(part("Check every pull request"))
        self.assertEqual(len(items), 3)
        ci, review, weekly = items
        self.assertIn("**In CI:**", ci)
        self.assertIn("`specone init --pr-check`", ci)
        self.assertIn("(docs/install.md#ci)", ci)
        self.assertIn("(docs/install.md#pull-request-check)", ci)
        self.assertIn("**Free review:**", review)
        self.assertIn("(review/README.md)", review)
        self.assertIn("**Weekly:**", weekly)
        self.assertIn("(docs/install.md#weekly-dependency-check)", weekly)
        self.assertNotIn("--require-tests --from-state implementing", readme())
        self.assertIn("--require-tests --from-state implementing", section(read(INSTALL), "CI"))

    def test_DOCS_SITE_TIDY_AC14_learn_more_last(self) -> None:
        # DOCS-SITE-TIDY-AC14: no team/support/contributing/license heading; Learn more last.
        found = headings(readme())
        for gone in ("In a team", "Support", "Contributing", "License"):
            self.assertNotIn(gone, found)
        self.assertEqual(found[-1], "Learn more")
        links = bases(part("Learn more"))
        for link in (
            SITE,
            "docs/guide.md",
            TEAM,
            "docs/troubleshooting.md",
            "docs/README.md",
            "CHANGELOG.md",
            "https://github.com/visieai/specone/issues",
            "SECURITY.md",
            "CONTRIBUTING.md",
            "LICENSE",
        ):
            with self.subTest(link=link):
                self.assertIn(link, links)
        self.assertIn("MIT", part("Learn more"))
        team = flat(
            section(read(GUIDE), "In a team: someone else approves the spec, engineers build")
        )
        self.assertIn('`[reviewers] spec = "self"`', team)


if __name__ == "__main__":
    unittest.main()
