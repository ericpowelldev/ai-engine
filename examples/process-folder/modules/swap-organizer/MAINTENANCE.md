# Maintaining swap-organizer

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

`__tests__/features/reminder/test_connectors.py` runs the connectors of the reminder on a test context: they hand the orientation part.

`__tests__/features/tables/test_connectors.py` runs the connectors of the tables on a test context: they hand a status line part whose command runs the script `tables` on the written file, and write `tables.json` in the module's folder of the wired folder.

`__tests__/features/tables/scripts/test_count.py` runs the script `count.py` on a temporary tables file: it prints the number of tables, and a missing file, a file with no list, or a call without one fails.

The engine's `__tests__/test_examples.py` proves that its flow, its amendment, its parts, and its file reach a wired folder.

## Generated files

`tables.json` in the module's folder of a wired folder, written by the write connector of `features/tables/wiring/shared/connectors.py`.

## Forms that others rely on

It hands the form `orientation_report_part` of the engine's library, as a text part, and the form `status_line_part`. The status line part names the script `tables` and the file `tables.json`, so a change to either is a change to the connector. A change to that form in the library is a change to the connector. The amendment `seed-label-print` relies on a skill of that name with an amendable part `Checks`.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand.
