# Maintaining content-type-activities

## Tests

Run each `test_*.py` file of the module alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

- `__tests__/utils/activities/test_validate.py` runs the validator through the baseline's validator runner on the fixtures of `__fixtures__/utils/activities/` and on documents in a temporary folder.
- `__tests__/utils/activities/test_predict.py` tests the file patterns and the script `predict`.
- `__tests__/wiring/shared/test_activities_wiring.py` wires a temporary profile that loads this module, the fixture module `seed-catalogue`, and the stock agent module of a brand, on a temporary engine root and a temporary home, and lists the issues of that wiring exactly. With the fixture module `form-reader`, which reads the forms handed to other modules, it runs the part of the predicted activities through the engine's entry script.

## Generated files

None in the module. A wiring writes the patterns file into the wired folder at `<entry name>/activity-patterns.json`.

## Forms that others rely on

- **Read:** the routed content of `activities`, in the hand phase.
- **Handed, in the hand phase:** `on_demand_piece` and `always_on_text` of the content-type `activities`, each brought by the module of the activity, which the baseline collects; `worker_part` of the content-type `activities`; `entry_metadata` of each entry with metadata; and `orientation_report_part` as a script part that names this module's script `predict`.
- The form of a document of `content/activities/`, as any module writes it, and the items of an audit in `audit/items.json`.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test. When the forms `on_demand_piece`, `always_on_text`, `worker_part`, `entry_metadata`, or `orientation_report_part` gain or lose a field, the hand connector builds them with that change.
