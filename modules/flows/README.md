# engine-flows

A flow is a way of working, such as preparing a seed swap day, that a session works in. The architect selects it before the session starts, with the option `starting_flow`, or in the session.

Working in no special flow is the default flow, named `default`, which is selected like any flow.

## Features

| Feature | What it does |
|---|---|
| `flows` | Reads the flows, hands each flow and its skills, writes their documents, shows the flows in the orientation report and in the status line, and keeps the flow of a session |

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `starting_flow` | `"default"` |
| `features.flows` | `true` |

<!-- /generated -->

- `starting_flow`: the flow that a session starts in when it has selected none, by its name. A name that no flow has is a wiring issue.

The module's limits are the group `flows` of the profile's section `limits` (the engine's `docs/load-order-and-settings.md`, section *Limits*).

- `flows.main`: a flow's own text, in the skill `flow-<flow>`. `flows.main_amended`: that text with its amendments.
- `flows.step`: the text of one skill of a flow. `flows.step_amended`: that text with its amendments.
- `flows.start`: a flow's `start.md`, with its amendments.
- `flows.end`: a flow's `end.md`, with its amendments.

Every other background document falls under `general.body`.

`docs/` holds one document per concept.
