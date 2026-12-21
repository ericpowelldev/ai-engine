# profile-doctor

Checks that a profile is set up and wired correctly on this machine, one point at a time, and guides the repair of each point that fails. The check writes nothing.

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
| `doctor [--profile <folder>]` | Checks the profile given, else the session's, and prints one line per point, `pass: <name>: <sentence>` or `fail: <name>: <sentence>`, then a closing line. A failing sentence names the repair. It exits 0 when every point holds, with `FAILURE_EXIT_CODE` when one does not, and with `USAGE_EXIT_CODE` when no profile can be checked (both of `baseline/scripts/script_output.py`) |

It starts through the engine's entry script, as `run.sh run <entry name> doctor`.

### The points

In this order:

| Point | Holds when |
|---|---|
| `Python` | The Python that runs the engine is at least the oldest version the engine's entry script accepts |
| `profile` | The profile resolves with no issue: its chain of profiles, its load order with a module at each entry's path, and its settings |
| `known` | The profile is one of the engine's known profiles. The list is read and never rewritten |
| `launchers` | Each brand that the profile lists has its recorded launcher, and each recorded launcher file is in the engine's launcher folder |
| `wired <brand>/<name>` | One point per wired folder of the profile that holds a wiring's log: a dry run of its wiring for that brand, with the project's profile that its log names, reports no issue. A brand that the profile lists with no wired folder of the profile's own fails this point too, and so does a wired folder whose project's profile is gone |

## Procedures

- `doctor`, which only the architect starts, runs the check, repairs what it reports, and runs it again.
