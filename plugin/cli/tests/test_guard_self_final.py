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
from tests.test_guard_self_audit import LAUNCHER, STATE, AuditCase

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
    """AC01 and AC02 as amended 2026-12-29: a clear copy into a folder counts by what it makes."""

    def powershell(self, commands: tuple[str, ...], want: str) -> None:
        """`check` for PowerShell calls."""
        for command in commands:
            with self.subTest(command=command):
                found = reason(call("PowerShell", self.cwd, command=command))
                self.assertIn(want, found) if want else self.assertEqual(found, "")

    def test_GUARD_SELF_AC01_ordinary_copies_into_a_folder_are_allowed(self) -> None:
        self.put(".github/hooks/specone.json", "{}")
        self.check(
            (
                "cp a.json .",
                "cp a.json ./",
                "cp -r ../x .",
                "cp *.json .",
                "cp a.json b.json .",
                "cp -Rp src/a .",
                "cp --recursive --force src/a .",
                "cp 'my notes.md' \"b c.md\" .",
                "cp résumé.pdf .",
                "cp -t . a.json",
                "cp docs/xargs-notes.md .",
                "cp a.json . 2>/dev/null || true",
                "cp a.json .; cp b.json .",
                "cp -r ../x .; cp -r ../y .",
                "mkdir -p out && cp a.json .",
                "npm run build && cp dist/a.js .",
                # round 4: ordinary forms that are clear too
                "cp ~/notes.txt .",
                "cp src/{a,b}.py .",
                "cp a[1].py .",
                "cp -r 'app/[id]' .",
                "cp ./*.py src/*.py .",
                "cp --backup=t a.json .",
                "sudo cp a.json .",
                "sudo -n cp -r ../x .",
                "(cd src && ls); cp a.json .",
                "for f in a b; do cp a.json .; done",
                "for f in a b; do cp -r ../x .; done",
                "while true; do mv a.json .; done",
                "cp $(ls) src",
                "bash build.sh && cp dist/a.js .",
                "echo 'a; b' > out.txt && cp a.json .",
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
                "cd sub && cp ../a ..",
                "cd sub && cp ../a .",
                "ln -s .specone x; cp a x",
            ),
            "",
        )
        self.powershell(
            (
                "Copy-Item a.json .",
                "Copy-Item a.json . -Recurse -Force",
                "Move-Item src/a.py .",
                "cp a.json,b.json .",
                "Copy-Item src\\a.py .\\",
                "Copy-Item -Recurse ..\\x .",
            ),
            "",
        )

    def test_GUARD_SELF_AC01_a_made_path_that_is_guarded_stays_refused(self) -> None:
        shutil.rmtree(self.root / ".codex")  # only the AC01 files
        self.put(".github/hooks/specone.json", "{}")
        self.put("other/.specone/bin/specone", "x")
        self.check(
            (
                "cp -r payload/.specone .",
                "cp -r payload/.SPECONE .",
                "cp -r 'payload/.specone' .",
                "cp -r a payload/.specone .",
                "cp -r payload/.spec* .",
                "cp -r payload/.? .",
                "cp -r payload/{a,.specone} .",
                "cp -r payload/.[s]pecone .",
                "cp -r ~/.specone .",
                "sudo cp -r payload/.specone .",
                "for f in a b; do cp -r payload/.specone .; done",
                "cp -r payload/bin .specone",
                "cp -r payload/bin other/.specone",
                "cp -r payload/specs .",
                "mv payload/.github .",
                "mv -t . payload/.github",
                "ln -s ../.github .",
                "git mv payload/.github .",
                "cp -r -t .github x/hooks",
                f"cp -r ../payload/{self.root.name} ..",
                "cd src; cp -r payload/.specone ..",
                "cp -r payload/.\u017fpecone .",
            ),
            SELF_REASON,
        )
        self.powershell(
            (
                "Copy-Item -Recurse p/.specone .",
                "Copy-Item -Recurse p/.specone,a .",
                "Move-Item p/.github . -Force",
                "Copy-Item -Recurse p\\.specone .\\",
            ),
            SELF_REASON,
        )

    def test_GUARD_SELF_AC01_an_unclear_copy_stays_refused(self) -> None:
        shutil.rmtree(self.root / ".codex")  # only the AC01 files
        self.put(".github/hooks/specone.json", "{}")
        self.check(
            (
                "cp -r payload/. .",
                "cp -r payload/ .",
                "cp -r payload/.. .",
                "cp -r .. .",
                "cp -R src/ .",
                "cp -r payload/* .",
                "cp -r pay*/x .",
                'cp "$F" .',
                'cp "$(cat list)" .',
                "cp -t . `cat list`",
                "cp -r ~ .",
                "cp ??T payload .",
                "cp *a .",
                "cp {-rT,payload} .",
                "cp -r payload/{a,b}/. .",
                "cp -r payload/.[!x]pecone .",
                "cp -r payload/.[x\\]s]pecone .",
                'cp -r payload/.s"pec"one .',
                # an option outside the short list, after a file, or read two ways
                "cp -rT payload .",
                "cp -S x payload .",
                "cp -r -S -t payload .",
                "cp --parents src/a .",
                "cp -r -- -x/.specone .",
                "cp a.json . -v",
                # a call that is not plain
                "sh -c 'cp -r payload/x .'",
                "eval cp a.json .",
                "ls payload | xargs cp a .",
                "find payload | cp a .",
                'for f in a b; do cp "$f" .; done',
                "for f in a b; do cp a.json .; cd sub; done",
                "(cp a.json .)",
                "cp() (ls); cp a.json .",
                "chdir src; cp a.json ..",
                "pushd src; cp a.json ..",
                "git -C sub status; cp a.json .",
                "alias ls=ls; cp a.json .",
                "sudo -u x cp a.json .",
                "popd; cp a.json .",
                "cp a.json . # note",
            ),
            SELF_REASON,
        )
        self.powershell(
            (
                "Copy-Item -Recurse -Force p/.specone . -Debug:$false",
                "Copy-Item @p .",
                "Get-Item p/.specone | Copy-Item a .",
            ),
            SELF_REASON,
        )

    def test_GUARD_SELF_AC01_no_copy_is_clear_after_a_link(self) -> None:
        self.check(
            (
                "ln -s .codex x; cp -R payload/x .",
                "ln -s .codex x; cp a.json .",
                "ln -s .codex link; cp -R payload/lin? .",
                "ln -s b .; ln -s .codex x; cp -R payload/x .",
                "ln -s .codex x; sh -c 'cp -R payload/x .'",
                "/bin/ln -s .codex x; cp -R payload/x .",
                "cp -as .codex x; cp -R payload/x .",
                "mv payload/x .; cp -R other/x .",
                "cp -a payload/x .; cp -R other/X .",
                "cp -R other/x payload/x .",
                "cp -a payload/x .; rm payload/x; cp -a payload/x .",
                "for f in 1 2; do cp -R payload/x .; ln -s .codex x; done",
                "for f in 1 2; do cp -R payload/x .; mv other/x .; done",
            ),
            "specone",
        )
        (self.root / "link").symlink_to(".codex")  # `cp -R` may write through a link
        (self.root / "[id]").symlink_to(".codex")
        (self.root / "sub/below").symlink_to("../.codex")  # also one folder down
        names = ("link", "./lin?", "LINK", "sub", "[id]")
        self.check(tuple(f"cp -R payload/{name} ." for name in names), "specone")

    def test_GUARD_SELF_AC01_a_windows_junction_is_a_link(self) -> None:
        (self.root / "joined").mkdir()
        real = guard._is_link
        joined = mock.patch.multiple(
            guard,
            WINDOWS=True,
            _is_link=lambda path: path.endswith("joined") or real(path),
            _leads_to_guard=lambda path, cwd: path.endswith("joined"),
        )
        with joined:
            self.check(("cp -R payload/joined .",), "specone")

    def test_GUARD_SHELL_AC01_links_in_the_target_folder_are_counted(self) -> None:
        for index in range(200):
            (self.root / f"l{index}").symlink_to("src")
        self.check(("cp a.json .",), "")
        with mock.patch.object(guard, "MAX_FOLDER_STEPS", 3000):
            self.check(("cp a.json .",), COMPLEX)

    def test_GUARD_SELF_AC01_an_error_in_the_reader_keeps_the_folder_rule(self) -> None:
        for name in ("_clear_names", "_guarded_tops"):
            with mock.patch.object(guard, name, side_effect=ValueError), self.subTest(name=name):
                self.check(("cp a.json .",), "specone")

    def test_GUARD_SELF_AC01_the_project_a_copy_lands_in_counts(self) -> None:
        shutil.rmtree(self.root / ".codex")  # only the AC01 files
        for name in ("config.toml", "bin/specone"):
            self.put(f"inner/.specone/{name}", "[specone]\n")
        self.check(("cp -r payload/.specone inner",), SELF_REASON)
        self.check(("cp a.json inner", "cp -r x inner/"), "")
        inner = str(self.root / "inner")
        self.assertIn(SELF_REASON, reason(bash("cp -r payload/.specone ..", inner)))
        self.assertEqual(reason(bash("cp -r ../x/a ..", inner)), "")

    def test_GUARD_SELF_AC01_other_commands_keep_the_folder_rule(self) -> None:
        self.put(".github/hooks/specone.json", "{}")
        self.check(
            ("rm -r -iv .github -f", "rm -r -Iv .codex", "mv -iv .github x", "git rm -r .github"),
            "specone",
        )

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
            lambda n: "cp -r a .;cp -r b .;" * (n // 4),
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
        self.assertIn(COMPLEX, self.judge("touch {1..250}a;" * 3700))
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
