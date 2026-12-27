"""Tests for INSTALL-DIST: one plugin source (`#dist`), every install command correct.

The AC01 to AC05 tests read the docs as text, normalized (whitespace, line breaks), and
find sections by heading, so the tests check meaning, not layout. AC03 and
AC04 also build the update notice with `update.notice_text`.
AC06 (the fresh-install check) is tested in test_install_check.py.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tests.git_support import REPO
from tests.test_ci_hygiene import cli_version

INSTALL = REPO / "docs" / "install.md"
README = REPO / "README.md"
CONTRACT = REPO / "docs" / "contract.md"
TROUBLE = REPO / "docs" / "troubleshooting.md"
CONTRIBUTING = REPO / "CONTRIBUTING.md"
DOCS = (README, INSTALL, CONTRACT, TROUBLE, CONTRIBUTING)
PIN_HEADING = "### Pin a version"

PLUGIN_CACHE = Path("/home/u/.claude/plugins/cache/specone/specone/0.31.0/cli/src/specone")
NOTICE_HOW = (
    "`claude plugin marketplace update specone`, then "
    "`claude plugin update specone@specone` (`--scope project` for a project install), "
    "restart, then `/specone:init`"
)
NOTICE_PIN = (
    "(pinned `#dist-v...` install: `claude plugin marketplace remove specone`, "
    "then `/plugin install specone --marketplace visieai/specone#dist`)"
)

SUBCOMMANDS = {
    "install",
    "uninstall",
    "update",
    "list",
    "marketplace add",
    "marketplace update",
    "marketplace remove",
}
SCOPES = {"user", "project", "local"}
SOURCE = re.compile(r"visieai/specone#[\w.+-]+")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def norm(text: str) -> str:
    """Collapses whitespace, so a check does not depend on line breaks."""
    return re.sub(r"\s+", " ", text).strip()


def sections(text: str) -> list[tuple[str, str]]:
    """Returns (heading, body) for every markdown heading.

    A body ends at the next heading of the same or a higher level.
    """
    lines = text.splitlines()
    fenced = False
    heads: list[tuple[int, int, str]] = []
    for i, line in enumerate(lines):
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced and (m := re.match(r"(#{1,6}) ", line)):
            heads.append((i, len(m.group(1)), line.strip()))
    found: list[tuple[str, str]] = []
    for n, (i, level, heading) in enumerate(heads):
        end = len(lines)
        for j, other, _ in heads[n + 1 :]:
            if other <= level:
                end = j
                break
        found.append((heading, "\n".join(lines[i + 1 : end])))
    return found


def section(text: str, heading: str) -> str:
    """The body under the exact heading, or "" when there is none."""
    for head, body in sections(text):
        if head == heading:
            return body
    return ""


def find_section(text: str, *patterns: str) -> str:
    """The smallest heading plus body (normalized) that matches every regex pattern."""
    matches = [
        whole
        for head, body in sections(text)
        if all(re.search(p, whole := norm(f"{head} {body}"), re.IGNORECASE) for p in patterns)
    ]
    return min(matches, key=len, default="")


def bullet(text: str, start: str) -> str:
    """The normalized list item that starts with `- <start>`, or "" when there is none."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith(f"- {start}"):
            item = [line[2 + len(start) :]]
            for rest in lines[i + 1 :]:
                if not rest.strip() or rest.lstrip().startswith(("- ", "#")):
                    break
                item.append(rest)
            return norm(" ".join(item))
    return ""


def without_pin_note(text: str) -> str:
    """The text without the `### Pin a version` section (fenced headings do not count)."""
    body = section(text, PIN_HEADING)
    if not body and PIN_HEADING not in text.splitlines():
        return text
    return text.replace(f"{PIN_HEADING}\n{body}", "", 1)


