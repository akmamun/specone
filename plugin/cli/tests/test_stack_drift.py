"""Tests for noticing apps the stack config does not cover (spec: STACK-DRIFT).

Every test name carries the AC it covers. The new check is reached through
`specone validate --json`, so a missing check fails as an assertion, not as
an import error. Tests that prove an issue is absent first show that the
same project reports it in the case the AC says it must, so they cannot pass
before the check exists.
"""

from __future__ import annotations

import json
import re
import tempfile
import tomllib
import unittest
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from tests.flow_support import json_out, spec_md, spec_rel, write_state
from tests.support import POSIX_ONLY, make_project, run_cli
from tests.test_plugin_files import normalize
from tests.test_skill_spec import section
from tests.test_stack import patched_today
from tests.test_upgrade import OLD_STATE
from tests.test_validate import spec_file, spec_text

CONFIG = ".specone/config.toml"
ROOT_APP = '[[apps]]\nname = "core"\npath = "."\n'
PYPROJECT = '[project]\nname = "core"\nrequires-python = ">=3.11"\n'
PACKAGE_JSON = '{"name": "web", "version": "1.0.0"}\n'
GO_MOD = "module example.com/svc\n\ngo 1.22\n"
# The app name rule of `specone init` (init.APP_NAME_RE).
SAFE_APP_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
# Every character a suggested command may hold when it names an app.
SAFE_COMMAND = re.compile(r"^[A-Za-z0-9 ._-]+$")
NEW_APP_HINT = (
    "specone stack detect --write, or add the folder to ignore_apps in .specone/config.toml"
)


def issues_of(payload: Mapping[str, Any], code: str) -> list[dict[str, Any]]:
    """Returns the issues of a validate payload with one code.

    Args:
        payload: The decoded `specone.validate/1` payload.
        code: The issue code to keep.

    Returns:
        The matching issues, in payload order.
    """
    return [i for i in payload.get("issues", []) if i.get("code") == code]


class StackDriftCase(unittest.TestCase):
    """Base class with project and validate helpers."""

    def project(self, files: Mapping[str, str | bytes]) -> Path:
        """Writes a temporary project.

        Args:
            files: POSIX paths mapped to their content; a root Python app
                (`pyproject.toml`) and a config listing it are added unless
                given.

        Returns:
            The resolved project root.
        """
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        all_files: dict[str, str | bytes] = {CONFIG: ROOT_APP, "pyproject.toml": PYPROJECT}
        all_files.update(files)
        return make_project(tmp, all_files)

    def validate(self, root: Path, *args: str) -> tuple[int, dict[str, Any]]:
        """Runs `specone validate --root <root> --json <args>`.

        Args:
            root: The project root.
            *args: More arguments (spec IDs, flags).

        Returns:
            The exit code and the decoded stdout.
        """
        return json_out(["validate", "--root", str(root), *args])

    def detect(self, root: Path, *args: str) -> tuple[int, dict[str, Any]]:
        """Runs `specone stack detect --root <root> --json <args>`.

        Args:
            root: The project root.
            *args: More arguments (`--write`, `--confirmed`, `--app`).

        Returns:
            The exit code and the decoded stdout.
        """
        return json_out(["stack", "detect", "--root", str(root), *args])

    def snapshot(self, root: Path) -> dict[str, bytes]:
        """Returns every file under `.specone/` with its bytes."""
        base = root / ".specone"
        return {
            p.relative_to(root).as_posix(): p.read_bytes() for p in base.rglob("*") if p.is_file()
        }

    def new_app_issues(self, root: Path, *args: str) -> list[dict[str, Any]]:
        """Runs validate and returns its `stack_new_app` issues.

        Args:
            root: The project root.
            *args: More arguments (spec IDs, flags).

        Returns:
            The `stack_new_app` issues.
        """
        return issues_of(self.validate(root, *args)[1], "stack_new_app")

    def assert_languages_in_order(self, message: str, expected: list[str]) -> None:
        """Asserts a message names exactly these languages, in this order.

        Args:
            message: The issue message.
            expected: The languages that must appear, in order.
        """
        positions = [message.find(lang) for lang in expected]
        self.assertNotIn(-1, positions, f"languages {expected} not all in {message!r}")
        self.assertEqual(positions, sorted(positions), f"order of {expected} in {message!r}")
        for other in {"Python", "Node", "Go"} - set(expected):
            self.assertNotIn(other, message, f"{other} is not in this folder: {message!r}")


