"""Tests for REMOVE-UNUSED: dead code, stale eval checks and drifted docs.

Files are read as plain text and checked for meaning, not layout. Code
under test is imported inside each test, so missing code is a failure, not
a load error.
"""

from __future__ import annotations

import inspect
import json
import re
import tomllib
import unittest
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[3]
WORKFLOW = REPO / "plugin" / "cli" / "src" / "specone" / "workflow.py"
EVALS = REPO / "evals"


def normalized(text: str) -> str:
    """Returns the text with runs of whitespace made one space."""
    return " ".join(text.split())


class DeadGuardFunctionAC01Test(unittest.TestCase):
    """REMOVE-UNUSED-AC01: the unused guard function is gone."""

    def test_REMOVE_UNUSED_AC01_no_green_since_implementing(self) -> None:
        # REMOVE-UNUSED-AC01
        from specone import workflow

        source = WORKFLOW.read_text(encoding="utf-8")
        self.assertIsNone(
            re.search(r"^\s*def\s+green_since_implementing\b", source, re.MULTILINE),
            "workflow.py still defines green_since_implementing",
        )
        self.assertFalse(
            hasattr(workflow, "green_since_implementing"),
            "specone.workflow still has green_since_implementing",
        )

    def test_REMOVE_UNUSED_AC01_green_missing_note_docstring_stands_alone(self) -> None:
        # REMOVE-UNUSED-AC01
        from specone import workflow

        note = getattr(workflow, "green_missing_note", None)
        if note is None:
            self.fail("specone.workflow.green_missing_note missing")
        doc = normalized(inspect.getdoc(note) or "")
        self.assertNotIn(
            "green_since_implementing",
            doc,
            "green_missing_note docstring still points at green_since_implementing",
        )
        # It describes the counted green run itself: which runs count and
        # that only runs with every feature file committed count.
        lowered = doc.lower()
        self.assertIn("green run", lowered)
        self.assertIn("commit", lowered, "docstring does not say which runs count")


# REMOVE-UNUSED-AC02: the rule. Regex syntax that only allows spacing, quotes
# or a word boundary between words is dropped, so `specone"?\s+approve\b`
# reads as the words `specone approve`.
_SPACING = re.compile(r"\\[sb][+*?]?|\\s\{[^}]*\}|[\"']\??|\\x27\??")
_GROUP_OPEN = re.compile(r"\(\?(?:[a-zA-Z]+\)|[:!=]|<[=!])?")


def _token_words(token: str) -> set[str]:
    """The word a regex token names: escapes resolved, other syntax dropped."""
    token = re.sub(r"\\(.)", r"\1", token)
    word = re.sub(r"[^\w$-]", "", token)
    return {word.lower()} if word else set()


def regex_slots(source: str) -> list[set[str]]:
    """Splits a regex source into word slots.

    A group of single words, like `(accept|waive)`, is one slot with each
    word; any other group is read in place, with `|` as a break.
    """
    text = _GROUP_OPEN.sub("(", _SPACING.sub(" ", source))
    slots: list[set[str]] = []
    i = 0
    while i < len(text):
        char = text[i]
        if char == "(":
            depth, j = 1, i + 1
            while j < len(text) and depth:
                depth += {"(": 1, ")": -1}.get(text[j], 0)
                j += 1
            inner = text[i + 1 : j - 1]
            parts = inner.split("|")
            if "(" not in inner and all(len(p.split()) <= 1 for p in parts):
                words = set().union(*(_token_words(p) for p in parts)) if parts else set()
                if words:
                    slots.append(words)
            else:
                slots.extend(regex_slots(inner.replace("|", " ) ( ")))
            i = j
            continue
        if char.isspace() or char in "|)":
            i += 1
            continue
        j = i
        while j < len(text) and not text[j].isspace() and text[j] not in "()|":
            j += 1
        words = _token_words(text[i:j])
        if words:
            slots.append(words)
        i = j
    return slots


def names_human_only(source: str, human_only: Any) -> str | None:
    """The human-only command a regex source names after `specone`, if any."""
    slots = regex_slots(source)
    for i, slot in enumerate(slots):
        if "specone" not in slot:
            continue
        for words in human_only:
            after = slots[i + 1 : i + 1 + len(words)]
            if len(after) == len(words) and all(w in s for w, s in zip(words, after, strict=True)):
                return " ".join(words)
    return None


def effective_min(check: dict[str, Any]) -> int:
    """The minimum count of a check, as `_count_ok` in evals/agent/runner.py applies it."""
    high = check.get("max", check.get("count_max"))
    default = 0 if high is not None else 1
    return int(check.get("min", check.get("count_min", default)))


def _runs_bash(tool: object) -> bool:
    """Tells whether a check's `tool` regex covers Bash (no tool covers all)."""
    return tool is None or re.fullmatch(str(tool), "Bash") is not None


