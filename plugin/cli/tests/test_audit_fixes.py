"""Tests for AUDIT-FIXES: fixcheck, raised waived findings, masking and the launcher.

Secret-like values are built from pieces at run time. The red runs of
AUDIT-FIXES-AC01 are recorded by a real `specone testrun`.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from specone import init as init_mod
from tests import SLOW_MACHINE
from tests.flow_support import json_out, spec_md, spec_rel, write_state
from tests.git_support import git
from tests.support import POSIX_ONLY, PY, make_project
from tests.test_finding_same_as import SameAsCase
from tests.test_findings import AC1, AC2, SPEC, finding
from tests.test_guard_self import render_old
from tests.test_review_cost import TEST_CMD, FixcheckCase, failing_git, fix_red_run
from tests.test_run_scope import FAILING, sha
from tests.test_secret_mask import _action_secrets, mask

REPO = Path(__file__).resolve().parents[3]
SPEC_FILE = spec_rel(SPEC)
SARIF = spec_rel(SPEC, "review.sarif")
CONFIG_FILE = ".specone/config.toml"
RED_TEST = f"# covers {AC1}\n" + FAILING.format(body="self.fail('red')")


def path_python() -> str | None:
    """The `python3` or `python` on PATH that runs, or None."""
    for name in ("python3", "python"):
        found = shutil.which(name)
        if found and subprocess.run([found, "-c", ""], capture_output=True).returncode == 0:
            return name
    return None


class RealRunCase(FixcheckCase):
    """A small fix whose red run a real `specone testrun` records."""

    def base(self, commands: str, spec: str | None = None) -> None:
        """Commits the config, the spec and the ignore file as the new `<since>`."""
        config = f'[[apps]]\nname = "app"\npath = "."\n{commands}\n'
        (self.root / CONFIG_FILE).write_text(config, encoding="utf-8")
        (self.root / ".gitignore").write_text("__pycache__/\n.specone/state/\n", encoding="utf-8")
        if spec is not None:
            (self.root / SPEC_FILE).write_text(spec, encoding="utf-8")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "settings")
        self.since = git(self.root, "rev-parse", "HEAD").strip()

    def real_red_run(self) -> dict[str, Any]:
        """Commits the failing test and runs `specone testrun DEMO --phase red`."""
        self.make_test_commit({"tests/test_fix.py": RED_TEST})
        code, payload = json_out(["testrun", SPEC, "--phase", "red", "--root", str(self.root)])
        self.assertEqual(code, 0, payload)
        return dict(payload["run"])

    def one_line_fix(self) -> None:
        """Changes one line of the app."""
        self.fix({"src/app.py": "x = 2\n" + "x = 1\n" * 59})

    def assert_accepted(self) -> None:
        """The proof and the fix both hold."""
        code, payload = self.fixcheck()
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload["reasons"], [], payload)
        self.assertIs(payload["proof_ok"], True, payload)
        self.assertIs(payload["fix_ok"], True, payload)


class RedRunAC01Test(RealRunCase):
    """AUDIT-FIXES-AC01: fixcheck accepts the spec's own test run."""

    def test_AUDIT_FIXES_AC01_real_narrowed_unittest_run_counts(self) -> None:
        python = path_python()
        if python is None:
            self.skipTest("no python3 or python on PATH")
        self.base(f'test = "{python} -m unittest"')
        run = self.real_red_run()
        self.assertEqual(run["command"], f"{python} -m unittest tests/test_fix.py")
        self.one_line_fix()
        self.assert_accepted()

    def test_AUDIT_FIXES_AC01_real_test_spec_run_counts(self) -> None:
        script = "import sys\nprint('red for', sys.argv[1])\nsys.exit(1)\n"
        (self.root / "run_spec.py").write_text(script, encoding="utf-8")
        # A literal TOML string keeps the backslashes of a Windows path.
        self.base(f"test = '{PY} run_all.py'\ntest_spec = '{PY} run_spec.py {{id}}'")
        run = self.real_red_run()
        self.assertTrue(run["command"].endswith(f"run_spec.py {SPEC}"), run)
        self.one_line_fix()
        self.assert_accepted()

    def test_AUDIT_FIXES_AC01_scope_and_command_are_both_needed(self) -> None:
        scoped = f"run-spec {SPEC}"
        commands = f'test = "{TEST_CMD}"\ntest_spec = "run-spec {{id}}"'
        own = spec_md(SPEC, app="app").replace("owner: tester\n", "owner: tester\ntest: pytest\n")
        both = {"command": scoped, "command_sha256": sha(scoped), "scope": "spec"}
        for name, spec, extra, accepted in (
            ("both", None, both, True),
            ("another command", None, {**both, "command_sha256": sha("true")}, False),
            ("no scope", None, {**both, "scope": None}, False),
            ("another front matter test", own, both, False),
        ):
            with self.subTest(name=name):
                self.base(commands + f"\n# {name}", spec)
                self.put_run(fix_red_run(self.make_test_commit(), **extra))
                self.one_line_fix()
                if accepted:
                    self.assert_accepted()
                else:
                    code, payload = self.fixcheck()
                    self.assertEqual(self.assert_failed(payload, code), ["run_command"])
                self.reset()

    def test_AUDIT_FIXES_AC01_uncommitted_config_or_spec_fails_every_run(self) -> None:
        def edit(rel: str) -> None:
            path = self.root / rel
            path.write_text(path.read_text(encoding="utf-8") + "\n# more\n", encoding="utf-8")

        def staged(rel: str) -> None:
            before = (self.root / rel).read_bytes()
            edit(rel)
            git(self.root, "add", rel)
            (self.root / rel).write_bytes(before)

        def hidden(rel: str, flag: str) -> None:
            git(self.root, "update-index", flag, rel)
            edit(rel)

        for rel in (CONFIG_FILE, SPEC_FILE):
            for name, change in (
                ("changed", edit),
                ("staged", staged),
                ("skip-worktree", lambda rel: hidden(rel, "--skip-worktree")),
                ("assume-unchanged", lambda rel: hidden(rel, "--assume-unchanged")),
            ):
                with self.subTest(file=rel, change=name):
                    self.good_proof()  # the app's own `test`, which counts without the change
                    change(rel)
                    code, payload = self.fixcheck()
                    self.assertIn("run_command", self.assert_failed(payload, code))
                    git(self.root, "update-index", "--no-skip-worktree", rel)
                    git(self.root, "update-index", "--no-assume-unchanged", rel)
                    self.reset()

    def test_AUDIT_FIXES_AC01_untracked_config_or_failed_git_fails_every_run(self) -> None:
        for marker in ("cat-file", "--quiet"):
            with self.subTest(git=marker):
                self.good_proof()
                with failing_git(marker):
                    code, payload = self.fixcheck()
                self.assertIn("run_command", self.assert_failed(payload, code))
                self.reset()
        config = (self.root / CONFIG_FILE).read_bytes()
        for ignored in (False, True):
            with self.subTest(ignored=ignored):
                git(self.root, "rm", "-q", "--cached", "--ignore-unmatch", CONFIG_FILE)
                (self.root / ".gitignore").write_text(
                    f"{CONFIG_FILE}\n" if ignored else "# none\n", encoding="utf-8"
                )
                git(self.root, "add", ".gitignore")
                git(self.root, "commit", "-q", "-m", "config not in git")
                self.since = git(self.root, "rev-parse", "HEAD").strip()
                self.good_proof()
                code, payload = self.fixcheck()
                self.assertIn("run_command", self.assert_failed(payload, code))
                self.reset()  # removes the untracked config
                (self.root / CONFIG_FILE).parent.mkdir(exist_ok=True)
                (self.root / CONFIG_FILE).write_bytes(config)