class NewAppWarningAC01Test(StackDriftCase):
    """STACK-DRIFT-AC01: validate warns about a new app."""

    def test_STACK_DRIFT_AC01_one_issue_per_folder_in_path_order(self) -> None:
        # STACK-DRIFT-AC01
        root = self.project({"svc/go.mod": GO_MOD, "apps/web/package.json": PACKAGE_JSON})
        issues = self.new_app_issues(root)
        self.assertEqual(
            [i.get("file") for i in issues],
            ["apps/web/package.json", "svc/go.mod"],
            f"one stack_new_app per uncovered folder, in path order: {issues}",
        )
        for issue in issues:
            self.assertEqual(issue["severity"], "warning")
            self.assertIsNone(issue["spec_id"])
            self.assertIsNone(issue["line"])
            self.assertEqual(issue["hint"], NEW_APP_HINT)
        self.assertIn("apps/web", issues[0]["message"])
        self.assertIn("svc", issues[1]["message"])
        self.assert_languages_in_order(issues[0]["message"], ["Node"])
        self.assert_languages_in_order(issues[1]["message"], ["Go"])

    def test_STACK_DRIFT_AC01_first_manifest_and_every_language(self) -> None:
        # STACK-DRIFT-AC01: file is the first manifest in detect_app order;
        # the message names Python, Node, Go in that order.
        root = self.project(
            {
                "multi/go.mod": GO_MOD,
                "multi/package.json": PACKAGE_JSON,
                "multi/pyproject.toml": PYPROJECT,
            }
        )
        issues = self.new_app_issues(root)
        self.assertEqual(len(issues), 1, f"one issue for multi: {issues}")
        self.assertEqual(issues[0]["file"], "multi/pyproject.toml")
        self.assertIn("multi", issues[0]["message"])
        self.assert_languages_in_order(issues[0]["message"], ["Python", "Node", "Go"])

    def test_STACK_DRIFT_AC01_long_folder_path_file_not_cut(self) -> None:
        # STACK-DRIFT-AC01: the issue `file` is the real manifest path, also
        # when the folder path is longer than 200 characters (review F24).
        folder = "apps/" + "x" * 200
        manifest = f"{folder}/package.json"
        self.assertGreater(len(manifest), 200)
        issues = self.new_app_issues(self.project({manifest: PACKAGE_JSON}))
        self.assertEqual(
            [i.get("file") for i in issues],
            [manifest],
            f"the whole manifest path, not cut: {issues}",
        )

    def test_STACK_DRIFT_AC01_python_manifest_order(self) -> None:
        # STACK-DRIFT-AC01: setup.py comes before requirements*.txt, and
        # requirements files are taken by name.
        root = self.project(
            {
                "a/requirements.txt": "requests\n",
                "a/setup.py": "from setuptools import setup\nsetup()\n",
                "b/requirements.txt": "requests\n",
                "b/requirements-dev.txt": "pytest\n",
                "c/package.json": PACKAGE_JSON,
                "c/requirements.txt": "requests\n",
            }
        )
        issues = self.new_app_issues(root)
        self.assertEqual(
            [i.get("file") for i in issues],
            ["a/setup.py", "b/requirements-dev.txt", "c/requirements.txt"],
            f"first manifest per folder: {issues}",
        )
        self.assert_languages_in_order(issues[0]["message"], ["Python"])
        self.assert_languages_in_order(issues[2]["message"], ["Python", "Node"])

    def test_STACK_DRIFT_AC01_stdlib_package_names_its_init(self) -> None:
        # STACK-DRIFT-AC01: a stdlib package's file is its __init__.py.
        root = self.project(
            {
                "tools/kit/__init__.py": "",
                "tools/kit/core.py": "X = 1\n",
                "tools/tests/test_core.py": "import unittest\n",
            }
        )
        # CLI-INIT-AC08: a Python app with a manifest holds the package, so the
        # root here has none.
        (root / "pyproject.toml").unlink()
        issues = self.new_app_issues(root)
        self.assertEqual([i.get("file") for i in issues], ["tools/kit/__init__.py"], issues)
        self.assertIn("tools", issues[0]["message"])
        self.assert_languages_in_order(issues[0]["message"], ["Python"])

    def test_STACK_DRIFT_AC01_covered_folders_give_no_issue(self) -> None:
        # STACK-DRIFT-AC01: a folder equal to an [[apps]] path (as
        # apps_from_config reads it) is covered; skipped folders never count.
        config = ROOT_APP + '\n[[apps]]\nname = "svc"\npath = "svc/"\n'
        root = self.project(
            {
                CONFIG: config,
                "svc/go.mod": GO_MOD,
                "web/package.json": PACKAGE_JSON,
                "web/node_modules/dep/package.json": PACKAGE_JSON,
                ".hidden/go.mod": GO_MOD,
                "a/b/c/go.mod": GO_MOD,
            }
        )
        issues = self.new_app_issues(root)
        self.assertEqual([i.get("file") for i in issues], ["web/package.json"], issues)

    def test_STACK_DRIFT_AC01_exit_code_unchanged(self) -> None:
        # STACK-DRIFT-AC01: the warning does not change the exit code, also
        # when another issue is an error.
        bad_spec = {spec_file("alpha"): spec_text("ALPHA", drop=("owner",))}
        for extra in ({}, bad_spec):
            with self.subTest(with_error=bool(extra)):
                plain_code, _ = self.validate(self.project(dict(extra)))
                code, payload = self.validate(self.project({**extra, "svc/go.mod": GO_MOD}))
                self.assertEqual(len(issues_of(payload, "stack_new_app")), 1, payload)
                self.assertEqual(code, plain_code)

    def test_STACK_DRIFT_AC01_no_issue_with_spec_ids(self) -> None:
        # STACK-DRIFT-AC01: with spec IDs, no stack_new_app is reported.
        root = self.project({spec_file("alpha"): spec_text("ALPHA"), "svc/go.mod": GO_MOD})
        self.assertEqual(len(self.new_app_issues(root)), 1, "without spec IDs it is reported")
        self.assertEqual(self.new_app_issues(root, "ALPHA"), [])

    def test_STACK_DRIFT_AC01_no_issue_without_apps_entry(self) -> None:
        # STACK-DRIFT-AC01: with no [[apps]] entry, no stack_new_app.
        with_apps = self.project({"svc/go.mod": GO_MOD})
        self.assertEqual(len(self.new_app_issues(with_apps)), 1, "with [[apps]] it is reported")
        without = self.project({CONFIG: "", "svc/go.mod": GO_MOD})
        self.assertEqual(self.new_app_issues(without), [])

    def test_STACK_DRIFT_AC01_rejected_apps_entry_gives_no_issue(self) -> None:
        # STACK-DRIFT-AC01 (constraints): an [[apps]] entry that
        # apps_from_config rejects gives no stack_new_app.
        valid = self.project({"svc/go.mod": GO_MOD})
        self.assertEqual(len(self.new_app_issues(valid)), 1, "a valid entry reports it")
        rejected = self.project({CONFIG: '[[apps]]\nname = "core"\n', "svc/go.mod": GO_MOD})
        self.assertEqual(self.new_app_issues(rejected), [])

    @POSIX_ONLY
    def test_STACK_DRIFT_AC01_text_output_has_no_control_characters(self) -> None:
        # STACK-DRIFT-AC01 (review F22): a new folder whose name holds ESC and
        # BEL is named in the text output of validate and next with each
        # control character written as `\xNN` (as validate's _quote does).
        folder = "evil\x1b[31mred\x07"
        try:
            root = self.project({f"{folder}/go.mod": GO_MOD})
        except OSError:
            self.skipTest("the filesystem refuses control characters in folder names")
        self.assertEqual(len(self.new_app_issues(root)), 1, "the folder is a new app")
        for argv in (["validate", "--root", str(root)], ["next", "--root", str(root)]):
            with self.subTest(command=argv[0]):
                _code, out, err = run_cli(argv)
                text = out + err
                self.assertNotIn("\x1b", text, f"raw ESC in the {argv[0]} text output")
                self.assertNotIn("\x07", text, f"raw BEL in the {argv[0]} text output")
                self.assertIn("\\x1b", text, f"{argv[0]} does not show ESC as \\x1b")


class IgnoreAppsAC07Test(StackDriftCase):
    """STACK-DRIFT-AC07: the owner declines a folder (validate part)."""

    def test_STACK_DRIFT_AC07_ignored_folder_counts_as_covered(self) -> None:
        # STACK-DRIFT-AC07
        files = {"examples/demo/package.json": PACKAGE_JSON, "svc/go.mod": GO_MOD}
        plain = self.new_app_issues(self.project(files))
        self.assertEqual(
            [i.get("file") for i in plain],
            ["examples/demo/package.json", "svc/go.mod"],
            "without ignore_apps both folders are reported",
        )
        config = 'ignore_apps = ["examples/demo"]\n\n' + ROOT_APP
        root = self.project({CONFIG: config, **files})
        _, payload = self.validate(root)
        self.assertEqual(
            [i.get("file") for i in issues_of(payload, "stack_new_app")], ["svc/go.mod"]
        )
        self.assertEqual(issues_of(payload, "ignore_apps_invalid"), [])

    def test_STACK_DRIFT_AC07_invalid_ignore_apps_warns_and_is_ignored(self) -> None:
        # STACK-DRIFT-AC07: ignore_apps that is not a list of strings is
        # ignored and reported as ignore_apps_invalid.
        for value in ('"examples/demo"', '["examples/demo", 3]', "7"):
            with self.subTest(value=value):
                config = f"ignore_apps = {value}\n\n" + ROOT_APP
                root = self.project({CONFIG: config, "examples/demo/package.json": PACKAGE_JSON})
                plain_code, _ = self.validate(self.project({"examples/demo/package.json": "{}"}))
                code, payload = self.validate(root)
                invalid = issues_of(payload, "ignore_apps_invalid")
                self.assertEqual(len(invalid), 1, f"one ignore_apps_invalid: {payload}")
                self.assertEqual(invalid[0]["severity"], "warning")
                self.assertIsNone(invalid[0]["spec_id"])
                self.assertEqual(invalid[0]["file"], CONFIG)
                self.assertIsNone(invalid[0]["line"])
                self.assertIn("ignore_apps", invalid[0]["message"])
                self.assertEqual(
                    [i.get("file") for i in issues_of(payload, "stack_new_app")],
                    ["examples/demo/package.json"],
                    "the invalid key is ignored, so the folder is still new",
                )
                self.assertEqual(code, plain_code)


WEB_APP = '\n[[apps]]\nname = "web"\npath = "web"\n'
WEB_PACKAGE_JSON = (
    '{"name": "web", "version": "1.0.0", "packageManager": "pnpm@8.1.0",'
    ' "engines": {"node": ">=18"}}\n'
)
CONFIRMED = "status: confirmed 2026-12-01"


def stack_file(app: str) -> str:
    """Returns the path of an app's stack.md, relative to the project root."""
    return f".specone/knowledge/apps/{app}/stack.md"


