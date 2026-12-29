# 0062: The Node seeds name their test files with two globs

- Status: accepted
- Date: 2026-12-28 (reason and quotes corrected 2026-12-29)
- Decided by: product owner (DEV-PORTABLE-AC02)

## Context

D0044 item 2 kept `node --test src/todos/` in the Node test seeds. Whether
Node accepts a folder there depends on its version: Node 24 does not
(D0044), Node 26.15.1 does (checked 2026-12-29). PR #165 reported that
Node 26.4 refuses it with `Cannot find module`; we could not reproduce that
on 26.15.1 and did not try 26.4. A command that names the files does not
depend on this.

The form of the globs matters too. With no matching file, Node runs no test
and exits 0, so a red run looks green. One glob such as
`src/todos/*_test.js` skips `*.test.js` files. Single quotes fail the same
way on Windows: npm uses `cmd.exe` there, which keeps them as part of the
pattern.

## Decision

The Node seeds and the eval scenarios that name the seed test command use
`node --test "src/todos/**/*.test.js" "src/todos/**/*_test.js"`. Node
expands the globs itself, and both `sh` and `cmd.exe` remove double quotes.
So the command runs every test file of either naming style under
`src/todos/`, and no other, on Node 22 and newer. Plain `node --test` was
rejected: on Node 26 its default patterns also run TypeScript tests, such as
the node-npm-next seed's `src/lib/price.test.ts`, which fails. This
supersedes D0044 item 2; D0044 item 1 (Node 26 in CI) stays.

## Consequences

- A seed test file can use either naming style; a failing test in either
  fails the run.
- D0044's consequence "older Node fails them" no longer holds for Node 22
  and newer.
