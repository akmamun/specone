# Project knowledge

Knowledge is what specone tells agents about your code: your versions, your
rules and how you do things. With it, an agent can use your helpers and your
real library versions instead of guessing.

If your terminal does not find `specone`, use `.specone/bin/specone` from the
project root (Windows `.specone\bin\specone.cmd`). Setup creates it.

## Where it lives

Everything is in `.specone/knowledge/`, as Markdown files that you commit.

| Folder | What is in it |
|---|---|
| `common/` | Rules for every app: conventions, security, dependency policy, review checklist, lessons and patterns |
| `apps/<app>/` | Facts about one app: stack, architecture, domain, integrations, product, workflow and lessons |
| `apps/<app>/patterns/` | "How we do X here", one file for each spec that added a pattern |

The CLI writes `stack.md` from your manifests and lockfiles, not the AI. Each
value names its source:

```text
| python | >=3.11 | pyproject.toml:4 |
```

## Fill it the first time

The first `/specone:spec` or `/specone:fix` drafts the app files from your
code. A question the code could not answer stays as a `TODO` line. Answer it in
the file, or type `/specone:init` to go through the files and approve, edit or
reject each draft.

## Add your own rules

Edit the files in `common/` like any other file. specone adds a missing file
but never overwrites yours. Write one rule per line, so it can be checked, and
end it with a source and a date:

```text
- Prices are whole cents, never floats. <!-- source: src/money.py:12, updated: 2026-12-29 -->
```

Never put passwords, customer data or internal host names here.

## How it stays up to date

- **After each spec,** the agent adds new facts and patterns for the app. For
  `common/`, it only proposes a change, which you copy by hand.
- **When a version changes,** the agent updates `stack.md` at the end of the
  spec. To do it yourself, run `specone stack detect --write`.
- **When a cited file or line is gone,** `specone validate` reports
  `knowledge_source_missing` with the place to correct.

## One solution for one problem

A pattern names one example in your code and the helper to reuse:

```text
## Read a setting

- Use: `src/settings.py:10`
- Helper: `setting()` in `src/settings.py`
- Paths: `src/**`
```

An agent gets the patterns whose paths match the files it works on. The review
reports a duplicated helper or a second way to do a known thing. Why each spec
has its own pattern file: [the guide](guide.md#rules-that-keep-agents-honest).

## Large projects

- **Knowledge for each module:** run `specone init --knowledge apps`. It adds
  one file for each module it finds in an app.
- **Size limits:** each file has a limit of about 1,500 tokens, because agents
  read it often. Change `file_token_budget` in
  [the settings](guide.md#optional-settings).
