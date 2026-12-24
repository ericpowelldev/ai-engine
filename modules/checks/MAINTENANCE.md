# Maintaining checks

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says. `__tests__/` and `__fixtures__/` follow the folders of the module. The test of the check runner also proves that the section *Variables of a check* of `docs/checks.md` equals the runner's list. The test of a brand's wiring wires a temporary profile with a fixture module and runs the handed commands through the entry script, with the brand's own transcript reader loaded after this module.

## Generated files

The table of options in `README.md` is generated from `module.json`. In the folder `checks/` of a session's folder, the runner keeps an empty file for each pause, in `pauses/`, and the whole of each message over its limit, in `messages/`. They go with the session's folder.

## Forms that others rely on

- The item of a check and its fields.
- The exit codes, the facts on standard input, and the variables of a check's script, whose names are in `lib/runs/bash_check.py` and `lib/sessions/values.py`.
- The declaration in the wired folder, which only this module's adapter reads.
- The handed form `transcript_reader`, which this module reads. Without one, a check that needs the architect's message gets none.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand, and a change to a field of a check or to an option is a change of form (`version-forms.json`).

## A new brand

A brand gets a folder `features/checks/wiring/<brand>/` with its map of the values of `when`, its read connector, the texts of a file before and after its agent's writes, and its adapter at the path that the script `check` names.
