# Maintaining maintenance

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

- `__tests__/features/audits/test_audits.py` runs every audit in a temporary session (`audit_session_case.py`) on fixture modules: one clean, one with a fault for each audit, one that handles an invented content-type. It writes the texts that name a person or a machine itself, so that no file of the engine holds them whole.
- `__tests__/features/audits/rules/` and `__tests__/features/audits/evidence/` test the files of the same folders of `features/audits/`, each alone, on made-up files in temporary folders.
- `__tests__/features/audits/test_engine_target.py` runs the shared audits on a clean and a faulty fixture engine.
- `__tests__/features/audits/test_layout.py` checks the layout audit on made-up modules, and `test_module_imports.py` which paths `module_imports` takes for another module's code. Each other test file beside them is named for the file of `features/audits/` that it tests.
- `__tests__/content/checks/` runs each check's script in the temporary session.
- `__tests__/features/engine_audit/scripts/` runs the engine's tools on a temporary engine root or a copy of a fixture. They write only there. Two tests of `test_forms.py` read the engine's own code and record, and the one of the record fails while `version-forms.json` lags behind the engine's forms.
- `__tests__/features/audits/scripts/` runs the scripts in the temporary session, and `test_wiring.py` wires the module with a brand's agent module and runs an audit through the entry script.

## Generated files

`prepare` and `run-folder` make the run folders in this module's data folder of the session's profile. The table of options in `README.md` is generated from `module.json`. `changelog` writes into the engine's `changelog.md`, and `changelog` and `forms --write` write `version-forms.json` at the engine's root.

## Forms that others rely on

- **Read:** the audit items of any module (`lib/forms/audit_items.py`), after this module's own `audit/items.json`, which judge every module and the engine. The exceptions of an audit and the planted pieces of any module or the engine (`lib/forms/audit_exceptions.py`, `lib/forms/audit_planted.py`), and a module's settings documents for a brand's agent (`lib/forms/settings_document.py`). The names of the worker tiers (`lib/forms/worker_tiers.py`). The product words and names of a brand's agent module (`lib/forms/product_words.py`).
- **Read as text:** the classes and constants that `CODE_FORMS` of `features/engine_audit/scripts/forms.py` names.
- **Recognized:** `{{SKILL:<name>}}`, `{{INCLUDE:<file>#<heading>}}`, and a pointer to a shared document, as places that name a piece of content, and the first two, `{{SCRIPT:<name>}}`, `{{FILE:<path>}}`, and `{{ENV:<name>}}`, in the form that `baseline/features/placeholders/placeholders.py` fills.

Nothing is handed.

## The engine's maintenance

`version.json` states the engine's version, and the `engine_version` of every stock module states the same. A change of a recorded form comes with a new version, or, while the version stays, with `version-forms.json` written again by `forms --write`. The tests in the engine's `__tests__/` check the whole engine: that the engine and each module have no unlisted finding of a scripted audit (the engine's `MAINTENANCE.md`, section *Auditing*), that each module is in its form, and that the stock profile lists each module. The skill `engine-standards` states how the engine's files, modules, code, documents, and tests are written.

An audit that is added, removed, or changed changes `docs/audits.md` in the same change, and a script that is added, removed, or changed changes `docs/scripts.md`. `docs/register.md` says what else a new audit, principle, or item needs.
