# Scripts

Each script starts through the engine's entry script, as `engine.py run <module path> <script> [arguments]`. `USAGE_EXIT_CODE` and `FAILURE_EXIT_CODE` are those of `baseline/features/entry/script_output.py`.

## Of an audit

`audits`, `inventory`, and `prepare` take `[<folder>] [--root <engine folder>]`: the folder of a module or of an engine, from the current folder when the path is relative. With no folder, they work on the engine of `--root`, else the session's, else the one that runs the script. `audits` judges a module against that same engine. A folder that is neither gives `USAGE_EXIT_CODE`.

| Script | What it does |
|---|---|
| `audits ... [--audit <name>]... [--path <file or folder>]... [--out <file>]` | Runs the scripted audits and prints one line for each finding. `--audit` runs only the audits it names, those that the option `audits.scripted_audits` turns off too. `--path` keeps the findings about a file, or the files of a folder, and every finding that names no file. `--out` writes the lines whole to a file and prints nothing |
| `prepare ... [--items <file>]` | Makes a run folder with the inventory in it, and prints the folder, the worker tiers, and the areas |
| `inventory ... [--items <file>] [--out <file>]` | Writes the inventory alone, to a file or to standard output. It needs no session |
| `run-folder` | Makes a new empty folder for one audit run in this module's data folder of the session's profile, and prints its path |
| `gate [<run folder>] [--inventory <file>] [--ledgers <folder>]` | Checks the ledgers of a run against its inventory, as `gate.md` says |
| `settings` | Prints this module's settings in effect, one line each with the file it comes from, or outside a session its defaults. It gives `FAILURE_EXIT_CODE` when a number is no whole number above zero or a tier names no worker tier |
| `wire-copy <module folder>` | Wires a copy of what the module is built on and prints the wiring's issues, as `wire-copy.md` says |
| `links <name>...` | Prints each place in the loaded modules that names a piece of content, as `<name>: <module key>: <file>:<line>: <form>`. The form is `skill`, `include`, or `file`, the last for a pointer to a shared document. An include is found by its file or by its file with its heading, and a shared document also by the name `~shared--<document>` |

`--items` takes the questions of a file in the form of `audit/items.json` in place of those that judge the target. The source of each is the module key of the folder that holds the file's `audit/` folder. An item that is not in the form is left out, with a line on standard error. For the engine, a wrong item of this module's own stops the script.

## Of the engine

`changelog`, `fixes`, and `forms` take `--root <engine folder>` too.

| Script | What it does |
|---|---|
| `changelog` | Writes the changelog entry of the engine's current version and records the forms (`version-forms.md`) |
| `fixes <fixes file>` | Applies the accepted fixes of an audit, each proven by one test file (`fixes.md`) |
| `forms [--write]` | Lists the changes of form since those recorded with the version, or records them (`version-forms.md`) |
| `options-table <module folder> [--check]` | Writes the table of a module's options into its README, or only compares it (`options-table.md`) |
