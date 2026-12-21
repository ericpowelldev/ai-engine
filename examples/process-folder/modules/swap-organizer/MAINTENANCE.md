# Maintaining swap-organizer

## Tests

The module has no test of its own: the engine's `__tests__/test_examples.py` proves that its flow, its amendment, and its part reach a wired folder. Each `test_*.py` file of a module runs alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

## Generated files

None.

## Forms that others rely on

It hands the form `orientation_report_part` of the engine's library, as a text part. A change to that form in the library is a change to the connector. The amendment `seed-label-print` relies on a procedure of that name with an amendable part `Checks`.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand.