def units(text: str) -> list[str]:
    """Normalized paragraphs and list items; a code fence joins the unit before it."""
    found: list[list[str]] = []
    fenced = False
    blank = True
    for line in text.splitlines():
        if line.startswith("```"):
            if not fenced and not found:
                found.append([])
            fenced = not fenced
            found[-1].append(line)
        elif fenced:
            found[-1].append(line)
        elif not line.strip():
            blank = True
        else:
            if blank or line.startswith(("- ", "#")):
                found.append([])
            found[-1].append(line)
            blank = False
    return [norm(" ".join(u)) for u in found]


def commands(text: str) -> list[str]:
    """Every `claude plugin` or `/plugin` command, from code blocks and inline code."""
    found: list[str] = []
    prose: list[str] = []
    fenced = False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            found.extend(
                m.group(0).strip() for m in re.finditer(r"(?:claude plugin|/plugin)\b.*", line)
            )
        else:
            prose.append(line)
    for span in re.findall(r"`([^`]+)`", norm("\n".join(prose))):
        span = span.strip()
        if span.startswith(("claude plugin", "/plugin")):
            found.append(span)
    return found


def command_errors(cmd: str) -> list[str]:
    """The INSTALL-DIST-AC04 rules a command breaks."""
    words = cmd.split()
    rest = words[2:] if words[:2] == ["claude", "plugin"] else words[1:]
    if not rest:
        return [] if cmd == "/plugin" else [f"no subcommand: {cmd}"]
    errors: list[str] = []
    sub = " ".join(rest[:2]) if rest[0] == "marketplace" else rest[0]
    if sub not in SUBCOMMANDS:
        errors.append(f"subcommand {sub!r} not allowed: {cmd}")
    if "github.com/visieai/specone" in cmd:
        errors.append(f"https source: {cmd}")
    args = rest[2:] if rest[0] == "marketplace" else rest[1:]
    if sub == "marketplace add" and args and args[0] != "..." and not SOURCE.fullmatch(args[0]):
        errors.append(f"source not visieai/specone#<ref>: {cmd}")
    if "--marketplace" in args:
        at = args.index("--marketplace")
        value = args[at + 1] if at + 1 < len(args) else ""
        if not SOURCE.fullmatch(value):
            errors.append(f"--marketplace source not visieai/specone#<ref>: {cmd}")
        names = [a for a in args[:at] if not a.startswith("-")]
        if names != ["specone"]:
            errors.append(f"--marketplace after {names}, not a bare plugin name: {cmd}")
    if "--scope" in args:
        at = args.index("--scope")
        value = args[at + 1] if at + 1 < len(args) else ""
        if value not in SCOPES:
            errors.append(f"--scope {value!r}: {cmd}")
    return errors


def load_update() -> Any:
    try:
        from specone import update
    except ImportError:
        raise AssertionError("specone.update missing") from None
    return update


def plugin_notice(env_extra: dict[str, str] | None = None) -> str:
    """The notice text for a Claude Code plugin install."""
    update = load_update()
    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_")}
    env.update(env_extra or {})
    with mock.patch.dict(os.environ, env, clear=True):
        text: str = update.notice_text("99.0.0", "0.31.0", PLUGIN_CACHE, Path("/work/app"))
    return text


def all_notices() -> list[str]:
    """The notice texts of the plugin, submodule and uv install types."""
    update = load_update()
    root = Path("/work/app")
    places = (
        PLUGIN_CACHE,
        root / "tools" / "specone" / "plugin" / "cli" / "src" / "specone",
        Path("/home/u/.local/share/uv/tools/specone/lib/specone"),
    )
    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_")}
    with mock.patch.dict(os.environ, env, clear=True):
        return [update.notice_text("99.0.0", "0.31.0", where, root) for where in places]


