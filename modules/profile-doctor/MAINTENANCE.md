# Maintaining profile-doctor

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

The test of the points checks each point in-process on a temporary profile, engine root, and home, and proves that no point writes. It also proves that the repair adds the profile to the known profiles and wires each brand it lists, writes nothing while the profile point fails, writes nothing when no failing point is one it mends, and prints the check alone when every point holds. The test in `__tests__/` wires a temporary profile that loads this module and a brand's agent module on a temporary engine root with a temporary home, and proves that the wiring has no issues. It then makes that profile ready to launch, runs the script through the engine's entry script with a session's variables, and proves that the repair wires a removed wired folder again and writes nothing outside the profile's `.local/` and the engine's `.local/`.

## Generated files

None.

## Forms that others rely on

None is handed or read. The script reads what the baseline defines: the resolving of a profile, the list of known profiles, the record of launchers, the wiring's log, and a dry run of a wiring. Its repair calls the baseline's making of a profile ready. The procedure `doctor` names the script with the placeholder `{{SCRIPT:doctor}}`. The repair sentences of the points name the entry script's calls `wire`, `register`, and `load-order`, with the arguments each takes.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. When the baseline changes where it keeps the known profiles, the launchers' record, or the wired folders, when making a profile ready writes something new, or when a call of the entry script that a point's repair names changes its arguments, the points, the repair, and the procedure change with it.
