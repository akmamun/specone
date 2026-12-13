"""Tests for CLI-HARDENING: fixes from the v0.21.0 audit.

Every test names the AC it covers. Code under test is reached through the
CLI (`run_cli`) or imported inside the test, so missing behavior fails as an
assertion and not as an import error. Damaged specone files (`state.json`,
`metrics.json`, `review.sarif`) are written by the tests into temporary
projects only.
"""

from __future__ import annotations

import contextlib
import errno
import io
import json
import os
import tempfile
import threading
import time
import unittest
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any, ClassVar
from unittest import mock

from tests.flow_support import spec_md, spec_rel, write_state
from tests.git_support import commit_all, copy_specone, git
from tests.support import POSIX_ONLY, PY, make_project, run_cli, shell_quote
from tests.test_audit import AuditTestCase, chdir
from tests.test_map import FillProject
from tests.test_metrics_baseline import finding, metrics_doc, sarif_text, tokens
from tests.test_stack import StackTestCase, temp_dir, write_files

SPEC = "DEMO"
LIMIT = 1_000_000  # secrets.MAX_TEXT_BYTES
OVER = LIMIT + 1
BREAKS = ("\n", "\r", "\x0b", "\x0c", "\x85", "\u2028", "\u2029")
DEEP = "[" * 200_000 + "]" * 200_000
OLD_STATE = {
    "schema_version": 1,
    "id": SPEC,
    "state": "po_review",
    "lane": "full",
    "history": [{"from": "draft", "to": "po_review", "note": "po_review by hand"}],
}


def snapshot(folder: Path, *, skip_locks: bool = False) -> dict[str, bytes]:
    """Returns every file below `folder` mapped to its bytes (symlinks as their target).

    With `skip_locks`, `.lock` files and the folders that hold only them are
    left out: a command takes its lock before it refuses.
    """
    out: dict[str, bytes] = {}
    for path in sorted(folder.rglob("*")):
        rel = path.relative_to(folder).as_posix()
        if skip_locks and (path.name.endswith(".lock") or rel == ".specone/state"):
            continue
        if path.is_symlink():
            out[rel] = b"-> " + os.readlink(path).encode()
        elif path.is_file():
            out[rel] = path.read_bytes()
        else:
            out[rel + "/"] = b""
    return out


class HardeningCase(unittest.TestCase):
    """Base class: temporary projects with the spec `DEMO`."""

    def tmp(self) -> Path:
        """Returns a new resolved temporary folder."""
        return Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()

    def project(self, extra: Mapping[str, str | bytes] | None = None) -> Path:
        """Writes a project with DEMO (two ACs) and more files."""
        files: dict[str, str | bytes] = {spec_rel(SPEC): spec_md(SPEC, acs=2)}
        files.update(extra or {})
        return make_project(self.tmp() / "proj", files)

    def cli(self, root: Path, *args: str) -> tuple[int, str]:
        """Runs the CLI with `--root` and `--json`; returns the code and stdout + stderr."""
        code, out, err = run_cli([*args, "--root", str(root), "--json"])
        return code, out + err

    def assert_clean_error(self, code: int, output: str, rel: str) -> None:
        """Asserts exit 1, a message naming `rel` and no internal error."""
        self.assertNotIn("internal error", output)
        self.assertEqual(code, 1, output)
        self.assertIn(rel, output)


# --- CLI-HARDENING-AC01 ---------------------------------------------------


