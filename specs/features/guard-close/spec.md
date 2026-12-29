---
id: GUARD-CLOSE
title: Close the last open guard findings
status: active
owner: akmamun
app: cli
code: [docs/security.md, plugin/cli/src/specone/guard.py, plugin/cli/src/specone/guard_text.py]
tests: []
depends_on: [HUMAN-ONLY, GUARD-SELF, GUARD-PROSE, GUARD-HINT, GUARD-GAPS-THREE, MINOR-CLEANUP]
last_reviewed: 2026-12-29
---

# Close the last open guard findings

## Purpose

The specone guard is a hook that reads each command an agent wants to run.
It refuses commands that write a spec's approval record or the guard's own
files. Reviews and the v0.34 security audit left a short list of commands it
does not read, such as `stdbuf -oL rm <file>` and `curl -o <file>`. This spec
closes the ones that a small rule can close without getting in the way of
everyday work. It keeps the others as documented known gaps. The guard is a
safety net: a script can always get past it, so the pull request diff of
these files stays the real control.

## Users and scenarios

- An agent tries to replace the launcher with `curl -o`; the guard refuses it.
- An agent downloads a file, unpacks an archive, makes a folder or applies a
  patch to source code; nothing changes for it.
- An agent applies a patch from inside a spec's folder, and the patch changes
  the approval record; the guard refuses it.
- A maintainer reads `docs/security.md` and sees which forms are still not
  caught.

## Requirements

- When a command runs behind `stdbuf`, `ionice` or `busybox`, the system
  shall check the command behind it.
- When a command changes the owner, group, flags or access list of the
  guard's own files, the system shall refuse it like `chmod`.
- When a tool's output option or argument names a guarded file, the system
  shall refuse the command.
- When a rollback takes its paths from a list file, or runs where git matches
  paths case-blind, the system shall refuse it.
- When a patch would change a guarded file from another folder, or names it
  in a header the guard skips today, the system shall refuse it.
- When a shell name follows an option after a wrapper, the system shall read
  it as a shell.
- When a `gh release` command names a secret file with a label, the system
  shall refuse it.

## Acceptance criteria

### GUARD-CLOSE-AC01: More wrappers and mode tools are read

- **Given** the guard and a project with a launcher and a spec's `state.json`
- **When** an agent runs a command behind `stdbuf`, `ionice` or
  `busybox`, or runs `chown`, `chgrp`, `setfacl`, `chflags` or `chattr`
- **Then** a command behind one of the three is checked as the same command
  behind `nice` is today, and an option of the wrapper that the guard does
  not know is read fail closed, as for `nice`. These are refused:
  - `stdbuf -oL rm specs/features/x/state.json`
  - `ionice -c 3 rm specs/features/x/state.json`
  - `busybox chmod 0 .specone/bin/specone`
  - `busybox patch -i bad.patch`, where the patch changes `state.json`
  - `ionice -c 3 specone approve X`, with the human-only reason, as today
- **And** each of the five mode tools is refused where `chmod` is refused
  today (GUARD-SELF-AC01), with the same reason:
  `chown root .specone/bin/specone` and `chattr +i .specone/bin/specone` are
  refused
- **And** these stay allowed: `stdbuf -oL make test | tee out.log`,
  `ionice -c 3 rm -rf build`, `busybox ls .specone/bin`,
  `chown me src/a.py` and `chown -R me:staff .`

### GUARD-CLOSE-AC02: Tools that write by an option or argument are read

- **Given** the guard and a guarded file (Glossary)
- **When** an agent runs one of these commands, also behind a wrapper or
  after a `cd` in the same call
- **Then** the guard refuses it, with the reason that file has today, when a
  path in this table is a guarded file:

  | Command | Paths that count |
  |---|---|
  | `mkdir`, `mktemp` | every argument |
  | `curl` | the value of `--output-dir`; the value of `-o` and `--output`, as given and inside the `--output-dir` folder; with `-O` or `--remote-name`, the last part of each URL, in that folder or else the current one |
  | `wget` | the value of `-O`, `-P` and their long forms; also the last part of each URL, in the `-P` folder or else the current one |
  | `tar` | the value of `-C` and `--directory` |
  | `unzip` | the value of `-d` |
  | `sort` | the value of `-o` and `--output` |
  | `find` | every argument, when one of them is `-delete`, `rm`, `mv`, `cp`, `ln`, `tee`, `sed`, `truncate` or `chmod` |