class OneSourceAC01Test(unittest.TestCase):
    """INSTALL-DIST-AC01: every plugin line uses `#dist`, except the pin note."""

    def test_INSTALL_DIST_AC01_plugin_sources_are_dist_outside_pin_note(self) -> None:
        for path in DOCS:
            text = without_pin_note(read(path))
            with self.subTest(file=path.name):
                for cmd in commands(text):
                    for source in SOURCE.findall(cmd):
                        self.assertEqual(source, "visieai/specone#dist", cmd)
                self.assertFalse(
                    re.search(r"visieai/specone#dist-v\d", text),
                    "pinned plugin source outside the pin note",
                )

    def test_INSTALL_DIST_AC01_install_lines_use_dist(self) -> None:
        for path in (README, INSTALL):
            with self.subTest(file=path.name):
                self.assertIn(
                    "/plugin install specone --marketplace visieai/specone#dist",
                    commands(without_pin_note(read(path))),
                )

    def test_INSTALL_DIST_AC01_pin_note_shows_current_tag(self) -> None:
        body = norm(section(read(INSTALL), PIN_HEADING))
        self.assertTrue(body, f"{PIN_HEADING!r} section missing in docs/install.md")
        self.assertIn(f"visieai/specone#dist-v{cli_version()}", body)

    def test_INSTALL_DIST_AC01_pin_note_says_no_updates_and_remove_first(self) -> None:
        body = norm(section(read(INSTALL), PIN_HEADING))
        self.assertTrue(
            re.search(r"no updates|never updates|does not (get|receive) updates", body, re.I),
            "pin note does not say a pinned install gets no updates",
        )
        self.assertIn("claude plugin marketplace remove specone", body)
        self.assertTrue(
            re.search(r"(another|other|different) source", body, re.I),
            "pin note does not say to remove before adding from another source",
        )

    def test_INSTALL_DIST_AC01_contract_tag_bullet_says_plugin_uses_dist(self) -> None:
        item = bullet(read(CONTRACT), "**A tag:**")
        self.assertTrue(item, "contract.md 'A tag' bullet missing")
        self.assertTrue(re.search(r"#dist`", item), "bullet does not name `#dist`")
        self.assertFalse(re.search(r"#dist-v\d", item), "bullet still pins a plugin tag")
        self.assertTrue(re.search(r"pin", item, re.I), "bullet does not point to the pin note")

    def test_INSTALL_DIST_AC01_troubleshooting_update_entry_gives_update_command(self) -> None:
        entry = find_section(read(TROUBLE), r"missing or old")
        self.assertTrue(entry, "troubleshooting entry for missing or old commands missing")
        self.assertIn("claude plugin update specone@specone", entry)
        self.assertFalse(re.search(r"#dist-v\d", entry), "entry still names a pinned tag")
        self.assertNotIn("reinstall with the new tag", entry.lower())

    def test_INSTALL_DIST_AC01_readme_upgrade_bullet_links_install_upgrade(self) -> None:
        item = bullet(read(README), "**Upgrading?**")
        self.assertTrue(item, "README upgrade bullet missing")
        self.assertIn("docs/install.md#upgrade", item)
        self.assertNotIn("install the new tag", item.lower())

    def test_INSTALL_DIST_AC01_cli_and_action_tags_unchanged(self) -> None:
        version = cli_version()
        git = "git+https://github.com/visieai/specone.git"
        install = read(INSTALL)
        self.assertIn(f'uv tool install "{git}@v{version}#subdirectory=plugin/cli"', install)
        self.assertIn(f'pipx install "{git}@v{version}#subdirectory=plugin/cli"', install)
        self.assertIn(f'uv tool install "{git}@v{version}#subdirectory=plugin/cli"', read(README))
        action = read(REPO / "review" / "README.md")
        self.assertIn(f"uses: visieai/specone/review@v{version}", action)