class SarifTargetAC01Test(AuditTestCase):
    """CLI-HARDENING-AC01: `audit --sarif` never overwrites a specone file."""

    def setUp(self) -> None:
        super().setUp()
        from tests.osv_records import FakeOsv

        self.fake = FakeOsv()

    def audit_project(self, config: str, spec_folder: str) -> Path:
        """Writes a project with a spec and its four specone files."""
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        files = {
            ".specone/config.toml": config,
            f"{spec_folder}/spec.md": spec_md(SPEC),
            f"{spec_folder}/review.sarif": sarif_text([]),
            f"{spec_folder}/state.json": json.dumps({"schema_version": 1, "id": SPEC}),
            f"{spec_folder}/metrics.json": metrics_doc(SPEC, []),
            ".specone/reports/old.sarif": "{}\n",
            ".git/HEAD": "ref: refs/heads/main\n",
            "out/old.sarif": "{}\n",
            "input.json": json.dumps({"findings": []}),
            "app.py": "x = 1\n",
        }
        return make_project(root, files)

    def report(self, root: Path, target: str) -> tuple[int, str]:
        with chdir(root):
            code, out, err = self.cli(
                root,
                "--sarif",
                str(root / target),
                "--input",
                "input.json",
                "--json",
                fake=self.fake,
            )
        return code, out + err

    def assert_refused(self, root: Path, targets: Sequence[str]) -> None:
        for target in targets:
            with self.subTest(target=target):
                before = snapshot(root)
                code, output = self.report(root, target)
                self.assertEqual(code, 2, output)
                self.assertIn(target, output)
                self.assertEqual(snapshot(root), before, f"{target} changed a file")

    def assert_written(self, root: Path, targets: Sequence[str]) -> None:
        for target in targets:
            with self.subTest(target=target):
                code, output = self.report(root, target)
                self.assertEqual(code, 0, output)
                data = json.loads((root / target).read_text(encoding="utf-8"))
                self.assertIn("runs", data)

    def test_CLI_HARDENING_AC01_spec_files_specs_folder_git_and_specone_refused(self) -> None:
        # CLI-HARDENING-AC01: the four spec files, any path under the specs
        # folder or .git/, and .specone/ outside reports/: exit 2, unchanged.
        root = self.audit_project("", spec_rel(SPEC).rsplit("/", 1)[0])
        folder = spec_rel(SPEC).rsplit("/", 1)[0]
        self.assert_refused(
            root,
            [
                f"{folder}/review.sarif",
                f"{folder}/state.json",
                f"{folder}/metrics.json",
                f"{folder}/spec.md",
                f"{folder}/new.sarif",
                "specs/features/other/x.sarif",
                ".git/x.sarif",
                ".specone/x.sarif",
                ".specone/state/x.sarif",
            ],
        )

    def test_CLI_HARDENING_AC01_reports_and_other_paths_still_written(self) -> None:
        # CLI-HARDENING-AC01: .specone/reports/ and other project paths are
        # written as before, new or existing.
        root = self.audit_project("", spec_rel(SPEC).rsplit("/", 1)[0])
        self.assert_written(
            root,
            [
                ".specone/reports/secure.sarif",
                ".specone/reports/old.sarif",
                "out/old.sarif",
                "a/b.sarif",
            ],
        )

    def test_CLI_HARDENING_AC01_specs_folder_is_project_root(self) -> None:
        # CLI-HARDENING-AC01: with specs_dir = "." only the four spec file
        # names, .git/ and .specone/ (outside reports/) are refused.
        root = self.audit_project('specs_dir = "."\n', "demo")
        self.assert_refused(
            root,
            [
                "demo/review.sarif",
                "demo/state.json",
                "demo/metrics.json",
                "demo/spec.md",
                ".git/x.sarif",
                ".specone/x.sarif",
            ],
        )
        self.assert_written(root, ["out/old.sarif", "out/new.sarif", ".specone/reports/r.sarif"])


# --- CLI-HARDENING-AC02 ---------------------------------------------------


