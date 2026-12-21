# session-stack

Shows which modules and settings are in effect for a profile, as the engine resolves it. It writes nothing.

- `module.json` declares the module and its script.
- `utils/` holds the code of the module's script.
- `MAINTENANCE.md` says how the module is maintained.
- `__tests__/` holds the module's tests, in the module's own folder structure.

## Options

This module has no options.

## Scripts

| Script | What it does |
|---|---|
| `stack [--profile <folder>] [--project-profile <folder>]` | Prints the stack: the chain of profiles from the engine's own to the launched one, a project's profile laid over it, the modules in load order with their folders, the entries that do not load with the reason, each module's settings in effect with the file each value comes from, the envs with each secret hidden, and the issues of resolving |

It starts through the engine's entry script, as `run.sh run <entry name> stack`. The profile is the one given, else the session's. A project's profile is the one given, else the session's when the profile is the session's too.
