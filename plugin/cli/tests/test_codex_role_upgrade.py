"""init upgrades Codex role files an older specone wrote (CODEX-ROLE-UPGRADE)."""

from __future__ import annotations

import hashlib
import itertools
import json
import os
import shutil
import sys
import unittest
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from unittest import mock

from specone import codex_agents, init
from tests.git_support import git
from tests.support import run_cli
from tests.test_init import InitTestCase, temp_dir, write_files

REPO = Path(__file__).resolve().parents[3]
# In the spec's own folder, which never counts as tests: the role texts quote
# example AC IDs (TEST-HYGIENE-AC03, CLI-TRACE-AC01).
FIXTURES = REPO / "specs/features/codex-role-upgrade/fixtures/v0.34.0"
AGENTS = ".codex/agents"
CODEX = ("--tools", "codex")
ROLES = tuple(codex_agents._ROLES)
ARCHITECT = f"{AGENTS}/specone-architect.toml"
REAL_RENDER = codex_agents._render


def flat(text: str) -> str:
    return " ".join(text.replace("`", "").split())


def newer(role: str, skill: str) -> str | None:
    """The role text of a later release: today's text with one more line."""
    text = REAL_RENDER(role, skill)
    return None if text is None else text + "# a later release\n"


@contextmanager
def later_release() -> Iterator[None]:
    """Make init render a role text that differs from every v0.34.0 fixture."""
    with mock.patch("specone.codex_agents._render", side_effect=newer):
        yield


def install_fixtures(root: Path, roles: tuple[str, ...] = ROLES) -> None:
    """Put the v0.34.0 role files in place, byte for byte."""
    folder = root / AGENTS
    folder.mkdir(parents=True, exist_ok=True)
    for role in roles:
        shutil.copyfile(FIXTURES / f"specone-{role}.toml", folder / f"specone-{role}.toml")


def rows(result: dict[str, Any]) -> dict[str, str]:
    return {r["path"]: r["action"] for r in result.get("codex_agents", [])}


def not_added(result: dict[str, Any]) -> list[str]:
    return [
        path
        for w in result["warnings"]
        if w["code"] == "codex_agent_not_added"
        for path in w["files"]
    ]


