# Maintaining content-type-instructions

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

The validator's test runs the validator through the baseline's validator runner on documents in a temporary folder. The wiring tests of `__tests__/wiring/shared/` wire a temporary profile that loads this module, the fixture modules of `__fixtures__/wiring/shared/`, and a brand's agent module, in a temporary engine root and a temporary home, and list the issues that the wiring has exactly.
## Generated files

None.

## Forms that others rely on

- The form of a document of `content/instructions/`, as any module writes it.
- The handed form `always_on_text`, with the content-type `instructions`, which a brand's wiring writes into what its agent always reads.
- The items of an audit in `audit/items.json`.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test.