class DamagedFilesAC02Test(HardeningCase):
    """CLI-HARDENING-AC02: damaged specone files give a clean error."""

    METRICS = spec_rel(SPEC, "metrics.json")
    STATE = spec_rel(SPEC, "state.json")
    SARIF = spec_rel(SPEC, "review.sarif")

    def test_CLI_HARDENING_AC02_bad_metrics_entries(self) -> None:
        # CLI-HARDENING-AC02: an entry that is not an object, a tokens entry
        # without a whole-number value of 0 or more, or a step that is not text.
        cases: dict[str, list[Any]] = {
            "not-object": [5],
            "value-text": [tokens(1, None) | {"value": "x"}],
            "value-negative": [tokens(-1, None)],
            "value-float": [tokens(1, None) | {"value": 1.5}],
            "value-missing": [{"kind": "tokens", "step": None, "at": "2026-12-01T09:00:00Z"}],
            "step-number": [tokens(10, None) | {"step": 5}],
        }
        commands = (["metrics", "record", SPEC], ["metrics", "add", SPEC, "--tokens", "5"])
        for name, entries in cases.items():
            for argv in commands:
                with self.subTest(case=name, command=argv[1]):
                    root = self.project({self.METRICS: metrics_doc(SPEC, entries)})
                    before = snapshot(root)
                    code, output = self.cli(root, *argv)
                    self.assert_clean_error(code, output, self.METRICS)
                    self.assertEqual(snapshot(root), before)

    def test_CLI_HARDENING_AC02_state_with_non_object_items(self) -> None:
        # CLI-HARDENING-AC02: history or runs holding a non-object item.
        for field in ("history", "runs"):
            for argv in (["next", SPEC], ["metrics", "record", SPEC]):
                with self.subTest(field=field, command=argv[0]):
                    root = self.project()
                    write_state(root, SPEC, **{field: [5]})
                    code, output = self.cli(root, *argv)
                    self.assert_clean_error(code, output, self.STATE)

    def sarif_with(self, change: Mapping[str, Any]) -> str:
        """Builds DEMO's review.sarif with one open finding, its properties changed."""
        data = json.loads(sarif_text([finding(1, "security", "major", "open")]))
        props = data["runs"][0]["results"][0]["properties"]
        for key, value in change.items():
            if value is ...:
                props.pop(key, None)
            else:
                props[key] = value
        return json.dumps(data)

    def test_CLI_HARDENING_AC02_bad_review_sarif_findings(self) -> None:
        # CLI-HARDENING-AC02: a finding without a text summary, or with a
        # waiver or acceptance that is not an object.
        cases: dict[str, Mapping[str, Any]] = {
            "summary-missing": {"summary": ...},
            "summary-number": {"summary": 5},
            "waiver-text": {"waiver": "yes"},
            "acceptance-text": {"acceptance": "yes"},
        }
        commands = (
            ["findings", "waive", SPEC, "F1", "--by", "anna", "--reason", "ok"],
            ["findings", "accept", SPEC, "F1", "--by", "anna"],
        )
        for name, change in cases.items():
            for argv in commands:
                with self.subTest(case=name, command=argv[1]):
                    root = self.project({self.SARIF: self.sarif_with(change)})
                    write_state(root, SPEC, state="reviewing")
                    before = snapshot(root)
                    code, output = self.cli(root, *argv)
                    self.assert_clean_error(code, output, self.SARIF)
                    self.assertEqual(snapshot(root), before)

    def test_CLI_HARDENING_AC02_deep_nesting_in_init_and_next(self) -> None:
        # CLI-HARDENING-AC02: init and next on a metrics.json or state.json
        # nested deeper than Python can parse give the same clean error.
        for rel in (self.METRICS, self.STATE):
            for argv in (["init"], ["next", SPEC]):
                with self.subTest(file=rel, command=argv[0]):
                    root = self.project({rel: DEEP})
                    code, output = self.cli(root, *argv)
                    self.assert_clean_error(code, output, rel)


# --- CLI-HARDENING-AC03 ---------------------------------------------------


class FiniteNumbersAC03Test(HardeningCase):
    """CLI-HARDENING-AC03: numbers stay finite and capped."""

    METRICS = spec_rel(SPEC, "metrics.json")

    def assert_no_inf_nan(self, *texts: str) -> None:
        for text in texts:
            for word in ("Infinity", "NaN"):
                self.assertNotIn(word, text)

    def test_CLI_HARDENING_AC03_record_refuses_inf_nan_and_huge_tokens(self) -> None:
        # CLI-HARDENING-AC03: 1e999, NaN, Infinity, -Infinity and floats above
        # 10^15 in stored entries: `metrics record` exits 1 naming the file.
        entry = '{"kind": "tokens", "value": %s, "step": null, "at": "2026-12-01T09:00:00Z"}'
        for raw in ("1e999", "NaN", "Infinity", "-Infinity", "2e15"):
            with self.subTest(value=raw):
                doc = metrics_doc(SPEC, []).replace('"entries": []', f'"entries": [{entry % raw}]')
                root = self.project({self.METRICS: doc})
                before = snapshot(root)
                code, output = self.cli(root, "metrics", "record", SPEC)
                self.assert_clean_error(code, output, self.METRICS)
                self.assert_no_inf_nan(output)
                self.assertEqual(snapshot(root), before)

    def test_CLI_HARDENING_AC03_summary_lists_bad_values_unreadable(self) -> None:
        # CLI-HARDENING-AC03: stored summary values that are floats above
        # 10^15 or the NaN/Infinity literals: the spec is listed in `unreadable`.
        for raw in ("2e15", "1e999", "NaN", "Infinity", "-Infinity"):
            for field in ("tokens", "build_seconds"):
                with self.subTest(value=raw, field=field):
                    doc = metrics_doc(SPEC, [], {"tokens": 10, "build_seconds": 5})
                    doc = doc.replace(
                        f'"{field}": {10 if field == "tokens" else 5}', f'"{field}": {raw}'
                    )
                    root = self.project({self.METRICS: doc})
                    write_state(root, SPEC, state="done")
                    code, output = self.cli(root, "metrics", "summary")
                    self.assert_no_inf_nan(output)
                    self.assertEqual(code, 1, output)
                    payload = json.loads(output[: output.rindex("}") + 1])
                    self.assertEqual([u["id"] for u in payload["unreadable"]], [SPEC], payload)