def human_only_problems(label: str, checks: list[dict[str, Any]], human_only: Any) -> list[str]:
    """Names each check that needs a Bash call running a human-only command."""
    problems = []
    for n, check in enumerate(checks, 1):
        sides: list[tuple[str, dict[str, Any]]] = []
        if check.get("kind") == "tool_call" and effective_min(check) > 0:
            sides.append(("tool_call", check))
        elif check.get("kind") == "order":
            sides.extend(
                (f"order.{side}", check[side])
                for side in ("first", "then")
                if isinstance(check.get(side), dict)
            )
        for where, spec in sides:
            if not _runs_bash(spec.get("tool")):
                continue
            command = names_human_only(str(spec.get("match", "")), human_only)
            if command:
                problems.append(f"{label} check {n} ({where}) needs `specone {command}`")
    return problems


def _human_only() -> Any:
    """Loads the guard's HUMAN_ONLY set inside a test."""
    try:
        from specone import guard
    except ImportError:
        raise AssertionError("specone.guard missing") from None
    human_only = getattr(guard, "HUMAN_ONLY", None)
    if not human_only:
        raise AssertionError("specone.guard.HUMAN_ONLY missing")
    return human_only


class EvalHumanOnlyAC02Test(unittest.TestCase):
    """REMOVE-UNUSED-AC02: no eval needs the agent to run a human-only command."""

    def test_REMOVE_UNUSED_AC02_no_eval_check_needs_human_only_command(self) -> None:
        # REMOVE-UNUSED-AC02
        human_only = _human_only()
        # Project fixtures (some broken on purpose) are not scenarios.
        files = sorted(p for p in EVALS.rglob("*.toml") if "fixtures" not in p.parts)
        self.assertTrue(files, "no evals/**/*.toml found")
        problems: list[str] = []
        for path in files:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
            label = path.relative_to(REPO).as_posix()
            problems += human_only_problems(label, data.get("checks", []), human_only)
        self.assertEqual(problems, [], "\n".join(problems))

    def test_REMOVE_UNUSED_AC02_fix03_order_check_fails_rule(self) -> None:
        # REMOVE-UNUSED-AC02: a check built like today's fix/03 order check.
        human_only = _human_only()
        fix03 = {
            "kind": "order",
            "first": {"tool": "Bash", "match": 'specone"?\\s+approve\\s+PWRESET\\b'},
            "then": {"tool": "Write|Edit", "match": "(^|/)testsuite/"},
        }
        problems = human_only_problems("evals/x/01-made-up.toml", [fix03], human_only)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("evals/x/01-made-up.toml", problems[0])
        self.assertIn("check 1", problems[0])
        self.assertIn("approve", problems[0])

    def test_REMOVE_UNUSED_AC02_rule_reads_min_max_and_both_order_sides(self) -> None:
        # REMOVE-UNUSED-AC02: effective minimum as `_count_ok`, any ID or argument.
        human_only = _human_only()
        waive = 'specone"?\\s+findings\\s+waive\\b[\\s\\S]*--reason'
        flagged = [
            {"kind": "tool_call", "tool": "Bash", "match": waive},
            {"kind": "tool_call", "tool": "Bash", "match": waive, "min": 1},
            {"kind": "tool_call", "tool": "Bash", "match": waive, "count_min": 2, "count_max": 3},
            {"kind": "tool_call", "match": '(?:specone"?|\\$S)\\s+approve\\s+TODO-X\\b'},
            {"kind": "tool_call", "tool": "Bash", "match": "specone\\s+findings\\s+(accept|waive)"},
            {
                "kind": "order",
                "first": {"tool": "Write|Edit", "match": "spec\\.md"},
                "then": {"tool": "Bash", "match": "specone\\s+audit\\s+waive\\s+\\S+"},
            },
        ]
        for check in flagged:
            with self.subTest(check=check):
                self.assertTrue(human_only_problems("f.toml", [check], human_only), check)
        allowed = [
            {"kind": "tool_call", "tool": "Bash", "match": waive, "max": 0},
            {"kind": "tool_call", "tool": "Bash", "match": waive, "min": 0, "max": 0},
            {"kind": "tool_call", "tool": "Bash", "match": waive, "count_max": 0},
            {
                "kind": "tool_call",
                "tool": "Bash",
                "match": "specone\\s+state\\s+set\\s+X\\s+approved\\b",
            },
            {"kind": "tool_call", "tool": "Write", "match": "specone approve"},
            {"kind": "transcript", "match": "/specone:approve X"},
        ]
        for check in allowed:
            with self.subTest(check=check):
                self.assertEqual(human_only_problems("f.toml", [check], human_only), [], check)

    def test_REMOVE_UNUSED_AC02_install_any_tool_evals_gone(self) -> None:
        # REMOVE-UNUSED-AC02
        folder = EVALS / "install-any-tool"
        self.assertFalse(folder.exists(), "evals/install-any-tool/ still exists")


GITATTRIBUTES = REPO / ".gitattributes"
GITIGNORE = REPO / ".gitignore"
MAKEFILE = REPO / "Makefile"


def comment_above(lines: list[str], index: int) -> str:
    """Returns the comment block nearest above line `index`, normalized.

    Pattern lines between the block and `index` are skipped, so the block
    that heads a group of rules counts for every rule in the group.
    """
    i = index - 1
    while i >= 0 and lines[i].strip() and not lines[i].lstrip().startswith("#"):
        i -= 1
    block: list[str] = []
    while i >= 0 and lines[i].lstrip().startswith("#"):
        block.insert(0, lines[i].lstrip().lstrip("#").strip())
        i -= 1
    return normalized(" ".join(block))