def stack_md(
    app: str,
    runtimes: list[tuple[str, str]],
    manager: tuple[str, str] | None,
    status: str = CONFIRMED,
    *,
    test_command: str = "-",
    extra: str = "",
) -> str:
    """Builds a stack.md in the layout `specone stack detect` writes.

    Args:
        app: The app name.
        runtimes: Runtime rows as (name, value).
        manager: The package manager row as (name, version), or None.
        status: The last line.
        test_command: The `test` cell of the Commands table.
        extra: More Markdown put before the status line.

    Returns:
        The stack.md text.
    """
    out = [
        f"# Stack: {app}",
        "",
        "<!-- source: specone stack detect, updated: 2026-12-01 -->",
        "",
        f"- App: `{app}`",
        "- Detected: 2026-12-01",
        "",
        "## Runtime",
        "",
        "| Name | Value | Source |",
        "|---|---|---|",
    ]
    out += [f"| {name} | {value} | manifest:1 |" for name, value in runtimes]
    out += ["", "## Package manager", "", "| Name | Version | Source |", "|---|---|---|"]
    if manager is not None:
        out.append(f"| {manager[0]} | {manager[1]} | package.json:1 |")
    out += [
        "",
        "## Commands",
        "",
        "| Command | Run |",
        "|---|---|",
        f"| test | {test_command} |",
        "| lint | - |",
        "| typecheck | - |",
        "",
    ]
    if extra:
        out += [extra, ""]
    out.append(status)
    return "\n".join(out) + "\n"


def stands_alone(text: str, token: str) -> bool:
    """Tells whether `token` appears in `text` not glued to other word characters."""
    pattern = r"(?<![\w@.=<>~^-])" + re.escape(token) + r"(?![\w@.-])"
    return re.search(pattern, text) is not None


class StackChangedAC02Test(StackDriftCase):
    """STACK-DRIFT-AC02: validate warns about a changed stack."""

    def changed_issues(self, root: Path, *args: str) -> list[dict[str, Any]]:
        """Runs validate and returns its `stack_changed` issues.

        Args:
            root: The project root.
            *args: More arguments (spec IDs, flags).

        Returns:
            The `stack_changed` issues.
        """
        return issues_of(self.validate(root, *args)[1], "stack_changed")

    def assert_issue_shape(self, issue: Mapping[str, Any], app: str) -> None:
        """Asserts the fixed fields of a `stack_changed` issue.

        Args:
            issue: The issue.
            app: The app it is about.
        """
        self.assertEqual(issue["severity"], "warning")
        self.assertIsNone(issue["spec_id"])
        self.assertEqual(issue["file"], stack_file(app))
        self.assertIsNone(issue["line"])
        self.assertEqual(issue["hint"], f"specone stack detect --app {app} --write")
        self.assertIn(app, issue["message"])

    def test_STACK_DRIFT_AC02_runtime_differs(self) -> None:
        # STACK-DRIFT-AC02: the runtime in stack.md differs from the detected one.
        root = self.project({stack_file("core"): stack_md("core", [("python", ">=3.10")], None)})
        issues = self.changed_issues(root)
        self.assertEqual(len(issues), 1, f"one stack_changed for core: {issues}")
        self.assert_issue_shape(issues[0], "core")
        message = issues[0]["message"]
        self.assertIn(">=3.10", message, "the value as it is in stack.md")
        self.assertIn(">=3.11", message, "the value as detected")

    def test_STACK_DRIFT_AC02_package_manager_differs(self) -> None:
        # STACK-DRIFT-AC02: the package manager version differs.
        root = self.project(
            {
                CONFIG: ROOT_APP + WEB_APP,
                "web/package.json": WEB_PACKAGE_JSON,
                stack_file("web"): stack_md("web", [("node", ">=18")], ("pnpm", "7.0.0")),
            }
        )
        issues = self.changed_issues(root)
        self.assertEqual(len(issues), 1, f"one stack_changed for web: {issues}")
        self.assert_issue_shape(issues[0], "web")
        self.assertIn("7.0.0", issues[0]["message"])
        self.assertIn("8.1.0", issues[0]["message"])

    def test_STACK_DRIFT_AC02_one_issue_per_app(self) -> None:
        # STACK-DRIFT-AC02: one issue per app whose stack changed.
        root = self.project(
            {
                CONFIG: ROOT_APP + WEB_APP,
                "web/package.json": WEB_PACKAGE_JSON,
                stack_file("core"): stack_md("core", [("python", ">=3.10")], None),
                stack_file("web"): stack_md("web", [("node", ">=16")], ("pnpm", "8.1.0")),
            }
        )
        issues = self.changed_issues(root)
        self.assertEqual(
            sorted(i.get("file") for i in issues),
            [stack_file("core"), stack_file("web")],
            f"one stack_changed per app: {issues}",
        )
        for issue in issues:
            self.assert_issue_shape(issue, "core" if "core" in issue["file"] else "web")

    def test_STACK_DRIFT_AC02_value_on_one_side_shows_dash(self) -> None:
        # STACK-DRIFT-AC02: a runtime or package manager on only one side
        # differs and shows `-` on the other.
        web = {CONFIG: ROOT_APP + WEB_APP, "web/package.json": WEB_PACKAGE_JSON}
        cases: dict[str, tuple[str, dict[str, str], list[str]]] = {
            "manager only detected": (
                "web",
                {**web, stack_file("web"): stack_md("web", [("node", ">=18")], None)},
                ["pnpm", "8.1.0"],
            ),
            "manager only in stack.md": (
                "core",
                {stack_file("core"): stack_md("core", [("python", ">=3.11")], ("uv", "0.4.0"))},
                ["uv", "0.4.0"],
            ),
            "runtime only in stack.md": (
                "web",
                {
                    **web,
                    stack_file("web"): stack_md(
                        "web", [("node", ">=18"), ("deno", "1.40")], ("pnpm", "8.1.0")
                    ),
                },
                ["deno", "1.40"],
            ),
        }
        for label, (app, files, shown) in cases.items():
            with self.subTest(case=label):
                issues = self.changed_issues(self.project(files))
                self.assertEqual(len(issues), 1, f"{label}: one stack_changed: {issues}")
                self.assert_issue_shape(issues[0], app)
                message = issues[0]["message"]
                for value in shown:
                    self.assertIn(value, message)
                self.assertTrue(
                    stands_alone(message, "-"), f"{label}: `-` for the missing side: {message!r}"
                )

    def test_STACK_DRIFT_AC02_long_message_names_every_value(self) -> None:
        # STACK-DRIFT-AC02: every differing value is named, also when the
        # joined message is longer than 200 characters (review F24).
        extra = [(f"runtime{i}", f"{i}.0.0-" + "v" * 30) for i in range(6)]
        files = {
            CONFIG: ROOT_APP + WEB_APP,
            "web/package.json": WEB_PACKAGE_JSON,
            stack_file("web"): stack_md("web", [("node", ">=18"), *extra], ("pnpm", "8.1.0")),
        }
        issues = self.changed_issues(self.project(files))
        self.assertEqual(len(issues), 1, f"one stack_changed for web: {issues}")
        message = issues[0]["message"]
        self.assertGreater(len(message), 200, message)
        for name, value in extra:
            self.assertIn(name, message, f"{name} is named: {message!r}")
            self.assertIn(value, message, f"{value} is named whole: {message!r}")
        self.assertFalse(message.endswith("..."), f"message is cut: {message!r}")

    def test_STACK_DRIFT_AC02_exit_code_unchanged(self) -> None:
        # STACK-DRIFT-AC02: the warning does not change the exit code, also
        # when another issue is an error.
        bad_spec = {spec_file("alpha"): spec_text("ALPHA", drop=("owner",))}
        changed = {stack_file("core"): stack_md("core", [("python", ">=3.10")], None)}
        same = {stack_file("core"): stack_md("core", [("python", ">=3.11")], None)}
        for extra in ({}, bad_spec):
            with self.subTest(with_error=bool(extra)):
                plain_code, plain = self.validate(self.project({**extra, **same}))
                self.assertEqual(issues_of(plain, "stack_changed"), [])
                code, payload = self.validate(self.project({**extra, **changed}))
                self.assertEqual(len(issues_of(payload, "stack_changed")), 1, payload)
                self.assertEqual(code, plain_code)

    def test_STACK_DRIFT_AC02_dependencies_and_test_command_not_reported(self) -> None:
        # STACK-DRIFT-AC02: a difference only in dependencies or in the test
        # command is not reported (also an old stack.md with a Dependencies table).
        changed = self.project({stack_file("core"): stack_md("core", [("python", ">=3.10")], None)})
        self.assertEqual(len(self.changed_issues(changed)), 1, "a runtime change is reported")
        old_deps = (
            "## Dependencies\n\n"
            "| Name | Group | Constraint | Resolved | Source | Resolved from |\n"
            "|---|---|---|---|---|---|\n"
            "| requests | main | >=2 | 2.31.0 | pyproject.toml:4 | - |"
        )
        deps_md = (
            "# Dependencies: core\n\n## Dependencies\n\n"
            "| Name | Group | Constraint | Resolved | Source | Resolved from |\n"
            "|---|---|---|---|---|---|\n"
            "| flask | main | >=3 | 3.0.0 | pyproject.toml:4 | - |\n\n"
            f"{CONFIRMED}\n"
        )
        root = self.project(
            {
                stack_file("core"): stack_md(
                    "core", [("python", ">=3.11")], None, test_command="pytest", extra=old_deps
                ),
                ".specone/knowledge/apps/core/stack-deps.md": deps_md,
            }
        )
        self.assertEqual(self.changed_issues(root), [])

    def test_STACK_DRIFT_AC02_no_issue_without_confirmed_readable_stack_md(self) -> None:
        # STACK-DRIFT-AC02: an app with no stack.md, an unreadable one or one
        # with `status: unconfirmed` gets no stack_changed.
        changed = self.project({stack_file("core"): stack_md("core", [("python", ">=3.10")], None)})
        self.assertEqual(len(self.changed_issues(changed)), 1, "a confirmed one is reported")
        unreadable = stack_md("core", [("python", ">=3.10")], None).encode("utf-8")
        cases: dict[str, dict[str, str | bytes]] = {
            "missing": {},
            "unconfirmed": {
                stack_file("core"): stack_md(
                    "core", [("python", ">=3.10")], None, "status: unconfirmed"
                )
            },
            "not UTF-8": {stack_file("core"): b"\xff\xfe" + unreadable},
            "a folder": {stack_file("core") + "/keep.txt": "x\n"},
        }
        for label, files in cases.items():
            with self.subTest(case=label):
                self.assertEqual(self.changed_issues(self.project(files)), [], label)