# --- CLI-HARDENING-AC04 ---------------------------------------------------


@contextlib.contextmanager
def fifo_feeder(path: Path, data: bytes) -> Iterator[None]:
    """Makes `path` a FIFO and writes `data` to a reader that opens it.

    The writer never blocks: it retries a non-blocking open until a reader
    appears or the block ends, so a command that refuses the FIFO leaves no
    thread behind.
    """
    os.mkfifo(path)
    stop = threading.Event()

    def feed() -> None:
        while not stop.is_set():
            try:
                fd = os.open(path, os.O_WRONLY | os.O_NONBLOCK)
            except OSError as err:
                if err.errno != errno.ENXIO:
                    return
                time.sleep(0.01)
                continue
            try:
                os.set_blocking(fd, True)
                os.write(fd, data)
            finally:
                os.close(fd)
            return

    thread = threading.Thread(target=feed, daemon=True)
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join(timeout=5)


class BoundedReadsAC04Test(HardeningCase):
    """CLI-HARDENING-AC04: bounded reads of input and specone files."""

    def bad_inputs(self, base: Path, good: str) -> Iterator[tuple[str, Path]]:
        """Yields (case, path) for a symlink and an oversize input file."""
        target = base / "real.json"
        target.write_text(good, encoding="utf-8")
        link = base / "link.json"
        link.symlink_to(target)
        yield "symlink", link
        big = base / "big.json"
        big.write_text(good + " " * OVER, encoding="utf-8")
        yield "oversize", big

    def findings_add(self, root: Path, source: str) -> tuple[int, str]:
        return self.cli(root, "findings", "add", SPEC, "--lens", "security", "--input", source)

    @POSIX_ONLY
    def test_CLI_HARDENING_AC04_findings_add_input_symlink_oversize(self) -> None:
        # CLI-HARDENING-AC04: `findings add --input` exits 1 naming the file.
        root = self.project()
        for case, path in self.bad_inputs(self.tmp(), "[]"):
            with self.subTest(case=case):
                code, output = self.findings_add(root, str(path))
                self.assert_clean_error(code, output, path.name)

    @POSIX_ONLY
    def test_CLI_HARDENING_AC04_findings_add_input_fifo(self) -> None:
        # CLI-HARDENING-AC04: a FIFO is not a regular file: exit 1 naming it.
        root = self.project()
        fifo = self.tmp() / "pipe.json"
        with fifo_feeder(fifo, b"[]"):
            code, output = self.findings_add(root, str(fifo))
        self.assert_clean_error(code, output, fifo.name)

    def test_CLI_HARDENING_AC04_stdin_read_up_to_the_limit(self) -> None:
        # CLI-HARDENING-AC04: `--input -` is read as before, up to the same limit.
        root = self.project()
        with mock.patch("sys.stdin", io.StringIO("[]")):
            code, output = self.findings_add(root, "-")
        self.assertEqual(code, 0, output)
        with mock.patch("sys.stdin", io.StringIO("[]" + " " * OVER)):
            code, output = self.findings_add(root, "-")
        self.assertNotIn("internal error", output)
        self.assertEqual(code, 1, output)

    @POSIX_ONLY
    def test_CLI_HARDENING_AC04_audit_input_symlink_oversize(self) -> None:
        # CLI-HARDENING-AC04: `audit --input` exits 1 naming the file.
        from specone import audit
        from tests.osv_records import FakeOsv

        root = self.project({"app.py": "x = 1\n"})
        for case, path in self.bad_inputs(self.tmp(), json.dumps({"findings": []})):
            with self.subTest(case=case), mock.patch.object(audit, "http_fetch", FakeOsv()):
                code, output = self.cli(
                    root, "audit", "--sarif", str(root / "out.sarif"), "--input", str(path)
                )
                self.assert_clean_error(code, output, path.name)
                self.assertFalse((root / "out.sarif").exists())

    def gitmodules_root(self) -> tuple[Path, Path]:
        """Writes a project with a specone submodule folder; returns (root, cli)."""
        from specone.init import SUBMODULE_CLI

        root = self.tmp() / "proj"
        folder = root / "tools" / "specone"
        cli = folder.joinpath(*SUBMODULE_CLI)
        cli.parent.mkdir(parents=True)
        cli.write_text("#!/bin/sh\n", encoding="utf-8")
        (folder / "specone").write_text("#!/bin/sh\n", encoding="utf-8")
        return root, cli

    @POSIX_ONLY
    def test_CLI_HARDENING_AC04_init_treats_refused_gitmodules_as_missing(self) -> None:
        # CLI-HARDENING-AC04: a symlink or oversize `.gitmodules` is missing.
        from specone.init import submodule_cli

        text = '[submodule "tools/specone"]\n\tpath = tools/specone\n\turl = ../specone\n'
        root, cli = self.gitmodules_root()
        (root / ".gitmodules").write_text(text, encoding="utf-8")
        self.assertEqual(submodule_cli(root), cli)  # a plain file is still read
        (root / ".gitmodules").unlink()
        real = self.tmp() / "gitmodules"
        real.write_text(text, encoding="utf-8")
        (root / ".gitmodules").symlink_to(real)
        self.assertIsNone(submodule_cli(root), "a symlinked .gitmodules was read")
        (root / ".gitmodules").unlink()
        (root / ".gitmodules").write_text(text + "#" * OVER + "\n", encoding="utf-8")
        self.assertIsNone(submodule_cli(root), "an oversize .gitmodules was read")

    @POSIX_ONLY
    def test_CLI_HARDENING_AC04_upgrade_skips_refused_record_with_warning(self) -> None:
        # CLI-HARDENING-AC04: the one-time upgrade skips a symlinked or
        # oversize state file with a `record_unreadable` warning naming it.
        rel = spec_rel(SPEC, "state.json")
        for case in ("symlink", "oversize"):
            with self.subTest(case=case):
                root = self.project({".specone/config.toml": 'specs_dir = "specs/features"\n'})
                path = root / rel
                if case == "symlink":
                    real = self.tmp() / "state.json"
                    real.write_text(json.dumps(OLD_STATE), encoding="utf-8")
                    path.symlink_to(real)
                    watched = real
                else:
                    big = dict(
                        OLD_STATE,
                        history=[{"from": "draft", "to": "po_review", "note": "x" * OVER}],
                    )
                    path.write_text(json.dumps(big), encoding="utf-8")
                    watched = path
                before = watched.read_bytes()
                code, output = self.cli(root, "init")
                self.assertNotIn("internal error", output)
                self.assertEqual(watched.read_bytes(), before, "the refused record was rewritten")
                payload = json.loads(output[: output.rindex("}") + 1])
                warnings = [
                    w for w in payload.get("warnings", []) if w["code"] == "record_unreadable"
                ]
                self.assertTrue(
                    warnings, f"no record_unreadable warning: {payload.get('warnings')}"
                )
                self.assertIn(rel, json.dumps(warnings))
                self.assertEqual(code, 0, output)