class UpgradeAC02Test(unittest.TestCase):
    """INSTALL-DIST-AC02: `## Upgrade`, `## Remove` and two troubleshooting entries."""

    def upgrade(self) -> str:
        body = norm(section(read(INSTALL), "## Upgrade"))
        self.assertTrue(body, "'## Upgrade' section missing in docs/install.md")
        return body

    def test_INSTALL_DIST_AC02_upgrade_steps_in_order(self) -> None:
        body = self.upgrade()
        steps = [
            "claude plugin marketplace update specone",
            "claude plugin update specone@specone",
            "restart",
            "/specone:init",
        ]
        places = [body.lower().find(step.lower()) for step in steps]
        for step, at in zip(steps, places, strict=True):
            self.assertNotEqual(at, -1, f"{step!r} missing in ## Upgrade")
        self.assertEqual(places, sorted(places), "upgrade steps out of order")
        self.assertIn("specone init", body)

    def test_INSTALL_DIST_AC02_upgrade_project_scope_inside_project(self) -> None:
        body = self.upgrade()
        self.assertIn("--scope project", body)
        self.assertTrue(
            re.search(r"(inside|in) (that|the) project", body, re.I),
            "upgrade does not say to run the project update inside the project",
        )

    def test_INSTALL_DIST_AC02_upgrade_moves_pinned_install_to_dist(self) -> None:
        body = self.upgrade()
        self.assertIn("#dist-v", body)
        remove = body.find("claude plugin marketplace remove specone")
        self.assertNotEqual(remove, -1, "pinned move lacks the marketplace remove")
        self.assertIn("visieai/specone#dist`", body[remove:])

    def test_INSTALL_DIST_AC02_upgrade_covers_uv_pipx_and_submodule(self) -> None:
        body = self.upgrade()
        self.assertIn("uv tool install", body)
        self.assertIn("pipx", body)
        self.assertIn("git submodule update --remote", body)

    def test_INSTALL_DIST_AC02_remove_section(self) -> None:
        body = norm(section(read(INSTALL), "## Remove"))
        self.assertTrue(body, "'## Remove' section missing in docs/install.md")
        uninstall = body.find("claude plugin uninstall specone@specone")
        remove = body.find("claude plugin marketplace remove specone")
        self.assertNotEqual(uninstall, -1, "plugin uninstall missing")
        self.assertGreater(remove, uninstall, "marketplace remove must follow the uninstall")
        self.assertIn("uv tool uninstall specone", body)
        self.assertIn("pipx uninstall specone", body)

    def test_INSTALL_DIST_AC02_troubleshooting_source_mismatch_entry(self) -> None:
        entry = find_section(read(TROUBLE), r"source doesn.t match", r"extraKnownMarketplaces")
        self.assertTrue(entry, "no troubleshooting entry for the source-mismatch refusal")
        self.assertTrue(
            re.search(r"already", entry, re.I)
            and re.search(r"(another|other|different) source", entry, re.I),
            "entry does not name the cause (already known from another source)",
        )
        self.assertIn("claude plugin marketplace remove specone", entry)

    def test_INSTALL_DIST_AC02_troubleshooting_stale_project_entry(self) -> None:
        entry = find_section(read(TROUBLE), r"project", r"older|old release", r"--scope project")
        self.assertTrue(entry, "no troubleshooting entry for a project install on an old release")
        self.assertIn("claude plugin update specone@specone", entry)
        self.assertIn(".claude/settings.json", entry)
        self.assertIn("#dist-v", entry)
        self.assertIn("claude plugin marketplace remove specone", entry)
        self.assertIn("visieai/specone#dist --scope project", entry)
        self.assertTrue(re.search(r"\bcommit", entry, re.I), "entry does not say to commit")


