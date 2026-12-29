"""Tests for SECRET-MASK: more secret values masked, more secret files known.

Every test name carries the AC it covers. Secret-like values and file names
are built from pieces at run time; no fixture file holds a secret. Init runs
in temporary projects.
"""

from __future__ import annotations

import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType
from typing import Any
from unittest import mock

from specone import secrets
from tests.flow_support import json_out, spec_md, spec_rel, write_state
from tests.speed import assert_linear
from tests.support import POSIX_ONLY, PY, make_project, run_cli
from tests.test_secret_list import rule_form, rules_for, temp_root

REPO = Path(__file__).resolve().parents[3]
DOT = "."
BEGIN = "-----BEGIN " + "RSA PRIVATE" + " KEY-----"
END = "-----END " + "RSA PRIVATE" + " KEY-----"
NEW_PATTERNS = (
    "*" + DOT + "env",
    DOT + "dev.vars",
    "local.settings.json",
    "application_default_" + "credentials.json",
    DOT + "credentials.json",
    DOT + "codex/auth.json",
    "composer/auth.json",
    DOT + "composer/auth.json",
)
GH_WINDOWS = "github cli/hosts.yml"


def _action_secrets() -> ModuleType:
    """Loads the review Action's copy from its file (it never imports the CLI)."""
    path = REPO / "review" / "src" / "specone_review" / "secrets.py"
    spec = importlib.util.spec_from_file_location("action_secrets_mask", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look the module up while it loads
    try:
        spec.loader.exec_module(module)
    finally:
        sys.modules.pop(spec.name, None)
    return module


def mask(text: str) -> str:
    """The CLI's mask, typed."""
    result = secrets.mask_secret_values(text)
    assert isinstance(result, str)
    return result


# Each case: the text and the masked text the CLI and the Action give.
FORMS: tuple[tuple[str, str], ...] = (
    ('{"password": "FAKEPASS' + 'VALUE1"}', '{"password": "***"}'),
    ("{'api_key': 'abcdefgh" + "12345'}", "{'api_key': '***'}"),
    ('{"Client_Secret" : "s3cr3t-' + 'value-1"}', '{"Client_Secret" : "***"}'),
    ("<password>hunter2" + "hunter2</password>", "<password>***</password>"),
    ("<apiToken>abcdefgh" + "ijkl</apiToken>", "<apiToken>***</apiToken>"),
    ("Authorization: Bearer abcdefgh" + "ijklmnop1234", "Authorization: Bearer ***"),
    ("authorization: basic dXNlcjpw" + "YXNzd29yZA==", "authorization: basic ***"),
    ("AUTHORIZATION: BEARER abcdefgh" + "1234", "AUTHORIZATION: BEARER ***"),
    ('"Authorization": "Bearer abcdefgh' + 'ijkl1234"', '"Authorization": "Bearer ***"'),
    ("postgres://app:p4ss" + "@db/app", "postgres://app:***@db/app"),
    ("url mysql://root:x" + "@127.0.0.1:3306/db ok", "url mysql://root:***@127.0.0.1:3306/db ok"),
    ("redis://:longpass" + "word99@cache:6379", "redis://:***@cache:6379"),
    ("postgres://app:ab@" + "cd@db/app", "postgres://app:***@db/app"),
    ('{"password": "it\'s-a-long-' + 'value"}', '{"password": "***"}'),
    ('{"api_token": "ab\\"cd-' + 'efgh"}', '{"api_token": "***"}'),
)
UNCHANGED: tuple[str, ...] = (
    "port: 54321234",
    '"name": "northwest12"',
    '{"password": "short"}',
    "<token>abc</token>",
    "<name>northwest12</name>",
    "Authorization: Bearer abc",
    "https://example.com/path@v1",
    "see https://user@example.com/x",
)


class ValueFormsAC01Test(unittest.TestCase):
    """SECRET-MASK-AC01: more secret value forms are masked, in both copies."""

    def test_SECRET_MASK_AC01_each_form_masked_name_user_and_host_kept(self) -> None:
        for text, want in FORMS:
            with self.subTest(text=text):
                self.assertEqual(mask(text), want)

    def test_SECRET_MASK_AC01_lookalikes_and_short_values_unchanged(self) -> None:
        for text in UNCHANGED:
            with self.subTest(text=text):
                self.assertEqual(mask(text), text)

    def test_SECRET_MASK_AC01_private_key_without_end_line(self) -> None:
        body = "MIIEpAIBAAKCAQEA" + "q1w2e3r4t5y6\nZmFrZWtleWJvZHk" + "yMzQ1Njc4\n"
        text = "log line\n" + BEGIN + "\n" + body
        masked = mask(text)
        self.assertTrue(masked.startswith("log line\n" + BEGIN), masked)
        self.assertNotIn("MIIEpAIBAAKCAQEA", masked)
        self.assertNotIn("ZmFrZWtleWJvZHk", masked)
        self.assertTrue(masked.endswith("***"), masked)

    def test_SECRET_MASK_AC01_full_private_key_block_still_masked(self) -> None:
        text = "a\n" + BEGIN + "\nMIIEpAIBAAKCAQEA" + "q1w2e3r4\n" + END + "\nb"
        self.assertEqual(mask(text), "a\n***\nb")

    def test_SECRET_MASK_AC01_secret_environment_values_masked(self) -> None:
        value = "envvalue-" + "xyz-12345"
        place = "/srv/some-" + "long-folder"
        env = {
            "MY_API_TOKEN": value,
            "SHORT_SECRET": "abc12",
            "PWD": place,
            "OLDPWD": place + "-old",
            "PLAIN_SETTING": "plain-" + "value-12345",
        }
        with mock.patch.dict(os.environ, env):
            text = f"got {value} at {place} and {place}-old, abc12, plain-value-12345"
            self.assertEqual(
                mask(text), f"got *** at {place} and {place}-old, abc12, plain-value-12345"
            )
            action = _action_secrets()
            self.assertEqual(action.mask_secret_values(text), mask(text))

    def test_SECRET_MASK_AC01_review_copy_gives_the_same_result(self) -> None:
        action = _action_secrets()
        key = "x\n" + BEGIN + "\nMIIEpAIBAAKCAQEA" + "q1w2e3r4\n"
        for text in (*(t for t, _ in FORMS), *UNCHANGED, key):
            with self.subTest(text=text):
                self.assertEqual(action.mask_secret_values(text), mask(text))

    def test_SECRET_MASK_AC01_one_megabyte_of_near_matches_within_a_second(self) -> None:
        near = (
            '"password": "x',
            "<password>abc<",
            "Authorization: Bearer ",
            "postgres://u:",
            "-----BEGIN RSA PRIVATE KEY",
            "key-key-key-",
            '"token":"',
        )
        unit = " ".join(near) + "\n"

        def text(size: int) -> str:
            begins = BEGIN + "\n" + (BEGIN + " ") * (size // 50)
            return unit * (size // len(unit) + 1) + begins

        for name, func in (("cli", mask), ("action", _action_secrets().mask_secret_values)):
            with self.subTest(copy=name):
                assert_linear(self, func, text, 250_000)


class TestrunTailAC02Test(unittest.TestCase):
    """SECRET-MASK-AC02: a test run masks all output before it cuts the tail."""

    def test_SECRET_MASK_AC02_key_straddling_the_cut_leaves_no_body_line(self) -> None:
        body = [f"QUJDREVGR0hJSktMTU5PUFFSU1RVVldY{n:04d}" for n in range(60)]
        block = BEGIN + "\n" + "\n".join(body) + "\n" + END
        # The BEGIN line falls before the last 4,000 characters; the END inside.
        filler = "x" * 3_000
        script = (
            "import sys\n"
            f"sys.stdout.buffer.write({b'y' * 2_000!r} + b'\\n')\n"
            f"sys.stdout.buffer.write({block.encode()!r} + b'\\n')\n"
            f"sys.stdout.buffer.write({filler.encode()!r} + b'\\n')\n"
            "sys.exit(1)\n"
        )
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        make_project(root, {spec_rel("DEMO"): spec_md("DEMO"), "emit.py": script})
        write_state(root, "DEMO", state="implementing")
        self.assertGreater(len(block) + len(filler) + 2, 4_000)
        self.assertLess(len(filler) + 2, 4_000)
        code, payload = json_out(
            ["testrun", "DEMO", "--phase", "red", "--cmd", f"{PY} emit.py", "--root", str(root)]
        )
        self.assertEqual(code, 0, payload)
        tail = payload["run"]["output_tail"]
        self.assertLessEqual(len(tail), 4_000)
        for line in body:
            with self.subTest(line=line):
                self.assertNotIn(line, tail)
        self.assertTrue(tail.rstrip().endswith(filler), tail[-80:])

    def test_SECRET_MASK_AC02_tail_is_the_last_4000_of_the_masked_text(self) -> None:
        value = "envvalue-" + "tail-1234"
        # Bytes: text output ends with CRLF on Windows, which shifts the cut by one.
        write = f"sys.stdout.buffer.write({value.encode()!r} * 997 + b'end\\n')"
        script = f"import sys\n{write}\nsys.exit(1)\n"
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        make_project(root, {spec_rel("DEMO"): spec_md("DEMO"), "emit.py": script})
        write_state(root, "DEMO", state="implementing")
        with mock.patch.dict(os.environ, {"MY_TOKEN": value}):
            code, payload = json_out(
                ["testrun", "DEMO", "--phase", "red", "--cmd", f"{PY} emit.py", "--root", str(root)]
            )
            want = mask(value * 997 + "end\n")[-4_000:]
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload["run"]["output_tail"].rstrip("\n"), want.rstrip("\n"))
        self.assertNotIn("tail-1234", payload["run"]["output_tail"])


class ListAC03Test(unittest.TestCase):
    """SECRET-MASK-AC03: the built-in list knows 8 more secret files."""

    def test_SECRET_MASK_AC03_eight_patterns_after_the_45(self) -> None:
        self.assertEqual(tuple(secrets.DENYLIST[45:53]), NEW_PATTERNS)
        self.assertEqual(len(secrets.DENYLIST), 55)  # GUARD-GAPS-THREE-AC05
        self.assertEqual(tuple(_action_secrets().DENYLIST), tuple(secrets.DENYLIST))

    def test_SECRET_MASK_AC03_matcher_says_secret_in_any_case(self) -> None:
        action = _action_secrets()
        samples = (
            "prod" + DOT + "env",
            "config/app" + DOT + "env",
            "~/" + DOT + "codex/auth.json",
            "~/.claude/" + DOT + "credentials.json",
            "~/.config/composer/auth.json",
            "~/" + DOT + "composer/auth.json",
            "worker/" + DOT + "dev.vars",
            "api/local.settings.json",
            "gcloud/application_default_" + "credentials.json",
        )
        for path in samples:
            for form in (path, path.upper(), path.lower()):
                with self.subTest(path=form):
                    self.assertTrue(secrets.is_secret(form))
                    self.assertTrue(action.is_secret(form.removeprefix("~/")))

    def test_SECRET_MASK_AC03_lookalikes_and_owner_decisions_not_secret(self) -> None:
        action = _action_secrets()
        for path in ("env.py", "environment.ts", DOT + "env.example", "secrets.py",
                     "secrets.yml", "kubeconfig",
                     DOT + "htpasswd", "locales/en/auth.json", "auth.json"):  # fmt: skip
            with self.subTest(path=path):
                self.assertFalse(secrets.is_secret(path))
                self.assertFalse(action.is_secret(path))

    def test_SECRET_MASK_AC03_a_harmless_env_file_allowed_with_one_path(self) -> None:
        name = "test" + DOT + "env"
        with temp_root() as root:
            rules = rules_for(root, ["!fixtures/" + name])
            self.assertIsNone(rules.error)
            self.assertFalse(secrets.is_secret("fixtures/" + name, rules))
            self.assertTrue(secrets.is_secret(name, rules))

    def test_SECRET_MASK_AC03_guard_refuses_a_new_secret_file(self) -> None:
        from specone.guard import hook_main

        target = "config/prod" + DOT + "env"
        payload = {"tool_name": "Read", "tool_input": {"file_path": target}, "cwd": "/"}
        out = io.StringIO()
        hook_main(io.StringIO(json.dumps(payload)), out)
        self.assertTrue(out.getvalue(), "the guard allowed a new secret file")
        reason = json.loads(out.getvalue())["hookSpecificOutput"]["permissionDecisionReason"]
        self.assertIn("prod" + DOT + "env", reason)

    def test_SECRET_MASK_AC03_install_doc_names_the_allow_and_composer_notes(self) -> None:
        text = (REPO / "docs/install.md").read_text(encoding="utf-8")
        section = text.split("## Secret files", 1)[1].split("\n## ", 1)[0]
        for pattern in NEW_PATTERNS:
            with self.subTest(pattern=pattern):
                self.assertIn(f"`{pattern}`", section)
        self.assertIn('[secrets] files = ["/auth.json"]', section)
        self.assertIn("!", section)


class InitRulesAC03Test(unittest.TestCase):
    """SECRET-MASK-AC03: init writes 104 built-in rules; a re-run on 88 adds 16."""

    def project(self, files: dict[str, str]) -> Path:
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        return make_project(root, {"pyproject.toml": '[project]\nname = "p"\n', **files})

    def deny(self, root: Path) -> list[str]:
        code, out, err = run_cli(["--root", str(root), "init", "--tools", "claude", "--json"])
        self.assertEqual(code, 0, out + err)
        data = json.loads((root / ".claude/settings.json").read_text(encoding="utf-8"))
        rules: list[str] = data["permissions"]["deny"]
        return rules

    @staticmethod
    def rules(patterns: tuple[str, ...]) -> list[str]:
        return [f"{tool}({rule_form(p)})" for p in patterns for tool in ("Read", "Edit")]

    def test_SECRET_MASK_AC03_init_writes_104_rules(self) -> None:
        rules = self.deny(self.project({}))
        self.assertEqual(len(rules), 108)  # GUARD-GAPS-THREE-AC05
        self.assertEqual(rules[88:104], self.rules(NEW_PATTERNS))

    def test_SECRET_MASK_AC03_rerun_on_88_rules_adds_only_the_16(self) -> None:
        old = self.rules(tuple(p for p in secrets.DENYLIST[:45] if p != GH_WINDOWS))
        self.assertEqual(len(old), 88)
        root = self.project({".claude/settings.json": json.dumps({"permissions": {"deny": old}})})
        rules = self.deny(root)
        self.assertEqual(rules[:88], old)
        self.assertEqual(rules[88:104], self.rules(NEW_PATTERNS))
        self.assertEqual(len(rules), 108)  # GUARD-GAPS-THREE-AC05


@POSIX_ONLY  # symlinks
class InitLinkAC04Test(unittest.TestCase):
    """SECRET-MASK-AC04: init refuses a linked `.specone` folder."""

    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.root = self.tmp / "proj"
        self.root.mkdir()
        (self.root / "pyproject.toml").write_text('[project]\nname = "p"\n', encoding="utf-8")
        self.outside = self.tmp / "outside"
        self.outside.mkdir()
        (self.outside / ".gitignore").write_text("keep\n", encoding="utf-8")

    def init(self, *extra: str) -> tuple[int, str, str]:
        return run_cli(["--root", str(self.root), "init", "--json", *extra])

    def tree(self, folder: Path) -> list[str]:
        return sorted(str(p.relative_to(folder)) for p in folder.rglob("*"))

    def assert_refused(self, name: str, extra: tuple[str, ...]) -> None:
        before_root = self.tree(self.root)
        before_out = self.tree(self.outside)
        code, out, err = self.init(*extra)
        self.assertEqual(code, 2, out + err)
        payload = json.loads(out)
        self.assertEqual(payload["schema"], "specone.error/1", out)
        self.assertIn(name, payload["error"])
        self.assertIn("real folder inside the project", payload["error"])
        self.assertEqual(self.tree(self.root), before_root)
        self.assertEqual(self.tree(self.outside), before_out)
        self.assertEqual((self.outside / ".gitignore").read_text(encoding="utf-8"), "keep\n")

    def test_SECRET_MASK_AC04_linked_specone_refused_with_and_without_dry_run(self) -> None:
        (self.root / ".specone").symlink_to(self.outside, target_is_directory=True)
        for extra in ((), ("--dry-run",)):
            with self.subTest(extra=extra):
                self.assert_refused(".specone", extra)

    def test_SECRET_MASK_AC04_linked_or_file_subfolder_refused(self) -> None:
        for sub in ("bin", "knowledge", "state", "reports"):
            for kind in ("link", "file"):
                with self.subTest(sub=sub, kind=kind):
                    self.root = self.tmp / f"proj-{sub}-{kind}"
                    (self.root / ".specone").mkdir(parents=True)
                    (self.root / "pyproject.toml").write_text("", encoding="utf-8")
                    target = self.root / ".specone" / sub
                    if kind == "link":
                        target.symlink_to(self.outside, target_is_directory=True)
                    else:
                        target.write_text("x\n", encoding="utf-8")
                    self.assert_refused(f".specone/{sub}", ())

    def test_SECRET_MASK_AC04_specone_as_a_file_refused(self) -> None:
        (self.root / ".specone").write_text("x\n", encoding="utf-8")
        self.assert_refused(".specone", ())

    def test_SECRET_MASK_AC04_missing_folders_created_as_today(self) -> None:
        (self.root / ".specone" / "knowledge").mkdir(parents=True)
        code, out, err = self.init()
        self.assertEqual(code, 0, out + err)
        for sub in ("knowledge", "state", "reports"):
            with self.subTest(sub=sub):
                self.assertTrue((self.root / ".specone" / sub).is_dir())

    def test_SECRET_MASK_AC04_planned_files_outside_the_root_skipped(self) -> None:
        (self.root / ".specone" / "knowledge").mkdir(parents=True)
        (self.root / ".specone" / "knowledge" / "apps").symlink_to(
            self.outside, target_is_directory=True
        )
        before_out = self.tree(self.outside)
        code, out, err = self.init()
        self.assertEqual(code, 0, out + err)
        payload: dict[str, Any] = json.loads(out)
        outside_warnings = [w for w in payload["warnings"] if w["code"] == "init_path_outside"]
        named = " ".join(" ".join([w["message"], *w["files"]]) for w in outside_warnings)
        self.assertIn(".specone/knowledge/apps/", named)
        self.assertEqual(self.tree(self.outside), before_out)

    def test_SECRET_MASK_AC04_planned_file_linked_outside_skipped(self) -> None:
        (self.root / ".specone").mkdir()
        (self.root / ".specone" / ".gitignore").symlink_to(self.outside / ".gitignore")
        code, out, err = self.init()
        self.assertEqual(code, 0, out + err)
        payload: dict[str, Any] = json.loads(out)
        files = [f for w in payload["warnings"] if w["code"] == "init_path_outside"
                 for f in w["files"]]  # fmt: skip
        self.assertIn(".specone/.gitignore", files)
        self.assertEqual((self.outside / ".gitignore").read_text(encoding="utf-8"), "keep\n")


if __name__ == "__main__":
    unittest.main()