class MapFillAC04Test(FillProject):
    """CLI-HARDENING-AC04: `map --fill` reads spec.md bounded and keeps CRLF."""

    def test_CLI_HARDENING_AC04_map_fill_keeps_crlf(self) -> None:
        # CLI-HARDENING-AC04: a CRLF spec.md stays CRLF after `map --fill`.
        from tests.test_trace import spec_file

        root = self.branch_project()
        spec = root / spec_file("DEMO")
        text = spec.read_text(encoding="utf-8")
        spec.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
        commit_all(root, "crlf")
        code, payload = self.fill(root)
        self.assertEqual(code, 0, payload)
        after = spec.read_bytes()
        self.assertIn(b"src/b.py", after)
        self.assertNotIn(b"\n", after.replace(b"\r\n", b""), "map --fill wrote LF line ends")


# --- CLI-HARDENING-AC05 ---------------------------------------------------


class OneLineValuesAC05Test(HardeningCase):
    """CLI-HARDENING-AC05: one-line values in new specs."""

    def new_root(self) -> Path:
        return make_project(
            self.tmp() / "proj", {".specone/config.toml": '[[apps]]\nname = "web"\npath = "."\n'}
        )

    def test_CLI_HARDENING_AC05_line_breaks_in_title_owner_app_exit_2(self) -> None:
        # CLI-HARDENING-AC05: any str.splitlines break in title, owner or app:
        # exit 2 and no file written.
        for char in BREAKS:
            for flag, value in (
                ("--title", f"A title{char}more"),
                ("--owner", f"an{char}na"),
                ("--app", f"w{char}eb"),
            ):
                with self.subTest(flag=flag, char=repr(char)):
                    root = self.new_root()
                    args = {"--title": "A title", "--owner": "anna", "--app": "web"}
                    args[flag] = value
                    before = snapshot(root)
                    argv = ["new", "PWRESET"] + [x for pair in args.items() for x in pair]
                    code, output = self.cli(root, *argv)
                    self.assertEqual(code, 2, output)
                    self.assertEqual(snapshot(root), before, "a file was written")

    def test_CLI_HARDENING_AC05_title_trimmed_before_the_check(self) -> None:
        # CLI-HARDENING-AC05: the title is checked after trimming.
        root = self.new_root()
        code, output = self.cli(root, "new", "PWRESET", "--title", "A title\n", "--owner", "anna")
        self.assertEqual(code, 0, output)

    def test_CLI_HARDENING_AC05_id_ending_with_line_break_refused(self) -> None:
        # CLI-HARDENING-AC05: an ID that ends with a line break is invalid (exit 1, no file).
        for char in ("\n", "\r\n"):
            with self.subTest(char=repr(char)):
                root = self.new_root()
                before = snapshot(root)
                code, output = self.cli(
                    root, "new", f"PWRESET{char}", "--title", "T", "--owner", "a"
                )
                self.assertEqual(code, 1, output)
                self.assertEqual(snapshot(root), before, "a file was written")


