"""Tests for SKILLS-STALE: `specone next` says when skill copies are older than the CLI."""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any
from unittest import mock

from specone import __version__
from tests.git_support import REPO
from tests.schema_check import check, load_schema
from tests.support import run_cli
from tests.test_tools import (
    AGENTS_DIR,
    ALPHA,
    ALPHA_NOW,
    ALPHA_V1,
    BETA,
    BETA_NOW,
    BETA_V1,
    RELEASES,
    SkillUpgradeTestCase,
    release_map,
    snapshot,
    try_symlink,
    write_bytes,
)

OLD = {"SKILL.md": b"---\nname: specone-old\n---\nold one\n"}
GAMMA = {"SKILL.md": b"---\nname: specone-gamma\n---\ngamma now\n"}
SKILLS = REPO / "plugin" / "skills"
COPIES = REPO / "plugin" / "cli" / "src" / "specone" / "templates" / "skills"


def flat(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


class StaleCase(SkillUpgradeTestCase):
    """A project with `.agents/skills` copies of the made-up skills (codex)."""

    def setUp(self) -> None:
        super().setUp()
        self.enterContext(mock.patch.dict(os.environ, {"SPECONE_NO_UPDATE_CHECK": "1"}))
        self.init_ok(self.root, "--tools", "codex")

    def next_json(self, *extra: str) -> dict[str, Any]:
        code, out, err = run_cli(["next", "--root", str(self.root), "--json", *extra])
        self.assertEqual(code, 0, (out, err))
        payload: dict[str, Any] = json.loads(out)
        self.assertIn("skills_outdated", payload)
        self.assertEqual(check(payload, load_schema("next-1")), [])
        return payload

    def next_text(self, *extra: str) -> list[str]:
        code, out, err = run_cli(["next", "--root", str(self.root), *extra])
        self.assertEqual(code, 0, (out, err))
        return out.rstrip().splitlines()


class OldCopiesAC01Test(StaleCase):
    def test_SKILLS_STALE_AC01_one_old_copy_named_with_the_fix(self) -> None:
        (self.root / ".specone" / "bin" / "specone").unlink()  # no launcher: bare command
        plain = self.next_json()
        self.place(ALPHA, ALPHA_V1)
        payload = self.next_json()
        text = (
            f"1 specone skill copy in {AGENTS_DIR} is older than this specone ({__version__}):"
            " update it with `specone init`"
        )
        self.assertEqual(
            payload["skills_outdated"], {"count": 1, "folders": [AGENTS_DIR], "text": text}
        )
        for key in ("action", "command", "cli_command", "owner_command", "reason"):
            self.assertEqual(payload[key], plain[key], key)
        lines = self.next_text()
        self.assertEqual(lines[-2], text, "the line is directly above the next step")

    def test_SKILLS_STALE_AC01_below_the_update_notice(self) -> None:
        self.place(ALPHA, ALPHA_V1)
        notice = {"current": __version__, "latest": "99.0.0", "text": "NOTICE"}
        with mock.patch("specone.update.check", return_value=notice):
            lines = self.next_text()
        self.assertEqual(lines[-3], "NOTICE")
        self.assertTrue(lines[-2].startswith("1 specone skill copy in "), lines)

    def test_SKILLS_STALE_AC01_update_remove_and_missing_all_count(self) -> None:
        # An earlier release (update), a retired skill (remove) and a new skill
        # this CLI ships that the folder lacks (copy) are old copies.
        self.write_releases({**RELEASES, "specone-old": [release_map(OLD)]})
        self.place(ALPHA, ALPHA_V1)
        self.place(BETA, BETA_V1)
        self.place(f"{AGENTS_DIR}/specone-old", OLD)
        write_bytes(self.skills / "specone-gamma", GAMMA)
        payload = self.next_json()
        self.assertEqual(payload["skills_outdated"]["count"], 4)
        self.assertEqual(
            payload["skills_outdated"]["text"],
            f"4 specone skill copies in {AGENTS_DIR} are older than this specone"
            f" ({__version__}): update them with `.specone/bin/specone init`",
        )

    def test_SKILLS_STALE_AC01_shared_folder_counted_once_and_folders_sorted(self) -> None:
        self.init_ok(self.root, "--tools", "codex,cursor,cline")
        self.place(ALPHA, ALPHA_V1)
        self.place(".cline/skills/specone-beta", BETA_V1)
        payload = self.next_json()
        self.assertEqual(payload["skills_outdated"]["count"], 2)
        self.assertEqual(payload["skills_outdated"]["folders"], [AGENTS_DIR, ".cline/skills"])
        self.assertIn(
            f"in {AGENTS_DIR}, .cline/skills are older", payload["skills_outdated"]["text"]
        )

    def test_SKILLS_STALE_AC01_folders_resolving_to_one_real_folder_count_once(self) -> None:
        shutil.rmtree(self.root / ".cline", ignore_errors=True)
        (self.root / ".cline").mkdir()
        if not try_symlink(self.root / ".cline" / "skills", self.root / AGENTS_DIR):
            self.skipTest("no symlinks")
        self.init_ok(self.root, "--tools", "codex,cline")
        self.place(ALPHA, ALPHA_V1)
        payload = self.next_json()["skills_outdated"]
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["folders"], sorted([AGENTS_DIR, ".cline/skills"]))

    def test_SKILLS_STALE_AC01_launcher_and_spec_id(self) -> None:
        self.assertTrue((self.root / ".specone" / "bin" / "specone").is_file())
        code, out, err = run_cli(
            ["--root", str(self.root), "new", "DEMO", "--title", "Demo", "--json"]
        )
        self.assertEqual(code, 0, (out, err))
        self.place(ALPHA, ALPHA_V1)
        for extra in ((), ("DEMO",)):
            with self.subTest(extra=extra):
                text = self.next_json(*extra)["skills_outdated"]["text"]
                self.assertTrue(text.endswith("update it with `.specone/bin/specone init`"), text)

    def test_SKILLS_STALE_AC01_status_and_spec_finish_show_the_line(self) -> None:
        for path in (SKILLS / "status" / "SKILL.md", COPIES / "specone-status" / "SKILL.md"):
            with self.subTest(path=str(path.relative_to(REPO))):
                self.assertTrue("`skills_outdated`" in flat(path), "no skills_outdated line")
        for path in (SKILLS / "spec" / "SKILL.md", COPIES / "specone-spec" / "SKILL.md"):
            with self.subTest(path=str(path.relative_to(REPO))):
                finish = flat(path).split("## Finish", 1)[1]
                self.assertTrue("`skills_outdated.text`" in finish, "no skills_outdated line")


