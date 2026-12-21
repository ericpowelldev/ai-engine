# agent-claude

The wiring of the brand of agent that this module is named for: the facts the agent is launched with, the agent's files in the wired folder, its merged settings, and the add-ons that those settings enable. It does nothing until a profile names that brand.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `install_plugins` | `true` |
| `plugin_install_seconds` | `30` |

<!-- /generated -->

- `install_plugins`: whether the wiring installs the add-ons that the written settings enable and the wired folder lacks.
- `plugin_install_seconds`: the time budget, in seconds, of all add-on installs in one wiring.

It also hands a claim, in the form `outside_changes_claim`, for each place where the agent writes files by itself in the wired folder, so that no change there is reported as a change from outside.

`docs/` holds one document per concept.