# --- CLI-HARDENING-AC06 ---------------------------------------------------


class DuplicateIdsAC06Test(HardeningCase):
    """CLI-HARDENING-AC06: duplicate spec IDs are refused by write commands."""

    def test_CLI_HARDENING_AC06_write_commands_refuse_duplicate_ids(self) -> None:
        # CLI-HARDENING-AC06: state set, testrun, findings add|waive|accept,
        # metrics record|add and lane exit 1 naming both folders, change nothing.
        commands = {
            "state set": ["state", "set", SPEC, "cancelled"],
            "testrun": [
                "testrun",
                SPEC,
                "--phase",
                "red",
                "--cmd",
                f'{PY} -c "raise SystemExit(1)"',
            ],
            "findings add": ["findings", "add", SPEC, "--lens", "security", "--input", "-"],
            "findings waive": ["findings", "waive", SPEC, "F1", "--by", "anna", "--reason", "ok"],
            "findings accept": ["findings", "accept", SPEC, "F1", "--by", "anna"],
            "metrics record": ["metrics", "record", SPEC],
            "metrics add": ["metrics", "add", SPEC, "--tokens", "5"],
            "lane": ["lane", SPEC, "quick"],
        }
        for name, argv in commands.items():
            with self.subTest(command=name):
                root = self.project({"specs/features/second/spec.md": spec_md(SPEC)})
                before = snapshot(root, skip_locks=True)
                with mock.patch("sys.stdin", io.StringIO("[]")):
                    code, output = self.cli(root, *argv)
                self.assertNotIn("internal error", output)
                self.assertEqual(code, 1, output)
                self.assertRegex(output, r"specs/features/demo(?![\w-])")
                self.assertIn("specs/features/second", output)
                self.assertEqual(snapshot(root, skip_locks=True), before, "a file changed")

    def test_CLI_HARDENING_AC06_read_only_commands_unchanged(self) -> None:
        # CLI-HARDENING-AC06 (Constraints): `status` is not changed by the check.
        root = self.project({"specs/features/second/spec.md": spec_md(SPEC)})
        _code, output = self.cli(root, "status")
        self.assertNotIn("internal error", output)
        self.assertNotIn("specs/features/second", output)


# --- CLI-HARDENING-AC07 ---------------------------------------------------


