# Maintaining atlas

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

`__tests__/` and `__fixtures__/` follow the folders of the module.

- The test of the amendments wires a temporary profile with a fixture module that brings the amended skill or not.
- The tests of the map and of the tasks check them on a temporary atlas folder.
- The test of the creation checks the table of places that a map gives.
- The test of the script wires a temporary profile that loads this module and one brand's agent module, creates atlases through the entry script and in the test's process, checks each refusal of `create`, checks that `verify` reports a missing handoff, finds the atlas from `--atlas` and from the working folder, and runs every action. The fixture module `bakery` is the tooling of a type stored outside.
- The test of the shared connectors checks the part `atlas` that the hand phase hands, and runs it as the start of a session runs it, in an atlas with and without a handoff, and in another folder.

## Generated files

- The wiring writes nothing of its own. The script writes into an atlas: its `.profile/` files, its `.module/` when asked, its entry documents, its records, and the generated `task-board.md` of the tasks folder after each task action. It adds the atlas's profile to the known profiles in the engine's `.local/`.

## Forms that others rely on

- It hands a part for the orientation report (`lib/forms/orientation_report_part.py`) that names its script `atlas` with the action `orientation`. A module that reads that form runs it in the folder the session started in.
- The settings of an atlas are the `options` of this module's `configuration` in the atlas's `.profile/profile.json`, under a name that `modules` gives to this module's folder.
- The amendments `content/amendments/wrap.md` and `content/amendments/idle-wrap.md` amend the part `Records` of the skills named `wrap` and `idle-wrap`, each of which must keep that part marked as amendable. It names the atlas script in plain words, since a placeholder for a script is filled with the scripts of the module that brings the amended text.
- A tooling of an outside type is written `{"module": <path>, "script": <script name>}`: a script that the `module.json` of the module at that path names, started with the action's arguments and `--atlas <folder>`, and exiting with `LACKS_EXIT_CODE` of `features/atlas/scripts/atlas.py` when it lacks the action.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand.
