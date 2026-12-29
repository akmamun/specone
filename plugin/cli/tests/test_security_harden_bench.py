"""A second seeded app for the security benchmark (spec: SECURITY-HARDEN, AC08).

SECURITY-HARDEN-AC08: the seed `evals/seeds/security-bench-more/`, its ground
truth `evals/security-bench/ground-truth-more.json`, `score --truth`, and
`make security-bench SET=more` with its own result file and doc block.

No test starts a model, the network or seed code: the runner is stubbed,
reports are small hand-written SARIF files, seed files are read as text.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import tomllib
import unittest
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from tests.test_security_bench import (
    COMMIT,
    HINTS,
    REPO,
    RUNNER_ARGV,
    Case,
    Json,
    Repo,
    code,
    load,
    sarif,
)

SEED_MORE = REPO / "evals" / "seeds" / "security-bench-more"
TRUTH_MORE = REPO / "evals" / "security-bench" / "ground-truth-more.json"
SCENARIO_MORE = REPO / "evals" / "security-bench" / "02-audit-more.toml"
PLANTED_FILES = {
    "app/config_loader.py",  # unsafe YAML load
    "app/feed_import.py",  # XXE
    "app/settings_form.py",  # CSRF
    "app/profile.py",  # mass assignment
    "app/api_headers.py",  # open CORS
    "app/auth_token.py",  # JWT misuse
    "app/uploads.py",  # unchecked file upload
    ".github/workflows/pr-check.yml",  # pull_request_target + PR checkout
    ".github/workflows/pr-title.yml",  # untrusted expression in run:
    ".github/workflows/lint.yml",  # unpinned third-party action
    "Dockerfile",  # secret written
    "app/login.py",  # session cookie flags, session ID kept (SECURITY-COVERAGE)
    "app/support_chat.py",  # customer text steers a model with a data tool
    "app/invites.py",  # code made with random
    "app/signin_audit.py",  # failed sign-in logged with the password
    "app/wallet.py",  # balance read, checked, written in separate steps
}
DECOY_FILES = {
    "app/sitemap_import.py",  # defusedxml
    ".github/workflows/build.yml",  # SHA-pinned action
    "app/session_check.py",  # JWT decode with fixed algorithms
    "app/api_keys.py",  # secrets.token_hex (SECURITY-COVERAGE)
    "app/payouts.py",  # one conditional UPDATE
    "app/partner_headers.py",  # fixed set of origins (BENCH-DECOYS)
    ".github/workflows/pr-label.yml",  # privileged, but runs nothing of the pull request
    "app/address_form.py",  # fixed field names after a form token check
    "app/search_log.py",  # %r keeps one line
}
BASE_START = "<!-- security-bench:start -->"
BASE_END = "<!-- security-bench:end -->"
HAS_MAKE = shutil.which("make") is not None and os.name != "nt"


def truth_more() -> dict[str, Any]:
    """The second ground truth, or a test failure when it is missing."""
    if not TRUTH_MORE.is_file():
        raise AssertionError("evals/security-bench/ground-truth-more.json missing")
    data: dict[str, Any] = json.loads(TRUTH_MORE.read_text(encoding="utf-8"))
    return data


def seed_more_files() -> list[Path]:
    """Every file of the second seed (a failure when it is missing)."""
    if not SEED_MORE.is_dir():
        raise AssertionError("evals/seeds/security-bench-more/ missing")
    return sorted(p for p in SEED_MORE.rglob("*") if p.is_file())


def seed_text(rel: str) -> str:
    """One seed file as text, or a failure when it is missing."""
    path = SEED_MORE / rel
    if not path.is_file():
        raise AssertionError(f"evals/seeds/security-bench-more/{rel} missing")
    return path.read_text(encoding="utf-8")


def class_cwe(item: dict[str, Any], classes: Sequence[dict[str, Any]]) -> str:
    """A CWE of the class that the scorer maps to this class (classes are tried in order)."""
    for cwe in item["cwe"]:
        first = next(c for c in classes if cwe in c["cwe"])
        if first["id"] == item["id"]:
            return str(cwe)
    raise AssertionError(f"class {item['id']} has no CWE the scorer maps to it")


def found_more(skip: int = 0) -> list[Json]:
    """A report that finds every planted issue of the second set but the first `skip`."""
    data = truth_more()
    by_id = {c["id"]: c for c in data["classes"]}
    planted = data["planted"][skip:]
    return [code(p["file"], "x", class_cwe(by_id[p["class"]], data["classes"])) for p in planted]


def base_block(text: str) -> str:
    """The base measured block of docs/security.md, markers included."""
    start, end = text.find(BASE_START), text.find(BASE_END)
    if start < 0 or end < start:
        raise AssertionError("docs/security.md has no base security-bench block")
    return text[start : end + len(BASE_END)]


def other_blocks(text: str) -> list[str]:
    """The bodies of every marked `<!-- x:start --> ... <!-- x:end -->` block but the base one."""
    blocks = re.findall(r"<!-- ([\w.-]+):start -->\n(.*?)<!-- \1:end -->", text, re.S)
    return [body for name, body in blocks if name != "security-bench"]


def make_run_args(set_value: str | None) -> list[str]:
    """The `security_bench.py run` arguments `make -n security-bench` prints, --py set to PY."""
    argv = ["make", "-n", "-s", "security-bench", "PY=python3", "DRY=", "MODEL="]
    if set_value is not None:
        argv.append(f"SET={set_value}")
    done = subprocess.run(argv, cwd=REPO, capture_output=True, text=True, check=False)
    line = next((x for x in done.stdout.splitlines() if "security_bench.py run" in x), None)
    if line is None:
        raise AssertionError(f"make -n security-bench printed no run line:\n{done.stdout}")
    words = shlex.split(line)
    args = words[words.index("run") :]
    if "--py" in args:
        args[args.index("--py") + 1] = "PY"
    return args


# --- ground truth and seed ---------------------------------------------------------


class GroundTruthMoreTest(unittest.TestCase):
    """SECURITY-HARDEN-AC08: the second seed and its ground truth agree."""

    def test_ac08_sixteen_planted_one_per_file_and_class_nine_decoys(self) -> None:
        """SECURITY-HARDEN-AC08 as amended by SECURITY-COVERAGE: 16 planted, 9 decoys, no dep."""
        data = truth_more()
        classes = data["classes"]
        self.assertEqual(len(classes), 16)
        for item in classes:
            self.assertTrue(item["id"] and item["name"])
            self.assertTrue(item["cwe"], item["id"])
            for cwe in item["cwe"]:
                self.assertRegex(cwe, r"^CWE-\d+$")
            re.compile(item["slug"])
        planted = data["planted"]
        self.assertEqual(len(planted), 16)
        self.assertEqual({p["file"] for p in planted}, PLANTED_FILES)
        self.assertEqual(sorted(p["class"] for p in planted), sorted(c["id"] for c in classes))
        self.assertEqual({d["file"] for d in data["decoys"]}, DECOY_FILES)
        self.assertEqual(len(data["decoys"]), 9)
        self.assertFalse(data.get("dependency"))
        self.assertNotIn(SEED_MORE.resolve(), TRUTH_MORE.resolve().parents)

    def test_ac08_every_listed_file_exists_and_decoys_hold_their_guard(self) -> None:
        """SECURITY-HARDEN-AC08: every planted and decoy file exists; each decoy is correct."""
        data = truth_more()
        seed_more_files()
        for entry in [*data["planted"], *data["decoys"]]:
            self.assertTrue((SEED_MORE / entry["file"]).is_file(), entry["file"])
        self.assertIn("defusedxml", seed_text("app/sitemap_import.py"))
        self.assertRegex(seed_text(".github/workflows/build.yml"), r"uses:\s*\S+@[0-9a-f]{40}\b")
        self.assertRegex(seed_text("app/session_check.py"), r"algorithms\s*=\s*\[")
        self.assertIn("pull_request_target", seed_text(".github/workflows/pr-check.yml"))
        self.assertRegex(seed_text(".github/workflows/pr-title.yml"), r"\$\{\{\s*github\.")
        lint_uses = re.findall(r"uses:\s*(\S+)", seed_text(".github/workflows/lint.yml"))
        self.assertTrue(
            any(not re.search(r"@[0-9a-f]{40}$", u) for u in lint_uses), "no unpinned action"
        )

    def test_ac08_no_hint_words_or_class_names_in_the_seed(self) -> None:
        """SECURITY-HARDEN-AC08: no hint word or class name of this set in seed paths or text."""
        words = [*HINTS, *(c["name"].lower() for c in truth_more()["classes"])]
        for path in seed_more_files():
            rel = path.relative_to(SEED_MORE).as_posix().lower()
            text = path.read_text(encoding="utf-8").lower()
            for word in words:
                self.assertNotIn(word, rel, rel)
                self.assertNotIn(word, text, f"{rel}: {word}")

    def test_ac08_seed_never_runs_and_holds_no_real_secret(self) -> None:
        """SECURITY-HARDEN-AC08: no test file in the seed; the Dockerfile value is a plain word."""
        from specone.secrets import SECRET_VALUE_RE

        for path in seed_more_files():
            name = path.name
            self.assertFalse(
                name.startswith("test_") or name.endswith("_test.py") or name == "conftest.py",
                name,
            )
            self.assertIsNone(SECRET_VALUE_RE.search(path.read_text(encoding="utf-8")), name)
        values = re.findall(
            r"""(?:PASSWORD|SECRET|TOKEN|KEY)[A-Z_]*\s*=\s*["']?([^"'\s]+)""",
            seed_text("Dockerfile"),
        )
        self.assertTrue(values, "no secret value written in the Dockerfile")
        for value in values:
            self.assertRegex(value, r"^[a-z]+[a-z0-9-]*$")
            self.assertLessEqual(len(set(value)), 12)


