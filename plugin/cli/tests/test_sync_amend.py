"""Tests for an amend from blocked or by the spec itself (spec: SYNC-AMEND).

`specone amend` accepts a `blocked` spec whose `blocked_from` it would accept
(AC01). `--source` may name the amended spec itself when it is in
`verifying` (or `blocked` from it) and has its own proof run; after the
owner's approval it goes straight to `verifying` (AC02). The spec and verify
skills take this path after a spec-sync "change the spec" answer (AC03).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from tests.flow_support import read_state, state_file
from tests.test_amend_proof import IMPL_INDEX, REBUILD, AmendProofCase
from tests.test_spec_amend import REASON, today_values
from tests.test_verify_once import OTHER, clean_run
from tests.test_workflow import AC1, SPEC, entry, path_to

REPO = Path(__file__).resolve().parents[3]
SKILLS = REPO / "plugin" / "skills"
PORTABLE = REPO / "plugin" / "cli" / "src" / "specone" / "templates" / "skills"
FIRST_FIVE = ("approved", "planned", "implementing", "reviewing", "verifying")
VERIFY_INDEX = len(path_to("verifying"))


def norm(text: str) -> str:
    """Collapses every run of whitespace into one space."""
    return " ".join(text.split())


class SyncAmendCase(AmendProofCase):
    """DEMO approved through the CLI, its AC1 then edited."""

    def change(self, **fields: Any) -> None:
        """Changes fields of DEMO's state file, keeping its approval."""
        path = state_file(self.root, SPEC)
        data = json.loads(path.read_text("utf-8"))
        data.update(fields)
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    def blocked(self, origin: str) -> None:
        """DEMO approved and edited, then blocked from `origin`."""
        self.approved_then_edited()
        history = [*path_to(origin), entry(origin, "blocked")]
        self.change(
            state="blocked", blocked_from=origin, question="change the spec?", history=history
        )

    def own_run(self, **fields: Any) -> dict[str, Any]:
        """DEMO's own clean passing verify run of the app's test at HEAD."""
        fields.setdefault("move_index", VERIFY_INDEX)
        return clean_run(self.cmd, self.head(self.root), **fields)

    def in_verifying(self, runs: list[dict[str, Any]], *, blocked: bool = False) -> None:
        """DEMO approved and edited, in verifying (or blocked from it) with runs."""
        self.approved_then_edited()
        history = path_to("verifying")
        fields: dict[str, Any] = {"state": "verifying", "history": history, "runs": runs}
        if blocked:
            fields.update(
                state="blocked",
                blocked_from="verifying",
                question="change the spec?",
                history=[*history, entry("verifying", "blocked")],
            )
        self.change(**fields)


class BlockedAC01Test(SyncAmendCase):
    """SYNC-AMEND-AC01: amend accepts a blocked spec."""

    def test_SYNC_AMEND_AC01_blocked_moves_to_spec_review_in_one_move(self) -> None:
        # SYNC-AMEND-AC01 (Then): one move blocked -> spec_review, the reason as note;
        # blocked_from, question and approval cleared.
        for origin in FIRST_FIVE:
            with self.subTest(origin=origin):
                self.source()
                self.blocked(origin)
                before = len(read_state(self.root, SPEC)["history"])
                code, out, err = self.amend("--json")
                self.assertEqual(code, 0, out + err)
                state = read_state(self.root, SPEC)
                self.assertEqual(len(state["history"]), before + 1)
                last = state["history"][-1]
                self.assertEqual(
                    (last["from"], last["to"], last["note"]), ("blocked", "spec_review", REASON)
                )
                self.assertEqual(state["state"], "spec_review")
                self.assertIsNone(state["blocked_from"])
                self.assertIsNone(state["question"])
                self.assertIsNone(state["approval"])
                self.assertRegex(self.history_lines()[-1], rf"^- \S+: {AC1} amended: ")

    def test_SYNC_AMEND_AC01_blocked_with_source_also_works(self) -> None:
        # SYNC-AMEND-AC01 (When: with `--source`): blocked from implementing, SRC OTHER.
        self.source()
        self.blocked("implementing")
        code, out, err = self.amend("--source", OTHER, "--json")
        self.assertEqual(code, 0, out + err)
        last = read_state(self.root, SPEC)["history"][-1]
        self.assertEqual((last["from"], last.get("amend_source")), ("blocked", OTHER))

    def test_SYNC_AMEND_AC01_blocked_from_draft_or_spec_review_refused(self) -> None:
        # SYNC-AMEND-AC01 (And): blocked_from draft (also a baselined draft) or
        # spec_review is refused as today and nothing is written.
        for origin in ("draft", "spec_review"):
            with self.subTest(origin=origin):
                self.blocked(origin)
                before = self.snapshot()
                code, out, err = self.amend()
                self.assertEqual(code, 1, out + err)
                self.assertIn("amend needs an approved spec", out + err)
                self.assertEqual(self.snapshot(), before)
        with self.subTest(origin="baselined draft"):
            self.blocked("draft")
            self.change(history=[entry(None, "draft"), entry("draft", "blocked")])
            before = self.snapshot()
            code, out, err = self.amend()
            self.assertEqual(code, 1, out + err)
            self.assertIn("amend needs an approved spec", out + err)
            self.assertEqual(self.snapshot(), before)


