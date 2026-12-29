# Fix a bug

`/specone:fix` proves the bug with a failing test before it changes any code.
The test stays, so you notice if the bug comes back.

## Fix one bug

Say what happens and what should happen:

```text
/specone:fix A password reset link still works after it was used. It should work once.
```

In Codex, type `$specone-fix <problem>`. In other tools, ask for the skill
`specone-fix`. Then:

1. **The agent finds the spec** that covers the code. If no spec does, it
   creates a small one.
2. **It writes the right behavior as an acceptance criterion** and shows it to
   you.
3. **You approve it** with `/specone:approve`, or `specone approve` in a
   terminal. In Claude Code the work goes on right away. In other tools, send
   `continue`.
4. **The agent writes one test** and runs it. The test must fail, which proves
   the bug.
5. **It fixes the code** until the test passes, then reviews and verifies the
   change.
6. **It asks** before it pushes the branch and opens a pull request.

You do not need a spec before you start. The first run also sets the project
up.

## Write a good bug report

A clear report means fewer questions. Include:

- what you did, with the exact input;
- what happened, and what you expected;
- the error text or log lines, without passwords or personal data.

## When the bug does not show

If the new test passes on the current code, the agent says "Bug not
reproduced" and changes no code. It shows what the test checked and asks for
exact steps. Give the input, the version that ran and the time it happened.

If you cannot answer now, the spec moves to `blocked` and keeps the question.
Continue later with `/specone:spec <ID>`.

## Which spec covers a file

The agent finds this for you. To look yourself, run `specone map <file>`
(or `.specone/bin/specone map <file>` from the project root):

<!-- source: docs/examples/tasks-run.txt -->

```text title="CLI output"
app.py  CSVEXPORT
```

## Fix or new feature?

- The code does not do what it should: `/specone:fix`.
- The code works, but you want something new or different: `/specone:spec`
  ([Build a feature](build-a-feature.md)).
- You want to look for security problems:
  [run the security check](security.md#run-the-security-check).
