# Maintaining maintenance-module

## Tests

Run each `test_*.py` file under `__tests__/` of the module alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

- `__tests__/utils/audits/test_audits.py` runs every scripted audit in-process in a temporary session (`audit_session_case.py`) on the fixture modules of `__fixtures__/utils/audits/`: one with nothing wrong, one with a fault for each audit, and one that handles an invented content-type. The fixture tests that fail and that run too long are there for the audit `tests`.
- `__tests__/utils/links/test_content_links.py` and the tests of each check in `__tests__/content/checks/` use the same temporary session.
- `__tests__/utils/runner/test_runner.py` wires a temporary profile that loads this module, the engine's module that handles the content-type of its checks, and the engine's agent module of a brand, on a temporary engine root and a temporary home. It finds the brand and those modules from the engine's modules folder, asserts the wiring's issues exactly, and runs the scripts through the engine's entry script on the fixture modules of `__fixtures__/utils/runner/`.

## Generated files

None.

## Forms that others rely on

- **Read:** the audit items of any module (`audit/items.json`, in the form of the engine's library), the places file of a wired folder, the profile it names with each loaded module's settings and content-types, and a module's `module.json`, all as the engine defines them.
- **Read as data:** the folders of `wiring/` of each module, which the audit `brand_words` takes as the names of brands, and the files of a module that name no brand, as `lib/audits/neutral_parts.py` lists them: the module whole except its caches and each `wiring/<brand>/`, `__tests__/wiring/<brand>/`, and `__fixtures__/wiring/<brand>/` folder. The audit `brand_words` reads that list.
- **Written:** the run folders, the record of the check `names-in-step`, and nothing else, all in this module's data folder of the session's profile. The inventory, the ledgers, and the verdicts follow the forms of the engine's library for audits.
- **Recognized:** the placeholders `{{PROCEDURE:<name>}}`, `{{INCLUDE:<file>#<heading>}}`, `{{SCRIPT:<name>}}`, and `{{ENV:<name>}}`, and a `see` field. The patterns of the three that the engine's library does not state are written in `utils/links/content_links.py` as a module that fills placeholders writes them: a change to their form changes them there too.

Nothing is handed.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. The procedure lists what each scripted audit finds: an audit added, removed, or changed in `utils/audits/` changes that table in the same change, and the README's list of scripts follows the scripts of `module.json`.
