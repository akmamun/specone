---
name: approve
description: Approve a spec's acceptance criteria as the owner, under your git name. Only a person can start it.
argument-hint: "[<ID>] [--pr <N>]"
disable-model-invocation: true
allowed-tools: Bash(.specone/bin/specone owner approve *) Bash("${CLAUDE_PLUGIN_ROOT}/cli/bin/specone" owner approve *)
license: MIT
metadata:
  spec: OWNER-COMMANDS
---

# specone approve

The owner's own step. Claude Code ran this command when the skill loaded,
with the owner's words as text on stdin (no shell reads them):

```!
L=.specone/bin/specone; [ -x "$L" ] || L="${CLAUDE_PLUGIN_ROOT}/cli/bin/specone"; "$L" owner approve <<'SPECONE_OWNER_WORDS_END'
$ARGUMENTS
SPECONE_OWNER_WORDS_END
```

Show its output and exit status as they are. Run nothing else. End with
the `Next:` line the output names. It failed: show the error and no other
command.
