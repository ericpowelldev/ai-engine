# engine-flows

A flow is a way of working, such as preparing a seed swap day, that a session works in. The architect selects it before the session starts, with the option `default_flow`, or in the session.

## Features

| Feature | What it does |
|---|---|
| `flows` | Reads the flows, hands each flow and its skills, writes their documents, shows the flows in the orientation report and in the status line, and keeps the flow of a session |

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `default_flow` | `""` |
| `limits.flows` | `{}` |
| `features.flows` | `true` |

<!-- /generated -->

- `default_flow`: the flow of a session that has selected none, empty for no flow. A name that is no routed flow takes the default, with a wiring issue.
- `limits`: `limits.flows` holds one limit, `description_chars`, the most characters of the description of a flow or of one of its skills. It is a soft cap: what is over it stays in, with a wiring issue. Without a whole number, there is no limit.

`docs/` holds one document per concept.