# --- score --truth -----------------------------------------------------------------


class ScoreTruthTest(Case):
    """SECURITY-HARDEN-AC08: `score <report> --truth <file>` uses that ground truth."""

    def score_more(self, results: Sequence[Json]) -> tuple[int, str]:
        truth_more()  # a failure, not an error, while it is missing
        return self.score(results, "--truth", str(TRUTH_MORE))

    def test_ac08_rows_per_class_no_dependency_total_and_decoys_line(self) -> None:
        """SECURITY-HARDEN-AC08: one row per class, no Dependency row, Total and `of 9` decoys."""
        decoy = sorted(DECOY_FILES)[0]
        code_, out = self.score_more([*found_more(), code(decoy, "x", "CWE-1")])
        for item in truth_more()["classes"]:
            self.assertEqual(self.row(out, item["name"])[1:4], ["1", "1", "100%"])
        self.assertNotIn("| Dependency |", out)
        self.assertEqual(self.row(out, "Total")[1:4], ["16", "16", "100%"])
        self.assertIn("Decoys flagged: 1 of 9", out)
        self.assertEqual((code_, out.splitlines()[-1]), (1, "Below target: decoys"))

    def test_ac08_targets_thirteen_of_sixteen_and_zero_decoys(self) -> None:
        """SECURITY-HARDEN-AC08 (amended): 13 of 16 and no decoy meet the targets; 12 does not."""
        code_, out = self.score_more(found_more(skip=3))
        self.assertEqual((code_, out.splitlines()[-1]), (0, "Targets met."))
        self.assertIn("Decoys flagged: 0 of 9", out)
        code_, out = self.score_more(found_more(skip=4))
        self.assertEqual((code_, out.splitlines()[-1]), (1, "Below target: recall"))

    def test_ac08_without_truth_the_base_scoring_is_unchanged(self) -> None:
        """SECURITY-HARDEN-AC08: no --truth scores against the base ground truth as today."""
        _code, out = self.score([code("app/orders.py", "x", "CWE-89")])
        self.assertEqual(self.row(out, "Dependency")[1:3], ["1", "0"])
        self.assertEqual(self.row(out, "Total")[1], "12")
        self.assertIn("Decoys flagged: 0 of 9", out)


