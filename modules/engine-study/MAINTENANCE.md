# Maintaining engine-study

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

The test of the script resolves a temporary profile on a temporary engine root with a temporary home. The test in `__tests__/` wires a temporary profile that loads this module and a brand's agent module.

## Generated files

None.

## Forms that others rely on

None is handed or read. The procedure `study` is an ordinary document of `procedures/`, which the baseline collects. Its text names the script `places` with the placeholder `{{SCRIPT:places}}`, which a module that fills placeholders turns into the line that starts the script.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. The procedure lists the places the script prints: when the script prints a new place, the procedure says so too.
