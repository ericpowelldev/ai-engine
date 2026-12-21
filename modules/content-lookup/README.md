# content-lookup

Looking up a definition: which module brings the entry of a name that is in effect in a session, and what that entry holds.

- `module.json` declares the module and its script.
- `wiring/shared/` holds the connector of the write phase that writes the definitions file.
- `utils/` holds the code of the module's script.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

This module has no options.

## Scripts

| Script | What it does |
|---|---|
| `lookup <name> [--content-type <name>] [--wired <folder>]` | Prints the definition in effect of a name in each content-type that holds it: the module that brings it with the module's folder, read from the wired folder's places file, and its fields. The wired folder is the one given, else the session's. It exits with `FAILURE_EXIT_CODE` when nothing matches, and with `USAGE_EXIT_CODE` for an unknown content-type or a wired folder whose files cannot be read, both constants of `baseline/scripts/script_output.py`. It changes nothing |

It starts through the engine's entry script, as `run.sh run <entry name> lookup`.

## Forms handed and read

### The definitions file

In the write phase, the module writes into the wired folder one definition for each item in effect of the contributions, each with its content-type, its name, the module that brings it, and its fields:

- each entry of the routed content, by its content-type;
- each procedure, under the content-type `procedures`, with its description, who may start it, its body, its input, and its keys per brand;
- each piece loaded on demand that no entry has, or that a module other than the entry's own brings in its place, with its description, its body, and its file patterns.

Where several modules bring an item of one name, only the one in effect is in the file. Each text is as the content steps left it.