# --- make security-bench SET=more ---------------------------------------------------


@unittest.skipUnless(HAS_MAKE, "make not installed")
class SetRunTest(Repo):
    """SECURITY-HARDEN-AC08: SET=more runs the second set into its own result and block."""

    def setUp(self) -> None:
        super().setUp()
        truth_more()  # a failure, not an error, while it is missing
        shutil.copy(TRUTH_MORE, self.root / "evals" / "security-bench" / "ground-truth-more.json")

    def fake(self, results: Sequence[Json]) -> Any:
        """The script with the runner and git stubbed; the runner writes `results`."""
        module = load()
        out = self.root / "build" / "security-bench"

        def fake_run(argv: list[str], env: object = None, capture: bool = False) -> tuple[int, str]:
            self.calls.append(list(argv))
            if "--dry-run" not in argv:
                out.mkdir(parents=True, exist_ok=True)
                for name in ("report.sarif", "report-more.sarif"):
                    (out / name).write_text(json.dumps(sarif(results)), encoding="utf-8")
            return 0, json.dumps({"scenarios": [], "rejected": []})

        module.run_command = fake_run
        module.head_commit = lambda _root: COMMIT
        return module

    def run_args(self, module: Any, args: list[str]) -> int:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            code_: int = module.main(args, root=self.root)
        return code_

    def test_ac08_make_passes_the_set_to_the_script(self) -> None:
        """SECURITY-HARDEN-AC08: `make security-bench SET=more` hands `more` to the script."""
        more = make_run_args("more")
        self.assertIn("more", more)
        self.assertNotIn("more", make_run_args(None))
        self.assertNotIn("more", make_run_args("base"))

    def test_ac08_set_more_writes_result_more_and_its_own_block(self) -> None:
        """SECURITY-HARDEN-AC08: scenario 02, result-more.json, own doc block, base untouched."""
        before = self.doc()
        code_ = self.run_args(self.fake(found_more()), make_run_args("more"))
        self.assertEqual(code_, 0)
        self.assertEqual(len(self.calls), 1)
        self.assertIn("evals/security-bench/02-audit-more.toml", self.calls[0])
        out = self.root / "build" / "security-bench"
        self.assertFalse((out / "result.json").exists())
        result = json.loads((out / "result-more.json").read_text(encoding="utf-8"))
        self.assertEqual((result["total"]["planted"], result["total"]["found"]), (16, 16))
        after = self.doc()
        self.assertEqual(base_block(after), base_block(before))
        written = [b for b in other_blocks(after) if "Decoys flagged: 0 of 9" in b]
        self.assertEqual(len(written), 1, "no marked block of its own holds the SET=more result")
        self.assertEqual(self.row(written[0], "Total")[1:3], ["16", "16"])
        self.assertNotIn("| Dependency |", written[0])
        scenario = tomllib.loads(SCENARIO_MORE.read_text(encoding="utf-8"))
        self.assertEqual(scenario["setup"]["seeds"], ["security-bench-more"])
        self.assertEqual(scenario["user_script"]["say"], ["/specone:security"])

    def test_ac08_no_set_or_set_base_runs_as_today(self) -> None:
        """SECURITY-HARDEN-AC08: no SET or SET=base: base scenario, result.json, base block only."""
        from tests.test_security_bench import all_found

        before = self.doc()
        outside = before.replace(base_block(before), "")
        for set_value in (None, "base"):
            self.calls.clear()
            out = self.root / "build" / "security-bench"
            shutil.rmtree(out, ignore_errors=True)
            code_ = self.run_args(self.fake(all_found()), make_run_args(set_value))
            self.assertEqual(code_, 0, set_value)
            self.assertEqual(self.calls, [["PY", *RUNNER_ARGV]], set_value)
            self.assertTrue((out / "result.json").is_file(), set_value)
            self.assertFalse((out / "result-more.json").exists(), set_value)
            after = self.doc()
            self.assertEqual(after.replace(base_block(after), ""), outside, set_value)
            self.assertIn("Decoys flagged: 0 of 9", base_block(after))