class RoleUpgrade(InitTestCase):
    def test_CODEX_ROLE_UPGRADE_AC01_rewrites_unedited_older_role_files(self) -> None:
        # CODEX-ROLE-UPGRADE-AC01: each unedited v0.34.0 file is rewritten, row
        # `update`, text line `updated <path>`, named in the `git add` command.
        with temp_dir() as root, later_release():
            git(root, "init", "-q")
            (root / "app.py").touch()
            install_fixtures(root)
            code, out, err = run_cli(["--root", str(root), "init", *CODEX])
            self.assertEqual(code, 0, err)
            add = next(ln for ln in out.splitlines() if "git add" in ln)
            for role in ROLES:
                path = f"{AGENTS}/specone-{role}.toml"
                self.assertIn(f"updated {path}", out.splitlines())
                self.assertIn(path, add)
                expected = newer(role, codex_agents._ROLES[role])
                self.assertEqual((root / path).read_text(encoding="utf-8"), expected)
            self.assertNotIn("left alone", out)

    def test_CODEX_ROLE_UPGRADE_AC01_json_row_is_update(self) -> None:
        # CODEX-ROLE-UPGRADE-AC01: the `codex_agents` row has action `update`
        # and no `codex_agent_not_added` warning names the file.
        with temp_dir() as root, later_release():
            install_fixtures(root, ("architect",))
            result = self.init_ok(root, *CODEX)
            self.assertEqual(rows(result)[ARCHITECT], "update")
            self.assertIn(ARCHITECT, result["updated"])
            self.assertNotIn(ARCHITECT, not_added(result))

    def test_CODEX_ROLE_UPGRADE_AC01_dry_run_writes_nothing(self) -> None:
        # CODEX-ROLE-UPGRADE-AC01: with --dry-run the row is `update`, the text says
        # `would update <path>` and the file keeps its bytes.
        with temp_dir() as root, later_release():
            install_fixtures(root, ("architect",))
            before = (root / ARCHITECT).read_bytes()
            result = self.init_ok(root, *CODEX, "--dry-run")
            self.assertEqual(rows(result)[ARCHITECT], "update")
            code, out, err = run_cli(["--root", str(root), "init", *CODEX, "--dry-run"])
            self.assertEqual(code, 0, err)
            self.assertIn(f"would update {ARCHITECT}", out.splitlines())
            self.assertEqual((root / ARCHITECT).read_bytes(), before)

    def test_CODEX_ROLE_UPGRADE_AC01_docs_list_update(self) -> None:
        # CODEX-ROLE-UPGRADE-AC01: docs/cli-json.md and the init schema list `update`;
        # the warning text says the target is not an older shipped text.
        schema = json.loads((REPO / "docs/schemas/init-1.schema.json").read_text("utf-8"))
        item = schema["properties"]["codex_agents"]["items"]["properties"]["action"]
        self.assertIn("update", item["enum"])
        doc = flat((REPO / "docs/cli-json.md").read_text("utf-8"))
        self.assertIn("Actions are create, unchanged, update and not_added", doc)
        self.assertIn(
            "codex_agent_not_added (the target differs and is not an older shipped text "
            "for that role",
            doc,
        )

    def test_CODEX_ROLE_UPGRADE_AC02_edited_or_other_role_text_is_kept(self) -> None:
        # CODEX-ROLE-UPGRADE-AC02 (a): an edited file, or another role's shipped
        # text, is kept with `not_added` and the warning, with or without --dry-run.
        edited = (FIXTURES / "specone-architect.toml").read_text("utf-8") + "# mine\n"
        other = (FIXTURES / "specone-implementer.toml").read_text("utf-8")
        for case, text in (("edited", edited), ("other role", other)):
            for extra in ((), ("--dry-run",)):
                with self.subTest(case=case, extra=extra), temp_dir() as root, later_release():
                    write_files(root, {ARCHITECT: text})
                    result = self.init_ok(root, *CODEX, *extra)
                    self.assertEqual(rows(result)[ARCHITECT], "not_added")
                    self.assertIn(ARCHITECT, not_added(result))
                    self.assertEqual((root / ARCHITECT).read_text("utf-8"), text)

    def assert_kept(self, root: Path, *extra: str) -> None:
        """Init keeps ARCHITECT: row `not_added` and the warning names it."""
        result = self.init_ok(root, *CODEX, *extra)
        self.assertEqual(rows(result)[ARCHITECT], "not_added")
        self.assertIn(ARCHITECT, not_added(result))

    def test_CODEX_ROLE_UPGRADE_AC02_other_line_endings_are_kept(self) -> None:
        # CODEX-ROLE-UPGRADE-AC02: exact bytes, no normalization; CRLF is an edit.
        data = (FIXTURES / "specone-architect.toml").read_bytes().replace(b"\n", b"\r\n")
        for extra in ((), ("--dry-run",)):
            with self.subTest(extra=extra), temp_dir() as root, later_release():
                write_files(root, {ARCHITECT: data})
                self.assert_kept(root, *extra)
                self.assertEqual((root / ARCHITECT).read_bytes(), data)

    @unittest.skipIf(sys.platform == "win32" or os.geteuid() == 0, "needs POSIX file modes")
    def test_CODEX_ROLE_UPGRADE_AC02_unreadable_file_is_kept(self) -> None:
        # CODEX-ROLE-UPGRADE-AC02 (b): a file init cannot read is kept.
        for extra in ((), ("--dry-run",)):
            with self.subTest(extra=extra), temp_dir() as root, later_release():
                install_fixtures(root, ("architect",))
                path = root / ARCHITECT
                before = path.read_bytes()
                path.chmod(0)
                try:
                    self.assert_kept(root, *extra)
                finally:
                    path.chmod(0o644)
                self.assertEqual(path.read_bytes(), before)

    def test_CODEX_ROLE_UPGRADE_AC02_symlink_or_not_regular_is_kept(self) -> None:
        # CODEX-ROLE-UPGRADE-AC02 (c): a symlink to a shipped text, or a folder, is kept.
        for case, extra in itertools.product(("symlink", "folder"), ((), ("--dry-run",))):
            with self.subTest(case=case, extra=extra), temp_dir() as root, temp_dir() as away:
                with later_release():
                    (root / AGENTS).mkdir(parents=True)
                    target = away / "specone-architect.toml"
                    shutil.copyfile(FIXTURES / "specone-architect.toml", target)
                    if case == "symlink":
                        (root / ARCHITECT).symlink_to(target)
                    else:
                        (root / ARCHITECT).mkdir()
                    self.assert_kept(root, *extra)
                self.assertEqual(
                    target.read_bytes(), (FIXTURES / "specone-architect.toml").read_bytes()
                )
                self.assertEqual((root / ARCHITECT).is_symlink(), case == "symlink")

    def test_CODEX_ROLE_UPGRADE_AC02_linked_codex_folder_is_kept(self) -> None:
        # CODEX-ROLE-UPGRADE-AC02 (d): `.codex` or `.codex/agents` not a real folder.
        for case, extra in itertools.product(("codex link", "agents link"), ((), ("--dry-run",))):
            with self.subTest(case=case, extra=extra), temp_dir() as root, temp_dir() as away:
                with later_release():
                    real = away / "real"
                    install_fixtures(real, ("architect",))
                    if case == "codex link":
                        (root / ".codex").symlink_to(real / ".codex", target_is_directory=True)
                    else:
                        (root / ".codex").mkdir()
                        (root / AGENTS).symlink_to(real / AGENTS, target_is_directory=True)
                    self.assert_kept(root, *extra)
                self.assertEqual(
                    (real / ARCHITECT).read_bytes(),
                    (FIXTURES / "specone-architect.toml").read_bytes(),
                )

    def test_CODEX_ROLE_UPGRADE_AC02_name_defined_elsewhere_is_kept(self) -> None:
        # CODEX-ROLE-UPGRADE-AC02 (e): the role name is also defined in another file.
        for extra in ((), ("--dry-run",)):
            with self.subTest(extra=extra), temp_dir() as root, later_release():
                install_fixtures(root, ("architect",))
                write_files(root, {f"{AGENTS}/custom.toml": 'name = "specone-architect"\n'})
                self.assert_kept(root, *extra)
                self.assertEqual(
                    (root / ARCHITECT).read_bytes(),
                    (FIXTURES / "specone-architect.toml").read_bytes(),
                )

    @unittest.skipIf(sys.platform == "win32" or os.geteuid() == 0, "needs POSIX file modes")
    def test_CODEX_ROLE_UPGRADE_AC02_unreadable_sibling_keeps_every_role(self) -> None:
        # CODEX-ROLE-UPGRADE-AC02: another .toml in .codex/agents that init cannot
        # read may define any role name, so the unedited shipped files are kept.
        with temp_dir() as root, later_release():
            install_fixtures(root, ("architect",))
            sibling = root / AGENTS / "custom.toml"
            sibling.write_text('name = "other"\n', encoding="utf-8")
            sibling.chmod(0)
            try:
                self.assert_kept(root)
            finally:
                sibling.chmod(0o644)
            self.assertEqual(
                (root / ARCHITECT).read_bytes(),
                (FIXTURES / "specone-architect.toml").read_bytes(),
            )

    def test_CODEX_ROLE_UPGRADE_AC02_missing_role_instructions_is_kept(self) -> None:
        # CODEX-ROLE-UPGRADE-AC02 (f): init cannot render the current text.
        def missing(role: str, skill: str) -> str | None:
            return None if role == "architect" else newer(role, skill)

        with temp_dir() as root:
            install_fixtures(root, ("architect",))
            with mock.patch("specone.codex_agents._render", side_effect=missing):
                result = self.init_ok(root, *CODEX)
            self.assertEqual(rows(result)[ARCHITECT], "not_added")
            self.assertIn(ARCHITECT, not_added(result))
            self.assertEqual(
                (root / ARCHITECT).read_bytes(),
                (FIXTURES / "specone-architect.toml").read_bytes(),
            )

    def test_CODEX_ROLE_UPGRADE_AC02_hash_error_keeps_file(self) -> None:
        # CODEX-ROLE-UPGRADE-AC02: any error while hashing keeps the file.
        with temp_dir() as root, later_release():
            install_fixtures(root, ("architect",))
            with mock.patch("specone.codex_agents.hashlib.sha256", side_effect=ValueError):
                result = self.init_ok(root, *CODEX)
            self.assertEqual(rows(result)[ARCHITECT], "not_added")
            self.assertEqual(
                (root / ARCHITECT).read_bytes(),
                (FIXTURES / "specone-architect.toml").read_bytes(),
            )

    def swapped_for_link(self, away: Path) -> Any:
        """An apply_plan that first swaps ARCHITECT for a link to a shipped text."""
        real_apply = init.apply_plan
        target = away / "specone-architect.toml"
        shutil.copyfile(FIXTURES / "specone-architect.toml", target)

        def swap_then_apply(root: Path, plan: Any) -> list[str]:
            (root / ARCHITECT).unlink()
            (root / ARCHITECT).symlink_to(target)
            return real_apply(root, plan)

        return swap_then_apply

    def test_CODEX_ROLE_UPGRADE_AC02_link_swapped_in_before_write_is_kept(self) -> None:
        # CODEX-ROLE-UPGRADE-AC02 (c): a link put in place after the plan is kept
        # with the warning; its target is never written.
        with temp_dir() as root, temp_dir() as away, later_release():
            install_fixtures(root, ("architect",))
            with mock.patch("specone.init.apply_plan", side_effect=self.swapped_for_link(away)):
                self.assert_kept(root)
            self.assertTrue((root / ARCHITECT).is_symlink())
            self.assertEqual(
                (away / "specone-architect.toml").read_bytes(),
                (FIXTURES / "specone-architect.toml").read_bytes(),
            )

    @unittest.skipIf(sys.platform == "win32", "O_NOFOLLOW is POSIX")
    def test_CODEX_ROLE_UPGRADE_AC02_write_never_follows_a_link(self) -> None:
        # CODEX-ROLE-UPGRADE-AC02 (c): the write opens the file without following a
        # final link, so a link that passes the earlier check is still kept.
        with temp_dir() as root, temp_dir() as away, later_release():
            install_fixtures(root, ("architect",))
            with (
                mock.patch("specone.init.apply_plan", side_effect=self.swapped_for_link(away)),
                mock.patch("specone.codex_agents._is_link", return_value=False),
            ):
                self.assert_kept(root)
            self.assertEqual(
                (away / "specone-architect.toml").read_bytes(),
                (FIXTURES / "specone-architect.toml").read_bytes(),
            )

    def test_CODEX_ROLE_UPGRADE_AC02_edited_after_plan_is_kept(self) -> None:
        # CODEX-ROLE-UPGRADE-AC02: init hashes again right before writing; a file
        # edited after the plan is kept with the warning and init exits 0.
        real_apply = init.apply_plan

        def edit_then_apply(root: Path, plan: Any) -> list[str]:
            with open(root / ARCHITECT, "a", encoding="utf-8") as handle:
                handle.write("# edited after the plan\n")
            return real_apply(root, plan)

        with temp_dir() as root, later_release():
            install_fixtures(root, ("architect", "implementer"))
            with mock.patch("specone.init.apply_plan", side_effect=edit_then_apply):
                result = self.init_ok(root, *CODEX)
            self.assertEqual(rows(result)[ARCHITECT], "not_added")
            self.assertIn(ARCHITECT, not_added(result))
            self.assertNotIn(ARCHITECT, result["updated"])
            self.assertTrue(
                (root / ARCHITECT).read_text("utf-8").endswith("# edited after the plan\n")
            )
            # The other role, unchanged since the plan, is still rewritten.
            self.assertEqual(rows(result)[f"{AGENTS}/specone-implementer.toml"], "update")

    def test_CODEX_ROLE_UPGRADE_AC02_failed_write_keeps_the_file(self) -> None:
        # CODEX-ROLE-UPGRADE-AC02: a write that fails leaves the shipped text whole
        # and no temporary file, so the next init can still upgrade it.
        full = OSError(28, "No space left on device")
        with temp_dir() as root:
            install_fixtures(root, ("architect",))
            before = (root / ARCHITECT).read_bytes()
            with (
                mock.patch("os.write", side_effect=full),
                mock.patch("os.replace", side_effect=full),
            ):
                self.assertFalse(codex_agents.rewrite_if_shipped(root, ARCHITECT, "new\n"))
            self.assertEqual((root / ARCHITECT).read_bytes(), before)
            self.assertEqual([p.name for p in (root / AGENTS).iterdir()], [Path(ARCHITECT).name])
            self.assertTrue(codex_agents.rewrite_if_shipped(root, ARCHITECT, "new\n"))
            self.assertEqual((root / ARCHITECT).read_bytes(), b"new\n")

    @unittest.skipIf(sys.platform == "win32", "needs POSIX file modes")
    def test_CODEX_ROLE_UPGRADE_AC01_rewrite_keeps_the_file_mode(self) -> None:
        # CODEX-ROLE-UPGRADE-AC01: only the text of the role file changes.
        with temp_dir() as root:
            install_fixtures(root, ("architect",))
            (root / ARCHITECT).chmod(0o640)
            self.assertTrue(codex_agents.rewrite_if_shipped(root, ARCHITECT, "new\n"))
            self.assertEqual((root / ARCHITECT).stat().st_mode & 0o777, 0o640)

    def test_CODEX_ROLE_UPGRADE_AC03_list_holds_current_texts(self) -> None:
        # CODEX-ROLE-UPGRADE-AC03: every role text the CLI renders now is listed.
        for role, skill in codex_agents._ROLES.items():
            with self.subTest(role=role):
                text = REAL_RENDER(role, skill)
                assert text is not None
                digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
                self.assertIn(digest, codex_agents.SHIPPED_ROLES[role])

    def test_CODEX_ROLE_UPGRADE_AC03_v034_fixtures_are_listed_and_upgraded(self) -> None:
        # CODEX-ROLE-UPGRADE-AC03: each v0.34.0 fixture hashes to a listed value for
        # its own role, and init rewrites it.
        self.assertEqual(
            sorted(p.name for p in FIXTURES.iterdir()),
            sorted(f"specone-{r}.toml" for r in ROLES),
        )
        for role in ROLES:
            digest = hashlib.sha256((FIXTURES / f"specone-{role}.toml").read_bytes()).hexdigest()
            self.assertIn(digest, codex_agents.SHIPPED_ROLES[role])
        with temp_dir() as root, later_release():
            install_fixtures(root)
            result = self.init_ok(root, *CODEX)
            self.assertEqual(set(rows(result).values()), {"update"})

    def test_CODEX_ROLE_UPGRADE_AC03_one_edited_line_is_kept(self) -> None:
        # CODEX-ROLE-UPGRADE-AC03: one line edited in a fixture: unchanged, warning.
        text = (FIXTURES / "specone-architect.toml").read_text("utf-8")
        first, rest = text.split("\n", 1)
        edited = first.replace("specone-architect", "specone-architect ") + "\n" + rest
        self.assertNotEqual(edited, text)
        with temp_dir() as root, later_release():
            write_files(root, {ARCHITECT: edited})
            code, out, err = run_cli(["--root", str(root), "init", *CODEX])
            self.assertEqual(code, 0, err)
            self.assertIn(f"{ARCHITECT} left alone", out)
            self.assertEqual((root / ARCHITECT).read_text("utf-8"), edited)
