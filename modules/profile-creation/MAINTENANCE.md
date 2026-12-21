# Maintaining profile-creation

## Tests

Run each `test_*.py` file of the module alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

The test of the script runs it in-process on copies of the fixture content of `__fixtures__/utils/examples/` in temporary module folders, named with `--module` or by a places file written for the test. The test in `__tests__/` wires a temporary profile that loads this module, the module that fills placeholders, and a brand's agent module, on a temporary engine root with a temporary home.

## Generated files

None.

## Forms that others rely on

None is handed. The script reads the places file of a wired folder, as the baseline defines it, and the mark of an example in content. The procedure `create-profile` is an ordinary document of `procedures/`. Its text names the script `examples` with the placeholder `{{SCRIPT:examples}}`, and it calls the engine's entry script by its words `create-profile`, `register`, `load-order`, and `wire`, with the arguments each takes.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. When a word of the engine's entry script that the procedure calls changes its arguments, the procedure changes with it.
