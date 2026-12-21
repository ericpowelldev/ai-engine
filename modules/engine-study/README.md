# engine-study

Studying how the engine and its modules work before judging them or changing them. A study reads and changes nothing.

- `module.json` declares the module and its script.
- `procedures/` holds the module's procedures.
- `utils/` holds the code of the module's script.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.

## Options

This module has no options.

## Scripts

| Script | What it does |
|---|---|
| `places [--profile <folder>] [--project-profile <folder>]` | Prints the places a study reads: the engine's root with the README files of the root, the baseline, and the library; the profile's chain and a project's profile laid over it; the loaded modules in load order with each one's folder and README; and each content-type with the module that declares it |

It starts through the engine's entry script, as `run.sh run <entry name> places`. The profile is the one given, else the session's.

## Procedures

- `study` studies how the engine and its modules work, in lite mode (everything around one place) or full mode (the whole engine as the profile loads it).
