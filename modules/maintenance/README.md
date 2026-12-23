# engine-maintenance

Auditing a module or the engine with scripted audits, readers, and a gate that proves the reading, and the tools for maintaining the engine.

| Feature | What it does |
|---|---|
| `audits` | The scripted audits and the scripts of a run, which both features below need |
| `module_audit` | The skill `audit-module`, which audits one module and then drafts a cut for each of its pieces over a cap, and the checks `fast-audits` and `names-in-step` |
| `engine_audit` | The skills `audit-engine` and `engine-standards`, and the scripts for the engine's version forms, its changelog, the tables of options, and the fixes of an audit. The architect turns it on to maintain the engine |

## Options

<!-- generated: options -->

| Option | Default |
|---|---|
| `audits.kept_runs` | `5` |
| `audits.pack_chars` | `48000` |
| `audits.scripted_audits` | `{}` |
| `audits.test_timeout_seconds` | `120` |
| `audits.tiers.reader` | `"md"` |
| `audits.tiers.verifier` | `"xl"` |
| `features.audits` | `true` |
| `features.module_audit` | `true` |
| `features.engine_audit` | `false` |

<!-- /generated -->

- `audits.kept_runs`: how many finished runs of each audited module, and of the engine, stay on the disk with their reports.
- `audits.pack_chars`: about how many characters one pack of evidence has, which one reader reads in full. A piece of evidence is never split, so a larger one makes a larger pack.
- `audits.scripted_audits`: by audit name, false leaves that audit out of a run that names no audit.
- `audits.test_timeout_seconds`: the time limit of one test file in the audit `tests`.
- `audits.tiers`: the worker tier of the readers (`reader`) and of the second reader (`verifier`).

Both checks start off, and the option `each` of the module that handles checks turns each on by its name.

## Scripts

`docs/scripts.md` lists the scripts of both features, with their arguments.

`docs/` holds one document per concept. `docs/register.md` says what checks each principle and how to add a check, `docs/packs.md` what the readers of an audit are given, and `docs/gate.md` how their reading is proven.