class OwnSarifAC02Test(RealRunCase):
    """AUDIT-FIXES-AC02: the size check leaves out the spec's own review.sarif."""

    def add_review(self, summary: str = "The query is built from input.") -> None:
        """Records two findings with a real `specone findings add`."""
        items = [finding(summary=summary), finding(slug="other", severity="minor")]
        code, payload = self.add("security", items)
        self.assertEqual(code, 0, payload)
        for path in self.root.glob("input*.json"):
            path.unlink()

    def test_AUDIT_FIXES_AC02_own_sarif_untracked_or_tracked_is_left_out(self) -> None:
        self.base(f'test = "{TEST_CMD}"')
        self.add_review()
        lines = len((self.root / SARIF).read_text(encoding="utf-8").splitlines())
        self.assertGreater(lines, 40)  # over the fix's line limit on its own
        self.good_proof()
        self.one_line_fix()
        self.assertIn(f"?? {SARIF}", git(self.root, "status", "--porcelain"))
        self.assert_accepted()
        git(self.root, "add", SARIF)
        git(self.root, "checkout", "-q", "--", "src/app.py")
        git(self.root, "commit", "-q", "-m", "review", "--", SARIF)
        self.since = git(self.root, "rev-parse", "HEAD").strip()
        with (self.root / SARIF).open("a", encoding="utf-8", newline="\n") as handle:
            handle.write("\n" * 50)
        self.put_run(fix_red_run(self.make_test_commit({"tests/test_two.py": f"# {AC1}\n"})))
        self.one_line_fix()
        self.assert_accepted()

    def test_AUDIT_FIXES_AC02_sarif_elsewhere_or_in_the_test_commit_counts(self) -> None:
        big = "{}\n" * 77
        for rel in ("specs/features/other/review.sarif", "review.sarif"):
            with self.subTest(file=rel):
                self.good_proof()
                self.fix({rel: big})
                _code, payload = self.fixcheck()
                self.assertIs(payload["proof_ok"], True, payload)
                self.assertEqual(payload["reasons"], ["fix_lines"], payload)
                self.reset()
        commit = self.make_test_commit({"tests/test_fix.py": f"# {AC1}\n", SARIF: big})
        self.put_run(fix_red_run(commit))
        code, payload = self.fixcheck()
        self.assertIn("other_files_in_commit", self.assert_failed(payload, code))