NEW_APP_FILES: dict[str, str | bytes] = {
    "svc/go.mod": GO_MOD,
    "apps/web/package.json": PACKAGE_JSON,
}


class NextNewAppsAC04Test(StackDriftCase):
    """STACK-DRIFT-AC04 and AC07: next names the step that adds new apps."""

    def next_step(self, root: Path) -> dict[str, Any]:
        """Runs `specone next --json` with no spec ID.

        Args:
            root: The project root.

        Returns:
            The decoded `specone.next/1` payload (exit code 0 asserted).
        """
        code, payload = json_out(["next", "--root", str(root)])
        self.assertEqual(code, 0, payload)
        return payload

    def assert_new_app_step(self, payload: Mapping[str, Any], folders: list[str]) -> None:
        """Asserts the payload is the new-apps step naming these folders in order.

        Args:
            payload: The `specone next` payload.
            folders: The new folders, in path order.
        """
        self.assertIsNone(payload.get("spec_id"), payload)
        self.assertEqual(payload.get("action"), "init", payload)
        self.assertEqual(payload.get("cli_command"), "specone stack detect --write", payload)
        reason = str(payload.get("reason", ""))
        positions = [reason.find(folder) for folder in folders]
        self.assertNotIn(-1, positions, f"reason names {folders}: {reason!r}")
        self.assertEqual(positions, sorted(positions), f"path order of {folders}: {reason!r}")

    def test_STACK_DRIFT_AC04_step_fields(self) -> None:
        # STACK-DRIFT-AC04: spec_id null, action init, reason names the new
        # folders in path order, command the init skill, cli_command fixed.
        payload = self.next_step(self.project(NEW_APP_FILES))
        self.assert_new_app_step(payload, ["apps/web", "svc"])
        self.assertEqual(payload.get("command"), "/specone:init", payload)

    def test_STACK_DRIFT_AC04_reason_names_every_long_folder(self) -> None:
        # STACK-DRIFT-AC04: the reason names every new folder, in path order
        # and not cut, also when the list is longer than 200 characters
        # (review F24).
        folders = [f"apps/service-{i:02d}-" + "n" * 15 for i in range(10)]
        self.assertGreater(len(", ".join(folders)), 200)
        files: dict[str, str | bytes] = {f"{f}/package.json": PACKAGE_JSON for f in folders}
        payload = self.next_step(self.project(files))
        self.assert_new_app_step(payload, folders)
        reason = str(payload.get("reason", ""))
        self.assertNotIn("...", reason, f"the folder list is cut: {reason!r}")

    def test_STACK_DRIFT_AC04_command_is_the_placed_init_skill(self) -> None:
        # STACK-DRIFT-AC04: command names the init skill as the other init
        # steps do (skill_ref).
        skill = {".claude/skills/specone-init/SKILL.md": "---\nname: specone-init\n---\n"}
        payload = self.next_step(self.project({**NEW_APP_FILES, **skill}))
        self.assert_new_app_step(payload, ["apps/web", "svc"])
        self.assertEqual(payload.get("command"), "/specone-init", payload)

    def test_STACK_DRIFT_AC04_confirmed_stack_does_not_hide_new_apps(self) -> None:
        # STACK-DRIFT-AC04: a confirmed stack.md is no unconfirmed-stack
        # step, so the new-apps step applies.
        stack = {stack_file("core"): "# Stack\n\n" + CONFIRMED + "\n"}
        payload = self.next_step(self.project({**NEW_APP_FILES, **stack}))
        self.assert_new_app_step(payload, ["apps/web", "svc"])

    def test_STACK_DRIFT_AC04_each_earlier_step_wins(self) -> None:
        # STACK-DRIFT-AC04: an upgrade init step, a spec step, an adopt step
        # or an unconfirmed-stack step is returned instead.
        self.assert_new_app_step(self.next_step(self.project(NEW_APP_FILES)), ["apps/web", "svc"])
        cases: dict[str, tuple[dict[str, str | bytes], tuple[str | None, str, str]]] = {
            "upgrade": (
                {
                    spec_rel("DEMO"): spec_md("DEMO"),
                    spec_rel("DEMO", "state.json"): json.dumps(OLD_STATE),
                },
                (None, "init", "specone init"),
            ),
            "adopt": (
                {".specify/memory/constitution.md": "# x\n"},
                (None, "adopt", ""),
            ),
            "unconfirmed stack": (
                {stack_file("core"): "# Stack\n\nstatus: unconfirmed\n"},
                (None, "init", "specone stack detect --app core --write --confirmed"),
            ),
        }
        for label, (extra, (spec_id, action, cli_command)) in cases.items():
            with self.subTest(earlier=label):
                payload = self.next_step(self.project({**NEW_APP_FILES, **extra}))
                self.assertEqual(payload.get("spec_id"), spec_id, payload)
                self.assertEqual(payload.get("action"), action, payload)
                self.assertNotEqual(payload.get("cli_command"), "specone stack detect --write")
                if cli_command:
                    self.assertEqual(payload.get("cli_command"), cli_command, payload)

    def test_STACK_DRIFT_AC04_spec_step_wins(self) -> None:
        # STACK-DRIFT-AC04: a spec step is returned instead.
        self.assert_new_app_step(self.next_step(self.project(NEW_APP_FILES)), ["apps/web", "svc"])
        root = self.project({**NEW_APP_FILES, spec_rel("DEMO"): spec_md("DEMO")})
        write_state(root, "DEMO", state="draft")
        payload = self.next_step(root)
        self.assertEqual((payload.get("spec_id"), payload.get("action")), ("DEMO", "review spec"))

    def test_STACK_DRIFT_AC04_prove_step_wins(self) -> None:
        # STACK-DRIFT-AC04: the prove step (host specs adopted and current)
        # is returned instead of the new-apps step.
        from tests.adopt_support import LOGIN_PLAN, SP_LOGIN

        self.assert_new_app_step(self.next_step(self.project(NEW_APP_FILES)), ["apps/web", "svc"])
        root = self.project({**NEW_APP_FILES, SP_LOGIN: LOGIN_PLAN})
        code, _out, err = run_cli(["--root", str(root), "adopt"])
        self.assertEqual(code, 0, err)
        payload = self.next_step(root)
        self.assertEqual((payload.get("spec_id"), payload.get("action")), (None, "prove"))
        self.assertEqual(payload.get("cli_command"), "specone validate --require-tests", payload)

    def test_STACK_DRIFT_AC04_rejected_or_missing_apps_entry_gives_no_step(self) -> None:
        # STACK-DRIFT-AC04 (with AC01 constraints): no step without a valid
        # [[apps]] entry; the plain spec step follows.
        self.assert_new_app_step(self.next_step(self.project(NEW_APP_FILES)), ["apps/web", "svc"])
        for label, config in (("rejected", '[[apps]]\nname = "core"\n'), ("none", "")):
            with self.subTest(config=label):
                payload = self.next_step(self.project({**NEW_APP_FILES, CONFIG: config}))
                self.assertEqual(payload.get("action"), "spec", payload)
                self.assertIsNone(payload.get("spec_id"), payload)

    def test_STACK_DRIFT_AC07_ignored_folder_gives_no_step(self) -> None:
        # STACK-DRIFT-AC07: an ignored folder counts as covered in next.
        demo = {"examples/demo/package.json": PACKAGE_JSON}
        self.assert_new_app_step(self.next_step(self.project(demo)), ["examples/demo"])
        config = 'ignore_apps = ["examples/demo"]\n\n' + ROOT_APP
        payload = self.next_step(self.project({**demo, CONFIG: config}))
        self.assertEqual(payload.get("action"), "spec", payload)
        self.assertNotIn("examples/demo", json.dumps(payload))

    def test_STACK_DRIFT_AC07_ignored_folder_left_out_of_step(self) -> None:
        # STACK-DRIFT-AC07: other new folders still give the step, without
        # the ignored one.
        config = 'ignore_apps = ["examples/demo"]\n\n' + ROOT_APP
        files = {CONFIG: config, "examples/demo/package.json": PACKAGE_JSON, "svc/go.mod": GO_MOD}
        payload = self.next_step(self.project(files))
        self.assert_new_app_step(payload, ["svc"])
        self.assertNotIn("examples/demo", payload.get("reason", ""))

    def test_STACK_DRIFT_AC07_invalid_ignore_apps_is_ignored_in_next(self) -> None:
        # STACK-DRIFT-AC07: ignore_apps that is not a list of strings is
        # ignored, so the folder is still new.
        config = 'ignore_apps = "examples/demo"\n\n' + ROOT_APP
        files = {CONFIG: config, "examples/demo/package.json": PACKAGE_JSON}
        self.assert_new_app_step(self.next_step(self.project(files)), ["examples/demo"])


