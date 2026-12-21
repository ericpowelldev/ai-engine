# Maintaining content-type-settings

## Tests

Run each `test_*.py` file under `__tests__/` alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

- `__tests__/wiring/shared/test_settings_document.py` covers the reading of a settings document, the env placeholders, and the merge.
- `__tests__/wiring/shared/test_compare.py` covers the comparison of two settings objects and the `ignore` patterns.
- Each brand's `__tests__/wiring/<brand>/` holds the test that wires a temporary profile with this module, the fixture module of `__fixtures__/wiring/<brand>/`, and that brand's agent module, on a temporary engine root and a temporary home, changes the settings file from outside, wires again, and lists the issues of each wiring exactly.

## Generated files

None in the module. A wiring writes the copy of the settings that the settings file is written from into the wired folder, at `<entry name>/written-settings.json`.

## Forms that others rely on

- **Read:** `wiring/<brand>/settings.json` of every loaded module, in the form the README states.
- **Handed:** each brand's wiring hands one settings entry per `enforce` group to that brand's settings file, under the handoff that the brand's wiring documents name, and a claim of the settings file in the form `outside_changes_claim` when it compares the file.
- The copy follows the merge of the brand's settings file, since the settings file is written in the last phase after this module's last connector, and the wiring's log holds only the fingerprint of the file. The two change together: when the settings file's merge changes, `wiring/shared/merge.py` changes with it, and when the rules for which handed entry it leaves out change, the check of a settings entry in `wiring/<brand>/` changes with them, or the comparison reports differences that are none.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test. A new brand gets a folder `wiring/<brand>/` that reads that brand's documents and hands them in that brand's form.
