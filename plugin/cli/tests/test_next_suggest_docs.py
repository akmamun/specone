"""Tests for NEXT-SUGGEST-AC07: troubleshooting names why a prompt suggestion is missing.

Docs are read as plain text and checked for meaning, not layout: the section
is found by heading, whitespace, backticks and emphasis are normalized, and
key phrases are matched case-insensitively.
"""

from __future__ import annotations

import re
import unittest

from tests.test_docs_site import DOCS, REPO, link_problems, read
from tests.test_docs_site_more import section
from tests.test_smoke_docs import link_targets

TITLE = "Prompt suggestion missing"
ANCHOR = "prompt-suggestion-missing"
VARIABLE = "CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION"
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
NEGATION = re.compile(r"\b(never|not|don't|do not|no)\b", re.IGNORECASE)


def flat_keep(text: str) -> str:
    """Lowercases the text, drops backticks and `*` only, and joins whitespace."""
    return re.sub(r"\s+", " ", text.replace("`", "").replace("*", "")).lower()


def project_settings_problems(name: str, text: str) -> list[str]:
    """Lists places in a doc that put the variable into project settings.

    A fenced block holding the variable with an `"env"` key, or a paragraph
    that names `.claude/settings.json` and the variable with no negation.
    """
    problems: list[str] = []
    block: list[str] | None = None
    para: list[str] = []
    for line in [*text.splitlines(), ""]:
        if FENCE.match(line):
            if block is None:
                block = []
            else:
                body = "\n".join(block)
                if VARIABLE in body and re.search(r"[\"']env[\"']\s*:", body):
                    problems.append(f"{name}: fenced block sets {VARIABLE} under env")
                block = None
            continue
        if block is not None:
            block.append(line)
            continue
        if line.strip():
            para.append(line)
            continue
        joined = " ".join(para)
        if VARIABLE in joined and "settings.json" in joined and not NEGATION.search(joined):
            problems.append(f"{name}: paragraph puts {VARIABLE} in settings.json")
        para = []
    return problems


def all_docs() -> list[tuple[str, str]]:
    """Every Markdown file under docs/ and the README, as (name, text)."""
    files = [*sorted(DOCS.rglob("*.md")), REPO / "README.md"]
    return [(p.relative_to(REPO).as_posix(), read(p)) for p in files]


class TroubleshootingSectionTest(unittest.TestCase):
    """NEXT-SUGGEST-AC07: the "Prompt suggestion missing" section names each cause."""

    def body(self) -> str:
        try:
            raw = section(read(DOCS / "troubleshooting.md"), TITLE)
        except AssertionError:
            self.fail(f'docs/troubleshooting.md has no "## {TITLE}" section')
        return flat_keep(raw)

    def assert_says(self, body: str, *phrases: str) -> None:
        for phrase in phrases:
            self.assertIn(phrase.lower(), body, f"{TITLE} section does not say {phrase!r}")

    def test_NEXT_SUGGEST_AC07_config_setting(self) -> None:
        # NEXT-SUGGEST-AC07: check Prompt suggestions in /config.
        self.assert_says(self.body(), "prompt suggestions", "/config")

    def test_NEXT_SUGGEST_AC07_no_feature_flag_sessions(self) -> None:
        # NEXT-SUGGEST-AC07: no-flag sessions, off by default, the variable in your shell.
        body = self.body()
        self.assert_says(
            body,
            "bedrock",
            "agent platform",
            "foundry",
            "gateway",
            "disable_telemetry",
            "do_not_track",
            "off by default",
            f"{VARIABLE.lower()}=true",
            "shell",
        )

    def test_NEXT_SUGGEST_AC07_skipped_cases(self) -> None:
        # NEXT-SUGGEST-AC07: first session after install/upgrade, and Claude Code's skips.
        body = self.body()
        self.assert_says(body, "first session", "upgrade", "plan mode", "error", "cache")
        self.assertRegex(body, r"\bcold\b", "cold prompt cache not named")
        self.assertRegex(body, r"teammate", "agent-team teammates not named")

    def test_NEXT_SUGGEST_AC07_notice_hosts_and_next_line(self) -> None:
        # NEXT-SUGGEST-AC07: the fewer-suggestions notice, VS Code/Desktop, Next: still works.
        body = self.body()
        self.assert_says(body, "showing fewer prompt suggestions", "vs code", "desktop", "next:")

    def test_NEXT_SUGGEST_AC07_section_warns_off_project_settings(self) -> None:
        # NEXT-SUGGEST-AC07: never write the variable into a project's .claude/settings.json.
        try:
            raw = section(read(DOCS / "troubleshooting.md"), TITLE)
        except AssertionError:
            self.fail(f'docs/troubleshooting.md has no "## {TITLE}" section')
        self.assertEqual(project_settings_problems("docs/troubleshooting.md", raw), [])


