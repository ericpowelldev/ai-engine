# Maintaining content-type-glossary

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

The validator's test runs the validator through the baseline's validator runner on documents in a temporary folder. The wiring test wires a temporary profile that loads this module, the fixture module of `__fixtures__/wiring/shared/`, and a brand's agent module, in a temporary engine root and a temporary home, and lists the issues that the wiring has exactly.

## Generated files

None.

## Forms that others rely on

- The form of a document of `content/glossary/`, as any module writes it.
- The handed form `orientation_report_part`, a text part named `glossary`, which the orientation report shows.
- The handed form `worker_part`, with the content-type `glossary`, which a module of workers reads.
- The items of an audit in `audit/items.json`.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test.