- **And** an option's value counts as the next word, joined to the option
  (`-ofile`, `--output=file`), or after other short options (`-fsSLo file`);
  curl's `-O` also counts inside a group (`-LO`)
- **And** a folder that only holds a guarded file does not count, except
  `.specone/bin/` itself
- **And** these are refused: `mkdir -p .specone/bin/json`,
  `curl -fsSLo .specone/bin/specone https://example.com/x`,
  `cd .specone/bin && curl -LO https://example.com/json.py`,
  `curl --output-dir specs/features/x -o state.json https://example.com/x`,
  `wget -P .specone/bin https://example.com/x`,
  `tar -xf x.tar -C .specone/bin`, `unzip x.zip -d .specone/bin`,
  `mktemp .specone/bin/x.XXXX`,
  `sort -o specs/features/x/state.json a.json`,
  `find .specone/bin -delete` and, as today,
  `sudo --user curl rm specs/features/x/state.json`
- **And** these stay allowed: `mkdir -p src/new .github/hooks specs/features/y`,
  `curl -fsSL -o out.json https://example.com/state.json`,
  `curl -O https://example.com/state.json` in the project's top folder,
  `wget -P vendor https://example.com/a.tgz`, `tar -xzf a.tgz -C .`,
  `tar -czf b.tgz .specone specs`, `unzip a.zip -d vendor`, `mktemp -d`,
  `sort specs/features/x/state.json`, `find . -name '*.pyc' -delete`,
  `find . -name '*.sh' -exec chmod +x {} +` and
  `find .specone/bin -type f -exec cat {} +`

### GUARD-CLOSE-AC03: Rollbacks from a path list or a case-blind shell are refused

- **Given** the guard and a project with proof files
- **When** an agent runs a rollback from a revision (`git checkout <rev>`, or
  `git restore` with `--source` or `-s`)
- **Then** the guard refuses it with the proof-file reason, without reading
  the list, when it has `--pathspec-from-file`, in full or shortened to
  `--pathspec-f` or longer (fail closed);
  `git checkout HEAD~1 --pathspec-from-file=list.txt` and
  `git restore -s HEAD~1 --pathspec-from-file list.txt` are refused
- **And** when the guard's own environment holds `GIT_ICASE_PATHSPECS`, with
  any value (also empty or `0`), a rollback that names a path is refused as
  if the call had set it (GUARD-HINT-AC03);
  `git checkout HEAD~1 -- docs` is then refused
- **And** `git restore --pathspec-from-file=list.txt`, with no revision, stays
  allowed; so does `git checkout --pathspec-from-file list.txt`
- **And** `git checkout -- docs` and `git checkout main` stay allowed, also
  with the variable set
- **And** with no such variable, `git checkout HEAD~1 -- docs` stays allowed

### GUARD-CLOSE-AC04: Patches are read in the folder where they apply

- **Given** the guard and a patch it can read (GUARD-SELF-AC03)
- **When** an agent runs `patch`, `git apply` or `git am`
- **Then** each file name in the patch, and each patch file the command
  names, is read from the call's folder and also from every folder that the
  same call names before the patch with `cd` or `pushd`, or in the patch
  command with `-d`, `--directory` or git's `-C`. A match in any of them
  refuses the call
- **And** a relative folder is itself read from the call's folder and from the
  folder reached by the `cd` words before it
- **And** any argument of `patch` that is a guarded file refuses the call,
  also as the value of `-o`: `patch specs/features/x/state.json f.patch` is
  refused, whatever the patch says
- **And** these headers count too, with or without double quotes around the
  name: `rename to`, `copy to` and `Index:`; quoted names also count after
  `diff --git`, `---` and `+++`
