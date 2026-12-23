# engine-statusline

The status line of a session: a row of groups, its own and those that loaded modules hand as parts for the status line, the context and the rate limits in use among them. `docs/groups.md` gives the groups and their order. It works with every other module left out.

## Features

| Feature | What it does |
|---|---|
| `line` | The status line with its built-in and handed groups |
| `limits` | Hands the group `limits`, the context and the rate limits in use, to any status line |

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `line.groups` | `[]` |
| `features.line` | `true` |
| `features.limits` | `true` |

<!-- /generated -->

- `line.groups`: the names of the groups that show, in the order of the groups. An empty list shows every group, and a name that is no group is a wiring issue.

`docs/` holds one document per concept.
