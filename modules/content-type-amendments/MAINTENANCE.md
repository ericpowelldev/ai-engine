# Maintaining content-type-amendments

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

- `__tests__/utils/amendments/test_validate.py` runs the validator through the baseline's validator runner on the fixtures of `__fixtures__/utils/amendments/`.
- `__tests__/wiring/shared/test_amended_parts.py` tests the final text of a part and the amending of a text's marked parts.
- `__tests__/wiring/shared/test_amendments_wiring.py` wires a temporary profile that loads this module, the fixture module of `__fixtures__/wiring/shared/`, and a brand's agent module, on a temporary engine root and a temporary home, and lists the issues that wiring may have exactly.

## Generated files

None.

## Forms that others rely on

- **A content step** of the amend stage, which every text of a wiring passes through. It knows a text only by its name, so a module that wants its texts amended names them as `docs/forms.md`, section *Where an amendment sits*, says.
- **The marker** `<!-- amendable: <part> -->`, which the texts of other modules use, read through the library's documents.
- **Read:** the routed content of `amendments`, from the context that the baseline passes to the content step.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. The content step is the module's only connector point: it applies the amendments and reports the part that a text does not mark, and it keeps no state between calls.