- **And** these are refused: `git apply --directory=specs f.patch`,
  `git -C specs apply ../f.patch` and `cd specs && patch -p1 < ../f.patch`,
  where the patch names `features/x/state.json`;
  `patch -d specs/features/x -p1 -i st.patch` and
  `cd specs && patch -d features/x -p1 -i st.patch`, where it names
  `state.json`; and `git apply ren.patch`, where the patch has
  `rename to specs/features/x/state.json`
- **And** a call with a patch command where this gives more than 16 different
  folders is refused as too complex (fail closed)
- **And** these stay allowed when the patch changes only `src/a.py`:
  `git apply ok.patch`, `patch src/a.py ok.patch`,
  `patch -d packages/app -p1 < ok.patch`,
  `git apply --directory=packages/app ok.patch` and
  `cd packages/app && git apply ../../ok.patch`; so do
  `git am patches/*.patch` and `git apply "$P"`, which the guard does not read

### GUARD-CLOSE-AC05: Three small readings match the shell, and the docs match the guard

- **Given** the guard and `docs/security.md`
- **When** a Bash call has one of the forms below, or a person reads the page
- **Then** a shell word right after an option word is read as a shell after
  any wrapper, also when the wrapper has no option of its own, as
  MINOR-CLEANUP-AC01 says; `echo 'specone approve X' | sudo foo -x bash` is
  refused with the human-only reason, and
  `echo hello | sudo grep -e bash notes.txt` stays allowed
- **And** in a call with `gh` and, after it, `release`, the part of a word
  before its first `#` also counts as a file name;
  `gh release create v1 '.env#label'` is refused with the secret-file reason,
  and `gh release create v1 'dist/app.zip#App' --notes 'fixes #12'` stays
  allowed; text that GUARD-PROSE-AC04 exempts stays exempt, as in
  `gh release create v1 --notes '.env#12 is fixed'`
- **And** a redirect joined to a heredoc delimiter that ends in a quote reads
  the same as one after a space (GUARD-PROSE-AC05): with the body line "Never
  commit credentials to the repo.", `cat <<'EOF'>/tmp/notes.md` is allowed;
  `cat <<EOF>/tmp/notes.md` and `cat <<'EOF'>/tmp/cat` with that body stay
  refused
- **And** the page no longer lists these as not caught: `curl -o`,
  `wget -O`, `sort -o`, `busybox chmod`, `busybox patch`,
  `--pathspec-from-file`, `git apply --directory`, `patch -d`, `rename to`,
  `copy to` and `Index:`
- **And** the page names these as not caught: `find` that picks a guarded
  file by `-name` or from a folder above it, a file name that `xargs` reads
  from standard input, the content of an archive, a patch file named by a
  glob, a brace list or a variable, a patch after a `cd` to a folder in a
  variable, a quoted patch name with backslash escapes, and the other write
  options `tar -cf`, `wget -o`, `curl -D`, `curl -c` and `find -fprint`

## Constraints and non-goals

- Every rule but one only adds refusals. The exception is the joined heredoc
  redirect of AC05, which removes a false refusal.
- A new tool name never hides a tool that the guard reads today (the `sudo
  --user curl rm` example of AC02).
- The rules reuse the guard's wrapper tables, its target check and its
  `chmod` mark. The code grows by less than 5 KB (a trial needed about 3 KB).
  A review fix that would need more is raised with the owner first.
- `ionice` and `busybox` also join the list of programs that make a call's
  copies unclear (GUARD-SELF-AC01), next to `stdbuf`.
- The `[secrets]` check of `.specone/config.toml` (SECRET-LIST-AC06) does not
  read AC02's forms, as for `touch`.
- A PowerShell call that runs one of these programs is read by the same
  tables. Its own cmdlets do not change.
- The guard decides in one bounded pass (GUARD-SHELL). A growth test
  (`plugin/cli/tests/speed.py`) covers a long call with many `cd` words and a
  1 MB patch.
- Harmless calls that are now refused, on purpose:
  - `stdbuf -oL cp a.json .` and `ionice -c 3 cp a.json .` in the project's
    top folder, as `nice cp a.json .` is today; run the copy on its own
  - `mkdir -p .specone/bin`, and `tar -cf - -C .specone/bin .`, which only
    reads
  - `find .specone/bin -exec` with `sed` or `cp`, also when it only reads
  - `cd specs && find . -name '*.json' -delete`, which would also delete the
    proof files
  - a rollback of any path from a list file, or with `GIT_ICASE_PATHSPECS` in
    the environment; the owner runs it in a terminal
