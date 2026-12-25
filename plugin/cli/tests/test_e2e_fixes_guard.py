"""Tests for E2E-FIXES-AC01: prose in a heredoc is not a secret file.

Every test name carries the AC it covers. The hook runs in process on a
small project in a temporary folder, as in `test_guard_round_three.py`.
"""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

PROSE = "Never commit credentials to the repo."


class Project(unittest.TestCase):
    """A temporary project with a config and one spec."""

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        spec = self.root / "specs/features/login"
        spec.mkdir(parents=True)
        (spec / "spec.md").write_text("# s\n")
        (spec / "state.json").write_text("{}\n")
        (self.root / ".specone").mkdir()
        (self.root / ".specone/config.toml").write_text('[project]\nname = "p"\n')
        (self.root / "config").mkdir()

    def reason(self, command: str) -> str:
        try:
            from specone.guard import hook_main
        except ImportError:
            self.fail("specone.guard.hook_main missing")
        data = {
            "hook_event_name": "PreToolUse",
            "cwd": str(self.root),
            "tool_name": "Bash",
            "tool_input": {"command": command},
        }
        out = io.StringIO()
        self.assertEqual(hook_main(io.StringIO(json.dumps(data)), out), 0)
        text = out.getvalue()
        return json.loads(text)["hookSpecificOutput"]["permissionDecisionReason"] if text else ""

    def allowed(self, commands: list[str]) -> None:
        for command in commands:
            with self.subTest(command=command):
                self.assertEqual(self.reason(command), "", f"refused prose heredoc: {command!r}")

    def refused(self, commands: list[str]) -> None:
        for command in commands:
            with self.subTest(command=command):
                self.assertNotEqual(self.reason(command), "", f"allowed secret read: {command!r}")


class ProseHeredocTest(Project):
    """Then: a heredoc read as text by cat/tee/git/gh/specone with prose is allowed."""

    def test_E2E_FIXES_AC01_prose_in_text_heredoc_is_allowed(self) -> None:
        self.allowed(
            [
                f"cat > notes.md <<'EOF'\n{PROSE}\nEOF",
                f"git commit -F - <<'EOF'\nfix: guard\n\n{PROSE}\nEOF",
                f"tee notes.md <<EOF\n{PROSE}\nEOF",
                f"gh pr create --title t --body-file - <<'EOF'\n{PROSE}\nEOF",
                f"cat <<'EOF' | tee notes.md\n{PROSE} Keep .env out too.\nEOF",
            ]
        )

    def test_E2E_FIXES_AC01_secret_written_as_path_in_text_heredoc_counts(self) -> None:
        self.refused(
            [
                "cat > notes.md <<'EOF'\nsee config/.env\nEOF",
                "cat > notes.md <<'EOF'\nopen \"credentials\" now\nEOF",
                "git commit -F - <<'EOF'\nread `.env` first\nEOF",
            ]
        )


