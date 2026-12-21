# content-budgets

Limits on the size of each load that an agent receives, for every content-type. At the end of a wiring, the module judges each measured load against its limit less a headroom, reports each one over it as a wiring issue, and writes the loads file that its script prints.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `load_limits.always_on_chars` | `8000` |
| `load_limits.description_chars` | `320` |
| `load_limits.body_chars` | `20000` |
| `content_type_limits` | `{}` |
| `headroom_percent` | `10` |
| `exempt_procedures` | `[]` |

<!-- /generated -->

- `load_limits`: the general limit in characters of each part, `always_on_chars`, `description_chars`, and `body_chars`, each a whole number above zero.
- `content_type_limits`: by content-type, the limits that differ from the general ones, an object with any of the same three keys.
- `headroom_percent`: how far below each limit a load is reported, in percent, a whole number of at least 0 and below 100.
- `exempt_procedures`: the names of the procedures whose body is never reported.

`docs/` holds one document per concept.
