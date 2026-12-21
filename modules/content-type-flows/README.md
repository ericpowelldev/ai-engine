# content-type-flows

The module of the content-type `flows`: a flow is a way of working, such as preparing a seed swap day, that a session works in, selected before the session starts by the option `default_flow` or in the session by the architect. A wiring turns each flow into a procedure, its guides into procedures or pieces of content loaded on demand, and the flows into two parts of the orientation report and a part of the status line, for every brand.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `default_flow` | `""` |
| `limits` | `{}` |

<!-- /generated -->

- `default_flow`: the flow that a session works in when it has selected none, empty for no flow; a name that is no routed flow takes the default, with a wiring issue.
- `limits`: the limit `description_chars`, the most characters the description of a README or a guide may have; a README over it leaves the flow out, a guide over it is left out, and without a whole number there is no limit.

`docs/` holds one document per concept.