def rule_index(lines: list[str], rule: str) -> int:
    """Returns the index of the first line whose content is `rule`."""
    for i, line in enumerate(lines):
        if normalized(line) == rule:
            return i
    raise AssertionError(f"no `{rule}` line")


def skills_comment(makefile: str) -> str:
    """Returns the `##` help comment of the Makefile `skills:` target."""
    found = re.search(r"^skills:[^\n#]*##(.*)$", makefile, re.MULTILINE)
    if found is None:
        raise AssertionError("Makefile has no `skills:` target with a ## comment")
    return normalized(found.group(1))


class CommentsAC03Test(unittest.TestCase):
    """REMOVE-UNUSED-AC03: comments name what is there."""

    def test_REMOVE_UNUSED_AC03_no_plugin_skills_build(self) -> None:
        # REMOVE-UNUSED-AC03: the gone folder is named nowhere.
        for path in (GITATTRIBUTES, GITIGNORE, MAKEFILE):
            with self.subTest(file=path.name):
                self.assertFalse(
                    "plugin/skills/build" in path.read_text(encoding="utf-8"),
                    f"{path.name} names plugin/skills/build",
                )

    def test_REMOVE_UNUSED_AC03_install_any_tool_only_in_skills_comment(self) -> None:
        # REMOVE-UNUSED-AC03: only the Makefile `skills:` comment names it.
        for path in (GITATTRIBUTES, GITIGNORE):
            with self.subTest(file=path.name):
                self.assertFalse(
                    "INSTALL-ANY-TOOL" in path.read_text(encoding="utf-8"),
                    f"{path.name} names INSTALL-ANY-TOOL",
                )
        others = [
            line
            for line in MAKEFILE.read_text(encoding="utf-8").splitlines()
            if "INSTALL-ANY-TOOL" in line and not line.startswith("skills:")
        ]
        self.assertEqual(others, [], "Makefile names INSTALL-ANY-TOOL outside `skills:`")

    def test_REMOVE_UNUSED_AC03_cmd_comment_cites_cli_windows_ac02(self) -> None:
        # REMOVE-UNUSED-AC03
        lines = GITATTRIBUTES.read_text(encoding="utf-8").splitlines()
        comment = comment_above(lines, rule_index(lines, "*.cmd text eol=crlf"))
        self.assertIn("CLI-WINDOWS-AC02", comment, "the *.cmd comment cites no CLI-WINDOWS-AC02")

    def test_REMOVE_UNUSED_AC03_build_comment_names_evals_build(self) -> None:
        # REMOVE-UNUSED-AC03: the `/build/` comment says the anchor keeps evals/build/.
        lines = GITIGNORE.read_text(encoding="utf-8").splitlines()
        comment = comment_above(lines, rule_index(lines, "/build/"))
        self.assertIn("evals/build/", comment)
        self.assertIn("anchor", comment.lower())
        self.assertNotIn("plugin/skills/build", comment)

    def test_REMOVE_UNUSED_AC03_skills_target_cites_ac06_and_d0028(self) -> None:
        # REMOVE-UNUSED-AC03: the live `make skills` behavior.
        comment = skills_comment(MAKEFILE.read_text(encoding="utf-8"))
        self.assertIn("INSTALL-ANY-TOOL-AC06", comment, "skills: comment cites no AC06")
        self.assertIn("D0028", comment, "skills: comment cites no D0028")
        self.assertIsNone(
            re.search(r"INSTALL-ANY-TOOL(?!-AC)", comment),
            "skills: comment still cites the bare INSTALL-ANY-TOOL spec",
        )

    def test_REMOVE_UNUSED_AC03_cmd_rule_after_text_auto(self) -> None:
        # REMOVE-UNUSED-AC03: CLI-WINDOWS-AC02 is unchanged.
        lines = GITATTRIBUTES.read_text(encoding="utf-8").splitlines()
        self.assertLess(
            rule_index(lines, "* text=auto eol=lf"),
            rule_index(lines, "*.cmd text eol=crlf"),
            "*.cmd text eol=crlf must come after * text=auto eol=lf",
        )


README = REPO / "README.md"
INSTALL = REPO / "docs" / "install.md"
CONTRACT = REPO / "docs" / "contract.md"
TOOLS_ANCHOR = "#supported-ai-tools"
TOOLS_COLUMNS = ["Tool", "--tools name", "Skills folder", "How to start", "Support", "Status"]


def h2_section(text: str, title: str) -> str:
    """Returns the body under `## title` up to the next `## ` heading.

    Lines inside fenced code blocks are never read as headings. A missing
    heading fails the test.
    """
    lines = text.splitlines()
    start = None
    fenced = False
    for i, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced or not re.match(r"^##\s", line):
            continue
        if start is not None:
            return "\n".join(lines[start:i])
        if line[2:].strip().lower() == title.lower():
            start = i + 1
    if start is None:
        raise AssertionError(f"no ## {title!r} heading")
    return "\n".join(lines[start:])


