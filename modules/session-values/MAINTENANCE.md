# Maintaining session-values

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

The test of each brand's wiring wires a temporary profile that loads this module and that brand's agent module, in a temporary engine root and a temporary home, and runs the action at the start of a session through the entry script of a temporary engine root.

The test of the shared wiring wires a temporary profile that loads this module and the module of the orientation report for a made-up brand, keeps a value with the library, and prints the report through the entry script of a temporary engine root.

## Generated files

None. The values file of each session is written by `set`, through the engine's library, in the session's folder of the state folder.

## Forms that others rely on

- The variable `ENGINE_SESSION_ID`, set at the start of a session, and the session's folder in the state folder. The variable's name and the reading and writing of values belong to the library's `sessions` folder, which other modules use directly.
- The settings entry that each brand's wiring hands to that brand's settings file.
- The handed form `orientation_report_part`, a script part named `values` that runs `get --folder`, which the orientation report shows.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test.
