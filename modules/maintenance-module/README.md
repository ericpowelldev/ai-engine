# maintenance-module

Maintaining one module, whichever it is: the procedure `audit-module`, which audits a module that the architect names in two parts, and the scripts it runs. The scripted part finds candidate problems mechanically. The judged part has workers read the module in full, split into areas, and answer the questions of its audit items with quotations, a second worker check their findings, and a gate that refuses the report until the reading is proven. The audit changes nothing: each fix is the architect's.

- `module.json` declares the module, its options, and its scripts.
- `procedures/` holds the module's procedures.
- `content/` holds the module's checks, each off until the option `each` of the module that handles checks turns it on.
- `utils/` holds the code of the module's scripts, one folder per topic.
- `MAINTENANCE.md` says how the module is maintained.
- `docs/` explains which module the scripts audit and the gate of an audit run, one document per topic.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

The defaults are in `module.json`.

| Option | What it sets |
|---|---|
| `area_chars` | The most characters of one area of the inventory, a whole number above zero |
| `scripted_audits` | By audit name, false to leave that audit out of a run that names no audit. A name it does not list is on |
| `test_timeout_seconds` | The time limit of one test file in the audit `tests`, a whole number above zero |
| `tiers` | The worker tier of each kind of worker of the procedure: `reader`, the reader of one area, and `verifier`, the second reader of the findings. Each is one of the engine's worker tiers |

## Scripts

| Script | What it does |
|---|---|
| `audits <module> [--audit <name>]... [--out <file>] [--wired <folder>]` | Runs the scripted audits and prints one line per finding, as `<audit>: <file>:<line>: <what it found>`, and nothing when the module is clean. The procedure lists what each audit finds. An audit that needs the session's profile gives one finding when it cannot be read. Exit 0 whatever the findings, and `USAGE_EXIT_CODE` (of `baseline/scripts/script_output.py`) for an unknown module or audit |
| `links <name>... [--wired <folder>]` | Prints each place in the loaded modules that names a piece of content, as `<name>: <module>: <file>:<line>: <form>`. The forms are `procedure` (`{{PROCEDURE:<name>}}`), `include` (`{{INCLUDE:<file>#<heading>}}`, found by its file or by its file with its heading), and `see` (the `see` field of a JSON document of `content/`). Exit `USAGE_EXIT_CODE` for no name or a session that cannot be read |
| `run-folder [--wired <folder>]` | Makes a new empty folder for one audit run in this module's data folder of the session's profile, and prints its path |
| `inventory <module> [--out <file>] [--items <file>] [--wired <folder>]` | Writes the module's inventory: its files split into areas, each with every audit item. `--items` takes the items of a file in the form of `audit/items.json` in place of the module's |
| `gate <inventory file> <ledger folder>` | Checks the ledgers of a run against its inventory, and prints `passed` with the counts (exit 0) or one line per refusal (exit `FAILURE_EXIT_CODE`) |
| `settings` | Prints the settings in effect of the script's own entry, else this module's defaults, one line each with the file it comes from, and exits `FAILURE_EXIT_CODE` when a number is no whole number above zero or a tier of `tiers` names no worker tier |

Each starts through the engine's entry script, as `run.sh run <entry name> <script>`.

## Procedures

- `audit-module`, which only the architect starts, audits one module, with the module to audit as its input.

## Forms handed and read

### Audit items

A module's `audit/items.json` is a list of questions that a reader answers with evidence, each with a `name`, a `question`, and the `evidence` that answers it. The items that judge a module are its own, then those of each loaded module that handles a content-type whose place the module has a folder for under `content/`, each source once. The script `inventory` copies every item to every area.