def deps_file(app: str) -> str:
    """Returns the path of an app's stack-deps.md, relative to the project root."""
    return f".specone/knowledge/apps/{app}/stack-deps.md"


def last_line(text: str) -> str:
    """Returns the last non-empty line of a text."""
    lines = [line for line in text.splitlines() if line.strip()]
    return lines[-1].strip() if lines else ""


class DetectWriteAddsAppsAC05Test(StackDriftCase):
    """STACK-DRIFT-AC05 and AC07: `stack detect --write` adds the new apps."""

    def config_text(self, root: Path) -> str:
        """Returns the project's config text."""
        return (root / CONFIG).read_text(encoding="utf-8")

    def config_apps(self, root: Path) -> list[dict[str, Any]]:
        """Returns the `[[apps]]` entries of the project's config.

        Args:
            root: The project root.

        Returns:
            The entries, in file order (the test fails when the text is not TOML).
        """
        try:
            data = tomllib.loads(self.config_text(root))
        except tomllib.TOMLDecodeError:
            self.fail(f"config is not TOML: {self.config_text(root)!r}")
        apps = data.get("apps", [])
        return apps if isinstance(apps, list) else []

    def init_entries(self, files: Mapping[str, str]) -> dict[str, dict[str, Any]]:
        """Runs `specone init` on a fresh project and returns its app entries.

        Args:
            files: The project files (no config).

        Returns:
            The `[[apps]]` entries `specone init` writes, by path, without name.
        """
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        for rel, content in files.items():
            (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            (tmp / rel).write_text(content, encoding="utf-8", newline="\n")
        code, _out, err = run_cli(["--root", str(tmp), "init"])
        self.assertEqual(code, 0, err)
        entries = tomllib.loads((tmp / CONFIG).read_text(encoding="utf-8")).get("apps", [])
        return {e["path"]: {k: v for k, v in e.items() if k != "name"} for e in entries}

    def test_STACK_DRIFT_AC05_blocks_appended_in_path_order(self) -> None:
        # STACK-DRIFT-AC05: one [[apps]] block per new folder, in path order,
        # appended at the end; no other config line changes; config in
        # `updated`. Without --write or with --app, nothing is added.
        old = '# my config\n[knowledge]\nmode = "common"\n\n' + ROOT_APP
        root = self.project({CONFIG: old, **NEW_APP_FILES})
        for args in ((), ("--app", "core", "--write")):
            with self.subTest(args=args):
                code, _ = self.detect(root, *args)
                self.assertEqual(code, 0)
                self.assertEqual(self.config_text(root), old, f"nothing added with {args}")
        code, payload = self.detect(root, "--write")
        self.assertEqual(code, 0, payload)
        new = self.config_text(root)
        self.assertTrue(new.startswith(old), f"old lines kept as they were: {new!r}")
        self.assertEqual(
            [(a.get("name"), a.get("path")) for a in self.config_apps(root)],
            [("core", "."), ("web", "apps/web"), ("svc", "svc")],
        )
        self.assertIn(CONFIG, payload.get("updated", []), payload)

    def test_STACK_DRIFT_AC05_block_written_as_init_writes_it(self) -> None:
        # STACK-DRIFT-AC05: name, path, kind and the detected commands, as
        # `specone init` writes one.
        root = self.project(NEW_APP_FILES)
        code, payload = self.detect(root, "--write")
        self.assertEqual(code, 0, payload)
        added = {a.get("path"): a for a in self.config_apps(root)[1:]}
        expected = self.init_entries(
            {"pyproject.toml": PYPROJECT, **{k: str(v) for k, v in NEW_APP_FILES.items()}}
        )
        self.assertEqual(sorted(added), ["apps/web", "svc"], self.config_text(root))
        for path in ("apps/web", "svc"):
            with self.subTest(path=path):
                entry = {k: v for k, v in added[path].items() if k != "name"}
                self.assertEqual(entry, expected[path])
        self.assertEqual(added["svc"].get("test"), "go test ./...")

    def test_STACK_DRIFT_AC05_name_falls_back_to_path(self) -> None:
        # STACK-DRIFT-AC05: a find_apps name already in [[apps]] gives the
        # path with `/` replaced by `-`.
        clash = {"apps/web/package.json": '{"name": "core", "version": "1.0.0"}\n'}
        root = self.project(clash)
        code, payload = self.detect(root, "--write")
        self.assertEqual(code, 0, payload)
        self.assertEqual(
            [(a.get("name"), a.get("path")) for a in self.config_apps(root)],
            [("core", "."), ("apps-web", "apps/web")],
        )

    def test_STACK_DRIFT_AC05_name_gets_number_suffix(self) -> None:
        # STACK-DRIFT-AC05: when both names are taken, `-2`, `-3`, ... is
        # appended.
        web = {"web/package.json": PACKAGE_JSON, "lib/go.mod": GO_MOD, "tools/go.mod": GO_MOD}
        cases = {
            "-2": (ROOT_APP + '\n[[apps]]\nname = "web"\npath = "lib"\n', "web-2"),
            "-3": (
                ROOT_APP
                + '\n[[apps]]\nname = "web"\npath = "lib"\n'
                + '\n[[apps]]\nname = "web-2"\npath = "tools"\n',
                "web-3",
            ),
        }
        for label, (config, name) in cases.items():
            with self.subTest(suffix=label):
                root = self.project({CONFIG: config, **web})
                code, payload = self.detect(root, "--write")
                self.assertEqual(code, 0, payload)
                added = [a for a in self.config_apps(root) if a.get("path") == "web"]
                self.assertEqual([a.get("name") for a in added], [name], self.config_text(root))

    def test_STACK_DRIFT_AC05_name_not_given_twice_in_one_run(self) -> None:
        # STACK-DRIFT-AC05: a name given to another new app in this run is
        # taken too.
        files = {"a-b/go.mod": GO_MOD, "a/b/package.json": '{"name": "a-b", "version": "1.0.0"}\n'}
        root = self.project(files)
        code, payload = self.detect(root, "--write")
        self.assertEqual(code, 0, payload)
        added = {a.get("path"): a.get("name") for a in self.config_apps(root)[1:]}
        self.assertEqual(sorted(added), ["a-b", "a/b"], self.config_text(root))
        self.assertEqual(sorted(added.values()), ["a-b", "a-b-2"])

    def test_STACK_DRIFT_AC05_new_apps_unconfirmed_also_with_confirmed(self) -> None:
        # STACK-DRIFT-AC05: a new app is never confirmed in the run that adds
        # it; configured apps are confirmed with --confirmed (CLI-STACK-AC04).
        root = self.project(NEW_APP_FILES)
        code, payload = self.detect(root, "--write", "--confirmed")
        self.assertEqual(code, 0, payload)
        written = payload.get("written", [])
        for app in ("web", "svc"):
            for rel in (stack_file(app), deps_file(app)):
                with self.subTest(file=rel):
                    self.assertIn(rel, written, payload)
                    self.assertTrue((root / rel).is_file(), f"{rel} written")
                    self.assertEqual(last_line((root / rel).read_text()), "status: unconfirmed")
        core = (root / stack_file("core")).read_text(encoding="utf-8")
        self.assertTrue(last_line(core).startswith("status: confirmed"), core)

    def test_STACK_DRIFT_AC05_apps_list_leaves_new_apps_out(self) -> None:
        # STACK-DRIFT-AC05 (constraints): the JSON `apps` list does not list
        # the new folders; their stack files are in `written`.
        root = self.project(NEW_APP_FILES)
        code, payload = self.detect(root, "--write")
        self.assertEqual(code, 0, payload)
        self.assertIn(stack_file("svc"), payload.get("written", []), payload)
        self.assertEqual([a.get("name") for a in payload.get("apps", [])], ["core"])

    def test_STACK_DRIFT_AC05_bad_result_writes_nothing(self) -> None:
        # STACK-DRIFT-AC05: when the new config text does not parse as TOML
        # (an inline `apps` array cannot take a [[apps]] block), nothing is
        # written and the exit code is 1.
        inline = 'apps = [{ name = "core", path = "." }]\n'
        root = self.project({CONFIG: inline, **NEW_APP_FILES})
        before = self.snapshot(root)
        code, _out, _err = run_cli(["stack", "detect", "--root", str(root), "--json", "--write"])
        self.assertEqual(code, 1, "a bad config result exits 1")
        self.assertEqual(self.snapshot(root), before, "nothing under .specone/ is written")

    def test_STACK_DRIFT_AC05_duplicate_names_write_nothing(self) -> None:
        # STACK-DRIFT-AC05: when the new config text does not list every old
        # and new app exactly once (two old entries share a name), nothing is
        # written and the exit code is 1.
        config = ROOT_APP + '\n[[apps]]\nname = "core"\npath = "lib"\n'
        root = self.project({CONFIG: config, "lib/go.mod": GO_MOD, "svc/go.mod": GO_MOD})
        before = self.snapshot(root)
        code, _out, _err = run_cli(["stack", "detect", "--root", str(root), "--json", "--write"])
        self.assertEqual(code, 1, "a config that lists an app twice exits 1")
        self.assertEqual(self.snapshot(root), before, "nothing under .specone/ is written")

    def test_STACK_DRIFT_AC05_root_app_named_after_root_folder(self) -> None:
        # STACK-DRIFT-AC05: the new root app (path `.`) takes its find_apps
        # name, which is the root folder's own name without a package.json
        # name; when that is taken, the path name for `.` is the root folder's
        # name too, so `-2` follows.
        svc = {"svc/go.mod": GO_MOD, "pyproject.toml": PYPROJECT}
        for label, sub_name, suffix in (("free", "svc", ""), ("taken", None, "-2")):
            with self.subTest(root_name=label):
                tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
                root = tmp / "myproj"
                name = sub_name or root.name
                config = f'[[apps]]\nname = "{name}"\npath = "svc"\n'
                make_project(root, {CONFIG: config, **svc})
                code, payload = self.detect(root, "--write")
                self.assertEqual(code, 0, payload)
                self.assertEqual(
                    [(a.get("name"), a.get("path")) for a in self.config_apps(root)],
                    [(name, "svc"), (f"myproj{suffix}", ".")],
                    self.config_text(root),
                )

    @POSIX_ONLY
    def test_STACK_DRIFT_AC05_unsafe_folder_name_gets_safe_app_name(self) -> None:
        # STACK-DRIFT-AC05 (review F21, CWE-78): a new folder whose name is no
        # safe app name gets a name matching init.APP_NAME_RE in its [[apps]]
        # block, and the commands specone then suggests for it (next
        # cli_command, stack_changed hint) hold only safe characters.
        for folder in ("bad name;x", "a$b"):
            with self.subTest(folder=folder):
                try:
                    root = self.project({f"{folder}/go.mod": GO_MOD})
                except OSError:
                    self.skipTest("the filesystem refuses this folder name")
                code, payload = self.detect(root, "--write")
                self.assertEqual(code, 0, payload)
                added = [a for a in self.config_apps(root) if a.get("path") == folder]
                self.assertEqual(len(added), 1, self.config_text(root))
                name = str(added[0].get("name"))
                self.assertRegex(name, SAFE_APP_NAME, "the new app name is not a safe name")
                code, step = json_out(["next", "--root", str(root)])
                self.assertEqual(code, 0, step)
                command = str(step.get("cli_command") or "")
                self.assertRegex(command, SAFE_COMMAND, f"unsafe next cli_command: {step}")
                stack = root / stack_file(name)
                text = stack.read_text(encoding="utf-8")
                stack.write_text(text.replace("status: unconfirmed", CONFIRMED), encoding="utf-8")
                (root / folder / "go.mod").write_text(GO_MOD.replace("1.22", "1.23"))
                changed = issues_of(self.validate(root)[1], "stack_changed")
                self.assertEqual(len(changed), 1, changed)
                self.assertRegex(changed[0]["hint"], SAFE_COMMAND, "unsafe stack_changed hint")

    @POSIX_ONLY
    def test_STACK_DRIFT_AC05_specone_symlink_outside_writes_nothing(self) -> None:
        # STACK-DRIFT-AC05 (review F23, CWE-59): with `.specone` a symlink to
        # a folder outside the project, `stack detect --write` writes nothing
        # outside the project and exits 1.
        outside = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        (outside / "config.toml").write_text(ROOT_APP, encoding="utf-8")
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        root = tmp
        (root / "svc").mkdir()
        (root / "svc" / "go.mod").write_text(GO_MOD, encoding="utf-8")
        (root / "pyproject.toml").write_text(PYPROJECT, encoding="utf-8")
        (root / ".specone").symlink_to(outside, target_is_directory=True)
        before = {p: p.read_bytes() for p in outside.rglob("*") if p.is_file()}
        code, _out, _err = run_cli(["stack", "detect", "--root", str(root), "--json", "--write"])
        after = {p: p.read_bytes() for p in outside.rglob("*") if p.is_file()}
        self.assertEqual(after, before, "a file outside the project was written")
        self.assertEqual(code, 1, "a .specone folder outside the project exits 1")

    def test_STACK_DRIFT_AC07_ignored_folder_not_added(self) -> None:
        # STACK-DRIFT-AC07: an ignored folder counts as covered; no [[apps]]
        # block is added for it, the other new folder is.
        config = 'ignore_apps = ["examples/demo"]\n\n' + ROOT_APP
        files = {CONFIG: config, "examples/demo/package.json": PACKAGE_JSON, "svc/go.mod": GO_MOD}
        root = self.project(files)
        code, payload = self.detect(root, "--write")
        self.assertEqual(code, 0, payload)
        self.assertEqual(
            [a.get("path") for a in self.config_apps(root)], [".", "svc"], self.config_text(root)
        )
        self.assertFalse(any("demo" in w for w in payload.get("written", [])), payload)

    def test_STACK_DRIFT_AC07_invalid_ignore_apps_in_detect_warnings(self) -> None:
        # STACK-DRIFT-AC07: an invalid ignore_apps is ignored and `specone
        # stack detect` adds ignore_apps_invalid to its warnings.
        config = 'ignore_apps = "examples/demo"\n\n' + ROOT_APP
        root = self.project({CONFIG: config, "examples/demo/package.json": PACKAGE_JSON})
        code, payload = self.detect(root)
        self.assertEqual(code, 0, payload)
        codes = [w.get("code") for w in payload.get("warnings", [])]
        self.assertIn("ignore_apps_invalid", codes, payload)
        code, payload = self.detect(root, "--write")
        self.assertEqual(code, 0, payload)
        self.assertIn("ignore_apps_invalid", [w.get("code") for w in payload.get("warnings", [])])
        self.assertIn("examples/demo", [a.get("path") for a in self.config_apps(root)])


OLD_DATE = "2026-12-03"
RUN_DATE = "2026-12-15"
KEPT = f"status: confirmed {OLD_DATE}"


def deps_md(app: str, rows: tuple[tuple[str, str], ...] = (), status: str = KEPT) -> str:
    """Builds a stack-deps.md in the layout `specone stack detect` writes.

    Args:
        app: The app name.
        rows: Dependency rows as (name, resolved version).
        status: The last line.

    Returns:
        The stack-deps.md text.
    """
    out = [
        f"# Dependencies: {app}",
        "",
        "<!-- source: specone stack detect, updated: 2026-12-01 -->",
        "",
        "## Dependencies",
        "",
        "| Name | Group | Constraint | Resolved | Source | Resolved from |",
        "|---|---|---|---|---|---|",
    ]
    out += [f"| {name} | main | - | {version} | pyproject.toml:4 | - |" for name, version in rows]
    out += ["", status]
    return "\n".join(out) + "\n"


class KeepConfirmedAC06Test(StackDriftCase):
    """STACK-DRIFT-AC06: confirmed apps stay confirmed."""

    def write_run(self, root: Path) -> dict[str, Any]:
        """Runs `specone stack detect --write` on the run date.

        Args:
            root: The project root.

        Returns:
            The decoded stdout (the test fails on a non-zero exit code).
        """
        with patched_today(RUN_DATE):
            code, payload = self.detect(root, "--write")
        self.assertEqual(code, 0, payload)
        return payload

    def assert_run_dates(self, root: Path, app: str) -> None:
        """Asserts both files of an app show the run date on their date lines.

        Args:
            root: The project root.
            app: The app name.
        """
        stack = (root / stack_file(app)).read_text(encoding="utf-8")
        deps = (root / deps_file(app)).read_text(encoding="utf-8")
        self.assertIn(f"updated: {RUN_DATE} -->", stack, stack)
        self.assertIn(f"- Detected: {RUN_DATE}", stack, stack)
        self.assertNotIn("Detected: 2026-12-01", stack, stack)
        self.assertIn(f"updated: {RUN_DATE} -->", deps, deps)

    def assert_status(self, root: Path, app: str, status: str) -> None:
        """Asserts the last line of an app's stack.md and stack-deps.md.

        Args:
            root: The project root.
            app: The app name.
            status: The expected last line of both files.
        """
        for rel in (stack_file(app), deps_file(app)):
            with self.subTest(file=rel):
                text = (root / rel).read_text(encoding="utf-8")
                self.assertEqual(last_line(text), status, text)

    def changed_names(self, root: Path, app: str) -> list[str]:
        """Returns the names in an app's `changed` list, from a run without --write."""
        code, payload = self.detect(root)
        self.assertEqual(code, 0, payload)
        found = [a for a in payload.get("apps", []) if a.get("name") == app]
        self.assertEqual(len(found), 1, payload)
        return [c.get("name") for c in found[0].get("changed") or []]

    def test_STACK_DRIFT_AC06_unchanged_app_keeps_old_confirmed_date(self) -> None:
        # STACK-DRIFT-AC06: nothing changed, so both files are rewritten with
        # the detected values and the run's date on the `updated:` and
        # `Detected:` lines, and keep `status: confirmed <old date>`.
        old_stack = stack_md("core", [("python", ">=3.11")], None, KEPT)
        root = self.project({stack_file("core"): old_stack, deps_file("core"): deps_md("core")})
        self.assertEqual(self.changed_names(root, "core"), [])
        payload = self.write_run(root)
        self.assertIn(stack_file("core"), payload.get("written", []), payload)
        self.assertIn(deps_file("core"), payload.get("written", []), payload)
        stack = (root / stack_file("core")).read_text(encoding="utf-8")
        self.assertIn("- Kind: other", stack, "rewritten with the detected values")
        self.assert_run_dates(root, "core")
        self.assert_status(root, "core", KEPT)

    def test_STACK_DRIFT_AC06_dependency_or_test_command_change_keeps_date(self) -> None:
        # STACK-DRIFT-AC06: a `changed` list with only dependency entries, or a
        # different test command, has no runtime and no package-manager entry,
        # so the old confirmed date is kept.
        pyproject = PYPROJECT + 'dependencies = ["requests>=2"]\n'
        cases = {
            "dependency": (
                stack_md("core", [("python", ">=3.11")], None, KEPT),
                deps_md("core", (("requests", "1.0.0"),)),
                ["requests"],
            ),
            "test command": (
                stack_md("core", [("python", ">=3.11")], None, KEPT, test_command="pytest"),
                deps_md("core"),
                ["requests"],
            ),
        }
        for label, (old_stack, old_deps, changed) in cases.items():
            with self.subTest(case=label):
                files = {
                    "pyproject.toml": pyproject,
                    stack_file("core"): old_stack,
                    deps_file("core"): old_deps,
                }
                root = self.project(files)
                names = self.changed_names(root, "core")
                self.assertEqual(names, changed, "only dependency entries in `changed`")
                self.write_run(root)
                self.assert_run_dates(root, "core")
                self.assert_status(root, "core", KEPT)

    def test_STACK_DRIFT_AC06_no_config_writes_unconfirmed(self) -> None:
        # STACK-DRIFT-AC06 (review F13): the kept date is only for an [[apps]]
        # app; with no .specone/config.toml, `--write` without --confirmed
        # writes a confirmed, unchanged stack.md `status: unconfirmed`
        # (CLI-STACK-AC04 unchanged).
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        files = {
            "pyproject.toml": PYPROJECT,
            stack_file("core"): stack_md("core", [("python", ">=3.11")], None, KEPT),
            deps_file("core"): deps_md("core"),
        }
        root = tmp / "core"
        for rel, content in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(content, encoding="utf-8", newline="\n")
        self.assertFalse((root / CONFIG).exists(), "the project has no config")
        self.assertEqual(self.changed_names(root, "core"), [])
        self.write_run(root)
        self.assert_status(root, "core", "status: unconfirmed")

    def test_STACK_DRIFT_AC06_runtime_change_writes_unconfirmed(self) -> None:
        # STACK-DRIFT-AC06: a runtime entry in `changed` writes both files
        # `status: unconfirmed`, with the run's date on the date lines.
        old_stack = stack_md("core", [("python", ">=3.10")], None, KEPT)
        root = self.project({stack_file("core"): old_stack, deps_file("core"): deps_md("core")})
        self.assertIn("python", self.changed_names(root, "core"))
        self.write_run(root)
        self.assert_run_dates(root, "core")
        self.assert_status(root, "core", "status: unconfirmed")

    def test_STACK_DRIFT_AC06_package_manager_change_writes_unconfirmed(self) -> None:
        # STACK-DRIFT-AC06: a `package-manager` entry in `changed` writes both
        # files `status: unconfirmed`.
        old_stack = stack_md("web", [("node", ">=18")], ("pnpm", "7.0.0"), KEPT)
        files = {
            CONFIG: ROOT_APP + WEB_APP,
            "web/package.json": WEB_PACKAGE_JSON,
            stack_file("web"): old_stack,
            deps_file("web"): deps_md("web"),
        }
        root = self.project(files)
        self.assertIn("package-manager", self.changed_names(root, "web"))
        self.write_run(root)
        self.assert_run_dates(root, "web")
        self.assert_status(root, "web", "status: unconfirmed")

    def test_STACK_DRIFT_AC06_each_app_decided_on_its_own(self) -> None:
        # STACK-DRIFT-AC06: in one run, an unchanged confirmed app keeps its
        # date while an app whose package manager changed is unconfirmed.
        files = {
            CONFIG: ROOT_APP + WEB_APP,
            "web/package.json": WEB_PACKAGE_JSON,
            stack_file("core"): stack_md("core", [("python", ">=3.11")], None, KEPT),
            deps_file("core"): deps_md("core"),
            stack_file("web"): stack_md("web", [("node", ">=18")], ("pnpm", "7.0.0"), KEPT),
            deps_file("web"): deps_md("web"),
        }
        root = self.project(files)
        self.write_run(root)
        self.assert_status(root, "core", KEPT)
        self.assert_status(root, "web", "status: unconfirmed")


DRIFT_FILES: dict[str, str | bytes] = {
    **NEW_APP_FILES,
    CONFIG: 'ignore_apps = ["docs"]\n\n' + ROOT_APP + WEB_APP,
    "web/package.json": WEB_PACKAGE_JSON,
    stack_file("core"): stack_md("core", [("python", ">=3.10")], None),
    deps_file("core"): deps_md("core"),
    stack_file("web"): stack_md("web", [("node", ">=18")], ("pnpm", "7.0.0")),
}


class NothingChangesAC03Test(StackDriftCase):
    """STACK-DRIFT-AC03: validate and next change no file under `.specone/`."""

    def drift_project(self) -> Path:
        """Writes a project where both warnings apply and proves they do.

        Returns:
            The project root; validate reports `stack_new_app` for the new
            folders and `stack_changed` for both apps.
        """
        root = self.project(DRIFT_FILES)
        _code, payload = self.validate(root)
        new_apps = [i["file"] for i in issues_of(payload, "stack_new_app")]
        self.assertEqual(new_apps, ["apps/web/package.json", "svc/go.mod"], payload)
        changed = [i["file"] for i in issues_of(payload, "stack_changed")]
        self.assertEqual(changed, [stack_file("core"), stack_file("web")], payload)
        return root

    def assert_unchanged(self, root: Path, args: list[str]) -> None:
        """Runs the CLI and asserts `.specone/` is byte-identical after it.

        Args:
            root: The project root.
            args: The CLI arguments.
        """
        before = self.snapshot(root)
        self.assertIn(CONFIG, before, "the guard sees the config")
        run_cli(args)
        after = self.snapshot(root)
        self.assertEqual(sorted(after), sorted(before), f"files under .specone/ after {args}")
        for rel, data in before.items():
            self.assertEqual(after[rel], data, f"{rel} changed after {args}")

    def test_STACK_DRIFT_AC03_validate_writes_nothing(self) -> None:
        # STACK-DRIFT-AC03: with stack_new_app and stack_changed present,
        # validate (JSON and text) leaves every .specone/ file byte-identical.
        root = self.drift_project()
        self.assert_unchanged(root, ["validate", "--root", str(root), "--json"])
        self.assert_unchanged(root, ["validate", "--root", str(root)])

    def test_STACK_DRIFT_AC03_next_writes_nothing(self) -> None:
        # STACK-DRIFT-AC03: with both warnings present, next returns the
        # new-apps step and leaves every .specone/ file byte-identical.
        root = self.drift_project()
        before = self.snapshot(root)
        code, payload = json_out(["next", "--root", str(root)])
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload.get("cli_command"), "specone stack detect --write", payload)
        self.assertEqual(self.snapshot(root), before, "next changed a file under .specone/")
        self.assert_unchanged(root, ["next", "--root", str(root)])

    def test_STACK_DRIFT_AC03_next_with_unconfirmed_stack_writes_nothing(self) -> None:
        # STACK-DRIFT-AC03: new folders plus an unconfirmed stack.md (the
        # unconfirmed-stack step wins); next still writes nothing.
        files = {
            **NEW_APP_FILES,
            stack_file("core"): stack_md("core", [], None, "status: unconfirmed"),
        }
        root = self.project(files)
        self.assertEqual(
            [i["file"] for i in self.new_app_issues(root)],
            ["apps/web/package.json", "svc/go.mod"],
        )
        self.assert_unchanged(root, ["next", "--root", str(root), "--json"])
        self.assert_unchanged(root, ["validate", "--root", str(root), "--json"])


