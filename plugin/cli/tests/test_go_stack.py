"""Tests for Go support in stack detect, testrun and trace (spec: GO-STACK).

Every test name carries the AC it covers. New code is reached through the
existing entry points (`specone stack detect`, `collection_error`,
`find_ac_refs`, `scan_tests`), so missing Go support fails as an assertion.
Example AC IDs are built from parts (`ac_id`, `under`), so that tracing this
repository does not count them as mentions of real ACs.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from typing import Any

from tests.test_stack import STACK_MD, StackTestCase, patched_today, temp_dir, write_files
from tests.test_trace import TraceCase, ac_id, spec_file, spec_text, under

DATE = "2026-12-01"
MODULE = "example.com/tags"
GO_MOD = f"module {MODULE}\n\ngo 1.22.1\n\ntoolchain go1.22.3\n"
GO_TEST = "go test ./..."
GO_VET = "go vet ./..."
GO_GLOB = "**/*_test.go"
TICKET = "TICKET-TAGS"


def root_app(payload: dict[str, Any]) -> dict[str, Any]:
    """Finds the app at the project root.

    Args:
        payload: A `specone.stack/1` payload.

    Returns:
        The app whose path is `.`.

    Raises:
        AssertionError: When no app has path `.`.
    """
    for item in payload["apps"]:
        if item["path"] == ".":
            found: dict[str, Any] = item
            return found
    raise AssertionError(f"no root app in {payload['apps']}")


class GoDetectAC01Test(StackTestCase):
    """GO-STACK-AC01: a folder with go.mod is a Go app."""

    def go_project(self, tmp: Path) -> Path:
        """Writes a Go module at the project root.

        Args:
            tmp: The temporary parent folder.

        Returns:
            The project root.
        """
        return write_files(
            tmp / "proj",
            {
                "go.mod": GO_MOD,
                "tags.go": "package tags\n",
                "tags_test.go": "package tags\n",
            },
        )

    def test_GO_STACK_AC01_go_mod_gives_version_module_and_commands(self) -> None:
        # GO-STACK-AC01: Go version from the `go` line (go.mod:3), module path,
        # `go test ./...`, `go vet ./...` and test files `**/*_test.go`.
        with temp_dir() as tmp:
            root = self.go_project(tmp)
            payload = self.detect_ok(root)
            app = root_app(payload)
            self.assertEqual(app["language"], "go", app)
            self.assertEqual(app["languages"], ["go"], app)
            runtime = app["runtime"]
            self.assertIsNotNone(runtime, app)
            self.assertEqual(
                (runtime["name"], runtime["value"], runtime["source"], runtime["line"]),
                ("go", "1.22.1", "go.mod", 3),
            )
            self.assertEqual(app.get("module"), MODULE, app)
            self.assertEqual(app["commands"]["test"], GO_TEST, app)
            self.assertEqual(app["commands"]["lint"], GO_VET, app)
            self.assertEqual(app.get("test_files"), [GO_GLOB], app)

    def test_GO_STACK_AC01_toolchain_kept_without_runtime_conflict(self) -> None:
        # GO-STACK-AC01: the `toolchain` line is kept as written and is not a
        # second runtime that conflicts with the `go` line.
        with temp_dir() as tmp:
            root = self.go_project(tmp)
            payload = self.detect_ok(root)
            app = root_app(payload)
            self.assertIn("go1.22.3", json.dumps(app), app)
            self.assertEqual(app["runtime"]["value"] if app["runtime"] else None, "1.22.1")
            self.assertNotIn("runtime_conflict", self.codes(payload))
            self.assertNotIn("runtime_missing", self.codes(payload))

    def test_GO_STACK_AC01_stack_md_lines(self) -> None:
        # GO-STACK-AC01: --write puts the Go values in stack.md like Python and Node.
        with temp_dir() as tmp:
            root = self.go_project(tmp)
            with patched_today(DATE):
                payload = self.detect_ok(root, "--write")
            app = root_app(payload)
            self.assertEqual(app.get("language"), "go", app)
            target = root / STACK_MD.format(app=app["name"])
            self.assertTrue(target.is_file(), payload)
            text = target.read_text(encoding="utf-8")
            for needle in (
                "| go | 1.22.1 | go.mod:3 |",
                "go1.22.3",
                MODULE,
                f"| test | {GO_TEST} |",
                f"| lint | {GO_VET} |",
                GO_GLOB,
            ):
                with self.subTest(needle=needle):
                    self.assertIn(needle, text)

    def test_GO_STACK_AC01_module_folder_in_monorepo(self) -> None:
        # GO-STACK-AC01 (constraints): one app per module folder; a Node folder
        # next to it stays Node.
        with temp_dir() as tmp:
            root = write_files(
                tmp / "proj",
                {
                    "svc/go.mod": "module example.com/svc\n\ngo 1.23\n",
                    "svc/main.go": "package main\n",
                    "web/package.json": '{"name": "web", "engines": {"node": "20.1.0"}}',
                },
            )
            payload = self.detect_ok(root)
            by_path = {item["path"]: item for item in payload["apps"]}
            self.assertIn("svc", by_path, payload)
            svc = by_path["svc"]
            self.assertEqual(svc["languages"], ["go"], svc)
            self.assertEqual(svc.get("module"), "example.com/svc", svc)
            self.assertEqual(svc["runtime"]["value"] if svc["runtime"] else None, "1.23")
            self.assertIn("web", by_path, payload)
            self.assertNotIn("go", by_path["web"]["languages"], by_path["web"])

    def test_GO_STACK_AC01_no_go_mod_is_not_go(self) -> None:
        # GO-STACK-AC01: Python-only and Node-only folders, even with `.go`
        # files but no go.mod, are not Go.
        cases = {
            "python": {"pyproject.toml": '[project]\nname = "proj"\n', "x_test.go": "package x\n"},
            "node": {"package.json": '{"name": "proj"}', "main.go": "package main\n"},
        }
        for name, files in cases.items():
            with self.subTest(case=name), temp_dir() as tmp:
                root = write_files(tmp / "proj", files)
                payload = self.detect_ok(root)
                app = root_app(payload)
                self.assertNotIn("go", app["languages"], app)
                self.assertIsNone(app.get("module"), app)
                self.assertNotEqual(app["commands"]["test"], GO_TEST, app)


class GoCollectionAC02Test(unittest.TestCase):
    """GO-STACK-AC02: a Go run that did not build or found no tests is not red."""

    def collected(self, output: str, exit_code: int = 1, command: str = GO_TEST) -> bool:
        from specone.workflow import collection_error

        return collection_error(command, exit_code, output)

    def test_GO_STACK_AC02_build_and_setup_failures(self) -> None:
        # GO-STACK-AC02: `[build failed]` and `[setup failed]`, also through make.
        outputs = (
            f"# {MODULE}\n./tags.go:3:1: syntax error: non-declaration statement\n"
            f"FAIL\t{MODULE} [build failed]\nFAIL\n",
            f"# {MODULE}\ngo: updates to go.mod needed\nFAIL\t{MODULE} [setup failed]\nFAIL\n",
            f"ok  \texample.com/other\t0.01s\nFAIL\t{MODULE} [build failed]\nFAIL\n",
        )
        for command in (GO_TEST, "make test"):
            for output in outputs:
                with self.subTest(command=command, output=output):
                    self.assertTrue(self.collected(output, command=command))

    def test_GO_STACK_AC02_failing_run_with_no_tests(self) -> None:
        # GO-STACK-AC02: a failing run that found no tests and has no `--- FAIL:`.
        outputs = (
            f"testing: warning: no tests to run\nPASS\nok  \t{MODULE}\t0.01s [no tests to run]\n",
            f"?   \t{MODULE}\t[no test files]\nFAIL\n",
        )
        for output in outputs:
            with self.subTest(output=output):
                self.assertTrue(self.collected(output))

    def test_GO_STACK_AC02_test_failure_is_red(self) -> None:
        # GO-STACK-AC02: tests ran and failed, so it is a normal failure, even
        # with `[no test files]` from another package.
        outputs = (
            f"--- FAIL: TestX (0.00s)\n    tags_test.go:9: got 1, want 2\nFAIL\n"
            f"FAIL\t{MODULE}\t0.01s\nFAIL\n",
            f"?   \texample.com/other\t[no test files]\n--- FAIL: TestX (0.00s)\n"
            f"FAIL\t{MODULE}\t0.01s\nFAIL\n",
        )
        for output in outputs:
            with self.subTest(output=output):
                self.assertFalse(self.collected(output))
        self.assertFalse(self.collected(f"ok  \t{MODULE}\t0.01s [no tests to run]\n", 0))


class GoTraceAC03Test(TraceCase):
    """GO-STACK-AC03: Go test names and `_test.go` comments prove ACs."""

    def go_project(self) -> Path:
        """Writes a project with one spec and two Go test files.

        Returns:
            The project root.
        """
        return self.project(
            {
                spec_file(TICKET): spec_text(TICKET, [(1, "Trims"), (2, "Splits")]),
                "tags/go.mod": f"module {MODULE}\n\ngo 1.22.1\n",
                "tags/tags_test.go": (
                    'package tags\n\nimport "testing"\n\n'
                    f"func Test{under(TICKET, 1)}_trims_spaces(t *testing.T) {{\n}}\n"
                ),
                "tags/split_test.go": (
                    'package tags\n\nimport "testing"\n\n'
                    f"// {ac_id(TICKET, 2)}\nfunc TestSplit(t *testing.T) {{\n}}\n"
                ),
            }
        )

    def test_GO_STACK_AC03_test_prefix_is_a_boundary(self) -> None:
        # GO-STACK-AC03: a leading `Test` reads as a word boundary.
        from specone.trace import find_ac_refs

        line = f"func Test{under(TICKET, 1)}_trims_spaces(t *testing.T) {{"
        self.assertEqual(find_ac_refs(line), [ac_id(TICKET, 1)])
        self.assertEqual(find_ac_refs(f"// {ac_id(TICKET, 1)}"), [ac_id(TICKET, 1)])

    def test_GO_STACK_AC03_go_test_files_are_scanned(self) -> None:
        # GO-STACK-AC03: `**/*_test.go` is a default test glob; a test name and
        # a comment in `_test.go` files count for their ACs.
        from specone.trace import DEFAULT_TEST_GLOBS

        self.assertIn(GO_GLOB, DEFAULT_TEST_GLOBS)
        scan = self.scan(self.go_project())
        self.assertIn("tags/tags_test.go", scan.files)
        self.assertIn("tags/split_test.go", scan.files)
        mentions = {(m.ac_id, m.file) for m in scan.mentions}
        self.assertIn((ac_id(TICKET, 1), "tags/tags_test.go"), mentions)
        self.assertIn((ac_id(TICKET, 2), "tags/split_test.go"), mentions)
        self.assertNotIn(ac_id("TAGS", 1), {m.ac_id for m in scan.mentions})

    def test_GO_STACK_AC03_require_tests_counts_go_tests(self) -> None:
        # GO-STACK-AC03: `specone validate --require-tests` finds no untested AC.
        root = self.go_project()
        code, payload = self.run_json(root, "validate", "--require-tests")
        self.assertEqual(self.issues(payload, "untested_ac"), [], payload)
        self.assertEqual(self.issues(payload, "unknown_ac"), [], payload)
        self.assertEqual(code, 0, payload)


if __name__ == "__main__":
    unittest.main()
