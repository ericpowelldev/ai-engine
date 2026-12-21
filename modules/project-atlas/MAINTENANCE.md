# Maintaining project-atlas

## Tests

Run each `test_*.py` file under `__tests__/` alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

- `__tests__/test_wrap_amendment.py` wires a temporary profile with a fixture module that brings a procedure `wrap`, and checks the amendment's text in the wired text and the issues when the target or the module that handles amendments is absent.
- `__tests__/utils/atlas/test_atlas_records.py` checks the map of records, the task list, and the status report on a temporary atlas folder.
- `__tests__/utils/atlas/test_atlas.py` wires a temporary profile that loads this module and one brand's agent module, on a temporary engine root and a temporary home, and lists the issues of that wiring exactly. It creates an atlas through the entry script as the agent does, runs the part for the orientation report as the start of a session runs it, and runs every action of the script in the test's process. The fixture module `bakery` in `__fixtures__/utils/atlas/` is the tooling of a type stored outside.

## Generated files

The wiring writes nothing of its own. The script writes into an atlas: its `.profile/` files, its `.module/` when asked, its entry documents, its records, and the generated `README.md` of the tasks folder after each task action. It adds the atlas's profile to the known profiles in the engine's `.local/`.

## Forms that others rely on

- It hands a part for the orientation report (`lib/forms/orientation_report_part.py`) that names its script `atlas` with the action `orientation`. A module that reads that form runs it with the folder the session started in.
- The settings of an atlas are read from its `.profile/module-config.json` under this module's entry name, and the script finds its own entry in a resolved profile by the module's folder.
- The amendment `content/amendments/wrap.md` amends the part `Records` of a procedure named `wrap`, which that procedure must keep marked as amendable. It names the atlas script in plain words, since a placeholder for a script is filled with the scripts of the module that brings the amended text.
- A tooling of an outside type is any script that a loaded module names in its `module.json`, started with the action's arguments and `--atlas <folder>`, and exiting 3 when it lacks the action.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test. The module has no `wiring/<brand>/` folder, since nothing of it is one brand's.