INIT_SKILL_COPIES = (
    Path(__file__).resolve().parents[3] / "plugin" / "skills" / "init" / "SKILL.md",
    Path(__file__).resolve().parents[1]
    / "src"
    / "specone"
    / "templates"
    / "skills"
    / "specone-init"
    / "SKILL.md",
)
NEW_APPS_SPAN = re.compile(r"`specone stack detect --write(?: --json)?`")


NUMBERED_STEP = re.compile(r"^\d+\. ")


def new_apps_paragraph(steps: str) -> str:
    """Returns the paragraph of the Steps section that holds the new-apps run.

    The paragraph runs from the blank line or numbered step before the line
    with the `specone stack detect --write` code span to the next blank line
    or numbered step.

    Args:
        steps: The Steps section text.

    Returns:
        The paragraph text, or "" when no line holds the code span.
    """
    lines = steps.splitlines()
    hit = next((n for n, line in enumerate(lines) if NEW_APPS_SPAN.search(line)), None)
    if hit is None:
        return ""
    start = hit
    while start > 0 and lines[start - 1].strip() and not NUMBERED_STEP.match(lines[start]):
        start -= 1
    end = hit + 1
    while end < len(lines) and lines[end].strip() and not NUMBERED_STEP.match(lines[end]):
        end += 1
    return "\n".join(lines[start:end])


