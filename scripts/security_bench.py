"""Seeded benchmark of the security audit (SECURITY-BENCH).

`security_bench.py score <report> [--json] [--truth <file>]` matches a SARIF
report written by `specone audit --sarif` to the ground truth (by default
`evals/security-bench/ground-truth.json`) and prints recall and precision per
class; a ground truth with no dependency issue gets no Dependency row. A code finding
gets a class by its CWE, else by the first class slug regex that matches its
slug; it matches a planted issue when file and class are the same. Exit 0
when the targets are met, 1 when one is not, 2 when the report is missing or
not from specone.

`security_bench.py audit` (`make security-bench-audit`) copies the fixture
and the seed into a temp folder, runs `specone audit --sarif` there with an
empty input and scores only the dependency part. It starts no model; it
needs the network for OSV.

`security_bench.py run` (`make security-bench`, owner only: it costs money)
runs the scenario `evals/security-bench/01-audit.toml` once with the main
model through the eval runner, scores the report the scenario copied to
`build/security-bench/report.sarif`, writes `build/security-bench/
result.json` and replaces the measured block of `docs/security.md`. A run
that cannot finish changes no file and exits 2 (130 after Ctrl-C).
`--dry-run` passes `--dry-run` to the runner and prints the cost estimate.
`--set more` (`make security-bench SET=more`, SECURITY-HARDEN-AC08) runs the
second seeded app instead: `02-audit-more.toml`, `ground-truth-more.json`,
`result-more.json` and its own marked block; see SETS. `--set clean`
(BENCH-DECOYS-AC03) runs the clean app, where every code finding is a false
alarm; it writes a result only when every check of its scenario passed, so a
scan that stopped early never counts as 0 false alarms.

`security_bench.py collect` is the scenario's last check: run in the temp
project, it copies the newest `.specone/reports/secure-*.sarif` into this
checkout (`--set more`: as `report-more.sarif`). Standard library only.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import release_eval  # reuse: run, write_atomic, head_commit, current_version

ROOT = Path(__file__).resolve().parent.parent
TRUTH = Path("evals/security-bench/ground-truth.json")
SCENARIO = "evals/security-bench/01-audit.toml"
FIXTURE = Path("evals/mass/fixtures/python-requirements-pinned")
SEED = Path("evals/seeds/security-bench")
OUT = Path("build/security-bench")
DOC = Path("docs/security.md")
START = "<!-- security-bench:start -->"
END = "<!-- security-bench:end -->"
COST_LINE = "Estimated cost: about US$3 per run (Claude Opus 5.5 list price)."
EMPTY_INPUT = '{"findings": [], "waivers": []}'
COLUMNS = ["Class", "Planted", "Found", "Recall", "Reported", "Precision"]
RECALL_TARGET = 0.8  # at least 80% of the planted issues
DECOY_RATE = 0.1  # at most 1 flagged decoy per 10 decoys
OSV_DOWN = "cannot reach the OSV database"
# One entry per seeded app: ground truth, scenario, report, result file and doc markers.
SETS: dict[str, dict[str, Any]] = {
    "base": {
        "truth": TRUTH,
        "scenario": SCENARIO,
        "report": "report.sarif",
        "result": "result.json",
        "start": START,
        "end": END,
    },
    "more": {
        "truth": Path("evals/security-bench/ground-truth-more.json"),
        "scenario": "evals/security-bench/02-audit-more.toml",
        "report": "report-more.sarif",
        "result": "result-more.json",
        "start": "<!-- security-bench-more:start -->",
        "end": "<!-- security-bench-more:end -->",
    },
    "clean": {
        "truth": Path("evals/security-bench/ground-truth-clean.json"),
        "scenario": "evals/security-bench/03-audit-clean.toml",
        "report": "report-clean.sarif",
        "result": "result-clean.json",
        "start": "<!-- security-bench-clean:start -->",
        "end": "<!-- security-bench-clean:end -->",
        "strict": True,  # every check of the scenario must pass (BENCH-DECOYS-AC03)
    },
}

# Module names, so tests can replace them.
run_command = release_eval.run
head_commit = release_eval.head_commit


class BenchError(Exception):
    """The run cannot finish; no file changes (exit 2)."""


# --- scoring ---------------------------------------------------------------------


def load_truth(root: Path, truth: Path = TRUTH) -> dict[str, Any]:
    """The ground truth `truth` (relative to root); raises BenchError when it cannot be read."""
    path = root / truth
    try:
        data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise BenchError(f"cannot read {truth.as_posix()}: {exc}") from exc
    return data


def read_report(path: Path) -> list[dict[str, Any]]:
    """The `properties` of every result of a specone SARIF report.

    Raises:
        BenchError: When the file is missing, not JSON, or not SARIF from specone.
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise BenchError(f"{path}: no such report") from exc
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise BenchError(f"{path}: cannot read it as JSON ({exc})") from exc
    bad = BenchError(f"{path}: not a SARIF report written by specone")
    runs = data.get("runs") if isinstance(data, dict) else None
    if not isinstance(runs, list) or not runs:
        raise bad
    found: list[dict[str, Any]] = []
    for run in runs:
        driver = (
            ((run.get("tool") or {}).get("driver") or {})
            if isinstance(run, dict)
            else {}
        )
        results = run.get("results") if isinstance(run, dict) else None
        if not isinstance(driver, dict) or driver.get("name") != "specone":
            raise bad
        if not isinstance(results, list):
            raise bad
        for result in results:
            props = result.get("properties") if isinstance(result, dict) else None
            if not isinstance(props, dict) or not isinstance(props.get("lens"), str):
                raise bad
            found.append(props)
    return found


