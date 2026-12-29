"""UPDATE-NOTICE, amended 2026-12-29: retry (AC01), the command (AC04), failed checks (AC05)."""

from __future__ import annotations

import datetime
import os
import socket
import ssl
import time
import unittest
import urllib.error
from email.message import Message
from pathlib import Path
from typing import Any
from unittest import mock

from specone import __version__, update
from tests.schema_check import check, load_schema
from tests.support import run_cli
from tests.test_update_notice import NEWER, UpdateCase, response

REPO = Path(__file__).resolve().parents[3]
DAY = 24 * 3600
NOON = datetime.datetime(2027, 1, 1, 12, tzinfo=datetime.UTC).timestamp()


def answering(tag: str) -> mock.Mock:
    """A `urlopen` that answers with a release tag, a new body for each call."""
    return mock.Mock(side_effect=lambda *_args, timeout=0: response(tag))


def no_request() -> mock.Mock:
    return mock.Mock(side_effect=AssertionError("no request"))


class RetryAC01Test(UpdateCase):
    def test_UPDATE_NOTICE_AC01_failure_is_tried_again_after_four_hours(self) -> None:
        opener = answering(NEWER)
        self.write_cache(checked_at=time.time() - 3.9 * 3600, latest=None)
        self.assertIsNone(self.next_json(opener)["update"])
        self.assertEqual(opener.call_count, 0)
        self.write_cache(checked_at=time.time() - 4.1 * 3600, latest=None)
        self.assertEqual(self.next_json(opener)["update"]["latest"], "99.0.0")
        self.assertEqual(opener.call_count, 1)
        # An answer of the same age is still used.
        self.write_cache(checked_at=time.time() - 4.1 * 3600, latest="v98.0.0")
        self.assertEqual(self.next_json(opener)["update"]["latest"], "98.0.0")
        self.assertEqual(opener.call_count, 1)


class BadValuesAC01Test(UpdateCase):
    def test_UPDATE_NOTICE_AC01_huge_version_shows_no_notice(self) -> None:
        with mock.patch("urllib.request.urlopen", answering(f"v{'9' * 5000}.0.0")):
            for _again in range(2):  # from GitHub, then from the cache
                self.assertIsNone(update.check({}, self.root, NOON))

    def test_UPDATE_NOTICE_AC01_failed_write_leaves_no_file(self) -> None:
        with (
            mock.patch("urllib.request.urlopen", answering(NEWER)),
            mock.patch.object(os, "replace", side_effect=OSError("denied")),
        ):
            self.assertIsNone(update.check({}, self.root, NOON))
        self.assertEqual(list(update.cache_file().parent.iterdir()), [])


