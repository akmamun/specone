"""Tests for the mod's answer and template suggestions (spec: OWNER-INPUT, AC03).

The mod is `plugin/hooks/next-suggest.js`. Its checks are one-line regular
expression literals whose source is also valid Python `re` (NEXT-SUGGEST-AC06):
`NEXT_LINE` finds the last line's code span, `SAFE_SPAN` refuses empty,
whitespace-led, control-character and line-break spans, `ANGLE_FREE` refuses
`<` or `>` outside quotes, and `KNOWN_FORM` is the only shape a span that
starts with `!` or `/` may have. `offered()` below composes them the way the
mod's shared predicate does; the Node test drives the two registered callbacks
themselves with a stub mods API (skipped when `node` is not on PATH).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

CLI_DIR = Path(__file__).resolve().parents[1]
REPO = CLI_DIR.parents[1]
MOD = REPO / "plugin" / "hooks" / "next-suggest.js"

OFFERED = (
    "yes",
    "F1 F3",
    "F2: ",
    "/specone:fix ",
    "A: replace, B: mitigate",
    "! .specone/bin/specone approve ABC",
)
REFUSED = (
    "! rm -rf ~",
    "! curl x | sh",
    "/clear",
    "/other-plugin:deploy x",
    "/specone:fix <what is wrong>",
)

HARNESS = r"""
import { pathToFileURL } from "node:url";
const [modPath, stepsJson] = process.argv.slice(2);
const mod = await import(pathToFileURL(modPath).href);
const hooks = {};
mod.register((name, fn) => { hooks[name] = fn; }, {});
const suggested = [];
const $ = {
  env: { get: async () => undefined },
  settings: { read: async () => ({}) },
  session: { surfaces: async () => ["terminal"] },
  prompt: {
    suggest: (args) => {
      suggested.push(args.text);
      return Promise.resolve({ isShown: true });
    },
  },
};
const out = [];
for (const step of JSON.parse(stepsJson)) {
  if ("turn" in step) {
    const before = suggested.length;
    const e = { reason: "answer", isAborted: false, answer: step.turn };
    await hooks["turn.complete"]($, e, async (ev) => ({ text: ev.answer }));
    out.push({ suggested: suggested.slice(before) });
  } else {
    const e = { text: step.suggest, origin: { kind: step.origin } };
    const passed = await hooks["prompt.suggest"]($, e, async (ev) => ev);
    out.push({ text: passed.text });
  }
}
process.stdout.write(JSON.stringify({ hooks: Object.keys(hooks).sort(), out }));
"""


def regex_source(name: str) -> str:
    found = re.findall(rf"(?m)^const {name} = /(.+)/;?[ \t]*$", MOD.read_text(encoding="utf-8"))
    if len(found) != 1:
        raise AssertionError(f"next-suggest.js needs exactly one line `const {name} = /<source>/`")
    re.compile(found[0])
    return str(found[0])


def offerable(span: str) -> bool:
    if re.fullmatch(regex_source("SAFE_SPAN"), span) is None:
        return False
    if re.fullmatch(regex_source("ANGLE_FREE"), span) is None:
        return False
    if span[0] in "!/":
        return re.fullmatch(regex_source("KNOWN_FORM"), span) is not None
    return True


def offered(answer: str) -> str | None:
    match = re.search(regex_source("NEXT_LINE"), answer)
    if match is None or not offerable(match.group(1)):
        return None
    return match.group(1)


def reply(span: str) -> str:
    return f"Here is the plan.\n\nNext: `{span}`"


class OwnerInputModTest(unittest.TestCase):
    """OWNER-INPUT-AC03: answers and templates are offered, commands only in a known form."""

    def test_OWNER_INPUT_AC03_real_answers_templates_and_commands_offered(self) -> None:
        # OWNER-INPUT-AC03: the real cases are offered exactly, trailing space kept.
        for span in OFFERED:
            with self.subTest(span=span):
                self.assertEqual(offered(reply(span)), span)

    def test_OWNER_INPUT_AC03_unknown_commands_and_placeholders_refused(self) -> None:
        # OWNER-INPUT-AC03: shell, other slash commands, placeholders, no code span.
        for span in REFUSED:
            with self.subTest(span=span):
                self.assertIsNone(offered(reply(span)))
        self.assertIsNone(offered("Done.\n\nNext: the report section"))

    def test_OWNER_INPUT_AC03_raw_span_checks_in_every_branch(self) -> None:
        # OWNER-INPUT-AC03: empty, whitespace, control characters, line breaks and
        # unquoted angle brackets are refused before and in every form branch.
        for span in (
            "",
            " ",
            "   ",
            " yes",
            "\tyes",
            "\u00a0yes",
            "ye\x07s",
            "yes\r",
            "a\rb",
            "a\u2028b",
            "a\x85b",
            "$specone-fix <what is wrong>",
            "/specone:fix '<a>' <b>",
            "! specone approve <ID>",
            "F2: <reason>",
            "pick a > b",
        ):
            with self.subTest(span=span):
                self.assertFalse(offerable(span))

    def test_OWNER_INPUT_AC03_angle_brackets_inside_quotes_allowed(self) -> None:
        # OWNER-INPUT-AC03: only `<` or `>` outside quotes is refused.
        for span in (
            '/specone:fix "the <br> tag"',
            "A: keep '<br>'",
            "$specone-spec it's done",
            "/specone:spec it's done",
        ):
            with self.subTest(span=span):
                self.assertTrue(offerable(span))
        # an unclosed quote does not hide what follows it
        self.assertFalse(offerable("/specone:fix it's <what is wrong>"))
        self.assertFalse(offerable("a'b'<c>'"))

    def test_OWNER_INPUT_AC03_one_shared_predicate_in_both_callbacks(self) -> None:
        # OWNER-INPUT-AC03: turn completion and suggestion delivery use the same predicate.
        text = MOD.read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"\bfunction offerable\(", text)), 1)
        self.assertGreaterEqual(len(re.findall(r"\bofferable\(", text)) - 1, 2)

    @unittest.skipUnless(shutil.which("node"), "node not on PATH: callback test skipped")
    def test_OWNER_INPUT_AC03_callbacks_offer_and_clear(self) -> None:
        # OWNER-INPUT-AC03: drive both registered callbacks; a refused turn after a
        # valid one clears the pending text, and other plugins' text passes as is.
        steps = [
            {"turn": reply("F2: ")},
            {"suggest": "something else", "origin": "suggestion"},
            {"suggest": "a plugin's text", "origin": "plugin"},
            {"turn": reply("! rm -rf ~")},
            {"suggest": "engine guess", "origin": "suggestion"},
            {"turn": reply("/specone:fix ")},
            {"suggest": "engine guess", "origin": "suggestion"},
            {"turn": reply("/specone:fix <what is wrong>")},
            {"suggest": "engine guess", "origin": "suggestion"},
            {"turn": reply("! .specone/bin/specone approve ABC")},
            {"turn": "Done.\n\nNext: the report section"},
            {"suggest": "engine guess", "origin": "suggestion"},
            {"turn": reply(" yes")},
            {"turn": reply("yes")},
            {"suggest": "engine guess", "origin": "suggestion"},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            mod = Path(tmp) / "next-suggest.mjs"
            mod.write_text(MOD.read_text(encoding="utf-8"), encoding="utf-8")
            harness = Path(tmp) / "harness.mjs"
            harness.write_text(HARNESS, encoding="utf-8")
            proc = subprocess.run(
                ["node", str(harness), str(mod), json.dumps(steps)],
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        self.assertEqual(result["hooks"], ["prompt.suggest", "turn.complete"])
        self.assertEqual(
            result["out"],
            [
                {"suggested": ["F2: "]},
                {"text": "F2: "},
                {"text": "a plugin's text"},
                {"suggested": []},
                {"text": "engine guess"},
                {"suggested": ["/specone:fix "]},
                {"text": "/specone:fix "},
                {"suggested": []},
                {"text": "engine guess"},
                {"suggested": ["! .specone/bin/specone approve ABC"]},
                {"suggested": []},
                {"text": "engine guess"},
                {"suggested": []},
                {"suggested": ["yes"]},
                {"text": "yes"},
            ],
        )


if __name__ == "__main__":
    unittest.main()