class ConfigTestLineAC07Test(StackTestCase):
    """CLI-HARDENING-AC07: the config test line lands in its table."""

    APP_FILES: ClassVar[dict[str, str]] = {
        "api/requirements.txt": "fastapi==0.135.1\n",
        "web/requirements.txt": "x==1\n",
    }

    def set_test(self, config: str | bytes) -> tuple[int, dict[str, Any], bytes]:
        """Writes the config, runs `--test-command`, returns code, payload and new bytes."""
        with temp_dir() as tmp:
            files: dict[str, str | bytes] = dict(self.APP_FILES)
            root = write_files(tmp / "proj", files)
            path = root / ".specone" / "config.toml"
            path.parent.mkdir(parents=True)
            path.write_bytes(config.encode("utf-8") if isinstance(config, str) else config)
            code, payload = self.detect(root, "--app", "api", "--test-command", "python -m pytest")
            return code, payload, path.read_bytes()

    def test_CLI_HARDENING_AC07_comment_before_next_table(self) -> None:
        # CLI-HARDENING-AC07: the line goes after the last key, not after a comment.
        import tomllib

        config = (
            '[[apps]]\nname = "api"\npath = "api"\nlint = "ruff check"\n\n'
            '# the web app\n[[apps]]\nname = "web"\npath = "web"\n'
        )
        code, payload, after = self.set_test(config)
        self.assertEqual(code, 0, payload)
        expected = config.replace(
            'lint = "ruff check"\n', 'lint = "ruff check"\ntest = "python -m pytest"\n'
        )
        self.assertEqual(after.decode("utf-8"), expected)
        self.assertEqual(tomllib.loads(expected)["apps"][0]["test"], "python -m pytest")

    def test_CLI_HARDENING_AC07_multiline_array_lines_starting_with_bracket(self) -> None:
        # CLI-HARDENING-AC07: a multi-line array whose lines start with `[`
        # does not end the table; the file still parses as TOML.
        import tomllib

        config = (
            '[[apps]]\nname = "api"\npath = "api"\ngroups = [\n  ["a", "b"],\n  ["c"],\n]\n\n'
            '[[apps]]\nname = "web"\npath = "web"\n'
        )
        code, payload, after = self.set_test(config)
        text = after.decode("utf-8")
        try:
            apps = tomllib.loads(text)["apps"]
        except tomllib.TOMLDecodeError:
            self.fail(f"the config no longer parses as TOML:\n{text}")
        self.assertEqual(code, 0, payload)
        self.assertEqual(apps[0].get("test"), "python -m pytest", text)
        self.assertEqual(apps[0]["groups"], [["a", "b"], ["c"]])
        self.assertNotIn("test", apps[1])

    def test_CLI_HARDENING_AC07_crlf_line_ends_kept(self) -> None:
        # CLI-HARDENING-AC07: CRLF line ends are kept.
        import tomllib

        config = (
            '[[apps]]\r\nname = "api"\r\npath = "api"\r\n\r\n'
            '[[apps]]\r\nname = "web"\r\npath = "web"\r\n'
        )
        code, payload, after = self.set_test(config)
        self.assertEqual(code, 0, payload)
        self.assertIn(b'test = "python -m pytest"\r\n', after)
        self.assertNotIn(b"\n", after.replace(b"\r\n", b""), "LF line ends were written")
        self.assertEqual(
            tomllib.loads(after.decode("utf-8"))["apps"][0]["test"], "python -m pytest"
        )


# --- CLI-HARDENING-AC08 ---------------------------------------------------


