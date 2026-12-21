# Maintaining maintenance-engine

## Tests

From the engine's root, `python3 -m unittest <path of a test file>` runs one test file of the module's `__tests__/`, under a time limit, as the engine's `MAINTENANCE.md` says.

- The tests under `__tests__/utils/` run each script's main in the test's process on a temporary engine root or a temporary copy of a fixture. Those of `__tests__/utils/runner/` run the audit runner's scripts in a session of a temporary profile. The audits of the engine outside `modules/` run on a clean and a faulty fixture engine, and the planted texts that name a person or a machine are written by the test, so that no file of the engine holds them whole. A script that writes, the changelog, the forms, the fixes, and the options table, writes only into its temporary copy. Two tests of the forms read the engine's own code and record, and write nothing.
- `__tests__/test_maintenance_engine_wiring.py` wires a temporary profile that loads this module, the module of guides, and the stock brand's agent module, on a temporary engine root and a temporary home. It checks that the procedures and the guide are wired, and runs the audits through the entry script as an agent of that session would.

## Generated files

- `changelog` writes the entry of the current version into the engine's `changelog.md`, and `changelog` and `forms --write` write `version-forms.json` at the engine's root.
- `run-folder` makes the folders of the audit runs in this module's data folder of the session's profile, where the inventory, the readers' ledgers, and the verdicts are written.
- `options-table` writes the block between the marker lines of a module's README, this module's own included.

## Forms that others rely on

It reads the items of an audit (`lib/forms/audit_items.py`) from its own `audit/items.json`, the names of the worker tiers (`lib/forms/worker_tiers.py`) for its option `tiers`, and the parts of the engine that name no brand, as `lib/audits/neutral_parts.py` lists them: the neutral folders, documents, and examples of the engine's root, outside `modules/`. The audit `brand_words` reads that list, and the brand names from the modules' `wiring/` folders. Its inventory, ledgers, and verdicts follow the forms of `lib/audits/`. It reads the classes and constants that `CODE_FORMS` of `utils/version/forms.py` names, as text. It hands the guide `engine-standards`, in the form of a guide.

## The engine's maintenance

All of it applies. The audit covers the engine outside `modules/`: each stock module is audited by the module audit of `maintenance-module`. The planted fixtures of `__fixtures__/utils/audits/` break the engine's standards on purpose, and no audit of the engine reads them, since they lie under `modules/`.

### Versions and the changelog

`version.json` states the engine's version, as `<breaking>.<added>.<fixed>`, and the `engine_version` of every stock module's `module.json` states the same version. `version-forms.json` records the engine's forms with the version, as `docs/version-forms.md` describes. A change of a recorded form comes with a new version, or, while the version stays, with `version-forms.json` written again by `forms --write`. The test `test_the_engines_record_holds_its_computed_forms_and_version` of `__tests__/utils/version/test_forms.py` fails until one of the two is done. The guide `engine-standards`, section *Versions and the changelog*, gives the steps.

### The sweep

`__tests__/test_engine_is_neutral.py` at the engine's root is the engine's sweep. It checks that only a module's `wiring/<brand>/`, `__tests__/wiring/<brand>/`, and `__fixtures__/wiring/<brand>/` folders name a brand of agent (the parts that are scanned come from `lib/audits/neutral_parts.py`, the list that the audit `brand_words` reads), and that no file of the engine names a person. `__tests__/test_module_layout.py` checks that every module is in its form, and `__tests__/test_stock_profile.py` that the engine's own profile lists every module. A change to any part of the engine keeps the sweep passing.

### The standards

The guide `engine-standards` of this module states how the engine's files, modules, code, documents, and tests are written.
