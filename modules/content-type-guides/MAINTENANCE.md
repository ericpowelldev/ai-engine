# Maintaining content-type-guides

## Tests

Run each `test_*.py` file of the module alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

- `__tests__/utils/guides/test_validate.py` runs the validator through the baseline's validator runner on the fixtures of `__fixtures__/utils/guides/`.
- `__tests__/wiring/shared/test_guides_wiring.py` wires a temporary profile that loads this module, the fixture module of `__fixtures__/wiring/<brand>/` (its guides hold the settings of that brand), and a brand's agent module, on a temporary engine root and a temporary home, and lists the issues that wiring may have exactly.

## Generated files

None in the module. A wiring writes the background documents into the wired folder at `documents/<module>/<folder>/<file>`.

## Forms that others rely on

- **Handed:** `procedure` for each guide started by name or by the architect, and `on_demand_piece` of the content-type `guides` for each guide that the agent loads by itself, both in the hand phase. The baseline collects them, so no module needs to read them by name.
- **Read:** the routed content of `guides` in the hand phase, and the same content after the content steps in the write phase, for the background documents.
- A brand's wiring reads a procedure's `input` and its group of keys for that brand.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. When the forms `procedure` or `on_demand_piece` gain or lose a field, the hand connector builds them with that change.