@POSIX_ONLY
class MaskPathsAC08Test(HardeningCase):
    """CLI-HARDENING-AC08: stored run output holds no local paths."""

    def run_script(self, root: Path, home: Path, body: str) -> dict[str, Any]:
        """Runs `testrun` on a script under the root with a fake home; returns the stored run."""
        script = root / "t.py"
        script.write_text(body, encoding="utf-8")
        command = f"{PY} {shell_quote(str(script))}"
        with mock.patch.dict(os.environ, {"HOME": str(home)}):
            _code, output = self.cli(root, "testrun", SPEC, "--phase", "red", "--cmd", command)
        self.assertNotIn("internal error", output)
        state = json.loads((root / spec_rel(SPEC, "state.json")).read_text(encoding="utf-8"))
        run: dict[str, Any] = state["runs"][-1]
        self.assertEqual(run["exit_code"], 3, run)  # the raw exit code is kept
        return run

    def test_CLI_HARDENING_AC08_root_then_home_masked_whole_prefix_only(self) -> None:
        # CLI-HARDENING-AC08: the root becomes <project> first, then the home
        # folder ~; `<root>2` and `<home>2` are not masked as root or home.
        base = self.tmp()
        home = base / "home"
        root = make_project(home / "proj", {spec_rel(SPEC): spec_md(SPEC)})
        paths = [
            f"{root}/src/a.py",
            f"{root}",
            f"{root}2/x.py",
            f"{home}/other/file.txt",
            f"{base}/home2/y.txt",
        ]
        body = "".join(f"print({p!r})\n" for p in paths) + "raise SystemExit(3)\n"
        run = self.run_script(root, home, body)
        tail = run["output_tail"]
        self.assertIn("<project>/src/a.py", tail)
        self.assertIn("<project>\n", tail)
        self.assertIn("~/other/file.txt", tail)
        self.assertIn("~/proj2/x.py", tail)
        self.assertNotIn("<project>2", tail)
        self.assertIn(f"{base}/home2/y.txt", tail)
        self.assertNotIn("~/proj/", tail)
        self.assertNotIn(str(home), tail.replace(f"{base}/home2", ""))
        self.assertIn("<project>/t.py", run["command"])
        self.assertNotIn(str(root), run["command"])

    def test_CLI_HARDENING_AC08_masked_before_the_tail_is_cut(self) -> None:
        # CLI-HARDENING-AC08: masking runs on the full output, so a root path
        # cut in half by the 4000-character tail is still masked.
        base = self.tmp()
        root = make_project(base / "proj", {spec_rel(SPEC): spec_md(SPEC)})
        size = len(str(root))
        fill = 4000 + size // 2 - size - 2
        body = f"print({str(root)!r} + '/' + 'Z' * {fill})\nraise SystemExit(3)\n"
        run = self.run_script(root, base / "home", body)
        tail = run["output_tail"]
        self.assertIn("<project>/ZZZ", tail)
        self.assertNotIn(str(root)[size // 2 :] + "/", tail)


# --- CLI-HARDENING-AC10 ---------------------------------------------------


class CopySpeconeAC10Test(unittest.TestCase):
    """CLI-HARDENING-AC10: tests copy the tracked files."""

    def test_CLI_HARDENING_AC10_copy_holds_tracked_existing_files(self) -> None:
        # CLI-HARDENING-AC10: the copy holds exactly the tracked plugin/ paths
        # that exist, with working-tree content; untracked absent; a deleted
        # tracked file raises no error.
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        source = write_files(
            tmp / "src",
            {
                "specone": "#!/bin/sh\n",
                "LICENSE": "license\n",
                "README.md": "# readme\n",
                ".claude-plugin/marketplace.json": "{}\n",
                "plugin/a.txt": "old\n",
                "plugin/gone.txt": "gone\n",
                "plugin/cli/tests/test_x.py": "x = 1\n",
                "plugin/cli/src/m.py": "m = 1\n",
            },
        )
        git(source, "init", "-q")
        commit_all(source, "base")
        (source / "plugin" / "a.txt").write_text("new\n", encoding="utf-8")
        (source / "plugin" / "gone.txt").unlink()
        (source / "plugin" / "untracked.txt").write_text("u\n", encoding="utf-8")
        for with_tests, expected in (
            (False, {"plugin/a.txt", "plugin/cli/src/m.py"}),
            (True, {"plugin/a.txt", "plugin/cli/src/m.py", "plugin/cli/tests/test_x.py"}),
        ):
            with self.subTest(with_tests=with_tests):
                dest = copy_specone(
                    tmp / f"copy-{with_tests}", with_tests=with_tests, source=source
                )
                got = {
                    p.relative_to(dest).as_posix()
                    for p in (dest / "plugin").rglob("*")
                    if p.is_file()
                }
                self.assertEqual(got, expected)
                self.assertEqual((dest / "plugin" / "a.txt").read_text(encoding="utf-8"), "new\n")
                self.assertTrue((dest / "README.md").is_file())
                self.assertTrue((dest / ".claude-plugin" / "marketplace.json").is_file())


# --- CLI-HARDENING-AC11 ---------------------------------------------------


class GoVersionAC11Test(StackTestCase):
    """CLI-HARDENING-AC11: the go.mod `go` value is checked."""

    def test_CLI_HARDENING_AC11_bad_go_value_dropped_with_warning(self) -> None:
        # CLI-HARDENING-AC11: a value outside [A-Za-z0-9.+-]+, empty, or over
        # 64 characters is dropped with a manifest_invalid warning naming the
        # line, not the value.
        cases = {
            "pipe": "1.22|x`y",
            "semicolon": "1.22;rm",
            "empty": "",
            "long": "1." + "9" * 70,
        }
        for name, value in cases.items():
            with self.subTest(case=name), temp_dir() as tmp:
                go_mod = f'module example.com/tags\n\ngo "{value}"\n'
                root = write_files(tmp / "proj", {"go.mod": go_mod, "tags.go": "package tags\n"})
                payload = self.detect_ok(root)
                app = next(a for a in payload["apps"] if a["path"] == ".")
                runtime = app["runtime"]
                self.assertIsNone(runtime and runtime.get("value"), app)
                warnings = [w for w in payload["warnings"] if w["code"] == "manifest_invalid"]
                self.assertTrue(warnings, f"no manifest_invalid warning: {payload['warnings']}")
                text = json.dumps(warnings)
                self.assertIn("go.mod", text)
                self.assertIn("line 3", text)
                if value:
                    self.assertNotIn(value, text)

    def test_CLI_HARDENING_AC11_good_go_value_kept(self) -> None:
        # CLI-HARDENING-AC11: a valid value is kept without a warning.
        with temp_dir() as tmp:
            root = write_files(
                tmp / "proj", {"go.mod": "module example.com/tags\n\ngo 1.22.1\n", "tags.go": "x\n"}
            )
            payload = self.detect_ok(root)
            app = next(a for a in payload["apps"] if a["path"] == ".")
            self.assertEqual(app["runtime"]["value"], "1.22.1")
            self.assertNotIn("manifest_invalid", [w["code"] for w in payload["warnings"]])


if __name__ == "__main__":
    unittest.main()