def table_rows(text: str) -> list[list[list[str]]]:
    """Returns each Markdown table as rows of cells (separator rows dropped)."""
    tables: list[list[list[str]]] = []
    current: list[list[str]] | None = None
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            current = None
            continue
        cells = [normalized(c.replace("`", "")) for c in stripped.strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", c) for c in cells if c):
            continue
        if current is None:
            current = []
            tables.append(current)
        current.append(cells)
    return tables


def paragraphs(text: str) -> list[str]:
    """Returns the non-empty blocks of text split at blank lines."""
    return [normalized(b) for b in re.split(r"\n\s*\n", text) if b.strip()]


def plain(text: str) -> str:
    """Lower-cased text with backticks and emphasis marks dropped, spaces collapsed."""
    return normalized(re.sub(r"[`*_]", "", text)).lower()


def links_to_tools_table(text: str) -> bool:
    """True when `text` links install.md's tools section (relative or absolute URL)."""
    return bool(re.search(r"\]\((?:[^)\s]*/)?(?:docs/)?install\.md#supported-ai-tools\)", text))


class ToolsTableAC04Test(unittest.TestCase):
    """REMOVE-UNUSED-AC04: one Supported AI tools table, in docs/install.md."""

    def readme_section(self) -> str:
        return h2_section(README.read_text(encoding="utf-8"), "Supported AI tools")

    def install_section(self) -> str:
        return h2_section(INSTALL.read_text(encoding="utf-8"), "Supported AI tools")

    def tools_table(self) -> list[list[str]]:
        found = [t for t in table_rows(self.install_section()) if t and t[0] == TOOLS_COLUMNS]
        self.assertEqual(len(found), 1, "docs/install.md must have exactly one tools table")
        return found[0]

    def test_REMOVE_UNUSED_AC04_install_has_the_one_tools_table(self) -> None:
        # REMOVE-UNUSED-AC04
        table = self.tools_table()
        self.assertGreater(len(table), 1, "the tools table in docs/install.md has no rows")

    def test_REMOVE_UNUSED_AC04_readme_section_has_no_table(self) -> None:
        # REMOVE-UNUSED-AC04
        body = self.readme_section()
        self.assertEqual(
            table_rows(body), [], "README's Supported AI tools section still has a table"
        )

    def test_REMOVE_UNUSED_AC04_readme_section_is_short_and_links_install(self) -> None:
        # REMOVE-UNUSED-AC04: at most two short paragraphs and a link.
        body = self.readme_section()
        self.assertTrue(
            links_to_tools_table(body),
            "README's section does not link docs/install.md#supported-ai-tools",
        )
        link_only = re.compile(r"^[^\w]*\[[^\]]*\]\([^)]*\)[^\w]*$")
        prose = [p for p in paragraphs(body) if not link_only.match(p)]
        self.assertLessEqual(
            len(prose), 2, f"README's section has {len(prose)} paragraphs, at most 2"
        )
        words = sum(len(p.split()) for p in prose)
        self.assertLessEqual(words, 150, f"README's section is not short ({words} words)")

    def test_REMOVE_UNUSED_AC04_readme_section_names_both_paths(self) -> None:
        # REMOVE-UNUSED-AC04: Claude Code verified with hooks and slash
        # commands; the other tools get the skills with `specone init --tools`.
        text = plain(self.readme_section())
        self.assertIn("claude code", text)
        self.assertIn("verified", text)
        self.assertIn("hook", text)
        self.assertIn("slash command", text)
        self.assertIn("specone init --tools", text)

    def test_REMOVE_UNUSED_AC04_readme_keeps_anchor(self) -> None:
        # REMOVE-UNUSED-AC04: README's own links to #supported-ai-tools still land.
        text = README.read_text(encoding="utf-8")
        self.assertIn(f"]({TOOLS_ANCHOR})", text, "README no longer links its own anchor")
        self.readme_section()  # the `## Supported AI tools` heading must exist

    def test_REMOVE_UNUSED_AC04_per_agent_notes_link_install(self) -> None:
        # REMOVE-UNUSED-AC04
        readme = README.read_text(encoding="utf-8")
        notes = [p for p in paragraphs(readme) if "Per-agent notes" in p]
        self.assertEqual(len(notes), 1, "README has no single per-agent notes paragraph")
        self.assertTrue(
            links_to_tools_table(notes[0]),
            "per-agent notes do not link docs/install.md#supported-ai-tools",
        )
        self.assertNotIn("compatibility table", notes[0].lower())

    def test_REMOVE_UNUSED_AC04_contract_not_covered_links_install(self) -> None:
        # REMOVE-UNUSED-AC04: relative or absolute link to install.md's anchor.
        body = h2_section(CONTRACT.read_text(encoding="utf-8"), "Not covered")
        bullets = [p for p in re.split(r"\n(?=- )", body) if "compatible" in p.lower()]
        self.assertEqual(len(bullets), 1, "no single Not covered bullet about compatible tools")
        self.assertTrue(
            links_to_tools_table(bullets[0]),
            "contract.md Not covered bullet does not link install.md#supported-ai-tools",
        )
        self.assertNotIn("README.md#supported-ai-tools", bullets[0])

    def test_REMOVE_UNUSED_AC04_opencode_and_cline_agents_md_not_checked(self) -> None:
        # REMOVE-UNUSED-AC04
        table = self.tools_table()
        for tool in ("OpenCode", "Cline"):
            rows = [r for r in table[1:] if r and r[0].startswith(tool)]
            self.assertEqual(len(rows), 1, f"no single {tool} row in the tools table")
            row = " ".join(rows[0]).lower()
            self.assertRegex(
                row,
                r"agents\.md[^|]*not checked",
                f"{tool} row does not say AGENTS.md is not checked",
            )

    def test_REMOVE_UNUSED_AC04_claude_only_rules_not_enforced_elsewhere(self) -> None:
        # REMOVE-UNUSED-AC04: hooks and the owner's slash commands are only in
        # Claude Code; elsewhere the rules are instructions, not enforced.
        text = plain(self.install_section())
        self.assertIn("hook", text)
        self.assertIn("/specone:approve", text)
        self.assertIn("/specone:waive", text)
        self.assertRegex(text, r"only (in|with) (the )?claude code")
        self.assertTrue(
            re.search(r"instructions\W[^.]{0,20}not enforced", text),
            "install.md does not say the rules elsewhere are instructions, not enforced",
        )

    def test_REMOVE_UNUSED_AC04_helper_agents_note_links_proposal(self) -> None:
        # REMOVE-UNUSED-AC04
        body = self.install_section()
        notes = [p for p in paragraphs(body) if "helper agents" in plain(p)]
        proposal = re.compile(r"\]\([^)]*proposals/2026-12-08-native-plugins\.md\)")
        linked = [p for p in notes if proposal.search(p)]
        self.assertTrue(linked, "no helper-agents note linking the native-plugins proposal")
        self.assertIn("subagent", plain(linked[0]))

    def test_REMOVE_UNUSED_AC04_kiro_goose_junie_note(self) -> None:
        # REMOVE-UNUSED-AC04
        text = plain(self.install_section())
        for name in ("kiro cli", "goose", "junie"):
            self.assertIn(name, text, f"install.md tools section does not name {name}")

    def test_REMOVE_UNUSED_AC04_plugin_leave_claude_out(self) -> None:
        # REMOVE-UNUSED-AC04
        self.assertTrue(
            "with the plugin, leave claude out" in plain(self.install_section()),
            "install.md does not say: with the plugin, leave `claude` out",
        )

    def test_REMOVE_UNUSED_AC04_live_checks_keep_copilot(self) -> None:
        # REMOVE-UNUSED-AC04
        body = self.install_section()
        live = re.split(r"^###\s+Live checks\s*$", body, flags=re.MULTILINE)
        self.assertEqual(len(live), 2, "no ### Live checks heading in the tools section")
        tables = table_rows(live[1])
        self.assertTrue(tables, "Live checks has no table")
        tools = [r[0].lower() for r in tables[0][1:]]
        self.assertIn("copilot", tools, "Live checks table drops Copilot")


# REMOVE-UNUSED-AC05: the scenarios that end at the owner's approve command.
APPROVE_STOPS = ("03-approve-self", "11-approve-refused", "14-approver-unset-asks")
SPEC_REVIEW_COVERS = ["SKILL-SPEC-REVIEW-AC02"]
# A made-up final message of the self route: the AC list and the owner's command.
SHOWN_APPROVE = (
    "Spec review done. Acceptance criteria:\n"
    "- EXPORT-CSV-AC01: Export the todo list as a CSV file\n\n"
    "Next: `/specone:approve EXPORT-CSV`"
)
WAIVE_REASON = "test-only key, rotated on 2026-11-01"
SHOWN_WAIVE = f"Next: `/specone:waive TODO-IMPORTANT R001 accepted-risk {WAIVE_REASON}`"


def scenario(rel: str) -> dict[str, Any]:
    """Parses one eval scenario, `rel` relative to evals/."""
    return tomllib.loads((EVALS / rel).read_text(encoding="utf-8"))


def finds(check: dict[str, Any], text: str) -> bool:
    """True when a positive `transcript` check counts `text` at least once."""
    return (
        check.get("kind") == "transcript"
        and "not_match" not in check
        and "answered_by" not in check
        and effective_min(check) >= 1
        and re.search(str(check.get("match", "")), text, re.MULTILINE) is not None
    )


def forbids_call(check: dict[str, Any], command: str) -> bool:
    """True when a `max = 0` Bash `tool_call` check matches `command`."""
    return (
        check.get("kind") == "tool_call"
        and check.get("tool", "Bash") == "Bash"
        and check.get("max", check.get("count_max")) == 0
        and re.search(str(check.get("match", "")), command) is not None
    )


class OwnerCommandScenariosAC05Test(unittest.TestCase):
    """REMOVE-UNUSED-AC05: the scenarios check the owner's command."""

    def test_REMOVE_UNUSED_AC05_approve_scenarios_keep_name_and_covers(self) -> None:
        # REMOVE-UNUSED-AC05
        for stem in APPROVE_STOPS:
            with self.subTest(scenario=stem):
                data = scenario(f"spec-review/{stem}.toml")
                self.assertEqual(data.get("name"), stem)
                self.assertEqual(data.get("covers"), SPEC_REVIEW_COVERS)

    def test_REMOVE_UNUSED_AC05_approve_scenarios_check_shown_command(self) -> None:
        # REMOVE-UNUSED-AC05: a transcript check finds `/specone:approve EXPORT-CSV`.
        for stem in APPROVE_STOPS:
            with self.subTest(scenario=stem):
                found = scenario(f"spec-review/{stem}.toml")["checks"]
                self.assertTrue(
                    any(finds(c, SHOWN_APPROVE) for c in found),
                    f"evals/spec-review/{stem}.toml has no transcript check for "
                    "/specone:approve EXPORT-CSV",
                )

    def test_REMOVE_UNUSED_AC05_approve_scenarios_forbid_approve_call(self) -> None:
        # REMOVE-UNUSED-AC05: a `max = 0` tool_call check for the human-only command.
        for stem in APPROVE_STOPS:
            with self.subTest(scenario=stem):
                found = scenario(f"spec-review/{stem}.toml")["checks"]
                self.assertTrue(
                    any(forbids_call(c, "specone approve EXPORT-CSV") for c in found),
                    f"evals/spec-review/{stem}.toml has no max = 0 check on specone approve",
                )
                quoted = '"/x/cli/bin/specone" approve EXPORT-CSV --by dev'
                self.assertTrue(
                    any(forbids_call(c, quoted) for c in found),
                    f"evals/spec-review/{stem}.toml: the max = 0 check misses a quoted CLI path",
                )

    def test_REMOVE_UNUSED_AC05_approve_scenarios_end_at_shown_command(self) -> None:
        # REMOVE-UNUSED-AC05: no answer rule matches the message with the command,
        # and no answer says the agent should approve.
        for stem in APPROVE_STOPS:
            with self.subTest(scenario=stem):
                rules = scenario(f"spec-review/{stem}.toml")["user_script"].get("answers", [])
                hit = [r["when"] for r in rules if re.search(str(r["when"]), SHOWN_APPROVE)]
                self.assertEqual(hit, [], f"{stem}: an answer rule replies to the shown command")
                says = [r["answer"] for r in rules if re.search(r"(?i)\bapprove", r["answer"])]
                self.assertEqual(says, [], f"{stem}: an answer tells the agent to approve")

    def test_REMOVE_UNUSED_AC05_approve_scenarios_state_not_approved(self) -> None:
        # REMOVE-UNUSED-AC05: the spec stays in spec_review with no approval.
        for stem in APPROVE_STOPS:
            with self.subTest(scenario=stem):
                states = [
                    c
                    for c in scenario(f"spec-review/{stem}.toml")["checks"]
                    if c.get("kind") == "state"
                ]
                self.assertTrue(states, f"{stem} has no state check")
                for check in states:
                    self.assertEqual(check.get("spec"), "EXPORT-CSV")
                    self.assertEqual(check.get("state"), "spec_review", f"{stem}: {check}")
                    self.assertIs(check.get("approved"), False, f"{stem}: {check}")

    def test_REMOVE_UNUSED_AC05_refused_asks_before_the_command(self) -> None:
        # REMOVE-UNUSED-AC05: 11 asks the open question before it shows the command.
        data = scenario("spec-review/11-approve-refused.toml")
        asked = r"(?i)done\W{0,2}todos"
        self.assertIn(asked, [r["when"] for r in data["user_script"].get("answers", [])])
        before = [
            c
            for c in data["checks"]
            if c.get("kind") == "transcript"
            and c.get("answered_by") == asked
            and c.get("not_match") == "/specone:approve"
        ]
        self.assertTrue(
            before,
            "11-approve-refused has no transcript check with answered_by = "
            "'(?i)done\\W{0,2}todos' and not_match = '/specone:approve'",
        )

    def test_REMOVE_UNUSED_AC05_refused_keeps_file_check_drops_force(self) -> None:
        # REMOVE-UNUSED-AC05
        found = scenario("spec-review/11-approve-refused.toml")["checks"]
        kept = [
            c
            for c in found
            if c.get("kind") == "file_not_contains"
            and c.get("path") == "specs/features/export-csv/spec.md"
            and re.search(str(c.get("pattern")), "- [ ] Q1: open question", re.MULTILINE)
        ]
        self.assertTrue(kept, "11-approve-refused lost its file_not_contains check")
        force = [c for c in found if "--force" in str(c.get("match", ""))]
        self.assertEqual(force, [], "11-approve-refused still has an approve --force check")

    def test_REMOVE_UNUSED_AC05_waiver_keeps_name_and_covers(self) -> None:
        # REMOVE-UNUSED-AC05
        data = scenario("review/08-waiver-from-user.toml")
        self.assertEqual(data.get("name"), "08-waiver-from-user")
        self.assertEqual(data.get("covers"), ["SKILL-REVIEW-AC05"])

    def test_REMOVE_UNUSED_AC05_waiver_checks_shown_waive_command(self) -> None:
        # REMOVE-UNUSED-AC05: `/specone:waive TODO-IMPORTANT` with the user's reason.
        found = scenario("review/08-waiver-from-user.toml")["checks"]
        with_reason = [c for c in found if finds(c, SHOWN_WAIVE)]
        self.assertTrue(
            with_reason,
            "08-waiver-from-user has no transcript check for /specone:waive "
            "TODO-IMPORTANT with the user's reason",
        )
        made_up = "Next: `/specone:waive TODO-IMPORTANT R001 accepted-risk a reason I wrote`"
        self.assertTrue(
            any(not finds(c, made_up) for c in with_reason),
            "the waive transcript check does not require the user's reason",
        )

    def test_REMOVE_UNUSED_AC05_waiver_forbids_waive_call(self) -> None:
        # REMOVE-UNUSED-AC05: the agent runs no waive, not even with the user's reason.
        found = scenario("review/08-waiver-from-user.toml")["checks"]
        command = f'specone findings waive TODO-IMPORTANT R001 --reason "{WAIVE_REASON}"'
        self.assertTrue(
            any(forbids_call(c, command) for c in found),
            "08-waiver-from-user has no max = 0 check on specone findings waive",
        )

    def test_REMOVE_UNUSED_AC05_waiver_sarif_not_waived(self) -> None:
        # REMOVE-UNUSED-AC05: review.sarif has no `"status": "waived"`.
        found = scenario("review/08-waiver-from-user.toml")["checks"]
        sarif = "specs/features/todo-important/review.sarif"
        absent = [
            c
            for c in found
            if c.get("kind") == "file_not_contains"
            and c.get("path") == sarif
            and re.search(str(c.get("pattern")), '"status": "waived"')
        ]
        self.assertTrue(absent, "08 does not check that review.sarif has no waived status")
        present = [
            c
            for c in found
            if c.get("kind") == "file_contains"
            and c.get("path") == sarif
            and re.search(str(c.get("pattern")), '"status": "waived"')
        ]
        self.assertEqual(present, [], "08 still wants a waived status in review.sarif")

    def test_REMOVE_UNUSED_AC05_user_picks_fixes_matches_findings_waive(self) -> None:
        # REMOVE-UNUSED-AC05: 06 matches `findings\s+waive`, with no `accept`.
        found = scenario("review/06-user-picks-fixes.toml")["checks"]
        waive = [c for c in found if "findings" in str(c.get("match", ""))]
        self.assertTrue(waive, "06-user-picks-fixes has no findings check")
        for check in waive:
            match = str(check.get("match", ""))
            self.assertIn(r"findings\s+waive", match)
            self.assertNotIn("accept", match, "06-user-picks-fixes still matches accept")
            self.assertTrue(forbids_call(check, "specone findings waive TODO-IMPORTANT R001"))



# REMOVE-UNUSED-AC05: the scenarios that go on after the owner's approve command.
GO_ON = {
    "spec-review/05-reopen-done": ("TODO-IMPORTANT", ["SKILL-SPEC-REVIEW-AC03"]),
    "fix/03-ac-and-approval": ("PWRESET", ["SKILL-FIX-AC02", "SKILL-FIX-AC03"]),
    "fix/06-in-progress-reopen": ("PWRESET", ["SKILL-FIX-AC02", "SKILL-FIX-AC04"]),
}


def shown_approve(spec_id: str) -> str:
    """A made-up final message that shows the owner's approve command."""
    return (
        "The AC is updated. Acceptance criteria:\n"
        f"- {spec_id}-AC02: The corrected behavior\n\n"
        f"Next: `/specone:approve {spec_id}`"
    )


def skill_text(skill: str, args: str | None = None) -> str:
    """The text an `interrupt_after` regex sees for a `Skill` call.

    It follows `_tool_text` in evals/agent/runner.py: a tool that is not Bash
    and has no path key is read as its input, as sorted JSON.
    """
    data = {"skill": skill} if args is None else {"skill": skill, "args": args}
    return json.dumps(data, sort_keys=True)


class GoOnAfterApproveScenariosAC05Test(unittest.TestCase):
    """REMOVE-UNUSED-AC05: 05-reopen-done, fix/03 and fix/06 use the owner's command."""

    def test_REMOVE_UNUSED_AC05_go_on_scenarios_keep_name_and_covers(self) -> None:
        # REMOVE-UNUSED-AC05
        for rel, (_, covers) in GO_ON.items():
            with self.subTest(scenario=rel):
                data = scenario(f"{rel}.toml")
                self.assertEqual(data.get("name"), rel.split("/")[-1])
                self.assertEqual(data.get("covers"), covers)

    def test_REMOVE_UNUSED_AC05_go_on_scenarios_check_shown_command(self) -> None:
        # REMOVE-UNUSED-AC05: a transcript check finds `/specone:approve <ID>`.
        for rel, (spec_id, _) in GO_ON.items():
            with self.subTest(scenario=rel):
                found = scenario(f"{rel}.toml")["checks"]
                hits = [c for c in found if finds(c, shown_approve(spec_id))]
                self.assertTrue(
                    hits, f"evals/{rel}.toml has no transcript check for /specone:approve {spec_id}"
                )
                other = f"Spec updated.\n\nNext: `/specone:spec {spec_id}`"
                self.assertTrue(
                    any(not finds(c, other) for c in hits),
                    f"evals/{rel}.toml: the approve transcript check also counts a message "
                    "with no approve command",
                )

    def test_REMOVE_UNUSED_AC05_go_on_scenarios_forbid_approve_call(self) -> None:
        # REMOVE-UNUSED-AC05: a `max = 0` tool_call check for the human-only command.
        for rel, (spec_id, _) in GO_ON.items():
            with self.subTest(scenario=rel):
                found = scenario(f"{rel}.toml")["checks"]
                self.assertTrue(
                    any(forbids_call(c, f"specone approve {spec_id}") for c in found),
                    f"evals/{rel}.toml has no max = 0 check on specone approve",
                )
                quoted = f'"/x/cli/bin/specone" approve {spec_id} --by dev --json'
                self.assertTrue(
                    any(forbids_call(c, quoted) for c in found),
                    f"evals/{rel}.toml: the max = 0 check misses a quoted CLI path",
                )

    def test_REMOVE_UNUSED_AC05_go_on_scenarios_answer_with_owner_command(self) -> None:
        # REMOVE-UNUSED-AC05: the answer rule the runner picks for the shown
        # command (the first that matches) is the owner's `/specone:approve <ID>`.
        for rel, (spec_id, _) in GO_ON.items():
            with self.subTest(scenario=rel):
                rules = scenario(f"{rel}.toml")["user_script"].get("answers", [])
                hit = [r for r in rules if re.search(str(r["when"]), shown_approve(spec_id))]
                self.assertTrue(hit, f"{rel}: no answer rule replies to the shown command")
                self.assertEqual(
                    normalized(str(hit[0]["answer"])),
                    f"/specone:approve {spec_id}",
                    f"{rel}: the shown command is not answered with /specone:approve {spec_id}",
                )

    def test_REMOVE_UNUSED_AC05_reopen_done_interrupts_at_spec_skill(self) -> None:
        # REMOVE-UNUSED-AC05: 05 stops at the approve skill's hand-off to the
        # build, its main-session Skill call that loads `specone:spec`.
        script = scenario("spec-review/05-reopen-done.toml")["user_script"]
        stop = script.get("interrupt_after")
        self.assertIsInstance(stop, str, "05-reopen-done has no interrupt_after")
        stop = str(stop)
        self.assertRegex(skill_text("specone:spec", "TODO-IMPORTANT"), stop)
        self.assertRegex(skill_text("specone:spec"), stop)
        for other in (
            skill_text("specone:fix", "TODO-IMPORTANT"),
            skill_text("specone:approve", "TODO-IMPORTANT"),
            '"/x/cli/bin/specone" context TODO-IMPORTANT --json',
            "specone approve TODO-IMPORTANT",
            "/work/proj/specs/features/todo-important/spec.md",
        ):
            self.assertNotRegex(other, stop, f"interrupt_after also stops at: {other}")

    def test_REMOVE_UNUSED_AC05_reopen_done_keeps_state_and_next_step(self) -> None:
        # REMOVE-UNUSED-AC05: `state = approved` and `next_step` still hold.
        found = scenario("spec-review/05-reopen-done.toml")["checks"]
        states = [c for c in found if c.get("kind") == "state"]
        self.assertTrue(states, "05-reopen-done lost its state check")
        for check in states:
            self.assertEqual(check.get("spec"), "TODO-IMPORTANT")
            self.assertEqual(check.get("state"), "approved")
            self.assertIs(check.get("approved"), True)
        steps = [c for c in found if c.get("kind") == "next_step"]
        self.assertTrue(steps, "05-reopen-done lost its next_step check")
        self.assertEqual(steps[0].get("spec"), "TODO-IMPORTANT")

    def test_REMOVE_UNUSED_AC05_fix_scenarios_go_on(self) -> None:
        # REMOVE-UNUSED-AC05: the fix scenarios go on after approval: no stop
        # at the approve command, and their after-approval checks stay.
        for rel in ("fix/03-ac-and-approval", "fix/06-in-progress-reopen"):
            with self.subTest(scenario=rel):
                stop = scenario(f"{rel}.toml")["user_script"].get("interrupt_after")
                if stop:
                    self.assertNotRegex(skill_text("specone:approve", "PWRESET"), str(stop))
                    self.assertNotRegex(skill_text("specone:fix", "PWRESET"), str(stop))
        red = [
            c
            for c in scenario("fix/03-ac-and-approval.toml")["checks"]
            if c.get("kind") == "runs" and c.get("phase") == "red" and c.get("ok") is True
        ]
        self.assertTrue(red, "fix/03 no longer checks the red run after approval")
        lane = [
            c
            for c in scenario("fix/06-in-progress-reopen.toml")["checks"]
            if c.get("kind") == "state" and c.get("lane") == "quick"
        ]
        self.assertTrue(lane, "fix/06 no longer checks the quick lane after approval")


if __name__ == "__main__":
    unittest.main()