class RaisedSeverityAC03Test(SameAsCase):
    """AUDIT-FIXES-AC03: a raised severity opens a new finding."""

    def report(self, severity: str, ac: str | None = None, **fields: Any) -> dict[str, Any]:
        """One security report of the shared slug and file; returns the payload."""
        return self.ok_add("security", [finding(severity=severity, ac=ac, **fields)])

    def waived_minor(self) -> dict[str, Any]:
        """Stores F1 as a waived minor; returns the stored finding."""
        self.report("minor")
        code, payload = self.waive("F1", "--by", "anna", "--reason", "accepted risk")
        self.assertEqual(code, 0, payload)
        return self.stored(payload)

    def test_AUDIT_FIXES_AC03_higher_severity_opens_f2_and_blocks(self) -> None:
        for ac in (None, AC1):
            with self.subTest(ac=ac):
                self.sarif.unlink(missing_ok=True)
                first = self.waived_minor()
                payload = self.report("blocker", ac, summary="Now it is exploitable.")
                self.assertEqual(payload["added"], ["F2"])
                self.assertEqual(payload["open_blockers"], ["F2"])
                self.assertEqual(self.stored(payload), first)
                self.assertEqual(self.stored(payload, "F2")["status"], "open")
        write_state(self.root, SPEC, state="reviewing")
        code, payload = self.move("verifying")
        self.assertEqual(code, 1, payload)
        self.assertIn("open_blockers", json.dumps(payload))

    def test_AUDIT_FIXES_AC03_covered_reports_change_nothing(self) -> None:
        first = self.waived_minor()
        for severity, ac in (("nit", None), ("minor", None), ("minor", AC1)):
            with self.subTest(severity=severity, ac=ac):
                payload = self.report(severity, ac, summary="Other words.", line=7)
                self.assertEqual(payload["added"], [])
                self.assertEqual(payload["findings"], [first])
        self.report("major", AC1)
        code, payload = self.waive("F2", "--by", "anna", "--reason", "known")
        self.assertEqual(code, 0, payload)
        both = payload["findings"]
        for severity, ac in (("major", AC2), ("minor", None), ("major", AC1)):
            with self.subTest(severity=severity, ac=ac, waived="F1, F2"):
                payload = self.report(severity, ac)
                self.assertEqual((payload["added"], payload["findings"]), ([], both))
        self.assertEqual(self.report("blocker", AC1)["added"], ["F3"])

    def test_AUDIT_FIXES_AC03_later_rounds_find_f2_again(self) -> None:
        self.waived_minor()
        self.assertEqual(self.report("major", AC1)["added"], ["F2"])
        payload = self.report("blocker", AC2, summary="Seen again.")  # rule 3
        self.assertEqual(payload["added"], [])
        second = self.stored(payload, "F2")
        self.assertEqual(
            (second["ac"], second["severity"], second["summary"], second["status"]),
            (AC2, "blocker", "Seen again.", "open"),
        )
        payload = self.report("minor", AC1)  # rule 2: covered by F1
        self.assertEqual(payload["added"], [])
        self.assertEqual(self.stored(payload, "F2"), second)
        payload = self.report("major", AC1)  # F2 is a blocker, higher than the report
        self.assertEqual(payload["added"], ["F3"])

    def test_AUDIT_FIXES_AC03_a_finding_named_in_the_run_is_not_taken(self) -> None:
        self.waived_minor()
        self.report("major", AC1)
        run = [finding(severity="blocker", ac=AC2), finding(severity="major", ac=AC1)]
        payload = self.ok_add("security", run)
        self.assertEqual(payload["added"], ["F3"])
        self.assertEqual(self.stored(payload, "F2")["ac"], AC1)
        # F3 is the only one left for the third report: a fixed claim names F2.
        claim = {"lens": "security", "fixed": True, "same_as": "F2", "evidence": "src/db.py:42 ok"}
        payload = self.ok_add("security", [claim, finding(severity="blocker", ac=None)])
        self.assertEqual(payload["added"], [])
        self.assertEqual(self.stored(payload, "F2")["ac"], AC1)
        self.assertIsNone(self.stored(payload, "F3")["ac"])

    def test_AUDIT_FIXES_AC03_task_reviews_keep_to_their_own_task(self) -> None:
        def report(task: str, severity: str, ac: str) -> dict[str, Any]:
            item = finding(lens="task", severity=severity, ac=ac)
            code, payload = self.add_task(task, [item])
            self.assertEqual(code, 0, payload)
            return payload

        report("1.1", "minor", AC1)
        self.waive("F1", "--by", "anna", "--reason", "known")
        self.assertEqual(report("1.2", "major", AC1)["added"], ["F2"])
        self.assertEqual(report("1.2", "major", AC2)["added"], [])
        self.assertEqual(report("1.3", "major", AC1)["added"], ["F3"])

    def test_AUDIT_FIXES_AC03_same_as_f2_with_the_waived_key(self) -> None:
        first = self.waived_minor()
        self.report("blocker", AC1)
        payload = self.report("major", None, same_as="F2")  # the key of F1
        self.assertEqual((payload["added"], self.stored(payload)), ([], first))
        self.assertEqual(self.stored(payload, "F2")["severity"], "major")
        self.assertIsNone(self.stored(payload, "F2")["ac"])
        self.report("blocker", AC1)  # F2 takes AC1 again
        two = [finding(severity="blocker", ac=a) for a in (AC1, AC2)]
        self.assertEqual(self.ok_add("security", two)["added"], ["F3"])
        before = self.sarif.read_bytes()
        refused = self.add("security", [finding(ac=AC2, same_as="F2")])  # the key of open F3
        self.assert_refused(refused, before, 1, "collision")


