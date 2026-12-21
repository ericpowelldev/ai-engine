# content-entry

Adding or changing one piece of content in the place where the agent has it in context before the work it governs, with the script that gathers the context of an entry.

- `module.json` declares the module and its script.
- `procedures/` holds the module's procedures.
- `utils/` holds the code of the module's script.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.
- `__fixtures__/` holds the files those tests read, in the same structure.

## Options

This module has no options.

## Scripts

| Script | What it does |
|---|---|
| `context <content-type> [<keyword>...] [--wired <folder>]` | Prints the module that handles the content-type and the content-type's place in a module; the places an entry may go, which are that place in each loaded module outside the engine's root; the limits in effect, which are the option `limits` of the module that handles the content-type; the entries whose name or text holds every word of the keyword as a whole word, ignoring case, each with its module and whether it is in effect; and each name that two modules define, with the module in effect. An empty section prints `(none)`. It writes nothing |

The script reads the session from the places file of the wired folder given with `--wired`, else of the session's wired folder, and resolves the profile and the project's profile that the places file names. It exits 0 when it printed the context, and with `USAGE_EXIT_CODE` of `baseline/scripts/script_output.py` when the content-type is missing or unknown (it then lists the content-types on standard error), when no wired folder is known, or when the places file or the profile cannot be read.

It starts through the engine's entry script, as `run.sh run <entry name> context`.

## Procedures

- `entry`: only the architect starts it, with the entry as its input. It adds or changes one piece of content in the place where the agent has it in context before the work it governs.
