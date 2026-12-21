# Maintaining the library

## Tests

Each folder of `lib/` has its tests in `__tests__/` beside its code. Run each test file alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`. A test that writes a file writes it in a temporary folder, never in the home folder or in the engine's `.local/`.

The engine's sweep, `__tests__/test_engine_is_neutral.py` at the engine's root, scans `lib/` whole for the words of a brand of agent. `audits/neutral_parts.py` is the one list of the parts of the engine that name no brand: it gives the files of a module outside its caches and its `wiring/<brand>/`, `__tests__/wiring/<brand>/`, and `__fixtures__/wiring/<brand>/` folders (the module's other tests and fixtures are scanned), and the engine's neutral folders (the tests at the root included), documents, and examples. The sweep and the brand audits of both maintenance modules read it.

## Generated files

None.

## Forms that others rely on

The neutral forms of `forms/` are the shapes of the values that modules hand each other, so that neither module names the other. `forms/forms.md` describes each form, its name, its fields, and whether it is handed as an offer:

- Handed in a wiring: `procedure`, `on_demand_piece`, `always_on_text`, `worker_part`, `status_line_part`, `orientation_report_part`, `on_demand_pointers`, and `outside_changes_claim`.
- Handed as an offer: `entry_metadata` and `transcript_reader`.
- Not handed: the items of an audit in a module's `audit/items.json`, the names of the worker tiers, and a watcher's file.

Modules rely on these other shapes of the library too, each described in the docstring of its code:

- The neutral model of a session's transcript in `transcripts/`, and the functions that a transcript reader's file has.
- A session's identifier variable, its folder in the state folder, and its values file, in `sessions/`.
- The shell line that starts a module's script, in `runs/`.
- The settings file that a wiring writes for its script, in `options/`.

A change to a form, or to the name, the arguments, or the result of a public function, reaches every module that uses it. Search the baseline and every module for the name before the change, change each use with it, and state the change in `changelog.md` at the engine's root.

## The engine's maintenance

Every function of the library follows one rule: it takes an input and gives an output.

- **No wiring.** A function writes nothing into a wired folder on its own and runs no phase of a wiring. Wiring code calls it and decides what to write.
- **No content.** The library has no text that a session reads: content comes from the modules.
- **No brand.** A function names no brand of agent and reads no form of one brand. Code of one brand, such as reading the input of an agent's event or waking a session, is in a module's `wiring/<brand>/`. A brand's code reaches the library through a neutral interface, as a transcript reader fills the neutral model and a wake adapter runs a watcher through `sessions/`.
- **No job of its own.** The library has no script that runs a whole job and no action that an agent's event starts. A module's script does the job and calls the library for its parts.
- **Its own imports only.** A file of the library imports the Python standard library and other files of `lib/`, never the baseline or a module.

Code that more than one module needs goes into the library, in the folder of its topic. A new topic gets a new folder with its own `__tests__/`, and a line in `README.md`.
