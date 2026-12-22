# Maintaining content

## Tests

Tests sit in `__tests__/` and fixtures in `__fixtures__/`, each mirroring the folders. Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says. A test wires this module, fixtures, and the agent's module only.

## Generated files

The table of options in `README.md` is generated from `module.json`. In the wired folder, under the module's key, the wiring writes the loads file, the definitions file, the file patterns of the activities and of the guarded skills, and the prompt line.

## Forms that others rely on

- **The content-types** `activities`, `glossary`, `skills`, and `instructions` (`docs/forms.md`, and the engine's `docs/content.md` for skills).
- **Handed:** `skill`, `always_on_text`, `on_demand_pointers`, `worker_part`, and `orientation_report_part`.

## The engine's maintenance

The audit items in `audit/items.json` judge the content of these content-types, and `features/options.py` reads the options that several features share.