class SelfSourceAC02Test(SyncAmendCase):
    """SYNC-AMEND-AC02: `--source` may name the amended spec itself."""

    def test_SYNC_AMEND_AC02_self_source_does_what_amend_proof_does(self) -> None:
        # SYNC-AMEND-AC02 (Then): `Amended by DEMO:` line, amend_source DEMO, source and proof.
        for blocked in (False, True):
            with self.subTest(blocked=blocked):
                run = self.own_run()
                self.in_verifying([run], blocked=blocked)
                code, payload = self.cli(
                    self.root, "amend", SPEC, "--note", REASON, "--source", SPEC
                )
                self.assertEqual(code, 0, payload)
                self.assertEqual((payload["source"], payload["proof"]), (SPEC, run))
                last = read_state(self.root, SPEC)["history"][-1]
                self.assertEqual((last["to"], last.get("amend_source")), ("spec_review", SPEC))
                match = re.fullmatch(
                    rf"- (\S+): Amended by {SPEC}: {AC1} amended: (.+)", self.history_lines()[-1]
                )
                self.assertIsNotNone(match, self.history_lines()[-1])
                assert match is not None
                self.assertIn(match.group(1), today_values())

    def test_SYNC_AMEND_AC02_verify_once_copy_counts_when_its_source_does(self) -> None:
        # SYNC-AMEND-AC02 (Given): a VERIFY-ONCE copy counts while S's run still meets the rule.
        head = self.head(self.root)
        source_run = clean_run(self.cmd, head, move_index=IMPL_INDEX)
        copy = self.own_run(proven_by=OTHER)
        self.source([source_run])
        self.in_verifying([copy])
        code, out, err = self.amend("--source", SPEC)
        self.assertEqual(code, 0, out + err)
        # Review F1, F2: S's run no longer meets the rule while the copy itself is
        # clean: S cancelled, or S's run is from before S last entered implementing.
        cases: dict[str, tuple[list[dict[str, Any]], dict[str, Any]]] = {
            "S cancelled": ([source_run], {"state": "cancelled"}),
            "S old round": ([clean_run(self.cmd, head, move_index=IMPL_INDEX - 1)], {}),
        }
        for name, (runs, fields) in cases.items():
            with self.subTest(case=name):
                self.source(runs, **fields)
                self.in_verifying([{**copy, "started_at": runs[0]["started_at"]}])
                code, out, err = self.amend("--source", SPEC)
                self.assertEqual(code, 1, f"{name}: {out}{err}")
                self.assertIn(REBUILD, out + err)

    def test_SYNC_AMEND_AC02_refused_without_proof_or_from_another_state(self) -> None:
        # SYNC-AMEND-AC02 (And): no run, a run before the last spec_review, a
        # spec-scoped run, or another state: exit 1, nothing written, REBUILD.
        old_round = [
            *path_to("verifying"),
            entry("verifying", "spec_review"),
            entry("spec_review", "approved"),
        ]
        old_round.append({**entry("approved", "verifying"), "amend_source": SPEC})
        cases: dict[str, tuple[list[dict[str, Any]], dict[str, Any]]] = {
            "no run": ([], {}),
            "spec scope": ([self.own_run(scope="spec", phase="green")], {}),
            "before last spec_review": ([self.own_run()], {"history": old_round}),
            "reviewing": (
                [self.own_run()],
                {"state": "reviewing", "history": path_to("reviewing")},
            ),
            "blocked from reviewing": (
                [self.own_run()],
                {"state": "blocked", "blocked_from": "reviewing", "question": "q"},
            ),
        }
        for name, (runs, fields) in cases.items():
            with self.subTest(case=name):
                self.in_verifying(runs)
                if fields:
                    self.change(**fields)
                before = self.snapshot()
                code, out, err = self.amend("--source", SPEC)
                self.assertEqual(code, 1, f"{name}: {out}{err}")
                self.assertIn(REBUILD, out + err)
                # Review F3: the message names the case.
                case = "only from verifying" if "reviewing" in name else "has no proof run"
                self.assertIn(case, out + err)
                self.assertEqual(self.snapshot(), before)

    def test_SYNC_AMEND_AC02_approval_goes_straight_to_verifying(self) -> None:
        # SYNC-AMEND-AC02 (And): after approval DEMO moves approved -> verifying with a
        # green run proven_by DEMO, never entering planned or implementing.
        run = self.own_run()
        self.in_verifying([run])
        code, out, err = self.amend("--source", SPEC)
        self.assertEqual(code, 0, out + err)
        code, payload = self.approve()
        self.assertEqual(code, 0, payload)
        state = read_state(self.root, SPEC)
        self.assertEqual(state["state"], "verifying")
        amend_at = max(i for i, h in enumerate(state["history"]) if h["to"] == "spec_review")
        after = [h["to"] for h in state["history"][amend_at + 1 :]]
        self.assertEqual(after, ["approved", "verifying"])
        green = state["runs"][-1]
        self.assertEqual((green["phase"], green["proven_by"]), ("green", SPEC))
        self.assertEqual(green["commit"], run["commit"])