- Known gaps that stay, with the reason:
  - `find . -name <name> -delete` and `find <folder above> -exec`: a rule on
    the name would refuse ordinary clean-up.
  - `xargs` with names from standard input: any program can make that list.
  - An archive that holds a guarded path, unpacked in the project's top
    folder: the guard does not open archives.
  - A patch file named by a glob, a brace list or a variable: refusing it
    would stop `git am patches/*.patch` and ordinary loops.
  - `chmod` and the five mode tools on a folder above the guard's files, and
    on a shared hook file (GUARD-SELF review F28).
  - Other writers on a guarded file, such as `unlink`, `shred`, `yq -i`,
    `sponge` and any script, and other write options of AC02's tools:
    `tar -cf`, `wget -o`, `curl -D`, `curl -c` and `find -fprint`.
- Amends these approved ACs, with no AC text change (D0034):
  - HUMAN-ONLY-AC06: "or a Bash call writes one (a redirect target ...)": the
    write forms also include AC02's.
  - GUARD-GAPS-THREE-AC02: "or the assignment `GIT_ICASE_PATHSPECS=<any
    value>` before `git`": the variable in the guard's environment also
    counts, and so does `--pathspec-from-file` (AC03). Its constraint that
    `--pathspec-from-file` is not in scope no longer holds.
  - GUARD-HINT-AC03: "with no `PATHSPECS` before a rollback that is not in a
    nested string, the rollback is checked as today": it is refused when the
    guard's environment holds the variable (AC03). Its constraint that a
    variable "already in the environment, or set by an earlier tool call, is
    not seen" now holds only when the variable does not reach the guard's own
    environment.
  - GUARD-SELF-AC01: "and also `chmod` (new, for these files only)": also the
    five mode tools (AC01) and AC02's forms. The folder clauses do not apply
    to AC02's forms, except on `.specone/bin/` itself.
  - GUARD-SELF-AC02: "any shell or PowerShell write to the file": also AC02's
    forms, without the folder clauses.
  - GUARD-SELF-AC03: the headers and folders of AC04, and the path list of
    AC03, also count.

  The first three have their History line now. GUARD-SELF is still being
  finished on another branch, so the build adds its History line first.
- MINOR-CLEANUP-AC01 is not amended. Its text is right and the code was
  wrong.
- No new dependency.

## Glossary

- **Fail closed:** when the guard cannot be sure, it refuses.
- **Guarded file:** a proof file (`state.json`, `review.sarif` of a spec, or
  `.specone/audit-waivers.toml`), the launcher, any path in `.specone/bin/`,
  that folder itself, `.github/hooks/specone.json`, or a shared hook file
  (`.codex/hooks.json`, `.gemini/settings.json`) that holds the specone hook.
- **Launcher:** `.specone/bin/specone`, the small script that starts the
  specone CLI.
- **Mode tool:** a program that changes who may read or write a file, or its
  flags, such as `chmod`.
- **Rollback:** a git command that brings a file back from an older revision.
- **Wrapper:** a program that runs the command after it, such as `sudo` or
  `nice`.

## Open questions

## Spec review

- 2026-12-29: 13 findings applied (4 major): `curl --output-dir` with `-o`,
  git's `-C`, the operands of `patch` and how folders combine are covered;
  the docs entries to remove are named; more allowed examples were added.

## History

- 2026-12-29: Created, from the open guard findings of v0.34: GUARD-PROSE
  F20, GUARD-GAPS-THREE F7, MINOR-CLEANUP F5, audit N-5, N-6 and N-9, and the
  known gaps of `docs/security.md`.
- 2026-12-29: First review, two readings of the code (no AC changed): AC02's
  "every argument" of `find` leaves out a pattern that `find` negates (`-not
  -path '*/.*/*'`), because it names what stays; and a release label is also
  read when `gh` or `release` is part of a longer word (fail closed).
- 2026-12-29: Done (full lane); change note changes/2026-12-29-guard-close.md.
