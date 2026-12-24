# engine-checks

The module of the content-type `checks`: a check is a script that runs at one time of a session and answers one yes-or-no question about the action at hand. A finding warns the agent, stops the action once or each time, or comes with a correction of the written file. `docs/` holds one document per concept.

## Features

| Feature | What it does |
|---|---|
| `checks` | Reads the checks of every loaded module and runs those of one event of the agent with one command |

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `each` | `{}` |
| `timeout_seconds` | `30` |
| `features.checks` | `true` |

<!-- /generated -->

- `each`: turns single checks on or off by name.
- `timeout_seconds`: the time limit of one run of a check's script, a whole number above zero.

The limit on the message of a check is `checks.message` in the section `limits` of a profile.

## Scripts

| Script | What it does |
|---|---|
| `check <declaration file>` | Runs the checks of one event, with the event's input on standard input, and prints the answer in the agent's form |
