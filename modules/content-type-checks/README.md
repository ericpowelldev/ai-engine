# content-type-checks

The module of the content-type `checks`. A check is a Python script that runs at one time of a session, its `when`, such as before the agent writes a file or runs a shell command, and answers one yes-or-no question about the action at hand; a blocking finding stops the action.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `each` | `{}` |
| `timeout_seconds` | `30` |

<!-- /generated -->

- `each`: turns single checks on or off by name, as `docs/which-checks-run.md` says.
- `timeout_seconds`: the time limit of one run of a check's script, a whole number above zero. A value of the wrong form takes its default, with a wiring issue.

`docs/` holds one document per concept.
