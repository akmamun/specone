# Use specone in an existing project

You can add specone to a project at any time. Setup does not change your
source code, and you do not write specs for code that already works.

## Start with your next change

[Install specone](install.md), open the project and ask for a real change:

```text
/specone:spec Users can filter notes by tag
```

The first run sets the project up, then goes on with your request. To set up
without a feature, type `/specone:init`, or run `specone init` in a terminal.
To see first what it would write, run `specone init --dry-run`. The terminal
commands on this page need the [CLI installed](install.md#one-person-uv-or-pipx).

## Check what it found

Setup finds each app, its versions and its test command from your own files.
In a terminal, `specone stack detect` shows the result:

<!-- source: docs/examples/tasks-run.txt -->

```text title="CLI output"
api (api): python backend-api
  runtime: python >=3.12 (pyproject.toml)
  frameworks: fastapi 0.121.0
  1 dependency
  test: python3 -m unittest
web (web): node frontend-web
  runtime: unknown
  package manager: npm
  frameworks: react 19.2.0
  1 dependency
  test: npm test
warning: runtime_missing: no node version found for web; pin it in .nvmrc
```

If the test command is wrong, tell the agent, or set it yourself:

```sh
specone stack detect --app api --test-command "python3 -m pytest" --replace
```

Then confirm the stack with `specone stack detect --write --confirmed`. In your
AI tool, the agent does this for you.

- **Setup missed an app:** name every app yourself, for example
  `specone init --app api=services/api --app web=apps/web`.
- **A folder is not an app,** such as a demo: delete its `[[apps]]` block from
  `.specone/config.toml` and add the folder to `ignore_apps`
  ([settings](guide.md#optional-settings)).
- **One command runs all your checks:** set `check` for the app
  ([how](guide.md#optional-settings)).

## Commit the setup

Setup prints a `git add` line for the files it wrote. Run it and commit. Your
teammates then get the same settings and knowledge. The main files:

| Path | What it is |
|---|---|
| `.specone/config.toml` | Your settings |
| `.specone/knowledge/` | What agents should know about your code ([more](knowledge.md)) |
| `specs/features/` | One folder for each spec |
| `AGENTS.md` | Rules for agents. If you had this file, specone adds one section and keeps your text |

Setup can also add specone entries to `CLAUDE.md`, `.claude/settings.json` and
`.gitattributes`. `specone init --dry-run` lists what it would write.

## Existing code and specs

- **Code without a spec** stays as it is. You get a spec only when you change
  or fix something.
- **specone specs from before setup** have no `state.json`. Run
  `specone approve --baseline` once to record your approval of their ACs.
- **Spec Kit or Superpowers:** keep them. `specone adopt` gives their
  scenarios and tasks AC IDs. `specone validate --require-tests` then shows
  which have no test ([setup](install.md#spec-kit-and-superpowers)).

## Next steps

- [Build a feature](build-a-feature.md)
- [Share the plugin with your team](install.md#share-the-plugin-with-a-team)
- [Check every pull request](review-pull-requests.md)
