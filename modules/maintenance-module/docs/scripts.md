# Scripts

| Script | What it does |
|---|---|
| `audits <module folder> [--audit <name>]... [--out <file>]` | Runs the scripted audits of one module, which judge it against the engine, and prints one line per finding, as `<audit>: <file>:<line>: <what it found>`, and nothing when the module is clean. The procedure `audit-module` lists what each audit finds. An audit that needs the session's profile gives one finding when it cannot be read. Exit 0 whatever the findings, and `USAGE_EXIT_CODE` (of `baseline/scripts/script_output.py`) for a folder that holds no module or an unknown audit |
| `wire-copy <module folder>` | Wires a copy of what the module is built on, as `wire-copy.md` says, and prints one line per issue of that wiring, as `<source>: <message>`, and nothing when there is none. Exit 0 whatever the issues, `USAGE_EXIT_CODE` for a folder that holds no module, a session that cannot be read, or no brand, and `FAILURE_EXIT_CODE` (of the same file) when the copy cannot be wired |
| `links <name>...` | Prints each place in the loaded modules that names a piece of content, as `<name>: <module>: <file>:<line>: <form>`. The forms are `procedure` (`{{PROCEDURE:<name>}}`), `include` (`{{INCLUDE:<file>#<heading>}}`, found by its file or by its file with its heading), and `see` (the `see` field of a JSON document of `content/`). Exit `USAGE_EXIT_CODE` for no name or a session that cannot be read |
| `run-folder` | Makes a new empty folder for one audit run in this module's data folder of the session's profile, and prints its path |
| `inventory <module folder> [--out <file>] [--items <file>]` | Writes the module's inventory: its files split into areas, each with every audit item. `--items` takes the items of a file in the form of `audit/items.json` in place of the module's |
| `gate <inventory file> <ledger folder>` | Checks the ledgers of a run against its inventory, and prints `passed` with the counts (exit 0) or one line per refusal (exit `FAILURE_EXIT_CODE`) |
| `settings` | Prints the settings in effect of this module as the session's profile loads it, else this module's defaults, one line each with the file it comes from, and exits `FAILURE_EXIT_CODE` when a number is no whole number above zero or a tier of `tiers` names no worker tier |

Each starts through the engine's entry script, as `engine.py run <module path> <script> [arguments]`, with this module's path in the `engine:` form, as in `engine.py run engine:modules/maintenance-module audits <module folder>`.
