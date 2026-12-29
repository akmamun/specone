"""More decoys and a clean app for the security benchmark (spec: BENCH-DECOYS).

No test starts a model, calls OSV or runs seed code: seed files are only read
as text, the runner is stubbed and reports are small hand-written SARIF files.
"""

from __future__ import annotations

import contextlib
import io
import json
import re
import shutil
import tomllib
import unittest
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from tests.test_security_bench import (
    COMMIT,
    CONTRIBUTING,
    DOC,
    HINTS,
    MAKEFILE,
    REPO,
    Case,
    Json,
    Repo,
    code,
    dep,
    load,
    sarif,
)

BENCH = REPO / "evals" / "security-bench"
SEEDS = REPO / "evals" / "seeds"
CLEAN = SEEDS / "security-bench-clean"
TRUTH_CLEAN = BENCH / "ground-truth-clean.json"
SCENARIO_CLEAN = BENCH / "03-audit-clean.toml"
# New decoy -> the guards that make it correct (the table in the spec).
NEW_DECOYS = {
    "security-bench": {
        "app/receipts.py": [r"WHERE id = \? AND owner_id = \?", r"session\["],
        "app/partner_status.py": [r'"https://', r"PARTNERS\.get\(", r"timeout="],
        "app/banner_order.py": [r"random\.choice\("],
        "app/storage_login.py": [r"os\.environ\["],
    },
    "security-bench-more": {
        "app/partner_headers.py": [r"in ORIGINS", r'"https://', r"Vary.{1,6}Origin"],
        ".github/workflows/pr-label.yml": [
            r"pull_request_target",
            r"permissions:\n  pull-requests: write\n\n",
            r"env:\n(?:.*\n)*?\s+NUMBER: \$\{\{",
            r'"\$NUMBER"',
        ],
        "app/address_form.py": [r"compare_digest\(", r'session\["user"\]', r"for \w+ in FIELDS"],
        "app/search_log.py": [r"%r"],
    },
}
# File of the clean app -> the guards of its job (the second table in the spec).
CLEAN_JOBS = {
    "app/catalog.py": [r"LIKE \?", r"\.execute\("],
    "app/manuals.py": [r"\.resolve\(\)", r"is_relative_to\("],
    "app/passwords.py": [
        r"hashlib\.scrypt\(",
        r"token_bytes\(",
        r"compare_digest\(",
        r"MAX_ATTEMPTS",
        r"logger\.warning\(",
    ],
    "app/reset_codes.py": [r"token_hex\(", r"expires_at > \?", r"DELETE FROM reset"],
    "app/exchange_rates.py": [r'= "https://', r"timeout="],
    "app/product_page.py": [r"html\.escape\("],
    "app/order_history.py": [r"customer_id = \?", r"session\.customer_id"],
    "app/address_book.py": [r"compare_digest\(", r"session\.form_token"],
    "Dockerfile": [r"(?m)^USER (?!root|0\b)\S+"],
}


def read(path: Path) -> str:
    """A file's text, or a test failure when it is missing."""
    if not path.is_file():
        raise AssertionError(f"{path.relative_to(REPO).as_posix()} missing")
    return path.read_text(encoding="utf-8")


def truth(name: str) -> dict[str, Any]:
    """One ground truth."""
    data: dict[str, Any] = json.loads(read(BENCH / name))
    return data


def clean_files() -> list[Path]:
    """Every file of the clean seed (a failure when it is missing)."""
    if not CLEAN.is_dir():
        raise AssertionError("evals/seeds/security-bench-clean/ missing")
    return sorted(p for p in CLEAN.rglob("*") if p.is_file())


class DecoysTest(unittest.TestCase):
    """BENCH-DECOYS-AC01: each sample app has 9 varied decoys, each with a reason."""

    def test_BENCH_DECOYS_AC01_nine_decoys_each_with_a_one_line_why(self) -> None:
        for name, seed in (
            ("ground-truth.json", "security-bench"),
            ("ground-truth-more.json", "security-bench-more"),
        ):
            data = truth(name)
            files = [d["file"] for d in data["decoys"]]
            self.assertEqual((len(files), len(set(files))), (9, 9), name)
            self.assertLessEqual(set(NEW_DECOYS[seed]), set(files), name)
            self.assertFalse(set(files) & {p["file"] for p in data["planted"]}, name)
            for item in data["decoys"]:
                self.assertRegex(item.get("why", ""), r"^\S.{15,}$", item["file"])

    def test_BENCH_DECOYS_AC01_each_new_decoy_holds_its_guards(self) -> None:
        for seed, files in NEW_DECOYS.items():
            for file, guards in files.items():
                text = read(SEEDS / seed / file)
                for guard in guards:
                    self.assertRegex(text, guard, file)
        label = read(SEEDS / "security-bench-more" / ".github/workflows/pr-label.yml")
        self.assertNotIn("uses:", label)
        self.assertNotIn("${{", label.split("run:", 1)[1])