class NoticeAC03Test(unittest.TestCase):
    """INSTALL-DIST-AC03: the plugin notice gives the docs' upgrade, both paths."""

    def test_INSTALL_DIST_AC03_plugin_notice_exact_text(self) -> None:
        expected = f"specone 99.0.0 is out (you have 0.31.0). Update: {NOTICE_HOW} {NOTICE_PIN}"
        self.assertEqual(plugin_notice(), expected)

    def test_INSTALL_DIST_AC03_notice_does_not_read_claude_settings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            (home / ".claude").mkdir()
            source = {"source": "github", "repo": "visieai/specone", "ref": "dist-v1.0.0"}
            settings = {"extraKnownMarketplaces": {"specone": {"source": source}}}
            (home / ".claude" / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
            with mock.patch("pathlib.Path.home", return_value=home):
                text = plugin_notice({"HOME": str(home), "USERPROFILE": str(home)})
        self.assertIn(NOTICE_HOW, text)
        self.assertTrue(text.endswith(NOTICE_PIN), text)
        self.assertNotIn("dist-v1.0.0", text)


class CommandsAC04Test(unittest.TestCase):
    """INSTALL-DIST-AC04: every plugin command uses real subcommands and options."""

    def test_INSTALL_DIST_AC04_doc_commands_follow_the_rules(self) -> None:
        for path in DOCS:
            with self.subTest(file=path.name):
                errors = [e for cmd in commands(read(path)) for e in command_errors(cmd)]
                self.assertEqual(errors, [])
        self.assertTrue(commands(read(INSTALL)), "no plugin commands found in docs/install.md")

    def test_INSTALL_DIST_AC04_notice_commands_follow_the_rules(self) -> None:
        found = [c for text in all_notices() for c in commands(text)]
        self.assertIn("claude plugin marketplace update specone", found)
        errors = [e for cmd in found for e in command_errors(cmd)]
        self.assertEqual(errors, [])

    def test_INSTALL_DIST_AC04_install_md_names_lowest_versions(self) -> None:
        # INSTALL-DIST-AC04 And: each lowest version sits with the command form it is for.
        parts = units(read(INSTALL))
        slash = re.compile(r"(?<![\w-])/plugin install \S+ --marketplace ")
        shell = re.compile(r"\bclaude plugin install \S+ --marketplace ")
        self.assertTrue(
            any("2.1.275" in u and slash.search(u) for u in parts),
            "2.1.275 not named with the `/plugin install ... --marketplace` form",
        )
        self.assertTrue(
            any("2.1.292" in u and shell.search(u) for u in parts),
            "2.1.292 not named with the `claude plugin install ... --marketplace` form",
        )


class TeamAC05Test(unittest.TestCase):
    """INSTALL-DIST-AC05: the team section works for a teammate."""

    def team(self) -> str:
        entry = find_section(read(INSTALL), r"enabledPlugins", r"teammate")
        self.assertTrue(entry, "no docs/install.md section on sharing the plugin with a team")
        return entry

    def test_INSTALL_DIST_AC05_teammate_runs_same_install_line(self) -> None:
        entry = self.team()
        self.assertIn(
            "claude plugin install specone --marketplace visieai/specone#dist --scope project",
            entry,
        )
        self.assertTrue(re.search(r"user settings", entry, re.I), "user settings not named")
        self.assertTrue(
            re.search(r"(inside|in) the repository", entry, re.I),
            "does not say to run it inside the repository",
        )

    def test_INSTALL_DIST_AC05_settings_block_to_commit(self) -> None:
        self.assertIn(".claude/settings.json", self.team())
        good = False
        for block in re.findall(r"```jsonc?\n(.*?)```", read(INSTALL), re.S):
            try:
                data = json.loads(block)
            except json.JSONDecodeError:
                continue
            if not isinstance(data, dict):
                continue
            source = data.get("extraKnownMarketplaces", {}).get("specone", {}).get("source", {})
            if (
                source.get("source") == "github"
                and source.get("repo") == "visieai/specone"
                and source.get("ref") == "dist"
                and data.get("enabledPlugins", {}).get("specone@specone") is True
            ):
                good = True
        self.assertTrue(good, "no .claude/settings.json block with the specone #dist source")


if __name__ == "__main__":
    unittest.main()
