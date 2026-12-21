# maintenance-engine

The tools for maintaining the engine as a whole: its audit, which covers the engine outside `modules/` (each stock module is audited by the module audit, which judges a module against the engine), the guide of its standards, the forms of its version, its changelog, the generated tables of options, and the tool that applies an audit's fixes. The owner turns it on in a profile to maintain the engine.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `area_chars` | `300000` |
| `tiers.reader` | `"xl"` |
| `tiers.verifier` | `"xl"` |

<!-- /generated -->

- `area_chars`: the most characters of one area of the audit, which one reader reads in full.
- `tiers`: the worker tier of the readers of the areas (`reader`) and of the second reader who checks their findings (`verifier`).

`docs/` holds one document per concept.