def http_error(code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(update.URL, code, "raw detail", Message(), None)


CERTIFICATE = ssl.SSLCertVerificationError(1, "CERTIFICATE_VERIFY_FAILED raw detail")
CAUSES: list[tuple[BaseException, str, str]] = [
    (urllib.error.URLError(CERTIFICATE), "certificate", "certificate problem"),
    (CERTIFICATE, "certificate", "certificate problem"),
    (urllib.error.URLError(socket.gaierror(8, "raw detail")), "network", "network problem"),
    (TimeoutError("raw detail"), "network", "network problem"),
    (http_error(403), "github-limit", "GitHub limit"),
    (http_error(429), "github-limit", "GitHub limit"),
    (http_error(500), "other", "other problem"),
    (urllib.error.URLError(ssl.SSLError(1, "raw detail")), "other", "other problem"),
]


class FailedChecksAC05Test(UpdateCase):
    def failed(self, day: float, error: BaseException | None = None) -> dict[str, str] | None:
        """The notice after a failed check, `day` days after noon UTC on 2027-01-01."""
        opener = mock.Mock(side_effect=error or OSError("offline"))
        with mock.patch("urllib.request.urlopen", opener):
            return update.check({}, self.root, now=NOON + day * DAY)

    def test_UPDATE_NOTICE_AC05_third_failed_day_shows_the_line(self) -> None:
        self.assertIsNone(self.failed(0))
        self.assertIsNone(self.failed(0.25))  # the same day counts once
        self.assertIsNone(self.failed(4))  # days without a check do not reset the count
        self.assertEqual(
            self.failed(5),
            {
                "current": __version__,
                "latest": __version__,
                "text": "specone could not check for updates (network problem). Fix it: "
                "https://visieai.github.io/specone/install/#update-check-fails "
                "or turn it off: SPECONE_NO_UPDATE_CHECK=1",
                "check_failed": "network",
            },
        )

    def test_UPDATE_NOTICE_AC05_line_shows_one_whole_day_a_week(self) -> None:
        self.failed(0)
        self.failed(1)
        self.assertIsNotNone(self.failed(2))
        self.assertIsNotNone(self.failed(2.25))
        self.assertIsNone(self.failed(3))
        self.assertIsNone(self.failed(8))
        self.assertIsNotNone(self.failed(9))

    def test_UPDATE_NOTICE_AC05_cause_is_one_of_four_words(self) -> None:
        for error, cause, words in CAUSES:
            with self.subTest(error=repr(error)):
                self.cache_file().unlink(missing_ok=True)
                self.failed(0, error)
                self.failed(1, error)
                found = self.failed(2, error)
                assert found is not None
                self.assertEqual(found["check_failed"], cause)
                self.assertIn(f"({words})", found["text"])
                stored = self.cache_file().read_text(encoding="utf-8")
                self.assertNotIn("raw detail", stored + found["text"])

    def test_UPDATE_NOTICE_AC05_success_resets_the_count(self) -> None:
        self.failed(0)
        self.failed(1)
        with mock.patch("urllib.request.urlopen", answering("v0.0.1")):
            self.assertIsNone(update.check({}, self.root, now=NOON + 2 * DAY))
        self.assertIsNone(self.failed(4))
        self.assertIsNone(self.failed(5))
        self.assertIsNotNone(self.failed(6))

    def test_UPDATE_NOTICE_AC05_next_shows_it_in_text_and_json(self) -> None:
        self.write_cache(
            checked_at=time.time() - 60,
            latest=None,
            failed_days=3,
            failed_on="2026-12-01",
            cause="certificate",
        )
        payload = self.next_json(no_request())
        self.assertEqual(payload["update"]["check_failed"], "certificate")
        self.assertEqual(check(payload, load_schema("next-1")), [])
        with mock.patch("urllib.request.urlopen", no_request()):
            _code, out, _err = run_cli(["next", "--root", str(self.root)])
        lines = out.rstrip().splitlines()
        self.assertLess(lines.index(payload["update"]["text"]), len(lines) - 1)

    def test_UPDATE_NOTICE_AC05_old_or_broken_fields_count_as_not_set(self) -> None:
        good = {"failed_days": 3, "failed_on": "2027-01-01", "cause": "network"}
        now = NOON + DAY
        cases: list[tuple[dict[str, Any], bool]] = [
            (good, True),
            ({}, False),  # an older specone wrote the file
            (good | {"failed_days": "3"}, False),
            (good | {"failed_days": True}, False),
            (good | {"failed_days": -1}, False),
            (good | {"cause": "CERTIFICATE_VERIFY_FAILED"}, False),
            (good | {"cause": ["network"]}, False),
            (good | {"shown_on": "2027-01-01"}, False),
            (good | {"shown_on": "2028-01-01"}, True),  # in the future: not set
            (good | {"shown_on": 7}, True),
        ]
        for fields, shown in cases:
            with (
                self.subTest(fields=fields),
                mock.patch("urllib.request.urlopen", no_request()),
            ):
                self.write_cache(checked_at=now - 60, latest=None, **fields)
                found = update.check({}, self.root, now=now)
                self.assertEqual(found is not None, shown)

    def test_UPDATE_NOTICE_AC05_no_line_when_its_day_cannot_be_stored(self) -> None:
        self.write_cache(
            checked_at=NOON - 60, latest=None, failed_days=3, failed_on="2026-12-31", cause="other"
        )
        with mock.patch("specone.update.os.replace", side_effect=OSError("read-only")):
            self.assertIsNone(update.check({}, self.root, now=NOON))
        self.assertIsNotNone(update.check({}, self.root, now=NOON))

    def test_UPDATE_NOTICE_AC05_install_page_has_the_section(self) -> None:
        text = (REPO / "docs" / "install.md").read_text(encoding="utf-8")
        _before, found, after = text.partition("\n## Update check fails\n")
        self.assertTrue(found, "docs/install.md has no section `Update check fails`")
        section = after.split("\n## ", 1)[0]
        for words in ("Install Certificates.command", "proxy", "SPECONE_NO_UPDATE_CHECK=1"):
            self.assertIn(words, section)


class HowAC04Test(UpdateCase):
    PLUGIN = Path("/home/u/.claude/plugins/cache/specone/specone/0.31.0/cli/src/specone")
    CLAUDE = (
        "`claude plugin marketplace update specone`, then "
        "`claude plugin update specone@specone` (`--scope project` for a project install), "
        "restart, then `/specone:init` (docs/install.md)"
    )

    def setUp(self) -> None:
        super().setUp()
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_")}
        self.enterContext(mock.patch.dict(os.environ, env, clear=True))

    def launcher(self, mode: str) -> None:
        path = self.root / ".specone" / "bin" / "specone"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'MODE = "{mode}"\nTARGET = "x"\n', encoding="utf-8")

    def how(self, where: Path) -> str:
        text = update.notice_text("99.0.0", "0.31.0", where, self.root)
        head = "specone 99.0.0 is out (you have 0.31.0). Update: "
        self.assertTrue(text.startswith(head), text)
        return text[len(head) :]

    def test_UPDATE_NOTICE_AC04_plugin_names_the_launcher_only_when_it_runs_it(self) -> None:
        self.assertEqual(self.how(self.PLUGIN), self.CLAUDE)
        self.launcher("relative")
        self.assertEqual(self.how(self.PLUGIN), self.CLAUDE)
        self.launcher("plugin")
        self.assertEqual(self.how(self.PLUGIN), "`.specone/bin/specone upgrade`")

    def test_UPDATE_NOTICE_AC04_project_copy_names_the_launcher(self) -> None:
        where = self.root / "tools" / "specone" / "plugin" / "cli" / "src" / "specone"
        self.assertEqual(self.how(where), "`specone upgrade`")  # no launcher to run
        self.launcher("relative")
        self.assertEqual(self.how(where), "`.specone/bin/specone upgrade`")
        self.launcher("plugin")  # it runs the plugin, not this copy
        self.assertEqual(self.how(where), "`specone upgrade`")

    def test_UPDATE_NOTICE_AC04_other_installs_name_the_command(self) -> None:
        self.launcher("module")
        for where in (
            Path("/home/u/.local/share/uv/tools/specone/lib/python3.12/site-packages/specone"),
            self.root / ".venv" / "lib" / "python3.12" / "site-packages" / "specone",
            Path("/work/specone/plugin/cli/src/specone"),
        ):
            with self.subTest(where=str(where)):
                self.assertEqual(self.how(where), "`specone upgrade`")

    def test_UPDATE_NOTICE_AC04_plugin_found_like_init_finds_it(self) -> None:
        # A moved plugin cache (CLAUDE_CODE_PLUGIN_CACHE_DIR) is still a plugin install.
        cache = self.cache / "plugin-cache"
        where = cache / "cache" / "specone" / "specone" / "0.31.0" / "cli" / "src" / "specone"
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_PLUGIN_CACHE_DIR": str(cache)}):
            self.assertEqual(self.how(where), self.CLAUDE)


if __name__ == "__main__":
    unittest.main()