VALUE = "hunter2" + "hunter2"
QUOTE_VALUE = "it's-a-" + "long-one"
# Each case: the text with `<v>` for the value, and the masked text.
CODE_FORMS: tuple[tuple[str, str], ...] = (
    ('password: str = "<v>"', 'password: str = "***"'),
    ('const apiKey: string = "<v>";', 'const apiKey: string = "***";'),
    ("let password: &str = '<v>';", "let password: &str = '***';"),
    ('key: Dict[str, str] = "<v>"', 'key: *** str] = "***"'),
    ('token: str | None = "<v>"', 'token: str | None = "***"'),
    ('token: str|None = "<v>"', 'token: *** = "***"'),
    ('token: T |null = "<v>"', 'token: T |null = "***"'),
    ('password: str="<v>"', "password: ***"),
    ('password := "<v>"', 'password := "***"'),
    ('password:="<v>");', "password:***"),
    ('var password string = "<v>"', 'var password string = "***"'),
    ('const password string = "<v>"', 'const password string = "***"'),
    ('os.environ["API_KEY"] = "<v>"', 'os.environ["API_KEY"] = "***"'),
    ("os.environ['API_KEY']='<v>'", "os.environ['API_KEY']='***'"),
    ('os.environ.setdefault("API_KEY", "<v>")', 'os.environ.setdefault("API_KEY", "***")'),
    ("os.getenv('API_KEY','<v>')", "os.getenv('API_KEY','***')"),
    ('os.environ.get("API_KEY", "<v>")', 'os.environ.get("API_KEY", "***")'),
    ("'password' => '<v>',", "'password' => '***',"),
    ('{\\"password\\": \\"<v>\\"}', '{\\"password\\": \\"***\\"}'),
)
CODE_UNCHANGED: tuple[str, ...] = (
    'password := os.Getenv("DB_PASSWORD")',
    "password: str = None",
    "password: str = get_password()",
    'password: str = "short"',
    'os.getenv("REGION", "northwest12")',
    'os.environ.get("REGION", "northwest12")',
    'os.environ.get("API_KEY")',
    'os.environ.get("API_KEY", "short")',
    'config.get("API_KEY", "northwest12")',
    'const port string = "northwest12"',
    'region: str|None = "northwest12"',
    'def login(password: str, name: str = "northwest12")',
    'port: int = "northwest12"',
    "'title' => 'northwest12'",
    '{\\"name\\": \\"northwest12\\"}',
    'token => "northwest12"',
    'os.environ["API_KEY"] == "northwest12"',
    'The password: see docs = "northwest12"',
    'Keep const and password rules apart = "northwest12"',
    'if token:\n    label = "northwest12"',
)


