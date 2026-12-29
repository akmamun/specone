"""Tests for the final v0.34 audit minors in the guard (specs: GUARD-SELF, GUARD-SHELL).

Every test name carries the AC it keeps. Each command is judged in process by
`guard.hook_main` and never run.
"""

from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path
from time import process_time
from unittest import mock

from specone import guard
from tests.speed import assert_linear
from tests.test_guard_self import SELF_REASON, bash, call, reason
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
        for name in ("src", "sub", "patches", ".specone/knowledge"):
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

    def test_GUARD_SHELL_AC01_restores_count_the_guarded_files(self) -> None:
        # final review: each restored path is compared with every guarded file.
        for index in range(200):
            self.put(f"specs/features/f{index}/state.json", "{}")
        self.assertIn(COMPLEX, self.judge("git restore -s HEAD~1 " + "a* " * 6000))

    def test_GUARD_SHELL_AC01_powershell_lists_are_counted_before_the_join(self) -> None:
        for call_text in (
            "Copy-Item -Path {b} -Destination {a}",
            "New-Item -Path {a} -Name {b}",
        ):
            items = {name: ",".join([name] * 1500) for name in "ab"}
            with self.subTest(call=call_text):
                data = call("PowerShell", self.cwd, command=call_text.format(**items))
                self.assertIn(COMPLEX, reason(data))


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
            for run in (f"rm {LAUNCHER}", f"chmod 000 {LAUNCHER}", f"/bin/mv {LAUNCHER} x"):
                with self.subTest(command=f"{wrapper} {run}"):
                    self.assertIn(SELF_REASON, self.judge(f"{wrapper} {run}"))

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
                # final review: a number before a redirect, split options, other runners
                f"timeout 5 > /dev/null rm {LAUNCHER}",
                f"timeout 5 < /dev/null chmod 000 {LAUNCHER}",
                f"nice -n 5 > /dev/null rm {LAUNCHER}",
                f"timeout 5 > /dev/null env -i rm {LAUNCHER}",
                f"timeout $OPTS 5 rm {LAUNCHER}",
                f"env --split-string='nice -n' 5 rm {LAUNCHER}",
                f"sudo taskset 1 rm {LAUNCHER}",
                f"time arch -arm64 rm {LAUNCHER}",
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
            "cd .specone && (cd knowledge && ls) && echo x >> config.toml",
            "cd .specone; (cd knowledge; (cd y; ls); ls); echo x >> config.toml",
            "cd .specone; x=$(cd knowledge && pwd); echo x >> config.toml",
            "cd .specone; x=`cd knowledge && pwd`; echo x >> config.toml",
            "cd .specone; cd knowledge | cat; echo x >> config.toml",
            "cd .specone; cd knowledge && ls & echo x >> config.toml",
            "cd .specone; cd nowhere; echo x >> config.toml",
            "cd .specone; cd nowhere && ls; echo x >> config.toml",
            "cd .specone; cd nowhere || echo x >> config.toml",
            "cd .specone; cd knowledge || echo x >> config.toml",
            "cd .specone; cd nowhere && ls || echo x >> config.toml",
            "cd .specone; cd nowhere 2>/dev/null || true; echo x >> config.toml",
            "(cd src && ls); rm -rf .specone",
            "(cd src && ls); git checkout HEAD~1 -- specs",
            "cd nowhere || git checkout HEAD~1 -- specs",
            "mkdir other; cd nowhere; git checkout HEAD~1 -- specs",
            f"(cd src && ls); echo x > {HOOK_FILE}",
            # final review: the state of a group, the last part of a pipe, many failed `cd`
            "(cd src || exit 1); rm -rf .specone",
            "(cd src || exit 1); git checkout HEAD~1 -- specs",
            "ls | cd src; rm -rf .specone",
            "cd .specone; cd a || cd b || cd c || echo x >> config.toml",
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
                "sudo mkdir app; cd app; rm -rf .specone",
                "rails new app; cd app; rm -rf .specone",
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
            lambda n: "cd a||" * (n // 5) + "rm b",
        ):
            assert_linear(
                self, lambda text: reason(bash(text, self.cwd)), shape, 1500, process_time
            )