class InitSkillNewAppsAC04Test(unittest.TestCase):
    """STACK-DRIFT-AC04: the init skill handles the new-apps step of next."""

    def test_STACK_DRIFT_AC04_init_skill_runs_cli_command_then_confirms(self) -> None:
        # STACK-DRIFT-AC04: in both init skill copies, one paragraph of the
        # Steps section says that when `specone next` gives the new-apps init
        # step, the skill runs its `cli_command` (`specone stack detect
        # --write`, one code span on one line), then confirms each new app as
        # in step 3 (Confirm the stack).
        for path in INIT_SKILL_COPIES:
            with self.subTest(copy=path.name, folder=path.parent.name):
                self.assertTrue(path.is_file(), f"{path} missing")
                steps = section(path.read_text("utf-8"), "Steps")
                lines = [line for line in steps.splitlines() if NEW_APPS_SPAN.search(line)]
                self.assertTrue(
                    lines,
                    f"{path.parent.name}/SKILL.md never names the new-apps step's "
                    "cli_command `specone stack detect --write` in one code span",
                )
                flat = normalize(new_apps_paragraph(steps))
                run = NEW_APPS_SPAN.search(flat)
                assert run is not None
                para_start = flat.rfind("specone next", 0, run.start())
                self.assertGreaterEqual(
                    para_start, 0, "the paragraph does not name `specone next` before the run"
                )
                passage = flat[para_start:]
                self.assertIn(
                    "cli_command",
                    flat[para_start : run.start()],
                    "the paragraph does not say to run its `cli_command`",
                )
                self.assertIn(
                    "new app", passage.lower(), "the paragraph does not name the new apps"
                )
                confirm = re.search(r"step 3|Confirm the stack", flat[run.end() :])
                self.assertIsNotNone(
                    confirm,
                    "the paragraph does not confirm the new apps (step 3) after the cli_command",
                )


if __name__ == "__main__":
    unittest.main()
