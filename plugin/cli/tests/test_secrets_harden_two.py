"""Tests for SECRETS-HARDEN-TWO: masking, Windows path and git config gaps.

Every test name carries the AC it covers. Secret-like values are only
strings here; no fixture file holds a real secret.
"""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from specone import secrets
from specone.audit_checks import KINDS
from tests.git_support import git

VALUE = "abcd1234efgh5678"
KEY_HEAD = "-----BEGIN RSA " + "PRIVATE KEY-----"


class JsonKeyTest(unittest.TestCase):
    def test_SECRETS_HARDEN_TWO_AC01_json_key_value_is_masked(self) -> None:
        masked = secrets.mask_secret_values(f'{{"api_key": "{VALUE}"}}')
        self.assertEqual(masked, '{"api_key": "***"}')
        self.assertEqual(
            secrets.mask_secret_values(f"{{'auth_token': '{VALUE}'}}"), "{'auth_token': '***'}"
        )

    def test_SECRETS_HARDEN_TWO_AC01_other_names_are_kept(self) -> None:
        text = f'{{"name": "{VALUE}"}}'
        self.assertEqual(secrets.mask_secret_values(text), text)


class BearerTest(unittest.TestCase):
    def test_SECRETS_HARDEN_TWO_AC02_bearer_token_is_masked(self) -> None:
        self.assertEqual(
            secrets.mask_secret_values("Authorization: Bearer abcdefgh12345678xyz"),
            "Authorization: Bearer ***",
        )
        self.assertEqual(
            secrets.mask_secret_values("authorization: bearer abcdefgh12345678xyz=="),
            "authorization: bearer ***",
        )

    def test_SECRETS_HARDEN_TWO_AC02_bearer_stays_on_its_line(self) -> None:
        # Review finding bearer-crosses-newline.
        text = "the bearer\nauthenticationmechanisms are"
        self.assertEqual(secrets.mask_secret_values(text), text)

    def test_SECRETS_HARDEN_TWO_AC02_code_and_audit_kinds_unchanged(self) -> None:
        code = 'headers = {"Authorization": f"Bearer {token}"}'
        self.assertEqual(secrets.mask_secret_values(code), code)
        self.assertNotIn("bearer-token", KINDS)
        self.assertEqual(
            set(KINDS),
            {kind for kind, _pattern in secrets.SECRET_VALUE_KINDS},
        )


class CutOffKeyTest(unittest.TestCase):
    def test_SECRETS_HARDEN_TWO_AC03_key_without_end_line_is_masked(self) -> None:
        text = f"log: {KEY_HEAD}\nMIIabcdefgh\nQUJDREVGR0hJSktM\n"
        self.assertEqual(secrets.mask_secret_values(text), "log: ***\n")

    def test_SECRETS_HARDEN_TWO_AC03_short_first_line_and_json_escapes(self) -> None:
        # Review findings cut-key-short-first-run and cut-key-json-escaped-unmasked.
        short = f"{KEY_HEAD}\nMIIE\nabcdefghijklmnop\n"
        self.assertEqual(secrets.mask_secret_values(short), "***\n")
        escaped = f'{{"private_key": "{KEY_HEAD}\\nMIIEvQIBADANBgkqhkiG9w0BAQEFAASC'
        self.assertEqual(secrets.mask_secret_values(escaped), '{"private_key": "***')

    def test_SECRETS_HARDEN_TWO_AC03_needs_eight_key_characters(self) -> None:
        # Review finding cut-key-no-min-length: fewer than 8 key data characters
        # after a BEGIN line are kept; 8 across two short lines are masked.
        short = f"{KEY_HEAD}\nab\n"
        self.assertEqual(secrets.mask_secret_values(short), short)
        self.assertEqual(secrets.mask_secret_values(f"{KEY_HEAD}\nMIIE\nabcd\n"), "***\n")
        seven = f"{KEY_HEAD}\nMIIEvQI\n"
        self.assertEqual(secrets.mask_secret_values(seven), seven)

    def test_SECRETS_HARDEN_TWO_AC03_begin_line_alone_and_full_block(self) -> None:
        head = f'HEAD = "{KEY_HEAD}"'
        self.assertEqual(secrets.mask_secret_values(head), head)
        full = f"{KEY_HEAD}\nMIIabcdefgh\n-----END RSA " + "PRIVATE KEY-----\nafter"
        self.assertEqual(secrets.mask_secret_values(full), "***\nafter")


class WindowsPathTest(unittest.TestCase):
    def test_SECRETS_HARDEN_TWO_AC04_stream_and_trailing_forms_are_secret(self) -> None:
        for path in (".env::$DATA", ".env:x", "server.pem.", "server.pem ", ".ssh./id_rsa",
                     "app/.env::$DATA", "id_rsa. ."):  # fmt: skip
            with self.subTest(path=path):
                self.assertTrue(secrets.is_secret(path))

    def test_SECRETS_HARDEN_TWO_AC04_plain_files_stay_open(self) -> None:
        for path in ("notes.txt::$DATA", "README.md.", "src/app.py"):
            with self.subTest(path=path):
                self.assertFalse(secrets.is_secret(path))

    def test_SECRETS_HARDEN_TWO_AC04_raw_names_still_match(self) -> None:
        # Review finding windows-name-replaces-raw-name: the Windows form is a
        # second check, never a replacement for the name as written.
        for path in ("backup:server.pem", "keys/a:b.key", "id_rsa"):
            with self.subTest(path=path):
                self.assertTrue(secrets.is_secret(path))
        for path in ("plain:notes.txt",):
            with self.subTest(path=path):
                self.assertFalse(secrets.is_secret(path))


class FsmonitorTest(unittest.TestCase):
    def setUp(self) -> None:
        if shutil.which("git") is None:
            self.skipTest("git not installed")
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        git(self.root, "init", "-q")
        (self.root / "a.txt").write_text("a\n", encoding="utf-8")
        git(self.root, "add", "a.txt")
        self.mark = self.root / "PWNED"
        git(self.root, "config", "core.fsmonitor", f"touch '{self.mark}'; false")

    def test_SECRETS_HARDEN_TWO_AC05_git_runner_never_runs_fsmonitor(self) -> None:
        names = sorted(p.name for p in secrets.walk_files(self.root))
        self.assertIn("a.txt", names)
        self.assertEqual(secrets.git_text(self.root, "ls-files"), "a.txt")
        self.assertFalse(self.mark.exists())


if __name__ == "__main__":
    unittest.main()