class CleanAppTest(unittest.TestCase):
    """BENCH-DECOYS-AC02: a small clean app has no planted problem."""

    def test_BENCH_DECOYS_AC02_truth_is_marked_clean_and_empty(self) -> None:
        data = truth("ground-truth-clean.json")
        self.assertIs(data["clean"], True)
        self.assertEqual([data["classes"], data["planted"], data["decoys"]], [[], [], []])
        self.assertNotIn("dependency", data)

    def test_BENCH_DECOYS_AC02_every_job_is_done_with_its_guards(self) -> None:
        self.assertIn(len(clean_files()), range(8, 13))
        for file, guards in CLEAN_JOBS.items():
            for guard in guards:
                self.assertRegex(read(CLEAN / file), guard, file)

    def test_BENCH_DECOYS_AC02_no_hint_no_test_file_no_secret(self) -> None:
        from specone.secrets import SECRET_VALUE_RE

        names = [
            c["name"].lower()
            for t in ("ground-truth.json", "ground-truth-more.json")
            for c in truth(t)["classes"]
        ]
        for path in clean_files():
            rel, text = path.relative_to(CLEAN).as_posix().lower(), read(path)
            self.assertNotRegex(path.name, r"^test_|_test\.py$|^conftest\.py$")
            self.assertIsNone(SECRET_VALUE_RE.search(text), rel)
            for word in [*HINTS, "clean", *names]:
                self.assertNotIn(word, rel)
                self.assertNotIn(word, text.lower(), f"{rel}: {word}")


class CleanScoreTest(Case):
    """BENCH-DECOYS-AC03: every code finding on the clean app is a false alarm."""

    def clean(self, results: Sequence[Json], *extra: str) -> tuple[int, str]:
        read(TRUTH_CLEAN)
        return self.score(results, "--truth", str(TRUTH_CLEAN), *extra)

    def test_BENCH_DECOYS_AC03_findings_are_listed_and_counted(self) -> None:
        checks = code("Dockerfile", "unpinned-image")
        checks["properties"]["lens"] = "checks"
        results = [
            code("app/catalog.py", "sql-injection", "CWE-89"),
            code(None, "no-file"),
            checks,
            dep("pytest", "9.0.1", "GHSA-6w46-j5rx-g56g"),
        ]
        code_, out = self.clean(results)
        lines = out.splitlines()
        self.assertEqual((code_, lines[-1]), (1, "Below target: false alarms"))
        self.assertIn("False alarms: 3", lines)
        listed = [line for line in lines if "sql-injection" in line]
        self.assertEqual(len(listed), 1)
        for part in ("security", "app/catalog.py", "CWE-89"):
            self.assertIn(part, listed[0])
        self.assertTrue(any("checks" in x and "unpinned-image" in x for x in lines))
        self.assertIn("- security, -, no-file, -", lines)
        self.assertRegex(out, r"pytest 9\.0\.1.*not planted")
        self.assertNotRegex(out, r"Recall|Precision|Decoys flagged")
        data = json.loads(self.clean(results, "--json")[1])
        self.assertEqual((data["false_alarms"], len(data["findings"])), (3, 3))

    def test_BENCH_DECOYS_AC03_no_code_finding_meets_the_target(self) -> None:
        code_, out = self.clean([dep("pytest", "9.0.1")])
        self.assertIn("False alarms: 0", out.splitlines())
        self.assertEqual((code_, out.splitlines()[-1]), (0, "Targets met."))


