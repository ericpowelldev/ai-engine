# Maintaining content-type-checks

## Tests

Run each `test_*.py` file under `__tests__/` alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

- `__tests__/utils/checks/test_validate.py` runs the validator through the baseline's validator runner on the fixtures of `__fixtures__/utils/checks/`.
- `__tests__/utils/checks/test_check_run.py` runs the fixture scripts of `__fixtures__/utils/checks/scripts/` as checks, and proves that the README's section *Variables of a check* equals the runner's list.
- `__tests__/wiring/shared/test_check_declarations.py` covers the choice of which checks run, and the declaration with its file patterns as expressions.
- Each brand's `__tests__/wiring/<brand>/` holds the test of its adapter and the test that wires a temporary profile with this module, the fixture module of `__fixtures__/wiring/<brand>/`, and that brand's agent module, on a temporary engine root of links and a temporary home. It runs a handed hook through the entry script of that engine root, and lists the issues of the wiring exactly.

## Generated files

None in the module. A wiring writes each check's declaration into the wired folder at `checks/<check>.json`. The README's section *Variables of a check*, which its test reads from its heading to the next heading of the same level or higher, follows the list `VARIABLES` of `utils/checks/check_run.py`, and its test fails when they differ.

## Forms that others rely on

- **Read:** the routed content of `checks`, in the hand phase.
- **Handed:** each brand's wiring hands a settings entry per check to that brand's settings file, under the handoff that the brand's wiring documents name.
- The variables of a check, which every check's script reads. `ENGINE_SESSION_ID` is the library's name of the session's identifier variable.
- The declaration in the wired folder, which only this module's adapter reads.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test. A new brand gets a folder `wiring/<brand>/` with its map of the moments, its hand connector, and its adapter at the path that the script `check` names.
