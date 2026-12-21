# maintenance-module

Auditing one module, whichever it is, against the engine, through the procedure `audit-module`: scripted audits, a wired copy of what the module is built on, and readers whose findings a gate proves. The audit changes nothing.

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `area_chars` | `300000` |
| `scripted_audits` | `{}` |
| `test_timeout_seconds` | `120` |
| `tiers.reader` | `"xl"` |
| `tiers.verifier` | `"xl"` |

<!-- /generated -->

- `area_chars`: the most characters of one area of the inventory.
- `scripted_audits`: by audit name, false leaves that audit out of a run that names no audit.
- `test_timeout_seconds`: the time limit of one test file in the audit `tests`.
- `tiers`: the worker tier of the readers (`reader`) and of the second reader (`verifier`).

The items that judge a module are this module's own `audit/items.json`, which judge every module against the engine, then the module's own, then those of each loaded module that handles a content-type whose place the module has a folder for, each source once.

`docs/` holds one document per concept.
