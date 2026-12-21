# maintenance-engine

Maintaining the engine as a whole: its audit, its standards, how its tests run, the forms of its version, its changelog, the generated tables of options, and the tool that applies the fixes an audit finds. It is for the owner of the engine, or of a copy of it.

- `module.json` declares the module, its options, and its scripts.
- `procedures/` holds the module's procedures.
- `audit/` holds the audit items that judge the engine, which the audit's readers answer.
- `utils/` holds the code of the module's scripts, one folder per topic.
- `wiring/` holds a README for each brand. The module itself needs no wiring.
- `wiring/<brand>/` holds the wiring of the module for that brand.
- `docs/` explains the forms recorded with a version, the generated table of options, and the fixes of an audit, one document per topic.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

The defaults are in `module.json`.

| Option | What it sets |
|---|---|
| `area_chars` | The most characters of one area of the audit, which one reader reads in full. A whole number above zero |
| `test_timeout_seconds` | The time limit of one test file's run. A whole number above zero |
| `tiers` | `reader` and `verifier`: the worker tier of the readers of the areas and of the second reader who checks their findings, each the name of a worker tier |

## Scripts

Each starts through the engine's entry script, as `run.sh run <entry name> <script> [arguments...]`. A script that works on the engine takes `--root <engine folder>`, else the engine's root of the session.

| Script | What it does |
|---|---|
| `audits` | Runs the scripted audits of the engine and prints one line per finding |
| `settings` | Prints the settings in effect of the script's own entry in the session's profile, and reports each one that is not usable |
| `run-folder` | Makes a new empty folder for one audit run and prints its path |
| `inventory` | Writes the engine's files split into areas, each with this module's audit items |
| `gate` | Refuses the audit's report until every area was read in full, every item answered with quoted evidence, and every finding judged |
| `fixes` | Applies the accepted fixes of an audit, each proven by one test file within a time limit, and puts back each one whose proof fails |
| `forms` | Lists the changes of form since the forms recorded with the version, or records them with `--write` |
| `changelog` | Writes the changelog entry of the current version and records the forms |
| `options-table` | Writes the generated table of a module's options into its README, or checks it with `--check` |

## Procedures

- `audit-engine`, which the owner starts, audits the engine.
- `engine-standards` is started by a session or the owner when working on the engine, and gives the standards its files follow.
- `engine-tests` is started by a session or the owner when working on the engine, and gives how its tests run.

## Forms handed and read

### The items of an audit

The module reads the items of its audit from its own `audit/items.json`, in the form `audit_items` of the engine's library: a list of items, each with a `name`, a `question`, and the `evidence` that answers it.

### The names of the worker tiers

The module reads the names of the worker tiers from the engine's library, for its option `tiers`.

### The parts that name no brand

The module reads the list of the parts of the engine that name no brand: the neutral folders, documents, and examples of the engine's root, and each module whole except its caches and its `wiring/<brand>/`, `__tests__/wiring/<brand>/`, and `__fixtures__/wiring/<brand>/` folders. The audit `brand_words` reads that list.

The module hands nothing.
