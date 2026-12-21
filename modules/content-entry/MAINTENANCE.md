# Maintaining content-entry

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

The test of the script runs it in-process on a temporary engine root and a temporary home, with a profile that loads the fixture modules of `__fixtures__/utils/entry/` (one handles an invented content-type, one brings entries of it, and one lies inside the engine's root), and a places file written for the test. The test in `__tests__/` wires a temporary profile that loads this module, the module that fills placeholders, and a brand's agent module.

## Generated files

None.

## Forms that others rely on

None is handed. The script reads the places file of a wired folder and the option `limits` of the module that handles a content-type, both as the baseline defines them. The procedure `entry` is an ordinary document of `procedures/`. Its text names the script `context` with the placeholder `{{SCRIPT:context}}`, which a module that fills placeholders turns into the line that starts the script.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. The procedure lists what the script prints: when the script prints a new section, the procedure says so too.
