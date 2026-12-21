# content-budgets

Limits on the size of each load that an agent receives, for every content-type. At the end of a wiring, the module judges each measured load of the wired folder against its limit, reports each one over it as a wiring issue, and writes the loads file that its script prints.

- `module.json` declares the module, its options, and its script.
- `wiring/shared/` holds the connector of the last phase that judges the loads.
- `utils/` holds the code of the module's script.
- `docs/` explains the loads and limits, the loads file, and the wiring issue of an over load, one document per topic.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

The defaults are in `module.json`.

| Option | What it does |
|---|---|
| `load_limits` | The general limit in characters of each part: `always_on_chars`, `description_chars`, and `body_chars`, each a whole number above zero |
| `content_type_limits` | By content-type, the limits that differ from the general ones: an object with any of the same three keys |
| `headroom_percent` | The percentage below each limit from which a load is reported, at least 0 and below 100 |
| `exempt_procedures` | The names of the procedures whose body is never reported |

Options that cannot be used are a wiring issue each, and then no load is judged.

## Scripts

| Script | What it does |
|---|---|
| `loads [--wired <folder>] [--check]` | Prints from the loads file each load with its size, its estimated tokens, and its limit, then the sum, each file's always-on total, and each load or total over its limit. The wired folder is the one given, else the session's. With `--check` it exits with `FAILURE_EXIT_CODE` when something is over its limit. A missing or unreadable loads file exits with `USAGE_EXIT_CODE`. Both constants are in `baseline/scripts/script_output.py`. It changes nothing |

It starts through the engine's entry script, as `run.sh run <entry name> loads`.
