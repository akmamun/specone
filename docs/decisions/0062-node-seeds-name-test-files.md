# 0062: The Node seeds name their test files with two globs

- Status: accepted
- Date: 2026-12-28
- Decided by: product owner (approved DEV-PORTABLE-AC02, amended
  2026-12-28)

## Context

D0044 item 2 kept `node --test src/todos/` in the Node test seeds,
because Node 26 accepted a folder there. Node 26.4 no longer does: it
reads the folder as a module and fails with `Cannot find module`. So the
seed tests fail on a developer's machine with the newest Node 26, and
they will fail in CI once `setup-node` resolves `26` to 26.4. One glob such
as `src/todos/*_test.js` is no fix: it skips `*.test.js` files, and with
no match Node runs no test and exits 0, so a red run passes.

## Decision

The Node seeds and the eval scenarios that name the seed test command use
`node --test 'src/todos/**/*.test.js' 'src/todos/**/*_test.js'`. Node
expands the quoted globs itself, so the command runs every test file of
either naming style under `src/todos/`, and no other, on Node 22 to 26.4.
Plain `node --test` was rejected: on Node 26 its default patterns also run
TypeScript tests, such as the node-npm-next seed's `src/lib/price.test.ts`,
which fails. This supersedes D0044 item 2; D0044 item 1 (Node 26 in CI)
stays.

## Consequences

- A seed test file can use either naming style; a failing test in either
  fails the run.
- D0044's consequence "older Node fails them" no longer holds for
  Node 22 to 25.
