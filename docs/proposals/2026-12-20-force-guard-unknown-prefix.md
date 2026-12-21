# Proposal: refuse `specone ... --force` behind an unknown prefix

Date: 2026-12-20. Source: FIX-BATCH-FOUR review finding F3 (minor, security).

Status: done in v0.30.0 by GUARD-GAPS-AC01 (any prefix, any global flags).

## Problem

FIX-BATCH-FOUR-AC07 refuses `--force` only when `specone` is the command word
after the listed wrappers (`env`, `command`, `exec`, `sudo`, `nohup`, `time`,
`timeout`, `nice`, `xargs`, `uv run`, `uvx`, `pipx run`, `poetry run`) or
`python -m`. A prefix outside that list now lets the move through, where the
old, wider match refused it: `eval specone state set A done --force`,
`stdbuf -oL specone ...`, `flock x specone ...`, `setsid`, `doas`,
`uv --directory x run specone ...`.

## Proposal

When a word whose last path part is `specone` comes before the last
`--force` and the guard cannot name the command word, refuse (fail closed).
`git -C ../specone push --force` and `rm -rf build/specone --force` stay
allowed, because their command word (`git`, `rm`) is known.

## Change needed

A new AC (or an amendment of FIX-BATCH-FOUR-AC07, whose "refuses only when"
wording rules this out today). Owner decision (D0034).
