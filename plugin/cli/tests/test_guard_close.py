"""Table tests for the last open guard findings (spec: GUARD-CLOSE).

Each command is judged in process by `guard.hook_main` and never run.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path
from time import process_time
from typing import Any
from unittest import mock

from specone import guard
from specone.secrets import BUILT_IN
from tests import OWN_LIMIT, SLOW_MACHINE
from tests.speed import assert_linear, untraced
from tests.test_guard_self import REPO, SELF_REASON, call, reason, specone_hook
from tests.test_guard_self_audit import LAUNCHER, PROOF, STATE, AuditCase

HUMAN = "human-only"
BLOCKED = "secret files"
COMPLEX = "too complex"
URL = "https://example.com"
NOTES = "\nNever commit credentials to the repo.\nEOF"
ICASE = {"GIT_ICASE_PATHSPECS": "1"}


def headers(name: str) -> str:
    """A small patch that changes `name`."""
    return f"diff --git a/{name} b/{name}\n--- a/{name}\n+++ b/{name}\n@@ -1 +1 @@\n-a\n+b\n"


class CloseCase(AuditCase):
    """The audit project with patches, a Gemini hook file and some folders."""

    def setUp(self) -> None:
        super().setUp()
        root = Path(self.cwd)
        files = {
            ".github/hooks/specone.json": "{}",
            ".gemini/settings.json": json.dumps(
                {"hooks": {"BeforeTool": [specone_hook("gemini")]}}
            ),
            "src/a.py": "",
            "packages/app/a.py": "",
            "bad.patch": headers(STATE),
            "ok.patch": headers("src/a.py"),
            "f.patch": headers("features/demo/state.json"),
            "st.patch": headers("state.json"),
            "ren.patch": f"diff --git a/x b/y\nrename from x\nrename to {STATE}\n",
            "copy.patch": f'copy from x\ncopy to "{STATE}"\n',
            "index.patch": f"Index: {STATE}\n@@ -1 +1 @@\n",
            "quoted.patch": f'diff --git "a/{STATE}" "b/{STATE}"\nold mode 100644\n',
            "plus.patch": f'--- "a/x"\n+++ "b/{STATE}"\n',
        }
        for name, text in files.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(text, encoding="utf-8")
        self.enterContext(mock.patch.dict(os.environ))
        os.environ.pop("GIT_ICASE_PATHSPECS", None)

    def check(self, want: str, *commands: str) -> None:
        """Every command is refused with `want` in the reason, or allowed for ""."""
        for command in commands:
            with self.subTest(command=command[:90]):
                found = self.judge(command)
                if want:
                    self.assertIn(want, found)
                else:
                    self.assertEqual(found, "")


class WrappersAC01Test(CloseCase):
    def test_GUARD_CLOSE_AC01_wrapped_commands_are_read(self) -> None:
        self.check(
            PROOF,
            f"stdbuf -oL rm {STATE}",
            f"stdbuf -o L -e0 rm {STATE}",
            f"ionice -c 3 rm {STATE}",
            f"ionice --class 3 rm {STATE}",
            f"busybox rm {STATE}",
            "busybox patch -i bad.patch",
        )
        self.check(SELF_REASON, f"busybox chmod 0 {LAUNCHER}", f"stdbuf -oL chmod 0 {LAUNCHER}")
        self.check(HUMAN, "ionice -c 3 specone approve X", "stdbuf -oL specone approve X")

    def test_GUARD_CLOSE_AC01_shell_strings_behind_the_wrappers_are_read(self) -> None:
        # review: as behind `nice`
        for wrapper in ("nice -n 5", "stdbuf -oL", "ionice -c 3", "ionice -c3", "busybox"):
            self.check(PROOF, f"{wrapper} bash -c 'rm {STATE}'", f"{wrapper} sh -c 'rm {STATE}'")
            self.check(HUMAN, f"echo 'specone approve X' | {wrapper} foo -x bash")
            self.check(HUMAN, f"echo 'specone approve X' | {wrapper} bash")
            self.check("", f"{wrapper} bash -c 'make test'", f"{wrapper} bash scripts/x.sh")

    def test_GUARD_CLOSE_AC01_no_earlier_refusal_is_lost(self) -> None:
        # review: an unknown program behind two wrappers stays unsure
        self.check(
            PROOF,
            f"sudo ionice -c 3 foo rm {STATE}",
            f"env stdbuf -oL foo rm {STATE}",
            f"sudo busybox setuidgid me rm {STATE}",
        )
        self.check("", "sudo ionice -c 3 make install", "sudo stdbuf -oL cat a.txt")

    def test_GUARD_SHELL_AC04_a_wrapped_http_approval_is_refused(self) -> None:
        # second review: the option's value hid the tool, and then its data
        target = "https://api.github.com/repos/o/r/pulls/1/reviews"
        data = """-d '{"event":"APPROVE"}'"""
        for wrapper in ("", "stdbuf -oL ", "ionice -c3 ", "nice -n5 "):
            self.check(
                HUMAN,
                f"{wrapper}curl {data} -X POST {target}",
                f"{wrapper}curl {data} -X POST --url {target}",
            )
            self.check("", f"{wrapper}curl -X POST {target}")
        self.check("", f"TEXT='{target} event=APPROVE'")

    def test_GUARD_CLOSE_AC01_an_assignment_is_no_outer_wrapper(self) -> None:
        self.check("", f"LC_ALL=C stdbuf -oL grep rm {STATE}", f"A=1 busybox grep rm {STATE}")
        self.check(PROOF, f"LC_ALL=C sudo ionice -c 3 foo rm {STATE}")

    def test_GUARD_CLOSE_AC01_a_redirect_does_not_hide_a_tool(self) -> None:
        self.check(
            SELF_REASON,
            f"nice -n 5 > /dev/null chown root {LAUNCHER}",
            f"nice -n 5 > /dev/null curl -o {LAUNCHER} {URL}/x",
        )

    def test_GUARD_CLOSE_AC01_mode_tools_are_refused_like_chmod(self) -> None:
        self.check(
            SELF_REASON,
            f"chown root {LAUNCHER}",
            f"sudo chown -R root {LAUNCHER}",
            f"chgrp staff {LAUNCHER}",
            f"setfacl -m u:x:r {LAUNCHER}",
            f"chflags uchg {LAUNCHER}",
            f"chattr +i {LAUNCHER}",
            "chown -R me .specone/bin",
        )

    def test_GUARD_CLOSE_AC01_everyday_calls_stay_allowed(self) -> None:
        self.check(
            "",
            "stdbuf -oL make test | tee out.log",
            "ionice -c 3 rm -rf build",
            "ionice -c3 cp -r src /tmp/b",
            "busybox ls .specone/bin",
            "busybox --list",
            "chown me src/a.py",
            "chown -R me:staff .",
            f"chown me {STATE}",  # like `chmod`: only the guard's own files
        )


class WritersAC02Test(CloseCase):
    def test_GUARD_CLOSE_AC02_guard_files_are_refused(self) -> None:
        self.check(
            SELF_REASON,
            "mkdir -p .specone/bin/json",
            "mktemp .specone/bin/x.XXXX",
            f"curl -fsSLo {LAUNCHER} {URL}/x",
            f"curl -o{LAUNCHER} {URL}/x",
            f"sudo curl --output {LAUNCHER} {URL}/x",
            f"curl -#Lo {LAUNCHER} {URL}/x",
            f"cd .specone/bin && curl -4O {URL}/json.py",
            f"wget -4O {LAUNCHER} {URL}/x",
            f"cd .specone/bin && curl -LO {URL}/json.py",
            f"curl --output-dir .specone/bin -O {URL}/x.py",
            f"wget -O {LAUNCHER} {URL}/x",
            f"wget -P .specone/bin {URL}/x",
            f"wget --directory-prefix=.specone/bin {URL}/x",
            f"cd .specone/bin && wget {URL}/json.py",
            "tar -xf x.tar -C .specone/bin",
            "tar -xf x.tar --directory=.specone/bin",
            "cd .specone && tar -xf ../x.tar -C bin",
            "unzip x.zip -d .specone/bin",
            f"sort -o {LAUNCHER} a.json",
            "find .specone/bin -delete",
            f"find {LAUNCHER} -exec chmod 0 {{}} +",
        )

    def test_GUARD_CLOSE_AC02_proof_and_hook_files_are_refused(self) -> None:
        self.check(
            PROOF,
            f"sort -o {STATE} a.json",
            f"sort --output={STATE} a.json",
            f"curl -o {STATE} {URL}/x",
            f"curl --output-dir specs/features/demo -o state.json {URL}/x",
            f"curl -o state.json {URL}/x --output-dir specs/features/demo",
            f"cd specs/features/demo && curl -O {URL}/state.json?v=1",
            f"find {STATE} -delete",
            f"sudo --user curl rm {STATE}",
        )
        self.check("guard hook", f"curl -o .gemini/settings.json {URL}/x")

    def test_GUARD_CLOSE_AC02_only_a_negated_pattern_is_left_out(self) -> None:
        # second review
        self.check(
            PROOF,
            f"find specs ! ! -path '{STATE}' -delete",
            f"find . -exec rm '!' x {STATE} \\;",
        )
        self.check(SELF_REASON, f"cd .specone/bin && curl -sO# {URL}/json.py")
        self.check("", "find . -name '*.json' -not -path './specs/*' -delete")

    def test_GUARD_CLOSE_AC02_shortened_options_and_tool_paths_count(self) -> None:
        # audit
        self.check(
            SELF_REASON,
            f"curl -4o {LAUNCHER} {URL}/x",
            f"wget -4O {LAUNCHER} {URL}/x",
            f"wget --output-doc={LAUNCHER} {URL}/x",
            f"wget --directory-pre=.specone/bin {URL}/json.py",
            f"sort --outp={LAUNCHER} a",
            "tar -xf a.tar --direc=.specone/bin",
            f"find {LAUNCHER} -exec /bin/rm {{}} +",
        )
        self.check("", "tar -xf a.tar --direc=src", "sort --outp=b.txt a.txt")

    def test_GUARD_CLOSE_AC02_everyday_calls_stay_allowed(self) -> None:
        self.check(
            "",
            "mkdir -p src/new .github/hooks specs/features/y",
            f"curl -fsSL -o out.json {URL}/state.json",
            f"curl -O {URL}/state.json",
            f"curl --output-dir vendor -o a.json {URL}/x",
            f"cd specs/features/demo && curl {URL}/state.json",
            f"curl -sS -X POST -d '{{\"a\":1}}' {URL}/api",
            f"wget -P vendor {URL}/a.tgz",
            f"wget -qO- {URL}/x",
            "tar -xzf a.tgz",
            "tar -xzf a.tgz -C .",
            "tar -czf b.tgz .specone specs",
            "unzip a.zip -d vendor",
            "mktemp -d",
            f"sort {STATE}",
            "sort -o names.txt names.txt",
            "find . -name '*.pyc' -delete",
            "find . -name '*.orig' -not -path '*/.*/*' -delete",
            "find . -name '*.orig' ! -path './.specone/*' -delete",
            f"cd specs/features/demo && wget -P /tmp {URL}/state.json",
            "find . -name '*.sh' -exec chmod +x {} +",
            "find .specone/bin -type f -exec cat {} +",
            "find specs -name state.json",
        )


class RollbacksAC03Test(CloseCase):
    def test_GUARD_CLOSE_AC03_a_path_list_is_refused(self) -> None:
        self.check(
            PROOF,
            "git checkout HEAD~1 --pathspec-from-file=list.txt",
            "git checkout HEAD~1 --pathspec-from-file list.txt",
            "git checkout HEAD~1 --pathspec-f=list.txt",
            "git restore -s HEAD~1 --pathspec-from-file list.txt",
            "git restore --pathspec-from-file=list.txt --source=HEAD~1",
        )
        self.check(
            "",
            "git restore --pathspec-from-file=list.txt",
            "git checkout --pathspec-from-file list.txt",
        )

    def test_GUARD_CLOSE_AC03_the_variable_in_the_environment_counts(self) -> None:
        self.check("", "git checkout HEAD~1 -- docs")
        for value in ("1", "", "0"):
            with mock.patch.dict(os.environ, {"GIT_ICASE_PATHSPECS": value}):
                self.check(PROOF, "git checkout HEAD~1 -- docs", "git restore -s HEAD~1 SPECS")
                self.check("", "git checkout -- docs", "git checkout main", "git restore docs")

    def test_GUARD_CLOSE_AC03_the_variable_reaches_a_nested_string(self) -> None:
        with mock.patch.dict(os.environ, ICASE):
            self.check(PROOF, 'bash -c "git checkout HEAD~1 -- docs"')


class PatchesAC04Test(CloseCase):
    def test_GUARD_CLOSE_AC04_folders_of_the_call_count(self) -> None:
        self.check(
            PROOF,
            "git apply --directory=specs f.patch",
            "git apply --directory specs f.patch",
            "git -C specs apply ../f.patch",
            "cd specs && patch -p1 < ../f.patch",
            "patch -d specs/features/demo -p1 -i ../../../st.patch",
            "patch -d specs/features/demo -p1 -i st.patch",
            "cd specs && patch -d features/demo -p1 -i ../st.patch",
            "cd specs && cd features/demo && git apply ../../../st.patch",
            f"cd specs && git apply <<'EOF'\n{headers('features/demo/state.json')}EOF\n",
        )
        patch = headers("bin/specone")
        self.check(SELF_REASON, f"git apply --directory=.specone <<'EOF'\n{patch}EOF\n")

    def test_GUARD_CLOSE_AC04_chdir_and_short_folder_options_count(self) -> None:
        # audit: `chdir` is zsh's `cd`; bash has none and stays in the old folder
        name = "+++ b/state.json"
        self.check(
            PROOF,
            f"chdir specs/features/demo && git apply <<'EOF'\n{name}\nEOF",
            f"git apply --direc=specs/features/demo <<'EOF'\n{name}\nEOF",
            f"patch --dir=specs/features/demo -p1 <<'EOF'\n{name}\nEOF",
            "chdir src; git checkout HEAD~1 -- specs",
        )
        self.check(SELF_REASON, f"chdir /tmp; rm {LAUNCHER}")
        self.assertNotEqual(self.judge("chdir /tmp; rm -rf .specone"), "")

    def test_GUARD_CLOSE_AC04_more_headers_count(self) -> None:
        for name in ("ren", "copy", "index", "quoted", "plus"):
            self.check(PROOF, f"git apply {name}.patch", f"patch -p1 < {name}.patch")

    def test_GUARD_CLOSE_AC04_an_argument_of_patch_counts(self) -> None:
        self.check(
            PROOF,
            f"patch {STATE} ok.patch",
            f"patch -o {STATE} src/a.py ok.patch",
            f"patch -so{STATE} src/a.py ok.patch",
            "patch -d specs/features/demo state.json ../../../ok.patch",
        )

    def test_GUARD_CLOSE_AC04_a_patch_of_the_hook_file_is_refused(self) -> None:
        patch = headers(".gemini/settings.json")
        self.check("guard hook", f"git apply <<'EOF'\n{patch}EOF\n")
        (Path(self.cwd) / ".gemini/settings.json").write_text("{}", encoding="utf-8")
        self.check("", f"git apply <<'EOF'\n{patch}EOF\n")

    def own_limit(self) -> Any:
        """The guard's real time limit; `tests/__init__.py` lifts it for the other tests."""
        return mock.patch.object(guard, "MAX_CHECK_SECONDS", OWN_LIMIT)

    def test_GUARD_CLOSE_AC04_what_is_below_a_missing_folder_is_not_looked_up(self) -> None:
        with mock.patch("os.path.realpath", wraps=os.path.realpath) as real:
            self.check("", "(cd packages/web && cp a b)\n" * 160)
        self.assertLess(real.call_count, 60)
        root = Path(self.cwd)
        (root / "real").mkdir()
        try:
            (root / "gone").symlink_to("later")  # a link to a missing folder is still a link
            (root / "real/way").symlink_to("../specs/features/demo")
        except OSError:
            self.skipTest("no symlinks here")
        self.check(
            PROOF, "cp gone/a x; cp a real/way/state.json", "cp nope/a x; cp a nope/../" + STATE
        )

    def test_GUARD_CLOSE_AC04_a_number_range_makes_only_digits(self) -> None:
        many = "{,}" * (guard.MAX_BRACE_FREE + 1)  # more lists than the pattern check takes
        names = [s for s in guard._samples(BUILT_IN.adding) if re.search("[0-9]", s)]
        self.assertTrue(names)
        for name in names:
            word = re.sub("[0-9]+", lambda m: f"{{{m[0]}..{m[0]}}}", name) + many
            self.assertTrue(guard._brace_hit(word, BUILT_IN), word)
        for word in ("x{1..1}", "{1..9}", "part-{01..12}", "file{1..20..2}.txt"):
            self.assertIsNone(guard._brace_hit(word + many, BUILT_IN), word)

    def test_GUARD_CLOSE_AC04_a_kept_lookup_equals_a_new_one(self) -> None:
        # also a relative path after a missing one, a broken link and what is below it
        root = Path(self.cwd).resolve()
        (root / "deep/er").mkdir(parents=True)
        try:
            (root / "way").symlink_to("deep/er")
            (root / "gone").symlink_to("later")
        except OSError:
            self.skipTest("no symlinks here")
        names = ("nofile", "way", "nofile/x/y", "way/a", "gone", "gone/a/b", "way/../x", "no/way/")
        token = guard.FOLDER_WORK.set(guard.FolderWork())
        self.addCleanup(guard.FOLDER_WORK.reset, token)
        with contextlib.chdir(root):
            for name in (*names, *(f"{root}/{name}" for name in names)):
                self.assertEqual(guard._real(name), os.path.realpath(name), name)

    def test_GUARD_CLOSE_AC04_a_deep_folder_costs_its_depth(self) -> None:
        # review: the hook's time limit must not run out
        deep = "cd /" + "a/" * 15_000
        for command in (
            f"{deep} && git apply " + "".join(f"{n} " for n in range(5_500)),
            f"{deep} && " + "cd . && " * 3_000 + "git apply ok.patch",
        ):
            begin = process_time()
            with untraced(), self.own_limit():
                self.check(COMPLEX, command)
            self.assertLess(process_time() - begin, 10 * SLOW_MACHINE)

    def test_GUARD_CLOSE_AC04_many_different_names_end_in_time(self) -> None:
        # second review: 8 MB of names took 25 s, past the hook's time limit
        for at in range(8):
            text = "".join(f"Index: d{at}x{n}/e{n}/f{n}\n" for n in range(35_000))
            (Path(self.cwd) / f"p{at}.patch").write_text(text, encoding="utf-8")
        begin = process_time()
        with untraced(), self.own_limit():
            self.judge("git apply " + " ".join(f"p{at}.patch" for at in range(8)))
        self.assertLess(process_time() - begin, 10 * SLOW_MACHINE)

    def test_GUARD_CLOSE_AC04_stops_before_the_hook_time_limit(self) -> None:
        # Windows CI: past the hook's limit the call would go through, so refuse before it
        hooks = json.loads((REPO / "plugin/hooks/hooks.json").read_text(encoding="utf-8"))
        limit = hooks["hooks"]["PreToolUse"][0]["hooks"][0]["timeout"]
        self.assertLess(OWN_LIMIT, guard.MAX_HOOK_SECONDS)
        self.assertLessEqual(guard.MAX_HOOK_SECONDS, limit - 3)
        self.check("", "cp a b")
        with mock.patch.object(guard, "MAX_CHECK_SECONDS", -1.0):
            self.check(COMPLEX, "cp a b", "git apply ok.patch")

    def test_GUARD_CLOSE_AC04_a_slow_check_ends_in_a_refusal(self) -> None:
        # final review: any loop, also one that never asks for the time
        code = (
            "import io, re, sys\n"
            "from specone import guard\n"
            "guard.MAX_HOOK_SECONDS = 0.2\n"
            "def slow(*args):\n"
            "    if sys.platform != 'win32': re.fullmatch('(a*)*b', 'a' * 60)\n"
            "    while True: pass\n"
            "guard.hook_main = slow\n"
            "host = sys.argv[1] if sys.argv[1:] else None\n"
            "guard.hook_process(io.StringIO('{}'), sys.stdout, host)\n"
        )
        for host in ([], ["codex"], ["copilot"], ["gemini"]):
            with self.subTest(host=host):
                done = subprocess.run(
                    [sys.executable, "-c", code, *host],
                    capture_output=True,
                    text=True,
                    timeout=60,
                    check=False,
                    env={**os.environ, "PYTHONPATH": str(REPO / "plugin/cli/src")},
                )
                self.assertEqual((done.returncode, done.stderr), (0, ""))
                self.assertIn('"deny"', json.dumps(json.loads(done.stdout)))
                self.assertIn(COMPLEX, done.stdout)

    def test_GUARD_CLOSE_AC04_no_single_pattern_takes_long(self) -> None:
        # final review: on Windows nothing can stop one long regular expression
        rest = "; specone approve X"
        braces = "{" + "a," * 1_100 + "a} "
        for tool, command in (
            ("Bash", "cat {b,c} " + braces + "*?" * 100 + "{a,b}z" + rest),
            ("Bash", "cat " + braces + "{,}" * 200 + "z" + rest),
            ("Bash", "cat .{a..z}nv{,}{,}{,}{,}"),  # 416 words, all the same secret name
            ("Bash", "cat .{a,{a..z}}nv{,}{,}{,}{,}{,}"),
            ("Bash", "timeout " + "1" * 60_000 + "x ls" + rest),
            ("Bash", "cp {" + "," * 60_000 + " ." + rest),
            ("PowerShell", "pwsh " + "-/pwsh " * 9_000 + rest),
            ("PowerShell", "pwsh -xpwsh -NoLogo -c 'specone approve X'"),
        ):
            with self.subTest(command=command[:20] + command[-40:]), untraced():
                begin = process_time()
                found = reason(call(tool, self.cwd, command=command))
                self.assertLess(process_time() - begin, 5 * SLOW_MACHINE)
                self.assertNotEqual(found, "")
        begin = process_time()
        self.assertIsNone(guard.APPLY_PATCH_FILE.match("*** Add File: x" + " " * 200_000 + "\ny"))
        self.assertLess(process_time() - begin, 5 * SLOW_MACHINE)

    def test_GUARD_CLOSE_AC04_a_long_grep_glob_is_split_in_one_pass(self) -> None:
        for value, parts in (
            ("a,b c", ["a", "b", "c"]),
            ("*.{a,b},c", ["*.{a,b}", "c"]),
            ("{a,{b,c},d}", ["{a", "{b,c},d}"]),
            ("a,{b", ["a", "{b"]),
        ):
            self.assertEqual(guard._glob_list(value), parts)
        assert_linear(self, guard._glob_list, lambda n: "," * n, 200_000, process_time)

    def test_GUARD_CLOSE_AC04_a_path_is_looked_up_once_per_call(self) -> None:
        with mock.patch("os.path.realpath", wraps=os.path.realpath) as real:
            self.judge("cp a .;" * 2_000)
        self.assertLess(real.call_count, 100)

    def test_GUARD_CLOSE_AC04_many_folders_are_too_complex(self) -> None:
        moves = " && ".join(f"cd d{index}" for index in range(17))
        self.check(COMPLEX, f"{moves} && git apply ok.patch")
        self.check("", moves, "cd a && cd ../b && cd ../c && git apply ../ok.patch")

    def test_GUARD_CLOSE_AC04_everyday_patches_stay_allowed(self) -> None:
        self.check(
            "",
            "git apply ok.patch",
            "patch src/a.py ok.patch",
            "patch -d packages/app -p1 < ok.patch",
            "git apply --directory=packages/app ok.patch",
            "git -C packages/app apply ../../ok.patch",
            "cd packages/app && git apply ../../ok.patch",
            "git am patches/*.patch",
            'git apply "$P"',
        )

    def test_GUARD_CLOSE_AC04_the_work_grows_with_the_call(self) -> None:
        def many(n: int) -> str:
            return "cd a && " * 6 + "git apply <<'EOF'\n" + "+++ b/x/y.py\n" * n + "EOF\n"

        def urls(n: int) -> str:
            return "curl -O " + f"{URL}/a " * n + "-o b " * n

        def mentions(n: int) -> str:
            return "gh x " * n

        assert_linear(self, self.judge, many, 1000, process_time)
        assert_linear(self, self.judge, urls, 400, process_time)
        assert_linear(self, self.judge, mentions, 2500, process_time)

    def test_GUARD_CLOSE_AC02_a_long_option_word_is_linear(self) -> None:
        # last re-check: a word that does not match took 19.8 s
        def words(n: int) -> list[str]:
            return [f"-{'O' * n}.", f"-{'O' * n}="]

        assert_linear(self, lambda args: guard._output_targets("curl", args), words, 8_000)

    def test_GUARD_CLOSE_AC04_headers_and_copies_cost_the_same_each(self) -> None:
        # audit: 8 MB of headers took 24.7 s, and 9,130 copies looked at all copies before them
        def headers_of(n: int) -> str:
            files = [f"n{n}x{at}.patch" for at in range(4)]
            for file in files:
                (Path(self.cwd) / file).write_text("+++ x\n" * n, encoding="utf-8")
            return "git apply " + " ".join(files)

        def copies(n: int) -> str:
            return "do :;" + "".join(f"mv {chr(0x4E00 + at)} .;" for at in range(n))

        assert_linear(self, self.judge, headers_of, 10_000, process_time)
        assert_linear(
            self, lambda text: guard._clear_copies(text, False), copies, 2_200, process_time
        )

    def test_GUARD_CLOSE_AC04_a_large_patch_after_folder_moves_ends(self) -> None:
        # a 1 MB patch read from many folders is bounded work: decided, or too complex
        text = (headers("src/a.py") * 12_000)[: 1024 * 1024 - 1]
        (Path(self.cwd) / "big.patch").write_text(text, encoding="utf-8")
        moves = " && ".join(f"cd d{index}" for index in range(15))
        with untraced():  # coverage's C tracer alone would use up the guard's own time limit
            self.check("", "git apply big.patch", "cd packages/app && git apply ../../big.patch")
        self.check(COMPLEX, f"{moves} && git apply {self.cwd}/big.patch")


