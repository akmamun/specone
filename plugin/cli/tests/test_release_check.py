"""One local release check runs the CI checks that can run before the push (spec: RELEASE-CHECK).

AC01: `make release-check` runs check, mass, tool-check and the two stale checks, in order.
AC02: a failed part never hides another part's result; logs live in a temp folder.
AC03: a dirty working tree is named in a last warning line, never failing the run.
AC04: the release rules in CONTRIBUTING.md name the check.
RELEASE-EVAL-AC05 adds release-eval, the last part.
AC01 (amended 2026-12-23): the changelog part runs after releases-stale.
DIST-SIZE-AC01 adds dist-size, after releases-stale and before changelog; DIST-SIZE-AC06
adds dist-test between the two.
AC05: the findings part, after changelog, fails while a spec of the release has an open finding.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts" / "release_check.py"
CONTRIBUTING = REPO / "CONTRIBUTING.md"
NAMES = [
    "check",
    "mass",
    "tool-check",
    "skills-stale",
    "releases-stale",
    "dist-size",
    "dist-test",
    "changelog",
    "findings",
    "release-eval",
]
SUMMARY = re.compile(rf"^({'|'.join(NAMES)}): (ok|FAILED)$")
TIMEOUT = 60

# Loads scripts/release_check.py, swaps its parts for the stubs given as JSON, runs main.
DRIVER = """import importlib.util, json, sys
spec = importlib.util.spec_from_file_location("release_check_under_test", sys.argv[1])
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
stubs = json.loads(sys.argv[2])
module.parts = lambda bin, py: [(name, argv, None) for name, argv in stubs]
sys.exit(module.main(["--bin", "B/", "--py", "P"]))
"""

# A stub part: records its name, prints a marker, exits with the given code.
STUB = (
    "import os, sys\n"
    "open(os.environ['RC_RECORD'], 'a').write(sys.argv[1] + '\\n')\n"
    "print('OUTPUT-OF-' + sys.argv[1])\n"
    "sys.exit(int(sys.argv[2]))\n"
)


def load_module() -> Any:
    """Imports scripts/release_check.py, failing the test (not erroring) when it is missing."""
    import importlib.util

    if not SCRIPT.is_file():
        raise AssertionError("scripts/release_check.py missing")
    spec = importlib.util.spec_from_file_location("release_check_parts", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ctrl_c_on() -> None:
    """Lets a child Python turn Ctrl-C into KeyboardInterrupt.

    A shell starts background jobs (`make check` runs the tests with `&`) with
    SIGINT ignored, and a Python that starts with SIGINT ignored keeps ignoring
    it. A handler set here is reset to the default in the child.
    """
    if signal.getsignal(signal.SIGINT) is signal.SIG_IGN:
        signal.signal(signal.SIGINT, signal.default_int_handler)


class Run:
    """One scratch run of the release check with stub parts."""

    def __init__(self, test: unittest.TestCase) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="rc-test-"))
        test.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.work = self.root / "work"
        self.work.mkdir()
        self.tmp = self.root / "tmp"
        self.tmp.mkdir()
        self.record = self.root / "record.txt"
        self.stub = self.root / "stub.py"
        self.stub.write_text(STUB, encoding="utf-8")
        self.driver = self.root / "driver.py"
        self.driver.write_text(DRIVER, encoding="utf-8")
        self.env = dict(os.environ)
        self.env.update(
            RC_RECORD=str(self.record),
            TMPDIR=str(self.tmp),
            GIT_CEILING_DIRECTORIES=str(self.root),
        )

    def part(self, name: str, code: int = 0) -> list[object]:
        return [name, [sys.executable, str(self.stub), name, str(code)]]

    def stubs(self, failing: dict[str, int] | None = None) -> list[list[object]]:
        failing = failing or {}
        return [self.part(name, failing.get(name, 0)) for name in NAMES]

    def command(self, stubs: list[list[object]]) -> list[str]:
        if not SCRIPT.is_file():
            raise AssertionError("scripts/release_check.py missing")
        return [sys.executable, str(self.driver), str(SCRIPT), json.dumps(stubs)]

    def run(self, stubs: list[list[object]]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            self.command(stubs),
            cwd=self.work,
            env=self.env,
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            check=False,
        )

    def ran(self) -> list[str]:
        if not self.record.is_file():
            return []
        return self.record.read_text(encoding="utf-8").split()

    def git_init(self) -> None:
        subprocess.run(["git", "init", "-q", str(self.work)], check=True, env=self.env)


def lines(proc: subprocess.CompletedProcess[str]) -> list[str]:
    return [line for line in proc.stdout.splitlines() if line.strip()]


def summary(proc: subprocess.CompletedProcess[str]) -> list[str]:
    return [line for line in lines(proc) if SUMMARY.match(line)]


class PartsAndOrder(unittest.TestCase):
    """RELEASE-CHECK-AC01: one target runs every release check, in order."""

    def test_RELEASE_CHECK_AC01_parts_have_the_ci_commands_in_order(self) -> None:
        module = load_module()
        got = module.parts("/b/", "/p")
        self.assertEqual([part[0] for part in got], NAMES)
        self.assertEqual(got[0][1], ["make", "check", "BIN=/b/", "PY=/p"])
        self.assertEqual(got[1][1], ["make", "mass", "PY=/p"])
        self.assertEqual(got[2][1], ["make", "tool-check", "PY=/p"])
        self.assertEqual(got[3][1], ["/p", "scripts/dist.py", "skills", "--check", "--repo", "."])
        self.assertEqual(got[4][1], ["/p", "scripts/dist.py", "releases", "--check", "--repo", "."])
        self.assertEqual(got[5][1], ["/p", "scripts/dist.py", "size", "--repo", "."])
        self.assertEqual(got[6][1], ["make", "dist-test", "PY=/p"])  # DIST-SIZE-AC06
        self.assertEqual(got[7][1], ["/p", "scripts/release_check.py", "--changelog"])
        self.assertEqual(got[8][1], ["/p", "scripts/release_check.py", "--findings"])
        self.assertEqual(got[9][1], ["/p", "scripts/release_eval.py", "--check"])
        for part in got[3:6]:
            self.assertEqual((part[2] or {}).get("PYTHONPATH"), "plugin/cli/src")
        for part in [*got[:3], *got[6:]]:
            self.assertNotIn("PYTHONPATH", part[2] or {})

    def test_DIST_SIZE_AC01_release_check_runs_dist_size_part(self) -> None:
        # DIST-SIZE-AC01: `make release-check` runs `scripts/dist.py size --repo .`
        # as the part `dist-size`, after releases-stale; dist-test (AC06) and changelog follow.
        module = load_module()
        got = {part[0]: part for part in module.parts("/b/", "/p")}
        names = [part[0] for part in module.parts("/b/", "/p")]
        self.assertIn("dist-size", names)
        index = names.index("dist-size")
        self.assertEqual(names[index - 1], "releases-stale")
        self.assertEqual(names[index + 1 : index + 3], ["dist-test", "changelog"])
        self.assertEqual(got["dist-size"][1], ["/p", "scripts/dist.py", "size", "--repo", "."])
        self.assertEqual((got["dist-size"][2] or {}).get("PYTHONPATH"), "plugin/cli/src")

    @unittest.skipUnless(shutil.which("make"), "make not installed")
    def test_RELEASE_CHECK_AC01_make_target_passes_bin_and_py(self) -> None:
        proc = subprocess.run(
            ["make", "-n", "release-check", "BIN=/the/bin/", "PY=/the/py"],
            cwd=REPO,
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        call = [line for line in proc.stdout.splitlines() if "scripts/release_check.py" in line]
        self.assertEqual(len(call), 1, proc.stdout)
        self.assertTrue(call[0].lstrip().startswith("/the/py "), call[0])
        self.assertIn("/the/bin/", call[0])

    def test_RELEASE_CHECK_AC01_all_parts_pass_exit_zero_in_order(self) -> None:
        run = Run(self)
        proc = run.run(run.stubs())
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(run.ran(), NAMES)
        self.assertEqual(summary(proc), [f"{name}: ok" for name in NAMES])

    def test_RELEASE_CHECK_AC01_any_failing_part_fails_the_run(self) -> None:
        for name in NAMES:
            with self.subTest(failing=name):
                run = Run(self)
                proc = run.run(run.stubs({name: 3}))
                self.assertNotEqual(proc.returncode, 0)


def git_run(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=root,
        check=True,
        capture_output=True,
        timeout=TIMEOUT,
    )


def write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@unittest.skipUnless(shutil.which("git"), "git not installed")
class ChangelogPart(unittest.TestCase):
    """RELEASE-CHECK-AC01 (amended 2026-12-23): new specs are named in the changelog.

    A spec added since the previous tag and past implementing must be named.
    """

    def repo(self, unreleased: str, version_section: str = "") -> Path:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        git_run(root, "init", "-q")
        write(root, "plugin/cli/src/specone/__init__.py", '__version__ = "0.1.0"\n')
        write(root, "specs/features/old/spec.md", "---\nid: OLD\n---\n")
        write(root, "specs/features/old/state.json", '{"id": "OLD", "state": "done"}')
        git_run(root, "add", "-A")
        git_run(root, "commit", "-q", "-m", "one")
        git_run(root, "tag", "v0.1.0")
        write(root, "plugin/cli/src/specone/__init__.py", '__version__ = "0.2.0"\n')
        for folder, state in (
            ("new-one", "verifying"),
            ("new-two", "done"),
            ("wip", "implementing"),
        ):
            spec_id = folder.upper()
            write(root, f"specs/features/{folder}/spec.md", f"---\nid: {spec_id}\n---\n")
            write(
                root,
                f"specs/features/{folder}/state.json",
                json.dumps({"id": spec_id, "state": state}),
            )
        text = f"# Changelog\n\n## [Unreleased]\n\n{unreleased}\n"
        if version_section:
            text += f"\n## [0.2.0] - 2026-12-23\n\n{version_section}\n"
        write(root, "CHANGELOG.md", text + "\n## [0.1.0] - 2026-12-01\n\n- OLD.\n")
        git_run(root, "add", "-A")
        git_run(root, "commit", "-q", "-m", "two")
        return root

    def changelog(self, root: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--changelog"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            check=False,
        )

    def test_RELEASE_CHECK_AC01_changelog_part_fails_for_an_unnamed_spec(self) -> None:
        proc = self.changelog(self.repo("- A thing (NEW-ONE)."))
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("NEW-TWO", proc.stdout)
        self.assertNotIn("NEW-ONE", proc.stdout.replace("(NEW-ONE)", ""))
        self.assertNotIn("WIP", proc.stdout)  # not past implementing
        self.assertNotIn("OLD", proc.stdout)  # in the previous release

    def test_RELEASE_CHECK_AC01_changelog_part_passes_when_each_is_named(self) -> None:
        for unreleased, section in (("- (NEW-ONE, NEW-TWO)", ""), ("", "- NEW-ONE; NEW-TWO.")):
            with self.subTest(section=bool(section)):
                proc = self.changelog(self.repo(unreleased, section))
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


# The record specone stores with a closed status; an old version wrote `accepted`.
RECORDS = {
    "waived": {"waiver": {"by": "po", "reason": "r"}},
    "accepted": {"acceptance": {"by": "po", "at": "2026-01-01T00:00:00Z"}},
}


def sarif(*findings: tuple[str, str, str]) -> str:
    """A review.sarif with (id, severity, status) findings, in the shape specone writes."""
    results = [
        {
            "properties": {
                "id": found,
                "severity": severity,
                "status": status,
                "lens": "security",
                "slug": f"slug-{found.lower()}",
                "summary": "s",
                **RECORDS.get(status, {}),
            }
        }
        for found, severity, status in findings
    ]
    return json.dumps({"version": "2.1.0", "runs": [{"results": results}]})


@unittest.skipUnless(shutil.which("git"), "git not installed")
class FindingsPart(unittest.TestCase):
    """RELEASE-CHECK-AC05: no open finding of a spec of the release is released."""

    OPEN = (("F1", "nit", "open"),)

    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        git_run(self.root, "init", "-q")
        write(self.root, "plugin/cli/src/specone/__init__.py", '__version__ = "0.1.0"\n')
        for folder in ("same", "gone", "touched"):
            self.spec(folder, "done", sarif(*self.OPEN))
        self.commit()
        git_run(self.root, "tag", "v0.1.0")
        write(self.root, "plugin/cli/src/specone/__init__.py", '__version__ = "0.2.0"\n')

    def spec(self, folder: str, state: str, review: str | None) -> None:
        base = f"specs/features/{folder}"
        write(self.root, f"{base}/spec.md", f"---\nid: {folder.upper()}\n---\n")
        data = {"schema_version": 1, "id": folder.upper(), "state": state}
        write(self.root, f"{base}/state.json", json.dumps(data))
        if review is not None:
            write(self.root, f"{base}/review.sarif", review)

    def commit(self) -> None:
        git_run(self.root, "add", "-A")
        git_run(self.root, "commit", "-q", "--allow-empty", "-m", "c")

    def findings(self) -> subprocess.CompletedProcess[str]:
        self.commit()
        return self.part()

    def part(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--findings"],
            cwd=self.root,
            env={**os.environ, "GIT_CEILING_DIRECTORIES": str(self.root.parent)},
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            check=False,
        )

    def test_RELEASE_CHECK_AC05_open_findings_of_changed_reviews_are_named(self) -> None:
        self.spec("new-one", "verifying", sarif(("F2", "minor", "open"), ("F3", "nit", "open")))
        self.spec("touched", "done", sarif(*self.OPEN, ("F4", "major", "fixed")))
        self.spec("wip", "implementing", sarif(*self.OPEN))
        shutil.rmtree(self.root / "specs/features/gone")
        proc = self.findings()
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        named = [line for line in lines(proc) if re.search(r"\bF\d+\b", line)]
        self.assertEqual(len(named), 3, proc.stdout)
        want = (("NEW-ONE", "F2", "minor"), ("NEW-ONE", "F3", "nit"), ("TOUCHED", "F1", "nit"))
        for line, words in zip(named, want, strict=True):
            for word in words:
                self.assertIn(word, line)
        for spec_id in ("SAME", "WIP", "GONE"):
            self.assertNotIn(spec_id, proc.stdout)

    def test_RELEASE_CHECK_AC05_fixed_waived_and_accepted_do_not_count(self) -> None:
        closed = [("F1", "blocker", "fixed"), ("F2", "minor", "waived"), ("F3", "nit", "accepted")]
        self.spec("new-one", "done", sarif(*closed))
        proc = self.findings()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_RELEASE_CHECK_AC05_a_missing_or_bad_file_fails_and_is_named(self) -> None:
        state = "specs/features/touched/state.json"
        review = "specs/features/touched/review.sarif"
        good = sarif(("F1", "nit", "fixed"))
        cases: list[tuple[str, str | None]] = [
            (state, None),
            (state, "{"),
            (state, "[]"),
            (state, "{}"),
            (state, '{"schema_version": 1, "id": "TOUCHED"}'),
            (state, '{"schema_version": 1, "id": "TOUCHED", "state": "finished"}'),
            (state, '{"schema_version": 1, "id": "TOUCHED", "state": ["done"]}'),
            (review, None),
            (review, "{"),
            (review, "[]"),
            (review, '{"runs": []}'),
            (review, sarif(("F1", "nit", "waived")).replace('"waiver"', '"other"')),
            (review, sarif(("F1", "nit", "waived")).replace('"by"', '"other"')),
            (review, sarif(("F1", "nit", "waived")).replace('"reason"', '"other"')),
            (review, sarif(("F1", "nit", "accepted")).replace('"acceptance"', '"other"')),
            (review, '{"runs": [{"results": [{"properties": {"id": "F1"}}]}]}'),
        ]
        for rel, text in cases:
            with self.subTest(file=rel, text=text):
                self.spec("touched", "done", good)
                if text is None:
                    (self.root / rel).unlink()
                else:
                    write(self.root, rel, text)
                proc = self.findings()
                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                self.assertIn(rel, proc.stdout)
                self.assertNotIn("Traceback", proc.stderr)

    def test_RELEASE_CHECK_AC05_a_failing_git_or_tag_rule_fails_with_the_reason(self) -> None:
        write(self.root, "plugin/cli/src/specone/__init__.py", '__version__ = "next"\n')
        proc = self.findings()
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("'next' is not X.Y.Z", proc.stdout)
        with self.subTest("git fails"):
            shutil.move(self.root / ".git", self.root / "moved")
            proc = self.part()
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("not a git repository", proc.stdout)

    def test_RELEASE_CHECK_AC05_without_an_earlier_tag_it_says_so_and_passes(self) -> None:
        git_run(self.root, "tag", "-d", "v0.1.0")
        proc = self.findings()
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("no previous v* release tag", proc.stdout)

    def test_RELEASE_CHECK_AC05_contributing_names_the_part_and_the_rule(self) -> None:
        text = " ".join(CONTRIBUTING.read_text(encoding="utf-8").split())
        self.assertIn("`findings` part", text)
        rule = text[text.index("`findings` part") :][:400]
        self.assertIn("fixed, or waived by the owner", rule)


class FailuresNeverHide(unittest.TestCase):
    """RELEASE-CHECK-AC02: a failed part never hides another result."""

    def test_RELEASE_CHECK_AC02_failed_part_log_then_summary_others_still_run(self) -> None:
        run = Run(self)
        proc = run.run(run.stubs({"mass": 1}))
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(run.ran(), NAMES)
        out = lines(proc)
        self.assertIn("OUTPUT-OF-mass", proc.stdout)
        for name in NAMES:
            if name != "mass":
                self.assertNotIn(f"OUTPUT-OF-{name}", proc.stdout + proc.stderr)
        expected = [f"{name}: {'FAILED' if name == 'mass' else 'ok'}" for name in NAMES]
        self.assertEqual(summary(proc), expected)
        first_summary = out.index(expected[0])
        self.assertEqual(out[first_summary : first_summary + len(NAMES)], expected)
        log_at = max(i for i, line in enumerate(out) if "OUTPUT-OF-mass" in line)
        self.assertLess(log_at, first_summary)

    def test_RELEASE_CHECK_AC02_part_that_cannot_start_is_failed(self) -> None:
        run = Run(self)
        stubs = run.stubs()
        stubs[2] = ["tool-check", [str(run.root / "no-such-tool")]]
        proc = run.run(stubs)
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(run.ran(), [name for name in NAMES if name != "tool-check"])
        self.assertIn("tool-check: FAILED", summary(proc))
        self.assertEqual(len(summary(proc)), len(NAMES))

    def test_RELEASE_CHECK_AC02_log_folder_deleted_pass_or_fail(self) -> None:
        for failing in ({}, {"check": 1}):
            with self.subTest(failing=failing):
                run = Run(self)
                proc = run.run(run.stubs(failing))
                self.assertEqual(len(summary(proc)), len(NAMES), proc.stdout + proc.stderr)
                self.assertEqual(list(run.tmp.iterdir()), [])

    @unittest.skipIf(os.name == "nt", "POSIX signals")
    def test_RELEASE_CHECK_AC02_ctrl_c_stops_part_cleans_up_exits_130(self) -> None:
        run = Run(self)
        started = run.root / "started"
        pidfile = run.root / "pid"
        sleeper = (
            "import os, time\n"
            f"open({str(pidfile)!r}, 'w').write(str(os.getpid()))\n"
            f"open({str(started)!r}, 'w').close()\n"
            "time.sleep(60)\n"
        )
        stubs = run.stubs()
        stubs[1] = ["mass", [sys.executable, "-c", sleeper]]
        ctrl_c_on()
        proc = subprocess.Popen(
            run.command(stubs),
            cwd=run.work,
            env=run.env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            end = time.monotonic() + TIMEOUT
            while not started.exists() and time.monotonic() < end:
                time.sleep(0.05)
            self.assertTrue(started.exists(), "the sleeping part never started")
            proc.send_signal(signal.SIGINT)
            out, err = proc.communicate(timeout=TIMEOUT)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate()
        self.assertEqual(proc.returncode, 130, out + err)
        self.assertNotRegex(out + err, r"(?m)^\S+: (ok|FAILED)$")
        self.assertEqual(run.ran(), ["check"])
        self.assertEqual(list(run.tmp.iterdir()), [])
        child = int(pidfile.read_text(encoding="utf-8"))
        deadline = time.monotonic() + 10
        alive = True
        while alive and time.monotonic() < deadline:
            try:
                os.kill(child, 0)
            except ProcessLookupError:
                alive = False
            else:
                time.sleep(0.05)
        self.assertFalse(alive, "the running part was not stopped")


@unittest.skipUnless(shutil.which("git"), "git not installed")
class DirtyTree(unittest.TestCase):
    """RELEASE-CHECK-AC03: a dirty tree is named in the last line, never failing the run."""

    def test_RELEASE_CHECK_AC03_dirty_paths_named_last_not_part_output(self) -> None:
        run = Run(self)
        run.git_init()
        (run.work / "left-over.txt").write_text("x", encoding="utf-8")
        maker = "open('made-by-part.txt', 'w').close()"
        stubs = run.stubs()
        stubs.insert(1, ["maker", [sys.executable, "-c", maker]])
        proc = run.run(stubs)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        out = lines(proc)
        self.assertIn("left-over.txt", out[-1])
        self.assertNotIn("made-by-part.txt", proc.stdout + proc.stderr)
        self.assertTrue(SUMMARY.match(out[-2]), out)
        self.assertEqual(run.ran(), NAMES)

    def test_RELEASE_CHECK_AC03_dirty_tree_never_changes_exit_code(self) -> None:
        run = Run(self)
        run.git_init()
        (run.work / "left-over.txt").write_text("x", encoding="utf-8")
        proc = run.run(run.stubs({"skills-stale": 1}))
        self.assertEqual(proc.returncode, 1)
        self.assertIn("left-over.txt", lines(proc)[-1])

    def test_RELEASE_CHECK_AC03_clean_tree_prints_no_warning(self) -> None:
        run = Run(self)
        run.git_init()
        proc = run.run(run.stubs())
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(lines(proc), [f"{name}: ok" for name in NAMES])

    def test_RELEASE_CHECK_AC03_no_git_or_no_work_tree_skips_with_reason(self) -> None:
        for case in ("not a work tree", "git missing"):
            with self.subTest(case=case):
                run = Run(self)
                if case == "git missing":
                    run.git_init()
                    empty = run.root / "empty-path"
                    empty.mkdir()
                    run.env["PATH"] = str(empty)
                proc = run.run(run.stubs())
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                last = lines(proc)[-1]
                self.assertTrue(last.startswith("dirty-tree check skipped: "), lines(proc))
                self.assertGreater(len(last), len("dirty-tree check skipped: "))
                self.assertEqual(run.ran(), NAMES)


class ReleaseRules(unittest.TestCase):
    """RELEASE-CHECK-AC04: the release rules in CONTRIBUTING.md name the check."""

    def section(self) -> str:
        text = CONTRIBUTING.read_text(encoding="utf-8")
        start = text.index("Commits, versions and pull requests")
        end = text.find("\n## ", start)
        return " ".join(text[start : end if end != -1 else None].split())

    def test_RELEASE_CHECK_AC04_rules_say_run_rerun_clean_and_record(self) -> None:
        section = self.section()
        self.assertIn("make release-check", section)
        prepare = section.index("make release VERSION=X.Y.Z")
        bullets = [b for b in section.split(" - ") if "make release-check" in b]
        self.assertTrue(bullets)
        self.assertGreater(section.index("make release-check"), prepare)
        rule = " ".join(bullets).lower()
        self.assertIn("make release version=x.y.z", rule)
        self.assertRegex(rule, r"before push")
        self.assertIn("commit", rule)
        self.assertRegex(rule, r"re-?run")
        self.assertIn("clean tree", rule)
        self.assertIn("docs/progress.md", rule)
        self.assertIn("record", rule)


if __name__ == "__main__":
    unittest.main()
