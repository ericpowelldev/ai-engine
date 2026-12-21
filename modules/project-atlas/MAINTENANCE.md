# Maintaining project-atlas

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

- `__tests__/content/amendments/test_wrap.py` and `test_cold_wrap.py` wire a temporary profile with a fixture module that brings a procedure `wrap`, and checks the amendment's text in the wired text, and that the wiring has no issue when the target or the module that handles amendments is absent.
- `__tests__/utils/atlas/test_atlas_map.py` checks the map of records, and `test_atlas_tasks.py` checks the task list and the status report, on a temporary atlas folder.
- `__tests__/utils/atlas/test_atlas.py` wires a temporary profile that loads this module and one brand's agent module, on a temporary engine root and a temporary home, and lists the issues of that wiring exactly. It creates atlases through the entry script as the agent does and in the test's process, checks each refusal of `create`, finds the atlas from `--atlas` and from the working folder, and runs every action of the script. The fixture module `bakery` in `__fixtures__/utils/atlas/` is the tooling of a type stored outside.
- `__tests__/wiring/shared/test_connectors.py` runs the hand phase's connector on a stand-in context and checks the part `atlas` it hands, then wires a temporary profile that loads this module and one brand's agent module and runs that part as the start of a session runs it, in an atlas and in another folder.

## Generated files

- The wiring writes nothing of its own. The script writes into an atlas: its `.profile/` files, its `.module/` when asked, its entry documents, its records, and the generated `README.md` of the tasks folder after each task action. It adds the atlas's profile to the known profiles in the engine's `.local/`.

## Forms that others rely on

- It hands a part for the orientation report (`lib/forms/orientation_report_part.py`) that names its script `atlas` with the action `orientation`. A module that reads that form runs it in the folder the session started in.
- The settings of an atlas are the options of this module's entry in the atlas's `.profile/load-order.json`, the entry whose path reaches this module's folder.
- The amendments `content/amendments/wrap.md` and `content/amendments/cold-wrap.md` amend the part `Records` of the procedures named `wrap` and `cold-wrap`, each of which must keep that part marked as amendable. It names the atlas script in plain words, since a placeholder for a script is filled with the scripts of the module that brings the amended text.
- A tooling of an outside type is written `{"module": <path>, "script": <script name>}`: a script that the `module.json` of the module at that path names, started with the action's arguments and `--atlas <folder>`, and exiting with `LACKS_EXIT_CODE` of `utils/atlas/atlas.py` when it lacks the action.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test. The module has no `wiring/<brand>/` folder, since nothing of it is one brand's.