class CopyIntoFolderTest(FinalCase):
    """AC01 and AC02 as amended 2026-12-29: a copy into a folder counts by the paths it makes."""

    def test_GUARD_SELF_AC01_ordinary_copies_into_a_folder_are_allowed(self) -> None:
        self.put(".github/hooks/specone.json", "{}")
        commands = (
            "cp a.json .",
            "cp a.json ./",
            "cp -r ../x .",
            "cp *.json .",
            "cp src/{a,b}.py .",
            "cp a.json b.json .",
            "cp -pt . a.json",
            "cp -- a.json .",
            "cp docs/xargs-notes.md .",
            "grep -rl foo src | xargs sed -i s/a/b/ && cp a.json .",
            "cp --preserve=mode,timestamps a.json .",
            "cp -r 'app/[id]' .",
            "cp --backup=t résumé.pdf .",
            "mv -t . src/a.py",
            "mv -t .github ci.yml",
            "cp 'app/[id].tsx' .",
            "cp a[1-3].py .",
            "cp --target-directory=. a.json",
            "cp -r --parents src/a .",
            "mv src/a.py .",
            "mv -f src/a.py src/b.py .",
            "ln -s ../a .",
            "ln -sfn ../a .",
            "install -m 755 src/a .",
            "git mv src/a.py .",
            "cp notes.md .specone/",
            "cp ci.yml .github",
            "cp -r x .codex",
            "cp a.json ..",
            "cd src && cp a.json ..",
            "ln -s .specone x; cp a x",
        )
        self.check(commands, "")
        for command in (
            "Copy-Item a.json .",
            "Move-Item src/a.py .",
            "cp a.json,b.json .",
            "Move-Item -Path src/a.py -Destination .",
            "Copy-Item src/a.json -Destination . -ErrorAction Stop",
            "Copy-Item src/a.json . -PassThru -Filter a.json",
        ):
            with self.subTest(command=command):
                self.assertEqual(reason(call("PowerShell", self.cwd, command=command)), "")

    def test_GUARD_SELF_AC01_a_made_path_that_is_guarded_stays_refused(self) -> None:
        shutil.rmtree(self.root / ".codex")  # only the AC01 files
        self.put(".github/hooks/specone.json", "{}")
        self.check(
            (
                "cp -r payload/.specone .",
                "cp -r payload/.SPECONE .",
                "cp -r a payload/.specone .",
                "cp -r payload/{a,.github} .",
                "cp -r payload/.spec* .",
                "cp -r payload/bin .specone",
                "mv payload/.github .",
                "mv -t . payload/.github",
                "ln -s ../.github .",
                "git mv payload/.github .",
                "cp -r -t .github x/hooks",
                "cp -r -- -x/.specone .",
                f"cp -r ../payload/{self.root.name} ..",
                "cd src; cp -r payload/.specone ..",
                "cd src; cp --parents .specone/bin/lib.py ..",
                "ln -s .github x; cp -r p/hooks x",
                "ln -s .specone x; cp -R payload/x .",
                "ln -s .specone link; cp -R payload/lin? .",
                "ln -s .specone link; cp -R payload/LINK .",
                "ln -s .specone link; ln -s link next; cp -R payload/next .",
                "cp -r payload/.\u017fpecone .",
            ),
            SELF_REASON,
        )
        self.check(
            ("cp -r payload/specs .", "cd src; cp --parents specs/features/new/state.json .."),
            PROOF,
        )
        for command in (
            "Copy-Item -Recurse p/.specone .",
            "Copy-Item -Recurse p/.specone,a .",
            "Copy-Item -Recurse -Path p/.specone -Destination .",
            "Copy-Item -Destination . -Recurse -Path p/.specone",
            "Copy-Item -Recurse -Path p/.specone -Destination:.",
            "Get-Item p/.specone | Copy-Item -Recurse -ErrorAction Stop -Dest .",
            "cd src; Copy-Item -lp:.specone -Recurse -ErrorAction Stop ..",
        ):
            with self.subTest(command=command):
                data = call("PowerShell", self.cwd, command=command)
                self.assertIn(SELF_REASON, reason(data))

    def test_GUARD_SELF_AC01_an_unclear_copy_stays_refused(self) -> None:
        shutil.rmtree(self.root / ".codex")  # only the AC01 files
        self.put(".github/hooks/specone.json", "{}")
        self.check(
            (
                "cp -r payload/. .",
                "cp -r payload/ .",
                "cp -r payload/.. .",
                "cp -r .. .",
                "cp -r a payload/. .",
                "cp -R src/ .",
                "cp -r payload/* .",
                "cp -r payload/{a,.} .",
                'cp "$F" .',
                'cp "x/$F" .',
                "cp $F .",
                'cp "$(cat list)" .',
                "cp -t . `cat list`",
                "cp -r -t . a `cat list`",
                "cp -r -t . a $(cat list)",
                "cp -r payload/.[[:alpha:]]pecone .",
                "cp -r payload/.[!A-Z]pecone .",
                "cp -r payload/.? .",
                "cd src; cp -r --parents .github/hook? ..",
                "cd src; cp -r . ..",
                "ls payload | XARGS cp -rt . a",
                "ls payload | $'\\x78args' cp -rt . a",
                "cp -rt . a $(echo payload/.specone)",
                "echo .specone | xargs -I% sh -c 'cp -r payload/% .'",
                'cp -r payload/.spec{"x}",one} .',
                "cp -r -S -- -T payload .",
                "cp -R a -t/.specone -- .",
                "cp -rTt . payload",
                "cp -rT payload .",
                "mv -T payload .specone",
                "cp -r --no-target-directory payload .",
                "cp -r -S -t payload/. .",
                "cp -r -- -x/. .",
                "find payload | xargs cp -rt .",
                "find payload | xargs -I{} cp -r {} .",
                "ls payload | xargs cp -rt . a",
                "cp -r ~ .",
                "cp a .SPECONE*",
            ),
            SELF_REASON,
        )

    def test_GUARD_SELF_AC01_a_copy_that_makes_a_missing_guard_file(self) -> None:
        shutil.rmtree(self.root / ".codex")
        self.assertIn(SELF_REASON, self.judge("cp -r payload/.github ."))
        (self.root / "link").symlink_to(".specone")  # `cp -R` may write through a link
        for name in ("link", "lin?", "LINK"):
            with self.subTest(name=name):
                self.assertIn(SELF_REASON, self.judge(f"cp -R payload/{name} ."))

    def test_GUARD_SELF_AC02_copies_that_reach_a_shared_hook_file(self) -> None:
        shutil.rmtree(self.root / ".specone")  # only the shared hook file is left
        hook_reason = "specone guard hook"
        self.check(
            (
                "cp -r payload/.codex .",
                "cp hooks.json .codex/",
                "cp payload/*.json .codex",
                "cp -r payload/. .",
                'cp "$F" .codex',
                "git mv payload/.codex .",
            ),
            hook_reason,
        )
        self.check(("cp a.json .", "cp a.json .codex/", "mv src/a.py ."), "")

    def test_GUARD_SHELL_AC01_many_copies_into_a_folder_grow_linearly(self) -> None:
        for shape in (
            lambda n: "cp " + "a " * n + ".",
            lambda n: "cp a .;" * n,
            lambda n: "cp " + "*a " * n + ".",
            lambda n: "ln -s b a;" * n + "cp " + "a " * n + ".",
        ):
            assert_linear(
                self, lambda text: reason(bash(text, self.cwd)), shape, 1500, process_time
            )
        names = " ".join(f"src/a{index}.py" for index in range(500))
        self.check((f"cp {names} .", f"mv {names} ."), "")

    def test_GUARD_SHELL_AC01_a_shared_hook_file_is_read_once_per_call(self) -> None:
        with mock.patch.object(guard, "_hook_events", wraps=guard._hook_events) as read:
            self.check(("cp a .;" * 200,), "")
        self.assertLessEqual(read.call_count, 2)

    def test_GUARD_SHELL_AC01_brace_names_count_against_the_work_limit(self) -> None:
        self.assertIn(COMPLEX, self.judge("rm {1..250}a;" * 4000))
        self.assertIn(COMPLEX, self.judge("cp {1..250}/a .;" * 2700))
        self.check(("rm {1..250}a", "touch src/{a,b,c}.py"), "")

    def test_HUMAN_ONLY_AC06_a_redirect_on_cd_is_a_write(self) -> None:
        for command in (f"cd . > {STATE}", f"cd src > {STATE}", f"pushd src > {LAUNCHER}"):
            with self.subTest(command=command):
                self.assertNotEqual(self.judge(command), "")
        self.check(("cd src > /dev/null; ls", "pushd src > out.txt"), "")


class OrdinaryPatchTest(FinalCase):
    """Everyday patch calls stay allowed."""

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