class FollowsCliAC02Test(StaleCase):
    def assert_null(self) -> None:
        payload = self.next_json()
        self.assertIsNone(payload["skills_outdated"])
        lines = self.next_text()
        self.assertFalse(any("specone skill cop" in line for line in lines), lines)

    def test_SKILLS_STALE_AC02_current_copies_show_nothing(self) -> None:
        self.assert_null()

    def test_SKILLS_STALE_AC02_edited_copy_and_foreign_link_show_nothing(self) -> None:
        self.place(ALPHA, {**ALPHA_NOW, "SKILL.md": b"---\nname: specone-alpha\n---\nmine\n"})
        shutil.rmtree(self.root / BETA)
        if not try_symlink(self.root / BETA, self.root):
            self.skipTest("no symlinks")
        self.assert_null()

    def test_SKILLS_STALE_AC02_plugin_provides_claude_skills(self) -> None:
        self.init_ok(self.root, "--tools", "claude")
        self.place(".claude/skills/specone-alpha", ALPHA_V1)
        self.assertEqual(self.next_json()["skills_outdated"]["count"], 1)
        settings = self.root / ".claude" / "settings.json"
        settings.write_text(json.dumps({"enabledPlugins": {"specone@specone": True}}), "utf-8")
        self.assert_null()

    def test_SKILLS_STALE_AC02_no_or_odd_tools_line_shows_nothing(self) -> None:
        self.place(ALPHA, ALPHA_V1)
        config = self.root / ".specone" / "config.toml"
        text = config.read_text(encoding="utf-8")
        line = next(x for x in text.splitlines() if x.startswith("tools"))
        for value in ("", 'tools = "codex"\n', 'tools = ["nosuchtool"]\n'):
            with self.subTest(value=value):
                config.write_text(text.replace(line + "\n", value), encoding="utf-8")
                self.assert_null()

    def test_SKILLS_STALE_AC02_recorded_tool_without_copies_shows_nothing(self) -> None:
        shutil.rmtree(self.root / AGENTS_DIR)
        self.assert_null()
        (self.root / AGENTS_DIR).mkdir(parents=True)
        self.assert_null()

    def test_SKILLS_STALE_AC02_read_error_gives_null_and_writes_nothing(self) -> None:
        self.place(ALPHA, ALPHA_V1)
        before = snapshot(self.root)
        with mock.patch("specone.tools.plan_tools", side_effect=OSError("boom")):
            self.assertIsNone(self.next_json()["skills_outdated"])
        self.assertIsNotNone(self.next_json()["skills_outdated"])
        self.assertEqual(snapshot(self.root), before)

    def test_SKILLS_STALE_AC02_bad_release_list_counts_no_earlier_release(self) -> None:
        self.place(ALPHA, ALPHA_V1)
        self.releases.write_text("not json", encoding="utf-8")
        self.assert_null()


class LinkedInstallAC02Test(SkillUpgradeTestCase):
    """A submodule install: the skills folder is inside the project, so init links."""

    def setUp(self) -> None:
        super().setUp()
        self.enterContext(mock.patch.dict(os.environ, {"SPECONE_NO_UPDATE_CHECK": "1"}))
        inside = self.root / "tools" / "specone" / "templates" / "skills"
        write_bytes(inside / "specone-alpha", ALPHA_NOW)
        write_bytes(inside / "specone-beta", BETA_NOW)
        shutil.copy(self.releases, inside.parent / "skill-releases.json")
        self.skills = inside
        self.enterContext(mock.patch("specone.tools.portable_skills_dir", return_value=inside))
        self.init_ok(self.root, "--tools", "codex")
        if not (self.root / ALPHA).is_symlink():
            self.skipTest("no symlinks")

    def stale(self) -> Any:
        code, out, err = run_cli(["next", "--root", str(self.root), "--json"])
        self.assertEqual(code, 0, (out, err))
        payload = json.loads(out)
        self.assertIn("skills_outdated", payload)
        return payload["skills_outdated"]

    def test_SKILLS_STALE_AC02_links_follow_the_cli(self) -> None:
        self.assertIsNone(self.stale())

    def test_SKILLS_STALE_AC02_link_file_shows_nothing(self) -> None:
        link = os.readlink(self.root / ALPHA)
        (self.root / ALPHA).unlink()
        (self.root / ALPHA).write_text(link, encoding="utf-8")
        self.assertIsNone(self.stale())

    def test_SKILLS_STALE_AC01_missing_link_of_a_new_skill_counts(self) -> None:
        write_bytes(self.skills / "specone-gamma", GAMMA)
        self.assertEqual(self.stale()["count"], 1)
