# maintenance

Auditing a module or the engine with scripted audits, readers, and a gate that proves the reading, and the tools for maintaining the engine.

| Feature | What it does |
|---|---|
| `audits` | The scripted audits and the scripts of a run, which both features below need |
| `module_audit` | The skill `audit-module`, which audits one module, and the checks `fast-audits` and `names-in-step` |
| `engine_audit` | The skills `audit-engine` and `engine-standards`, and the scripts for the engine's version forms, its changelog, the tables of options, and the fixes of an audit. Off unless the architect turns it on to maintain the engine |

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `area_chars` | `300000` |
| `scripted_audits` | `{}` |
| `test_timeout_seconds` | `120` |
| `tiers.reader` | `"xl"` |
| `tiers.verifier` | `"xl"` |
| `features.audits` | `true` |
| `features.module_audit` | `true` |
| `features.engine_audit` | `false` |

<!-- /generated -->

- `area_chars`: the most characters of one area, which one reader reads in full.
- `scripted_audits`: by audit name, false leaves that audit out of a run that names no audit.
- `test_timeout_seconds`: the time limit of one test file in the audit `tests`.
- `tiers`: the worker tier of the readers (`reader`) and of the second reader (`verifier`).

Both checks start off, and the option `each` of the module that handles checks turns each on by its name.

## Scripts

`docs/scripts.md` lists the scripts of both features, with their arguments.

`docs/` holds one document per concept.
