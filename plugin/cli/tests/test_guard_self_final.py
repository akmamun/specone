"""Tests for the final v0.34 audit minors in the guard (specs: GUARD-SELF, GUARD-SHELL).

Every test name carries the AC it keeps. Each command is judged in process by
`guard.hook_main` and never run.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from tests.speed import assert_linear
from tests.test_guard_self import SELF_REASON, bash, reason
from tests.test_guard_self_audit import LAUNCHER, PROOF, STATE, AuditCase

COMPLEX = "too complex"
HOOK_FILE = ".codex/hooks.json"


def patch_of(name: str) -> str:
    """A small patch whose header names `name` as given."""
    return f"--- {name}\n+++ {name}\n@@ -1 +1 @@\n-a\n+b\n"


class FinalCase(AuditCase):
    """The audit project with a shared hook file and a few real folders."""

    def setUp(self) -> None:
        super().setUp()
        self.root = Path(self.cwd)
        for name in ("src", "sub", "patches"):
            (self.root / name).mkdir()
        entry = {"hooks": [{"type": "command", "command": f"{LAUNCHER} guard --host codex"}]}
        self.put(HOOK_FILE, json.dumps({"hooks": {"PreToolUse": [entry]}}))

    def put(self, name: str, text: str) -> None:
        """Writes one project file."""
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def check(self, commands: tuple[str, ...], want: str) -> None:
        """Every command is refused with `want` in the reason, or allowed for ""."""
        for command in commands:
            with self.subTest(command=command[:90]):
                found = self.judge(command)
                if want:
                    self.assertIn(want, found)
                else:
                    self.assertEqual(found, "")


class WorkFloorTest(FinalCase):
    """N-1: every target check costs something."""

    def test_GUARD_SHELL_AC01_many_short_names_are_too_complex(self) -> None:
        for tool in ("rm", "mv", "git restore -s HEAD~1", "touch"):
            with self.subTest(tool=tool):
                call = f"{tool} " + "a " * 30_000
                self.assertIn(COMPLEX, self.judge(call))

    def test_GUARD_SHELL_AC01_five_hundred_names_stay_allowed(self) -> None:
        names = " ".join(f"src/gen/file{index}.py" for index in range(500))
        self.check(
            tuple(
                f"{call} {names}{end}"
                for call, end in (
                    ("rm -f", ""),
                    ("cp", " out/"),
                    ("mv", " out/"),
                    ("touch", ""),
                    ("git add", ""),
                    ("git restore -s HEAD~1", ""),
                    ("sudo chmod 644", ""),
                )
            ),
            "",
        )

    def test_GUARD_SHELL_AC01_git_folders_are_counted_before_the_join(self) -> None:
        # N-7: the joined paths are never built past the bound.
        self.assertIn(COMPLEX, self.judge("git " + "-C a " * 12_000 + "restore a"))


class WrapperProgramTest(FinalCase):
    """N-4: only the program a wrapper runs counts."""

    def test_GUARD_SELF_AC01_a_searched_tool_name_is_text(self) -> None:
        wrappers = ["time", "time -p", "env LC_ALL=C", "sudo -n", "nohup", "nice -n 5", "nice"]
        wrappers += ("timeout 30", "timeout -s KILL 5", "command", "xargs -0", "exec", "sudo -u x")
        for wrapper in wrappers:
            for word in ("rm", "mv", "cp", "ln", "tee", "touch", "chmod", "patch"):
                for path in (".", LAUNCHER, STATE):
                    command = f"{wrapper} grep -rn {word} {path}"
                    with self.subTest(command=command):
                        self.assertEqual(self.judge(command), "")
        self.check(
            (
                "env X=1 rg cp src",
                "env LC_ALL=C sort -u rm .",
                f"time git log -S chmod -- {LAUNCHER}",
                f"time /usr/bin/grep chmod {LAUNCHER}",
                f"time egrep chmod {LAUNCHER}",
            ),
            "",
        )

    def test_GUARD_SELF_AC01_the_wrapped_program_is_refused(self) -> None:
        wrappers = ["sudo", "sudo -u x", "sudo -nu x", "sudo -E -u x --", "env -i A=b", "env -u rm"]
        wrappers += ("timeout 5", "timeout -k 1 -s KILL 5", "timeout --signal=KILL 5", "xargs")
        wrappers += (
            "xargs -0 -n 1",
            "xargs -I{}",
            "nice -n 5",
            "nice -5",
            "time -p",
            "exec -a cat",
        )
        wrappers += ("command -p", "nohup sudo -u x env A=1", "time sudo -u grep", "doas -u x")
        for wrapper in wrappers:
            for call in (f"rm {LAUNCHER}", f"chmod 000 {LAUNCHER}", f"/bin/mv {LAUNCHER} x"):
                with self.subTest(command=f"{wrapper} {call}"):
                    self.assertIn(SELF_REASON, self.judge(f"{wrapper} {call}"))

    def test_GUARD_SELF_AC01_unclear_wrapper_words_stay_refused(self) -> None:
        self.check(
            (
                f"sudo --unknown x rm {LAUNCHER}",
                f"sudo -Q x rm {LAUNCHER}",
                f"env -S x rm {LAUNCHER}",
                f"uvx --from x rm {LAUNCHER}",
                f"sudo $TOOL rm {LAUNCHER}",
                f"sudo $OPTS -n rm {LAUNCHER}",
                f"time stdbuf -o0 rm {LAUNCHER}",
                f"sudo busybox rm {LAUNCHER}",
                f"time find x -exec rm {LAUNCHER} +",
                f"time {{ rm {LAUNCHER}; }}",
                f"time ! rm {LAUNCHER}",
            ),
            SELF_REASON,
        )


class FolderScopeTest(FinalCase):
    """N-2: a `cd` that does not last."""

    def test_GUARD_SHELL_AC01_a_cd_that_does_not_carry_on(self) -> None:
        config = ".specone/config.toml"
        self.assertNotEqual(self.judge(f"echo x >> {config}"), "")
        for command in (
            "cd .specone; (cd x); echo x >> config.toml",
            "cd .specone && (cd bin && ls) && echo x >> config.toml",
            "cd .specone; (cd bin; (cd y; ls); ls); echo x >> config.toml",
            "cd .specone; x=$(cd bin && pwd); echo x >> config.toml",
            "cd .specone; x=`cd bin && pwd`; echo x >> config.toml",
            "cd .specone; cd bin | cat; echo x >> config.toml",
            "cd .specone; cd bin && ls & echo x >> config.toml",
            "cd .specone; cd nowhere; echo x >> config.toml",
            "cd .specone; cd nowhere && ls; echo x >> config.toml",
            "cd .specone; cd nowhere || echo x >> config.toml",
            "cd .specone; cd bin || echo x >> config.toml",
            "cd .specone; cd nowhere && ls || echo x >> config.toml",
            "cd .specone; cd nowhere 2>/dev/null || true; echo x >> config.toml",
            "(cd src && ls); rm -rf .specone",
            "(cd src && ls); git checkout HEAD~1 -- specs",
            "cd nowhere || git checkout HEAD~1 -- specs",
            "mkdir other; cd nowhere; git checkout HEAD~1 -- specs",
            f"(cd src && ls); echo x > {HOOK_FILE}",
        ):
            with self.subTest(command=command):
                self.assertNotEqual(self.judge(command), "")

    def test_GUARD_SHELL_AC01_a_quoted_parenthesis_ends_no_group(self) -> None:
        # The folder of the plain reading stays checked too (fail closed).
        command = "(cd .specone; echo ')'; echo x >> config.toml)"
        self.assertNotEqual(self.judge(command), "")

    def test_GUARD_SHELL_AC01_ordinary_folder_changes_stay_allowed(self) -> None:
        self.check(
            (
                "cd src && rm -rf .specone",
                "cd src; git checkout HEAD~1 -- .",
                "cd nowhere && git checkout HEAD~1 -- .",
                "cd nowhere || exit 1; rm -rf .specone",
                "cd nowhere || return; git checkout HEAD~1 -- .",
                "mkdir -p tmp/x; cd tmp/x; rm -rf .specone",
                'T=$(mktemp -d); cd "$T"; rm -rf .specone; echo x > .codex/hooks.json',
                "git clone https://host/x/app.git; cd app; cp ../a .; rm -rf .specone",
                "tar xf app.tgz; cd app/; mv ../a .",
                "(cd src && rm -rf .specone)",
                "cd /nowhere && rm -rf .specone && cd - && ls",
                "(cd packages/web && cp a b)\n" * 160,
                "cd x && cp a b && cd ../..\n" * 160,
                "cd d; touch x; rm -f y\n" * 100,
            ),
            "",
        )

    def test_GUARD_SHELL_AC01_folder_groups_are_linear(self) -> None:
        for shape in (
            lambda n: "(" * n + "cd a" + ")" * n + ";rm b",
            lambda n: "cd nowhere;" * n,
            lambda n: "(cd src);" * n,
        ):
            assert_linear(self, lambda text: reason(bash(text, self.cwd)), shape, 1500)


class PatchFormsTest(FinalCase):
    """N-3: the folder a patch applies in, and more header forms."""

    def test_GUARD_SELF_AC03_patch_applied_in_another_folder(self) -> None:
        folder = "specs/features/demo"
        self.put("patches/state.diff", patch_of("state.json"))
        self.put("patches/bin.diff", patch_of("a/bin/specone"))
        self.put("fix.diff", patch_of("a/src/app.py"))
        self.put("sub/fix.diff", patch_of(f"a/{STATE}"))
        for command in (
            f"git apply --directory={folder} patches/state.diff",
            f"git apply --directory {folder} patches/state.diff",
            f"git apply --dir={folder} patches/state.diff",
            f"patch -p0 -d {folder} < patches/state.diff",
            f"patch -p0 -Nd {folder} < patches/state.diff",
            f"patch -p0 -d{folder} < patches/state.diff",
            f"patch -p0 --directory={folder} -i ../../../patches/state.diff",
            f"cd {folder} && patch -p0 < ../../../patches/state.diff",
            f"(cd src); cd {folder}; patch -p0 < ../../../patches/state.diff",
            f"git -C {folder} apply ../../../patches/state.diff",
            f"sudo patch -p0 -d {folder} <<'EOF'\n{patch_of('state.json')}EOF",
            "patch -p1 -d .specone < patches/bin.diff",
            "git apply patches/bin.diff; git apply --directory=.specone patches/bin.diff",
            "cd sub && patch -p1 -d .. < fix.diff",
            "git -C sub apply fix.diff",
            "patch -p1 0< sub/fix.diff",
        ):
            with self.subTest(command=command):
                self.assertNotEqual(self.judge(command), "")

    def test_GUARD_SELF_AC03_more_header_forms(self) -> None:
        octal = STATE.replace(".json", "\\056json")
        rename = "diff --git a/x b/y\nsimilarity index 100%\n"
        for text, want in (
            (patch_of(f'"a/{STATE}"'), PROOF),
            (patch_of(f'"a/{octal}"'), PROOF),
            (f'diff --git "a/{STATE}" "b/{STATE}"\nold mode 1\n', PROOF),
            (f"{rename}rename from src/a.py\nrename to {STATE}\n", PROOF),
            (f"{rename}rename from {STATE}\nrename to old.json\n", PROOF),
            (f"{rename}copy from src/a.py\ncopy to {LAUNCHER}\n", SELF_REASON),
            (f"Index: {STATE}\n=====\n@@ -1 +1 @@\n-a\n+b\n", PROOF),
        ):
            self.put("fix.diff", text)
            for command in ("git apply fix.diff", f"patch -p1 <<'EOF'\n{text}EOF"):
                with self.subTest(command=command, text=text):
                    self.assertIn(want, self.judge(command))

    def test_GUARD_SELF_AC03_ordinary_patches_stay_allowed(self) -> None:
        self.put("ok.diff", patch_of("a/src/app.py") + "rename to src/b.py\nIndex: src/c.py\n")
        self.put("json.diff", patch_of("a/state.json"))
        self.check(
            (
                "git apply ok.diff",
                "patch -p1 -d sub < ok.diff",
                "git apply --directory=sub ok.diff",
                "cd src && patch -p1 < ../ok.diff",
                "patch -p1 -d src < json.diff",
            ),
            "",
        )


if __name__ == "__main__":
    unittest.main()