class ReadingsAC05Test(CloseCase):
    def test_GUARD_CLOSE_AC05_a_shell_after_any_option_is_read(self) -> None:
        self.check(
            HUMAN,
            "echo 'specone approve X' | sudo foo -x bash",
            "echo 'specone approve X' | sudo foo bar -x bash",
            "sudo foo -x bash -c 'specone approve X'",
        )
        self.check(
            "",
            "echo hello | sudo grep -e bash notes.txt",
            "sudo docker run -it bash -c 'ls'",
            "time git log --grep bash",
        )

    def test_GUARD_CLOSE_AC05_a_release_label_does_not_hide_a_secret_file(self) -> None:
        self.check(
            BLOCKED,
            "gh release create v1 '.env#label'",
            "gh release upload v1 'dist/server.key#my label'",
        )
        self.check(
            "",
            "gh release create v1 'dist/app.zip#App' --notes 'fixes #12'",
            "gh release create v1 --notes '.env#12 is fixed'",
            "gh issue list --search '#12'",
        )

    def test_GUARD_CLOSE_AC05_a_joined_heredoc_redirect_is_read(self) -> None:
        self.check("", f"cat <<'EOF'>/tmp/notes.md{NOTES}", f'cat <<"EOF">/tmp/notes.md{NOTES}')
        self.check(
            BLOCKED,
            f"cat <<EOF>/tmp/notes.md{NOTES}",
            f"cat <<'EOF'>/tmp/cat{NOTES}",
            f"cat <<'EOF'>/tmp/notes.md && sh /tmp/notes.md{NOTES}",
            "cat <<'EOF'>.env\nx\nEOF",
        )

    def test_GUARD_CLOSE_AC05_the_docs_match_the_guard(self) -> None:
        text = " ".join((REPO / "docs/security.md").read_text(encoding="utf-8").split())
        gaps = text.split("Not caught on a proof file:")[1].split("The real control")[0]
        gaps += text.split("## Known gaps")[1].split("### Narrow secret reads")[0]
        for name in (
            r"`curl -o`",
            r"`wget -O`",
            r"`sort -o`",
            r"`busybox chmod`",
            r"`busybox patch`",
            r"`--pathspec-from-file`",
            r"`git apply --directory`",
            r"`patch -d`",
            r"`rename to`",
            r"`copy to`",
            r"`Index:`",
        ):
            self.assertIsNone(re.search(name, gaps), name)
        for name in (
            "`-name`",
            "folder above",
            "`xargs`",
            "archive",
            "glob, a brace list or a variable",
            "`cd` to a folder in a variable",
            "backslash escapes",
            "`tar -cf`",
            "`wget -o`",
            "`curl -D`",
            "`curl -c`",
            "`find -fprint`",
        ):
            self.assertIn(name, gaps)


class OddPathWordsTest(CloseCase):
    """SECRET-GUARD-AC03: a word that is no path never hides the other words."""

    def test_SECRET_GUARD_AC03_a_word_python_cannot_read_skips_no_check(self) -> None:
        for word in ("~a\ud800/c", "a\ud800/c", "~a\0/c", "a\0b"):
            with self.subTest(word=ascii(word)):
                self.assertIn(BLOCKED, self.judge(f"cat {word} .env"))
                self.assertIn(PROOF, self.judge(f"rm {word} {STATE}"))
                self.assertIn(PROOF, self.judge(f"git apply {word} bad.patch"))
                self.assertEqual(self.judge(f"cat {word} src/a.py"), "")


if __name__ == "__main__":
    unittest.main()
