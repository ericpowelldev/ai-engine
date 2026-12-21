# Maintaining settings-documents

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

- `__tests__/wiring/shared/test_env_placeholders.py` covers the env placeholders. The reading of an agent settings document is covered by the library's test of it.
- `__tests__/wiring/shared/test_compare.py` covers the comparison of two settings objects and the `ignore` patterns.
- Each brand's `__tests__/wiring/<brand>/` holds the test that wires a temporary profile with this module, the fixture module of `__fixtures__/wiring/<brand>/`, and that brand's agent module, on a temporary engine root and a temporary home, changes the settings file from outside, wires again, and lists the issues of each wiring exactly.

## Generated files

None in the module. It reads `written-settings.json`, which the brand's agent module writes beside the settings file.

## Forms that others rely on

- **Read:** `wiring/<brand>/settings.json` of every loaded module, in the form that `docs/forms.md` states.
- **Handed:** each brand's wiring hands one settings entry per `enforce` group to that brand's settings file, under the handoff that the brand's wiring documents name, and a claim of the settings file in the form `outside_changes_claim` when it compares the file.
- **Also read:** the copy `written-settings.json` beside the brand's settings file, in the wired folder, as the brand's agent module writes it. The wiring's log holds only the fingerprint of the settings file, so the comparison needs that copy.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test. A new brand gets a folder `wiring/<brand>/` that reads that brand's documents and hands them in that brand's form.
