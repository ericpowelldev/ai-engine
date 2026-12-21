# content-type-activities

The content-type `activities`: one JSON document per activity, a kind of work with the rules and gotchas that hold while the agent does it. A wiring hands each activity as a piece of content loaded on demand, or as always-on text, for every brand.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `limits` | `{}` |
| `place` | `20` |

<!-- /generated -->

- `limits`: the size limits that the validator applies, in the groups `activity`, `rule`, and `gotcha`. An entry over a limit is a wiring issue and is left out. A `load_when` over its limit is a wiring issue, and the activity stays.
- `place`: the place of the always-on activities in the always-on text, a lower place first. A value that is no whole number takes its default, with a wiring issue.

`docs/` holds one document per concept.