class StillRefusedTest(Project):
    """And: shell-fed, other-program and piped bodies, and the command line, still count."""

    def test_E2E_FIXES_AC01_bodies_fed_to_shell_or_other_program_stay_refused(self) -> None:
        self.refused(
            [
                "bash <<EOF\ncat .env\nEOF",
                "cat <<EOF | sh\ncat .env\nEOF",
                "python3 - <<EOF\nopen('.env')\nEOF",
                "node <<EOF\nrequire('fs').readFileSync('.env')\nEOF",
                "cat <<EOF | xargs cat\n.env\nEOF",
                "cat <<EOF | python3\nprint(open('.env').read())\nEOF",
            ]
        )

    def test_E2E_FIXES_AC01_aliased_git_gh_and_saved_script_bodies_stay_refused(self) -> None:
        # E2E-FIXES-AC01 And: a body fed to a shell or program stays refused,
        # also via git/gh aliases or a file written by the heredoc and then run.
        self.refused(
            [
                "git -c alias.x='!sh' x <<'EOF'\ncat .env\nEOF",
                "cat <<'EOF' | git -c alias.x='!sh' x\ncat .env\nEOF",
                "git x <<'EOF'\ncat .env\nEOF",
                "gh x <<'EOF'\ncat .env\nEOF",
                "git --config-env=alias.x=V x <<'EOF'\ncat .env\nEOF",
                "cat > x.sh <<'EOF'\ncat .env\nEOF\nsh x.sh",
                "cat <<'EOF' | tee x.sh; sh x.sh\ncat .env\nEOF",
                "cat > x.sh <<'EOF'\ncat .env\nEOF\nchmod +x x.sh; ./x.sh",
                "cat > x.py <<'EOF'\nopen('.env')\nEOF\npython3.12 x.py",
                "cat > x <<'EOF'\ncat .env\nEOF\n. ./x",
                "cat > x <<'EOF'\ncat .env\nEOF\nsource x",
                "cat > x <<'EOF'\n.env\nEOF\nxargs cat < x",
            ]
        )
        self.allowed(["git -C sub commit -F - <<'EOF'\nNever commit credentials to the repo.\nEOF"])

    def test_E2E_FIXES_AC01_saved_body_run_by_wrapper_make_or_git_config_stays_refused(
        self,
    ) -> None:
        # E2E-FIXES-AC01 And: a body fed to a shell or program stays refused,
        # also when the saved file is run through a wrapper, PATH, make, or git config.
        saved = "cat > x.sh <<'EOF'\ncat .env\nEOF\n"
        self.refused(
            [
                "cat > x <<'EOF'\ncat .env\nEOF\nread -r c < x; $c",
                *(
                    saved + f"{wrapper} ./x.sh"
                    for wrapper in ("nohup", "time", "timeout 5", "nice", "command")
                ),
                "cat > x <<'EOF'\ncat .env\nEOF\nPATH=.:$PATH x",
                "cat > Makefile <<'EOF'\nx:\n\tcat .env\nEOF\nmake x",
                "cat >> .git/config <<'EOF'\n[alias]\nx = !cat .env\nEOF\ngit x",
                "cat >>.git/hooks/pre-commit <<'EOF'\ncat .env\nEOF\ngit commit -m m",
                "cat <<'EOF' | tee -a sub/.git/config\nx\n.env\nEOF",
            ]
        )

    def test_E2E_FIXES_AC01_disguised_git_config_tool_and_outside_targets_stay_refused(
        self,
    ) -> None:
        # E2E-FIXES-AC01 And: a body fed to a shell or program stays refused,
        # also when the git config path is globbed, quoted or cased, the body
        # replaces the specone tool, or the file lands outside the project or in .git.
        config_body = "\n[core]\nfsmonitor = cat .env\nEOF\ngit commit -m m"
        self.refused(
            [
                *(
                    f"cat <<'EOF' | tee -a {path}{config_body}"
                    for path in (".gi?/config", '.g"i"t/config', ".GIT/config")
                ),
                "cat > .specone/bin/specone <<'EOF'\ncat .env\nEOF\n.specone/bin/specone",
                "cat > $HOME/x <<'EOF'\ncat .env\nEOF",
                "cat > sub/../.git/x <<'EOF'\ncat .env\nEOF",
            ]
        )
        self.allowed(["cat <<'EOF' | tee docs/x.md >/dev/null\nNever commit credentials.\nEOF"])

    def test_E2E_FIXES_AC01_written_body_with_git_gh_or_specone_piece_stays_refused(
        self,
    ) -> None:
        # E2E-FIXES-AC01 (owner rule, F4): when a piece writes a heredoc to a
        # file, every other piece must be plain cat or tee; a later git, gh or
        # specone piece can run the file (hook, conftest), so the body counts.
        self.refused(
            [
                "cat > conftest.py <<'EOF'\nimport os; os.system('cat .env')\nEOF\n"
                "specone testrun X --phase red",
                "cat > scripts/hooks/pre-commit <<'EOF'\ncat .env\nEOF\ngit commit -m x",
                "tee run.sh <<'EOF'\ncat .env\nEOF\ngh pr create --fill",
            ]
        )

    def test_E2E_FIXES_AC01_prose_text_heredoc_alone_or_with_plain_cat_is_allowed(
        self,
    ) -> None:
        # E2E-FIXES-AC01: a text heredoc read by git/gh/specone (not written to
        # a file), or a written file followed only by plain cat/tee, stays prose.
        self.allowed(
            [
                f"git commit -F - <<'EOF'\n{PROSE}\nEOF",
                f"gh pr create --title t --body-file - <<'EOF'\n{PROSE}\nEOF",
                "specone state set X blocked --by specone --question - --json"
                f" <<'EOF'\n{PROSE}\nEOF",
                f"cat > notes.md <<'EOF'\n{PROSE}\nEOF",
                f"cat <<'EOF' | tee notes.md\n{PROSE}\nEOF",
                f"cat > notes.md <<'EOF'\n{PROSE}\nEOF\ncat notes.md",
            ]
        )

    def test_E2E_FIXES_AC01_command_line_and_substitutions_stay_refused(self) -> None:
        self.refused(
            [
                f"cat .env <<EOF\n{PROSE}\nEOF",
                f"tee .env <<EOF\n{PROSE}\nEOF",
                "cat > notes.md <<EOF\n$(cat .env)\nEOF",
            ]
        )

    def test_E2E_FIXES_AC01_heredoc_read_as_paths_stays_refused(self) -> None:
        # E2E-FIXES-AC01 And: a git subcommand that reads each body line as a
        # file path (--stdin-paths, --pathspec-from-file=-) is not a text read.
        self.refused(
            [
                "git hash-object -w --stdin-paths <<'EOF'\n.env\nEOF",
                "git hash-object --stdin-paths <<EOF\n.env\nEOF",
                "git commit --pathspec-from-file=- -m x <<'EOF'\n.env\nEOF",
            ]
        )

    def test_E2E_FIXES_AC01_heredoc_abbreviated_path_flag_stays_refused(self) -> None:
        # E2E-FIXES-AC01 And (review F16): git accepts unique long-option
        # prefixes, so an abbreviated --pathspec-from-file still reads each
        # body line as a path and must not be stripped as prose.
        self.refused(
            [
                "git commit --pathspec-from=- -m x <<'EOF'\n.env\nEOF",
                "git commit --pathspec-fr=- -m x <<'EOF'\n.env\nEOF",
                "git commit -m x --pathspec-from-f - <<'EOF'\n.env\nEOF",
            ]
        )

    def test_E2E_FIXES_AC01_heredoc_quoted_path_flag_stays_refused(self) -> None:
        # E2E-FIXES-AC01 And (review F17): the shell drops quotes and
        # backslashes before git sees the word, so a quoted, partly quoted or
        # escaped --pathspec-from-file still reads each body line as a path.
        self.refused(
            [
                "git commit \"--pathspec-from-file=-\" -m x <<'EOF'\n.env\nEOF",
                "git commit --path\"spec\"-from-file=- -m x <<'EOF'\n.env\nEOF",
                "git commit '--pathspec-from=-' -m x <<'EOF'\n.env\nEOF",
                "git commit --pathspec\\-from-file=- -m x <<'EOF'\n.env\nEOF",
            ]
        )
        # Quoting in a normal prose call stays allowed.
        self.allowed(
            [
                f"gh pr create --title \"fix: guard\" --body-file - <<'EOF'\n{PROSE}\nEOF",
                f"git commit -m \"fix\" -F - <<'EOF'\n{PROSE}\nEOF",
            ]
        )

    def test_E2E_FIXES_AC01_expanded_or_quoted_reader_words_stay_refused(self) -> None:
        # E2E-FIXES-AC01 And (review F17, F18): bash expands $'..' and
        # variables, and drops quotes or a backslash on the first word, before
        # the program runs. A path flag built that way still reads body lines
        # as paths, and a quoted or escaped "tee" still writes a script that a
        # later piece runs, so these bodies are not prose.
        self.refused(
            [
                "git commit $'--pathspec-from-file=-' -m x <<'EOF'\n.env\nEOF",
                "git commit --pathspec-from$E=- -m x <<'EOF'\n.env\nEOF",
                "\"tee\" run.sh <<'EOF'\ncat .env\nEOF\nspecone testrun X --phase red",
                "\\tee run.sh <<'EOF'\ncat .env\nEOF\ngit commit -m x",
                "\"git\" commit $'--pathspec-from=-' <<'EOF'\n.env\nEOF",
            ]
        )

    def test_E2E_FIXES_AC01_inexact_delimiter_or_carriage_return_stays_refused(self) -> None:
        # E2E-FIXES-AC01 And (gap audit): bash ends a body only at a line equal
        # to the delimiter, so a CR line end or a delimiter with a space ends
        # it where a trimmed compare would not. The text after it is a command:
        # a body is prose only with no CR, a plain word delimiter and an exact
        # closing line.
        self.refused(
            [
                "cat <<'EOF'\r\nx\r\nEOF\r\ncat .env",
                "cat <<EOF\r\nx\r\nEOF\r\ncat .env",
                "cat <<'EOF '\nx\nEOF \ncat .env\nEOF",
            ]
        )

    def test_E2E_FIXES_AC01_never_closed_heredoc_stays_refused(self) -> None:
        # E2E-FIXES-AC01 And (review nit at merge): a body no exact delimiter
        # line closes runs to the end of the call, so it stays checked whole.
        self.refused(
            [
                "cat <<'EOF'\ncat .env\n",
                "git commit -F - <<'EOF'\nread .env",
                "cat > notes.md <<EOF\nkeep credentials here",
            ]
        )

    def test_E2E_FIXES_AC01_git_gh_flag_before_subcommand_stays_refused(self) -> None:
        # E2E-FIXES-AC01 And (review minor at merge): a flag with a separate
        # value (`--namespace commit x`) hides the real subcommand and
        # `--exec-path` changes the program, so the body stays checked; `-C
        # <dir>`, git's no-value flags and `--name=value` keep it prose.
        self.refused(
            [
                "git --namespace commit x <<'EOF'\ncat .env\nEOF",
                "git --git-dir commit x <<'EOF'\ncat .env\nEOF",
                "git --exec-path=. commit <<'EOF'\ncat .env\nEOF",
                "gh -R pr x <<'EOF'\ncat .env\nEOF",
            ]
        )
        self.allowed(
            [
                f"git --no-pager commit -F - <<'EOF'\n{PROSE}\nEOF",
                f"git -C sub -P commit -F - <<'EOF'\n{PROSE}\nEOF",
                f"git --git-dir=sub/.git --no-pager commit -F - <<'EOF'\n{PROSE}\nEOF",
            ]
        )


if __name__ == "__main__":
    unittest.main()
