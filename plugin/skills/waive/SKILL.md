---
name: waive
description: Waive an open review finding as the owner, with your reason. Only a person can start it.
argument-hint: "<ID> <finding> <reason>"
disable-model-invocation: true
allowed-tools: Bash(.specone/bin/specone owner waive *) Bash("${CLAUDE_PLUGIN_ROOT}/cli/bin/specone" owner waive *)
license: MIT
metadata:
  spec: OWNER-COMMANDS
---

# specone waive

The owner's own step. Claude Code ran this command when the skill loaded,
with the owner's words as text on stdin (no shell reads them):

```!
L=.specone/bin/specone; [ -x "$L" ] || L="${CLAUDE_PLUGIN_ROOT}/cli/bin/specone"; "$L" owner waive <<'SPECONE_OWNER_WORDS_END'
$ARGUMENTS
SPECONE_OWNER_WORDS_END
```

Show its output and exit status as they are. Run nothing else. End with
the `Next:` line the output names. It failed: show the error and no other
command.
