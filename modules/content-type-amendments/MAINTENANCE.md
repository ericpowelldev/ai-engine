# Maintaining content-type-amendments

## Tests

Run each `test_*.py` file of the module alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

- `__tests__/utils/amendments/test_validate.py` runs the validator through the baseline's validator runner on the fixtures of `__fixtures__/utils/amendments/`.
- `__tests__/wiring/shared/test_amended_parts.py` tests the final text of a part and the amending of a text's marked parts.
- `__tests__/wiring/shared/test_amendments_wiring.py` wires a temporary profile that loads this module, the fixture module of `__fixtures__/wiring/shared/`, and a brand's agent module, on a temporary engine root and a temporary home, and lists the issues that wiring may have exactly.

## Generated files

None.

## Forms that others rely on

- **A content step** of the amend stage, which every text of a wiring passes through. It knows a text only by its name, so a module that wants its texts amended names them as the README's section *Where an amendment sits*, under *Forms handed and read*, says.
- **The marker** `<!-- amendable: <part> -->`, which the texts of other modules use, read through the library's documents.
- **Handed:** `always_on_text` of the content-type `compaction`, from a brand's wiring folder, in the hand phase.
- **Read:** the routed content of `amendments` in the hand phase.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. The hand connector, the content step, and the read connector share the amendments of one run, keyed by the run's issues, so a change to how one of them is called reaches the other two.