def class_of(props: dict[str, Any], classes: Sequence[dict[str, Any]]) -> str | None:
    """The class ID of a code finding: by CWE, else by slug regex; None when none fits."""
    cwe = props.get("cwe")
    for item in classes:
        if cwe in item["cwe"]:
            return str(item["id"])
    slug = str(props.get("slug") or "")
    for item in classes:
        if re.search(item["slug"], slug, re.IGNORECASE):
            return str(item["id"])
    return None


def ratio(part: int, whole: int) -> float | None:
    """The share part / whole, rounded to 4 places; None when whole is 0."""
    return round(part / whole, 4) if whole else None


def add_advisory(
    rows: dict[tuple[str, str, str], dict[str, str]], props: dict[str, Any]
) -> None:
    """Adds the advisory of one dependency result to the not-planted rows."""
    adv = props.get("advisory") or {}
    package, version = str(adv.get("package", "")), str(adv.get("version", ""))
    ident = str(adv.get("id") or props.get("id", ""))
    rows[(package, version, ident)] = {
        "package": package,
        "version": version,
        "id": ident,
    }


def score_clean(results: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Counts every result that is no advisory as a false alarm (BENCH-DECOYS-AC03)."""
    advisories: dict[tuple[str, str, str], dict[str, str]] = {}
    found = []
    for props in results:
        if props["lens"] == "dependencies":
            add_advisory(advisories, props)
        else:
            found.append({k: props.get(k) for k in ("lens", "file", "slug", "cwe")})
    found.sort(
        key=lambda row: [str(row[k] or "") for k in ("file", "slug", "lens", "cwe")]
    )
    return {
        "clean": True,
        "false_alarms": len(found),
        "findings": found,
        "not_planted": [advisories[k] for k in sorted(advisories)],
        "below_target": ["false alarms"] if found else [],
    }


def score(truth: dict[str, Any], results: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Matches the report to the ground truth (SECURITY-BENCH-AC03).

    A ground truth with no `dependency` scores no dependency issue: every
    advisory is listed as not planted (SECURITY-HARDEN-AC08). With
    `"clean": true` every code finding is a false alarm (BENCH-DECOYS-AC03).
    """
    if truth.get("clean") is True:
        return score_clean(results)
    classes = truth["classes"]
    planted = {(p["file"], p["class"]) for p in truth["planted"]}
    decoys = [d["file"] for d in truth["decoys"]]
    want = truth.get("dependency")
    found: set[tuple[str, str]] = set()
    reported: dict[str, int] = {c["id"]: 0 for c in classes}
    matching: dict[str, int] = {c["id"]: 0 for c in classes}
    other = 0
    flagged: set[str] = set()
    dependency_found = False
    not_planted: dict[tuple[str, str, str], dict[str, str]] = {}
    for props in results:
        if props["lens"] == "dependencies":
            adv = props.get("advisory") or {}
            package, version = str(adv.get("package", "")), str(adv.get("version", ""))
            if (
                want
                and package.lower() == want["package"].lower()
                and version == want["version"]
            ):
                dependency_found = True
            else:
                add_advisory(not_planted, props)
            continue
        file = props.get("file")
        if file in decoys:
            flagged.add(str(file))
        cls = class_of(props, classes)
        if not file or cls is None:
            other += 1
            continue
        reported[cls] += 1
        if (file, cls) in planted:
            matching[cls] += 1
            found.add((file, cls))
    rows = []
    for item in classes:
        n_planted = sum(1 for p in planted if p[1] == item["id"])
        n_found = sum(1 for f in found if f[1] == item["id"])
        rows.append(
            {
                "id": item["id"],
                "name": item["name"],
                "planted": n_planted,
                "found": n_found,
                "recall": ratio(n_found, n_planted),
                "reported": reported[item["id"]],
                "precision": ratio(matching[item["id"]], reported[item["id"]]),
            }
        )
    total_planted = len(planted) + int(bool(want))
    total_found = len(found) + int(dependency_found)
    total_reported = sum(reported.values()) + other
    result: dict[str, Any] = {
        "classes": rows,
        "other": {"reported": other},
        "dependency": {**want, "found": dependency_found} if want else None,
        "not_planted": [not_planted[k] for k in sorted(not_planted)],
        "total": {
            "planted": total_planted,
            "found": total_found,
            "recall": ratio(total_found, total_planted),
            "reported": total_reported,
            "precision": ratio(sum(matching.values()), total_reported),
        },
        "decoys": len(decoys),
        "decoys_flagged": len(flagged),
        "decoys_flagged_files": sorted(flagged),
    }
    below = []
    if total_found < RECALL_TARGET * total_planted:
        below.append("recall")
    if len(flagged) > DECOY_RATE * len(decoys):
        below.append("decoys")
    result["below_target"] = below
    return result


def pct(value: float | None) -> str:
    """A ratio as a whole percent, or `-`."""
    return "-" if value is None else f"{round(value * 100)}%"


def table_row(cells: Sequence[object]) -> str:
    """One Markdown table line."""
    return "| " + " | ".join(str(c) for c in cells) + " |"


def verdict(result: dict[str, Any]) -> str:
    """The last line: the targets met, or the ones that are not."""
    below = result["below_target"]
    return "Below target: " + " and ".join(below) if below else "Targets met."


def render_clean(result: dict[str, Any]) -> list[str]:
    """The false alarms, the advisories, the count and the verdict (BENCH-DECOYS-AC03)."""
    lines = [
        "- " + ", ".join(str(row[k] or "-") for k in ("lens", "file", "slug", "cwe"))
        for row in result["findings"]
    ]
    for adv in result["not_planted"]:
        lines.append(f"- {adv['package']} {adv['version']} ({adv['id']}): not planted")
    if lines:
        lines.append("")
    return [*lines, f"False alarms: {result['false_alarms']}", "", verdict(result)]


def render(result: dict[str, Any], deps_only: bool = False) -> list[str]:
    """The table, the not-planted advisories, the decoys line and the verdict."""
    if result.get("clean"):
        return render_clean(result)
    lines = [table_row(COLUMNS), "|" + "---|" * len(COLUMNS)]
    dep = result["dependency"]
    if not deps_only:
        for row in result["classes"]:
            lines.append(
                table_row(
                    [
                        row["name"],
                        row["planted"],
                        row["found"],
                        pct(row["recall"]),
                        row["reported"],
                        pct(row["precision"]),
                    ]
                )
            )
        n_other = result["other"]["reported"]
        lines.append(
            table_row(["Other", "-", "-", "-", n_other, pct(0.0) if n_other else "-"])
        )
    if dep:
        found = int(dep["found"])
        lines.append(table_row(["Dependency", 1, found, pct(float(found)), "-", "-"]))
    if not deps_only:
        total = result["total"]
        lines.append(
            table_row(
                [
                    "Total",
                    total["planted"],
                    total["found"],
                    pct(total["recall"]),
                    total["reported"],
                    pct(total["precision"]),
                ]
            )
        )
    lines.append("")
    for adv in result["not_planted"]:
        lines.append(f"- {adv['package']} {adv['version']} ({adv['id']}): not planted")
    if result["not_planted"]:
        lines.append("")
    if deps_only:
        lines.append("Targets met." if dep["found"] else "Below target: dependency")
        return lines
    lines.append(f"Decoys flagged: {result['decoys_flagged']} of {result['decoys']}")
    lines.append("")
    lines.append(verdict(result))
    return lines


# --- audit part (no model) -------------------------------------------------------


def cli_audit(argv: list[str], folder: Path, stdin: str) -> tuple[int, str]:
    """Runs the specone CLI of this checkout in `folder`; (exit code, output)."""
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "plugin" / "cli" / "src")
    env["SPECONE_NO_UPDATE_CHECK"] = "1"
    done = subprocess.run(  # noqa: S603 (argv built here, no shell)
        argv,
        input=stdin,
        cwd=folder,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return done.returncode, done.stdout + done.stderr


def audit_part(root: Path, py: str) -> int:
    """The dependency part (SECURITY-BENCH-AC04); returns 0 or 1, raises BenchError."""
    truth = load_truth(root)
    with tempfile.TemporaryDirectory(prefix="security-bench-") as tmp:
        folder = Path(tmp) / "project"
        shutil.copytree(root / FIXTURE, folder)
        shutil.copytree(root / SEED, folder, dirs_exist_ok=True)
        report = folder / "deps.sarif"
        argv = [py, "-m", "specone", "--root", str(folder), "audit"]
        argv += ["--sarif", str(report), "--input", "-", "--json"]
        code, out = cli_audit(argv, folder, EMPTY_INPUT)
        if code != 0:
            if OSV_DOWN in out:
                raise BenchError(
                    "OSV cannot be reached: the audit part needs the network"
                )
            raise BenchError(f"specone audit exited {code}: {out.strip()[-500:]}")
        result = score(truth, read_report(report))
    result["below_target"] = [] if result["dependency"]["found"] else ["dependency"]
    print("\n".join(render(result, deps_only=True)))
    return 1 if result["below_target"] else 0


# --- paid run --------------------------------------------------------------------


def replace_block(
    text: str, lines: Sequence[str], start_mark: str = START, end_mark: str = END
) -> str:
    """`docs/security.md` with one measured block replaced; BenchError without markers."""
    start, end = text.find(start_mark), text.find(end_mark)
    if start < 0 or end < start:
        raise BenchError(f"{DOC.as_posix()} has no {start_mark} ... {end_mark} block")
    return text[: start + len(start_mark)] + "\n" + "\n".join(lines) + "\n" + text[end:]


def check_finished(out: str) -> None:
    """Raises BenchError unless the runner's JSON shows one run with every check passed."""
    try:
        rows = json.loads(out)["scenarios"]
        ran = len(rows) == 1 and rows[0]["runs"] == 1
        failed = sorted(rows[0]["failed_checks"]) if ran else []
    except (ValueError, KeyError, TypeError) as exc:
        raise BenchError("the eval runner's result cannot be read") from exc
    if not ran:
        raise BenchError("the scenario did not run")
    if failed:
        raise BenchError(f"the scan did not finish: failed checks {', '.join(failed)}")


def paid_run(
    root: Path, py: str, model: str | None, dry_run: bool, set_name: str = "base"
) -> int:
    """The full run of one set (SECURITY-BENCH-AC05, AC06); returns 0 or 1, raises BenchError."""
    bench = SETS[set_name]
    argv = [py, "evals/agent/runner.py", "--runs", "1", "--model-main"]
    if dry_run:
        try:
            code, _ = run_command([*argv, "--dry-run", bench["scenario"]])
        except OSError as exc:
            raise BenchError(f"the eval runner cannot start: {exc}") from exc
        print(COST_LINE)
        return int(code)
    report = root / OUT / bench["report"]
    started = time.time()
    try:
        code, out = run_command([*argv, "--json", bench["scenario"]], capture=True)
    except OSError as exc:
        raise BenchError(f"the eval runner cannot start: {exc}") from exc
    if code not in (0, 1):
        raise BenchError(
            f"the eval runner exited {code} (for example claude is not installed)"
        )
    if bench.get("strict"):
        check_finished(out)
    if not report.is_file() or report.stat().st_mtime < started - 1:
        raise BenchError(
            f"no report from this run at {(OUT / bench['report']).as_posix()}"
        )
    result = score(load_truth(root, bench["truth"]), read_report(report))
    try:
        version = release_eval.current_version(root)
        commit = head_commit(root)
    except release_eval.EvalError as exc:
        raise BenchError(str(exc)) from exc
    date = _dt.date.today().isoformat()
    label = (
        model or "main (Claude Code default)"
    )  # a label only: the run uses the main model
    header = f"Measured on {date} with model {label}, specone {version}, commit {commit[:12]}, 1 run."
    block = [header, "", *render(result)]
    doc = root / DOC
    try:
        text = doc.read_text(encoding="utf-8")
    except OSError as exc:
        raise BenchError(f"cannot read {DOC.as_posix()}: {exc}") from exc
    new_text = replace_block(text, block, bench["start"], bench["end"])
    print("\n".join(block))
    meta = {"date": date, "model": label, "version": version, "commit": commit}
    (root / OUT).mkdir(parents=True, exist_ok=True)
    result_file = OUT / bench["result"]
    release_eval.write_atomic(
        root / result_file, json.dumps({**meta, **result}, indent=2) + "\n"
    )
    release_eval.write_atomic(doc, new_text)
    print(f"security-bench: wrote {result_file.as_posix()} and {DOC.as_posix()}")
    return 1 if result["below_target"] else 0


def collect(root: Path, project: Path, set_name: str = "base") -> int:
    """Copies the newest security report of `project` into this checkout (the set's report)."""
    reports = sorted((project / ".specone" / "reports").glob("secure-*.sarif"))
    if not reports:
        print(
            "security-bench: no .specone/reports/secure-*.sarif in the project",
            file=sys.stderr,
        )
        return 1
    target = root / OUT / SETS[set_name]["report"]
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(reports[-1], target)
    return 0


# --- entry -----------------------------------------------------------------------


def main(argv: Sequence[str] | None = None, root: Path | None = None) -> int:
    """Runs one subcommand; returns the exit code."""
    parser = argparse.ArgumentParser(
        description="Seeded benchmark of the security audit."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    p_score = sub.add_parser("score", help="score a specone SARIF report")
    p_score.add_argument("report", type=Path)
    p_score.add_argument("--json", action="store_true")
    p_score.add_argument(
        "--truth", type=Path, default=TRUTH, help="the ground truth to score with"
    )
    p_audit = sub.add_parser(
        "audit", help="the dependency part: specone audit only, no model"
    )
    p_audit.add_argument("--py", default=sys.executable)
    p_run = sub.add_parser("run", help="the paid run (owner only)")
    p_run.add_argument("--py", default="python3")
    p_run.add_argument(
        "--model",
        default=None,
        help="the main model's name for the result (label only)",
    )
    p_run.add_argument("--dry-run", action="store_true")
    p_run.add_argument("--set", dest="set_name", choices=sorted(SETS), default="base")
    p_collect = sub.add_parser("collect", help="the scenario's copy step")
    p_collect.add_argument("--project", type=Path, default=Path.cwd())
    p_collect.add_argument(
        "--set", dest="set_name", choices=sorted(SETS), default="base"
    )
    args = parser.parse_args(argv)
    folder = root if root is not None else ROOT
    try:
        if args.command == "score":
            result = score(load_truth(folder, args.truth), read_report(args.report))
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                print("\n".join(render(result)))
            return 1 if result["below_target"] else 0
        if args.command == "audit":
            return audit_part(folder, args.py)
        if args.command == "run":
            return paid_run(folder, args.py, args.model, args.dry_run, args.set_name)
        return collect(folder, args.project, args.set_name)
    except BenchError as exc:
        print(f"security-bench: {exc}; no file changed", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("security-bench: stopped; no file changed", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