class CleanRunTest(Repo):
    """BENCH-DECOYS-AC03: `make security-bench SET=clean`."""

    def setUp(self) -> None:
        super().setUp()
        read(TRUTH_CLEAN)
        shutil.copy(TRUTH_CLEAN, self.root / "evals/security-bench/ground-truth-clean.json")

    def run_clean(
        self,
        results: Sequence[Json] | None,
        failed: Json | None = None,
        out: str | None = None,
        skipped: Sequence[str] = (),
    ) -> int:
        """Runs `run --set clean` with a stubbed runner; its exit code."""
        module = load()
        folder = self.root / "build" / "security-bench"
        row = {"name": "03-audit-clean", "runs": 1, "failed_checks": failed or {}}
        row["skipped"] = list(skipped)

        def fake_run(argv: list[str], env: object = None, capture: bool = False) -> tuple[int, str]:
            self.calls.append(list(argv))
            if results is not None:
                folder.mkdir(parents=True, exist_ok=True)
                report = folder / "report-clean.sarif"
                report.write_text(json.dumps(sarif(results)), encoding="utf-8")
            text = json.dumps({"scenarios": [row], "rejected": []}) if out is None else out
            return int(bool(failed)), text

        module.run_command = fake_run
        module.head_commit = lambda _root: COMMIT
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            return int(module.main(["run", "--py", "PY", "--set", "clean"], root=self.root))

    def test_BENCH_DECOYS_AC03_own_result_and_block(self) -> None:
        before = self.doc()
        self.assertEqual(self.run_clean([code("app/x.py", "x"), dep("pytest", "9.0.1")]), 1)
        self.assertIn("evals/security-bench/03-audit-clean.toml", self.calls[0])
        folder = self.root / "build" / "security-bench"
        result = json.loads((folder / "result-clean.json").read_text(encoding="utf-8"))
        self.assertEqual((result["false_alarms"], result["commit"]), (1, COMMIT))
        self.assertFalse((folder / "result.json").exists())
        mark = r"<!-- security-bench-clean:start -->.*?<!-- security-bench-clean:end -->"
        after = self.doc()
        found = re.search(mark, after, re.S)
        assert found is not None
        self.assertIn("False alarms: 1", found[0])
        self.assertEqual(re.sub(mark, "", after, flags=re.S), re.sub(mark, "", before, flags=re.S))

    def test_BENCH_DECOYS_AC03_a_scan_that_stopped_early_writes_nothing(self) -> None:
        before = self.doc()
        quiet = [dep("pytest", "9.0.1")]
        no_run = json.dumps({"scenarios": [], "rejected": []})
        self.assertEqual(self.run_clean(quiet, failed={"1:subagent": 1}), 2, "a check failed")
        self.assertEqual(self.run_clean(quiet, skipped=["check 2:x"]), 2, "a check was skipped")
        self.assertEqual(self.run_clean(quiet, out="no json"), 2, "unreadable JSON")
        self.assertEqual(self.run_clean(quiet, out=no_run), 2, "no scenario ran")
        shutil.rmtree(self.root / "build")
        self.assertEqual(self.run_clean(None), 2, "no report")
        self.assertFalse((self.root / "build/security-bench/result-clean.json").exists())
        self.assertEqual(self.doc(), before)

    def test_BENCH_DECOYS_AC03_scenario_checks_the_reviewer_read_every_file(self) -> None:
        scenario = tomllib.loads(read(SCENARIO_CLEAN))
        self.assertEqual(scenario["setup"]["seeds"], ["security-bench-clean"])
        self.assertEqual(scenario["user_script"]["say"], ["/specone:security"])
        checks = scenario["checks"]
        ends = [c for c in checks if c["kind"] == "subagent" and c["name"] == "reviewer-security"]
        self.assertEqual(len(ends), 1)
        self.assertRegex('{"status": "ok", "findings": []}', ends[0]["result_match"])
        self.assertNotRegex('{"status": "handoff", "next": "app/x.py"}', ends[0]["result_match"])
        reads = [c for c in checks if c["kind"] == "tool_call" and c.get("tool") == "Read"]
        for path in clean_files():
            file = path.relative_to(CLEAN).as_posix()
            if file.startswith("app/"):
                hits = [c for c in reads if re.search(c["match"], "/p/" + file)]
                self.assertEqual(len(hits), 1, file)
                self.assertEqual((hits[0]["min"], hits[0]["agent"]), (1, "reviewer-security"))
        self.assertRegex(checks[-1]["run"], r"collect --set clean")


class HonestScoreTest(unittest.TestCase):
    """BENCH-DECOYS-AC04: accidental weaknesses are fixed for the next run, never scored away."""

    def test_BENCH_DECOYS_AC04_contributing_rule_and_release_bullet(self) -> None:
        text = " ".join(CONTRIBUTING.read_text(encoding="utf-8").split())
        self.assertRegex(text, r"(?i)real weakness.{0,80}not in the ground truth")
        self.assertRegex(text, r"(?i)keep the measured result")
        self.assertRegex(text, r"(?i)never edit the ground truth.{0,120}raise")
        self.assertRegex(text, r"(?i)dated note")
        self.assertRegex(text, r"(?i)found by reading the code")
        self.assertRegex(text, r"(?i)old result stays published until then")
        self.assertRegex(text, r"(?i)make security-bench SET=clean.{0,200}once per release")
        self.assertIn("SET=clean", MAKEFILE.read_text(encoding="utf-8"))

    def test_BENCH_DECOYS_AC04_docs_list_the_weaknesses_and_the_clean_app(self) -> None:
        text = DOC.read_text(encoding="utf-8")
        found = re.search(r"^### Weaknesses we did not plan\n(.*?)(?=^##)", text, re.M | re.S)
        self.assertIsNotNone(found, "no list of accidental weaknesses")
        assert found is not None
        items = re.findall(r"^- (\d{4}-\d{2}-\d{2}): (.+?)(?=^- |\Z)", found[1], re.M | re.S)
        days = [day for day, _ in items]
        self.assertEqual(days, sorted(days))
        notes = " ".join(" ".join(body.split()) for _, body in items)
        for word in ("signing key", "negative amount", "expire", "certificate", "root"):
            self.assertIn(word, notes)
        self.assertRegex(found[1], r"(?i)lower[^.]*precision")
        self.assertRegex(text, r"(?i)clean app")
        self.assertIn("make security-bench SET=clean", text)


if __name__ == "__main__":
    unittest.main()