def reopen_step3(folder: Path) -> str:
    """Step 3 of the reopen part, normalized."""
    text = norm((folder / "reopen.md").read_text("utf-8"))
    match = re.search(r"3\. \*\*Reopen for a change\*\*(.*?)4\. ", text)
    assert match, folder
    return match.group(1)


def mismatches(folder: Path) -> str:
    """The **Mismatches** section of the verify failures part, normalized."""
    text = (folder / "failures.md").read_text("utf-8")
    match = re.search(r"^## Mismatches\n(.*?)(?=^## )", text, re.M | re.S)
    assert match, folder
    return norm(match.group(1))


class SkillTextAC03Test(SyncAmendCase):
    """SYNC-AMEND-AC03: the skills take this path after "change the spec"."""

    def test_SYNC_AMEND_AC03_reopen_step3_self_source_then_fallback(self) -> None:
        # SYNC-AMEND-AC03 (Then, And): the spec-sync path with `--source <ID>`, the
        # retry without it, and every other reopen as today.
        for folder in (SKILLS / "spec", PORTABLE / "specone-spec"):
            with self.subTest(folder=str(folder)):
                step = reopen_step3(folder)
                self.assertRegex(step, r"spec-sync \"change the spec\" answer")
                self.assertRegex(
                    step, r"`verifying` or in `blocked` with `blocked_from` `verifying`"
                )
                self.assertIn("specone amend <ID> --source <ID> --note -", step)
                self.assertRegex(
                    step,
                    r"exits 1 with \"amend without --source to rebuild\", "
                    r"run it once more without `--source`",
                )
                self.assertRegex(step, r"any other error.{0,40}`error`.{0,40}\*\*Finish\*\*")
                self.assertRegex(step, r"`blocked` from an amendable state")
                self.assertIn("specone amend <ID> --note -", step.replace("--source <ID> ", "", 1))

    def test_SYNC_AMEND_AC03_mismatches_hand_over_as_spec_sync_change(self) -> None:
        # SYNC-AMEND-AC03 (And): "Change the spec" hands over as a spec-sync change,
        # also for a spec blocked after "No answer now".
        for folder in (SKILLS / "verify", PORTABLE / "specone-verify"):
            with self.subTest(folder=str(folder)):
                text = mismatches(folder)
                self.assertRegex(
                    text,
                    r"Change the spec: hand over to `(/specone:spec|specone-spec) <ID>` "
                    r"as a spec-sync change",
                )
                self.assertRegex(text, r"also for a spec that is `blocked` after \"No answer now\"")