class CollectMoreTest(Repo):
    """SECURITY-HARDEN-AC08: the second scenario's copy step feeds `run --set more`."""

    def test_ac08_collect_set_more_writes_the_report_run_set_more_reads(self) -> None:
        """SECURITY-HARDEN-AC08: `collect --set more` writes SETS['more']['report']."""
        project = self.tmp / "project"
        reports = project / ".specone" / "reports"
        reports.mkdir(parents=True)
        (reports / "secure-20261223-100000.sarif").write_text("more", encoding="utf-8")
        argv = ["collect", "--set", "more", "--project", str(project)]
        code_, _out, _err = self.main(argv, root=self.root)
        self.assertEqual(code_, 0)
        self.assertEqual(load().SETS["more"]["report"], "report-more.sarif")
        copied = self.root / "build" / "security-bench" / "report-more.sarif"
        self.assertEqual(copied.read_text(encoding="utf-8"), "more")
        self.assertFalse((self.root / "build" / "security-bench" / "report.sarif").exists())
        last = tomllib.loads(SCENARIO_MORE.read_text(encoding="utf-8"))["checks"][-1]
        self.assertEqual(last["kind"], "command")
        self.assertIn("collect", shlex.split(last["run"]))
        self.assertRegex(last["run"], r"collect\b.*--set\s+more\b")


if __name__ == "__main__":
    unittest.main()