class CodeFormsAC04Test(unittest.TestCase):
    """AUDIT-FIXES-AC04: more code assignments are masked, in both copies."""

    def assert_masked(self, text: str, want: str) -> None:
        for copy, func in (("cli", mask), ("action", _action_secrets().mask_secret_values)):
            with self.subTest(copy=copy, text=text):
                self.assertEqual(func(text), want)

    def test_AUDIT_FIXES_AC04_each_form_is_masked_and_the_name_stays(self) -> None:
        for text, want in CODE_FORMS:
            self.assert_masked(text.replace("<v>", VALUE), want)
        # A type of 8 or more characters goes with the last pass, as today.
        self.assert_masked(f'token: Final[str] = "{VALUE}"', 'token: *** = "***"')
        # The default of a call given to a secret name; the last pass takes the call's start.
        self.assert_masked(f'password = os.getenv("PW", "{VALUE}")', 'password = *** "***")')
        self.assert_masked(f'password = os.environ.get("PW", "{VALUE}")', 'password = *** "***")')

    def test_AUDIT_FIXES_AC04_a_value_with_spaces_is_masked_whole(self) -> None:
        # The pass for unquoted values may take a quote or a part of the value first.
        words = "correct horse battery"
        for text, want in (
            (f'password: str|None="{words}"', "password: ***"),
            (f'password=os.environ.get("PW","{words}")', "password=***)"),
            (
                'const password string = "abc token=12345678 rest"',
                'const password string = "***"',
            ),
            (
                'x = os.environ.get("API_KEY", "Zm9vkeyYmFyZm9v==").strip()',
                'x = os.environ.get("API_KEY", "***',
            ),
        ):
            for copy, func in (("cli", mask), ("action", _action_secrets().mask_secret_values)):
                with self.subTest(copy=copy, text=text):
                    masked = func(text)
                    self.assertTrue(masked.startswith(want.rstrip(")")), masked)
                    for word in ("horse", "battery", "rest", "Zm9v"):
                        self.assertNotIn(word, masked)

    def test_AUDIT_FIXES_AC04_no_text_before_a_form_uncovers_its_value(self) -> None:
        # Review F13 to F15: a pass may take a quote, a backslash or a name first.
        before = (
            "",
            'echo "token:" $USER ',
            'log("token:", user, ',
            "'token': ' ",
            '"password": " ',
            "token = login(",
            "token: getToken({",
            'log("user:", token=f(',
            "don't use a key=",
        )
        plain = (('password = "<v>"', ""), ('password="<v>"', ""))
        for prefix in before:
            for form, _want in CODE_FORMS + plain:
                other = "it's a horse" if "'<v>" not in form else 'a "horse" too'
                for value in (VALUE, "horse battery horse", other):
                    text = prefix + form.replace("<v>", value)
                    for copy, func in (
                        ("cli", mask),
                        ("action", _action_secrets().mask_secret_values),
                    ):
                        masked = func(text)
                        if "horse" in masked or "hunter2" in masked:
                            self.fail(f"{copy}: {text!r} gives {masked!r}")

    def test_AUDIT_FIXES_AC04_a_default_equal_to_the_name_keeps_the_name(self) -> None:
        for call in ("os.environ.get", "os.getenv"):
            self.assert_masked(
                f'{call}("SECRET_KEY", "SECRET_KEY")', f'{call}("SECRET_KEY", "***")'
            )

    def test_AUDIT_FIXES_AC04_the_same_text_on_another_line_stays(self) -> None:
        self.assert_masked(
            'const password string = "northwest12"\nregion = "northwest12"',
            'const password string = "***"\nregion = "northwest12"',
        )

    def test_AUDIT_FIXES_AC04_value_with_the_other_or_an_escaped_quote(self) -> None:
        for form in (
            'password: str = "{}"',
            'password := "{}"',
            'os.environ["API_KEY"] = "{}"',
            'os.getenv("API_KEY", "{}")',
            'os.environ.get("API_KEY", "{}")',
            'const password string = "{}"',
            '"password" => "{}"',
        ):
            self.assert_masked(form.format(QUOTE_VALUE), form.format("***"))
            self.assert_masked(form.format('ab\\"cd-' + "efgh"), form.format("***"))
        escaped = '{{\\"password\\": \\"{}\\"}}'
        self.assert_masked(escaped.format(QUOTE_VALUE), escaped.format("***"))

    def test_AUDIT_FIXES_AC04_lookalikes_stay(self) -> None:
        for text in CODE_UNCHANGED:
            self.assert_masked(text, text)

    def test_CLI_FINDINGS_AC04_plain_value_with_the_other_quote(self) -> None:
        # Release audit FA-04: a plain assignment, also inside another quoted value.
        self.assert_masked(f'DB_PASSWORD = "{QUOTE_VALUE}"', 'DB_PASSWORD = "***"')
        self.assert_masked('password=\'say-"hi"-' + "now'", "password='***'")
        self.assert_masked(f"cmd = \"password='{VALUE}'\"", "cmd = \"password='***'\"")
        self.assert_masked(
            f"x: str = \"token: str = '{VALUE}'\"", "x: str = \"token: str = '***'\""
        )

    def test_CLI_FINDINGS_AC04_a_wider_value_never_uncovers_the_next_secret(self) -> None:
        # Review F2, F3: masked before AUDIT-FIXES; a closing quote read as an opening one.
        for form in (
            'ask(prompt="Enter token:", password="{}")',
            'log("token:", user[\'id\'], password="{}")',
            "{{ key_dir = 'C:\\certs\\', password = '{}' }}",
        ):
            for copy, func in (("cli", mask), ("action", _action_secrets().mask_secret_values)):
                with self.subTest(copy=copy, form=form):
                    self.assertNotIn(VALUE, func(form.format(VALUE)))

    def test_CLI_FINDINGS_AC04_a_label_that_ends_in_a_colon_hides_no_secret(self) -> None:
        # Review F4: the label's closing quote was read as the start of a value.
        for form in (
            'log("token:", user, password="{}")',
            "log('Enter token: ', user, password = '{}')",
            'log("token:", user, password: str = "{}")',
            'log("token:", os.environ.get("API_KEY", "{}"))',
            'log("key=", region, "secret:", region, password="{}")',
            # The other reading: the first value ends in `key=` and closes there.
            'api_key="Zm9vkeyYmFy=", password="{}"',
            'api_key="Zm9vkeyYmFy=", region=\'x\', password="{}"',
        ):
            for copy, func in (("cli", mask), ("action", _action_secrets().mask_secret_values)):
                with self.subTest(copy=copy, form=form):
                    masked = func(form.format(VALUE))
                    self.assertNotIn(VALUE, masked)
                    self.assertNotIn("Zm9v", masked)

    def test_AUDIT_FIXES_AC04_one_megabyte_of_near_matches_within_five_seconds(self) -> None:
        near = (
            "password: str = 'x",
            'token: Dict[str, "',
            "var key string ",
            'os.environ["API_KEY"] = "x',
            'getenv("API_KEY", "x',
            'password = os.environ.get("API_KEY", "x',
            "const key string ",
            "token: str|None",
            'log("token:", user, password="',
            "'password' => 'x",
            '{\\"password\\": \\"x',
            "key-key-key-",
            "key: a.a.a.a[[[[[[[[",
        )
        line = " ".join(near)
        texts = (
            (line + "\n") * (1_000_000 // len(line)),
            line * (1_000_000 // len(line)),  # one line
            "password: " + " " * 1_000_000,
            "key-" * 250_000,
            'const key string = "northwest12"\n' + '\\"' * 20_000,  # 12 s when quadratic
            'key="' * 200_000,
            'key="abcdefgh key=' * 55_000,
            'key="' + "token: a|" * 110_000,
            'key="' + "const key " * 100_000,
        )
        for copy, func in (("cli", mask), ("action", _action_secrets().mask_secret_values)):
            for number, text in enumerate(texts):
                with self.subTest(copy=copy, text=number):
                    start = time.process_time()
                    func(text)
                    self.assertLess(time.process_time() - start, 5.0 * SLOW_MACHINE)


REAL_CLI = REPO / "plugin/cli/bin/specone"
LAUNCHER = ".specone/bin/specone"
TEMPLATE = REPO / "plugin/cli/src/specone/templates/launcher.tmpl"
MODES = ("relative", "plugin", "absolute", "module")


class LauncherAC05Test(unittest.TestCase):
    """AUDIT-FIXES-AC05: the launcher loads no module from its own folder."""

    def launcher(self, mode: str) -> tuple[Path, dict[str, str]]:
        """A project with a launcher in one mode and empty modules next to it."""
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        make_project(root, {f".specone/bin/{n}.py": "" for n in ("re", "json", "glob")})
        env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE_", "SPECONE_"))}
        env.update(CLAUDE_CONFIG_DIR=str(root / "none"), PYTHONDONTWRITEBYTECODE="1")
        target = "specone"
        if mode == "relative":
            (root / "tools").mkdir()
            start = f"import runpy\nrunpy.run_path({str(REAL_CLI)!r}, run_name='__main__')\n"
            (root / "tools/cli.py").write_text(start, encoding="utf-8")
            target = "../../tools/cli.py"
        elif mode == "absolute":
            target = str(REAL_CLI)
        elif mode == "plugin":
            env["CLAUDE_PLUGIN_ROOT"] = str(REPO / "plugin")
        else:  # no `specone` command on PATH: this Python's module
            env["PYTHONPATH"] = str(REPO / "plugin/cli/src")
            env["SPECONE_LAUNCHER"] = "1"
        path = root / LAUNCHER
        text = init_mod.render_launcher(init_mod.Launcher(mode, target))  # type: ignore[arg-type]
        path.write_text(text, encoding="utf-8", newline="\n")
        path.chmod(0o755)
        return path, env

    def assert_works(self, path: Path, env: dict[str, str], start: list[str]) -> None:
        """`--version` exits 0 and `guard` refuses a call that reads a secret file."""

        def run(*args: str, text: str = "") -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                [*start, str(path), *args],
                input=text,
                cwd=path.parents[2],
                env=env,
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )

        version = run("--version")
        self.assertEqual(version.returncode, 0, version.stderr)
        self.assertIn("specone", version.stdout)
        call = {
            "hook_event_name": "PreToolUse",
            "cwd": str(path.parents[2]),
            "tool_name": "Bash",
            "tool_input": {"command": "cat ." + "env"},
        }
        guard = run("guard", "--host", "codex", text=json.dumps(call))
        self.assertIn('"deny"', guard.stdout.replace("'", '"'), guard.stderr)

    def test_AUDIT_FIXES_AC05_python_start_works_in_every_mode(self) -> None:
        for mode in MODES:
            with self.subTest(mode=mode):
                self.assert_works(*self.launcher(mode), [sys.executable])

    @POSIX_ONLY
    def test_AUDIT_FIXES_AC05_program_start_works_in_every_mode(self) -> None:
        for mode in MODES:
            with self.subTest(mode=mode):
                self.assert_works(*self.launcher(mode), [])

    def test_AUDIT_FIXES_AC05_cli_starts_with_p_and_never_i(self) -> None:
        path, env = self.launcher("absolute")
        fake = path.parents[2] / "flags.py"
        fake.write_text("import sys\nprint(sys.flags.safe_path, sys.flags.isolated)\n")
        env["SPECONE_CLI"] = str(fake)
        done = subprocess.run(
            [sys.executable, str(path)], env=env, capture_output=True, text=True, check=False
        )
        self.assertEqual(done.stdout.split(), ["True", "0"], done.stderr)
        text = path.read_text(encoding="utf-8")
        self.assertIn('exec $py -P "$0" "$@"', text)
        self.assertNotIn('"-I"', text)

    def test_AUDIT_FIXES_AC05_older_python_starts_the_cli_without_p(self) -> None:
        # Only the CLI prints the version message, so it must still start there.
        path, env = self.launcher("absolute")
        code = compile(path.read_text(encoding="utf-8"), str(path), "exec")
        calls: list[list[str]] = []

        def start(*args: Any) -> int:
            calls.append(list(args[-1]))
            return 0

        with (
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch.object(sys, "path", [str(path.parent), *sys.path]),
            mock.patch.object(sys, "argv", [str(path), "--version"]),
            mock.patch.object(sys, "version_info", (3, 9, 6)),
            mock.patch.object(os, "execv", start),
            mock.patch.object(subprocess, "call", start),
        ):
            try:
                exec(code, {"__name__": "__main__", "__file__": str(path)})  # noqa: S102
            except SystemExit as done:  # Windows runs the CLI as a child
                self.assertEqual(done.code, 0)
            self.assertNotIn(str(path.parent), sys.path)
        self.assertEqual(calls, [[sys.executable, str(REAL_CLI), "--version"]])

    def test_AUDIT_FIXES_AC05_init_rewrites_the_version_before(self) -> None:
        folder = Path(__file__).resolve().parent / "fixtures/launchers"
        copies = [f.read_bytes() for f in folder.glob("*.tmpl")]
        self.assertIn(TEMPLATE.read_bytes(), copies)
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        make_project(root, {})
        chosen = init_mod.choose_launcher(root, init_mod.default_cli_bin(), {})
        before = (folder / "03f8b266.tmpl").read_text(encoding="utf-8")
        self.assertNotEqual(before, TEMPLATE.read_text(encoding="utf-8"))
        path = root / LAUNCHER
        path.parent.mkdir(parents=True)
        path.write_text(render_old(before, chosen), encoding="utf-8")
        planned, warning = init_mod._launcher_file(root, chosen)
        self.assertEqual((planned.action, warning), ("update", None))
        self.assertEqual(planned.content, init_mod.render_launcher(chosen))


if __name__ == "__main__":
    unittest.main()
