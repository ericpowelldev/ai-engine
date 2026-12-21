# Maintaining content-outside-changes

## Tests

Run each `test_*.py` file of the module alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

- `__tests__/wiring/shared/test_outside_changes.py` wires a temporary profile that loads this module, the fixture module of `__fixtures__/wiring/shared/`, and a brand's agent module, on a temporary engine root with a temporary home, changes the wired folder between wirings, and lists every issue of each wiring.
- `__tests__/wiring/<brand>/test_claimed_places.py` tests a brand's claims on their own.

## Generated files

None.

## Forms that others rely on

- **Read:** `outside_changes_claim` of `lib/forms/`, in the read phase, so a module hands its claims in the hand phase.
- **Handed:** `orientation_report_part` of `lib/forms/`, a text part named `outside-changes`, in the read phase and only when a change is reported.
- The comparison reads the wiring's log that the baseline writes into each wired folder, with each file's path, its module, and its fingerprint.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. When a brand's agent writes files by itself in a new place of the wired folder, that place is claimed in that brand's `wiring/<brand>/`.