class SectionLinksTest(unittest.TestCase):
    """NEXT-SUGGEST-AC07: guide.md and install.md link the section's anchor."""

    def test_NEXT_SUGGEST_AC07_guide_and_install_link_section(self) -> None:
        # NEXT-SUGGEST-AC07: one link per page to troubleshooting.md#prompt-suggestion-missing.
        for page in ("guide.md", "install.md"):
            targets = [t.strip() for t in link_targets(read(DOCS / page))]
            hits = [t for t in targets if t.endswith(f"troubleshooting.md#{ANCHOR}")]
            self.assertTrue(hits, f"docs/{page} has no link to troubleshooting.md#{ANCHOR}")
            bad = [p for p in link_problems(page) if ANCHOR in p]
            self.assertEqual(bad, [], f"docs/{page} link to the section is broken")


class NoProjectSettingsTest(unittest.TestCase):
    """NEXT-SUGGEST-AC07: no doc puts the variable in project settings."""

    def test_NEXT_SUGGEST_AC07_no_doc_sets_variable_in_settings(self) -> None:
        # NEXT-SUGGEST-AC07: no docs/ page or README sets the variable in settings.json.
        problems = [p for name, text in all_docs() for p in project_settings_problems(name, text)]
        self.assertEqual(problems, [])

    def test_NEXT_SUGGEST_AC07_check_catches_bad_examples(self) -> None:
        # NEXT-SUGGEST-AC07: the negative check catches a fenced env block and plain advice.
        fenced = f'```json\n{{"env": {{"{VARIABLE}": "true"}}}}\n```\n'
        prose = f"Add {VARIABLE}=true to .claude/settings.json.\n"
        warned = f"Never put {VARIABLE} in .claude/settings.json.\n"
        self.assertEqual(len(project_settings_problems("x.md", fenced)), 1)
        self.assertEqual(len(project_settings_problems("x.md", prose)), 1)
        self.assertEqual(project_settings_problems("x.md", warned), [])


class ReopenFixTest(unittest.TestCase):
    """NEXT-SUGGEST fix (2026-12-25): mod causes, the 2.1.287 minimum, done skill wording."""

    def test_NEXT_SUGGEST_AC07_section_names_mod_causes(self) -> None:
        # NEXT-SUGGEST-AC07: an old Claude Code (no mods) and the managed settings that block it.
        body = flat_keep(section(read(DOCS / "troubleshooting.md"), TITLE))
        for phrase in ("2.1.287", "allowmanagedmodsonly", "disableallhooks"):
            self.assertIn(phrase, body, f"{TITLE} section does not name {phrase!r}")

    def test_NEXT_SUGGEST_AC07_install_and_readme_name_mod_minimum(self) -> None:
        # NEXT-SUGGEST-AC07: docs/install.md and the README name the mod's 2.1.287 minimum.
        for page in (DOCS / "install.md", REPO / "README.md"):
            self.assertIn("2.1.287", read(page), f"{page.name} does not name 2.1.287")

    def test_NEXT_SUGGEST_AC01_done_skill_names_agent_file_to_follow(self) -> None:
        # NEXT-SUGGEST-AC01: the done skill (both copies) names the agent file to follow.
        skills = REPO / "plugin" / "cli" / "src" / "specone" / "templates" / "skills"
        for path in (
            REPO / "plugin" / "skills" / "done" / "SKILL.md",
            skills / "specone-done" / "SKILL.md",
        ):
            body = flat_keep(section(read(path), "Without subagents or hooks"))
            self.assertIn("follow the knowledge-curator agent (", body, str(path))
            self.assertIn("knowledge.md", body, str(path))

    def test_NEXT_SUGGEST_AC01_done_trim_keeps_empty_fill_message(self) -> None:
        # NEXT-SUGGEST-AC01: trimming the done skill (Constraints) drops no instruction:
        # an empty `fill.added` still prints "no new files" (both copies).
        skills = REPO / "plugin" / "cli" / "src" / "specone" / "templates" / "skills"
        for path in (
            REPO / "plugin" / "skills" / "done" / "SKILL.md",
            skills / "specone-done" / "SKILL.md",
        ):
            body = flat_keep(read(path))
            self.assertIn('fill.added list (or "no new files")', body, str(path))


if __name__ == "__main__":
    unittest.main()
