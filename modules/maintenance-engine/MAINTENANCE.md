# Maintaining maintenance-engine

## Tests

Run each `test_*.py` file under `__tests__/` of the module alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

- The tests under `__tests__/utils/` run each script's main in the test's process on a temporary engine root or a temporary copy of a fixture. The audits run on a clean and a faulty fixture engine, and the planted texts that name a person or a machine are written by the test, so that no file of the engine holds them whole. A script that writes, the changelog, the forms, the fixes, and the options table, writes only into its temporary copy.
- The test under `__tests__/wiring/` wires a temporary profile that loads this module and the brand's agent module, on a temporary engine root and a temporary home, and runs the audits through the entry script as an agent of that session would.

## Generated files

- `changelog` writes the entry of the current version into the engine's `changelog.md`, and `changelog` and `forms --write` write `version-forms.json` at the engine's root.
- `run-folder` makes the folders of the audit runs in this module's data folder of the session's profile, where the inventory, the readers' ledgers, and the verdicts are written.
- `options-table` writes the block between the marker lines of a module's README.

## Forms that others rely on

It reads the items of an audit (`lib/forms/audit_items.py`) from its own `audit/items.json`, the names of the worker tiers (`lib/forms/worker_tiers.py`) for its option `tiers`, and the parts of the engine that name no brand, as `lib/audits/neutral_parts.py` lists them: the neutral folders, documents, and examples of the engine's root, and each module whole except its caches and its `wiring/<brand>/`, `__tests__/wiring/<brand>/`, and `__fixtures__/wiring/<brand>/` folders. The audit `brand_words` reads that list. Its inventory, ledgers, and verdicts follow the forms of `lib/audits/`. It hands nothing.

## The engine's maintenance

All of it applies: this module states the engine's standards in its procedure `engine-standards`. The planted fixtures of `__fixtures__/utils/audits/` break those standards on purpose, and the audits never read them.
