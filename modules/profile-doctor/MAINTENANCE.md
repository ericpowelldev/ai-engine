# Maintaining profile-doctor

## Tests

Run each `test_*.py` file of the module alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

The test of the points checks each point in-process on a temporary profile, engine root, and home, and proves that no point writes the profile or the engine's `.local/`. The test in `__tests__/` wires a temporary profile that loads this module and a brand's agent module on a temporary engine root with a temporary home, and proves that the wiring has no issues. It then makes that profile ready to launch, and runs the script through the engine's entry script with a session's variables and a temporary path that holds only the programs the entry script needs.

## Generated files

None.

## Forms that others rely on

None is handed or read. The script reads what the baseline defines: the resolving of a profile, the list of known profiles, the record of launchers, the wiring's log, and a dry run of a wiring. The procedure `doctor` names the script with the placeholder `{{SCRIPT:doctor}}`, and it calls the engine's entry script by its words `wire` and `register`, with the arguments each takes. The repair sentences of the points name the words `wire`, `register`, and `load-order` the same way.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. When the baseline changes where it keeps the known profiles, the launchers' record, or the wired folders, or when a word of the entry script that a point's repair names changes its arguments, the points and the procedure change with it.
