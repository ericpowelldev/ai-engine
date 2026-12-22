# engine-maintenance

Auditing a module or the engine with scripted audits, readers, and a gate that proves the reading, and the tools for maintaining the engine.

| Feature | What it does |
|---|---|
| `audits` | The scripted audits and the scripts of a run, which both features below need |
| `module_audit` | The skill `audit-module`, which audits one module and then drafts a cut for each of its pieces over a cap, and the checks `fast-audits` and `names-in-step` |
| `engine_audit` | The skills `audit-engine` and `engine-standards`, and the scripts for the engine's version forms, its changelog, the tables of options, and the fixes of an audit. Off unless the architect turns it on to maintain the engine |

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `audits.area_chars` | `300000` |
| `audits.scripted_audits` | `{}` |
| `audits.test_timeout_seconds` | `120` |
| `audits.tiers.reader` | `"xl"` |
| `audits.tiers.verifier` | `"xl"` |
| `features.audits` | `true` |
| `features.module_audit` | `true` |
| `features.engine_audit` | `false` |

<!-- /generated -->

- `audits.area_chars`: the most characters of one area, which one reader reads in full.
- `audits.scripted_audits`: by audit name, false leaves that audit out of a run that names no audit.
- `audits.test_timeout_seconds`: the time limit of one test file in the audit `tests`.
- `audits.tiers`: the worker tier of the readers (`reader`) and of the second reader (`verifier`).

Both checks start off, and the option `each` of the module that handles checks turns each on by its name.

## Scripts

`docs/scripts.md` lists the scripts of both features, with their arguments.

`docs/` holds one document per concept.
