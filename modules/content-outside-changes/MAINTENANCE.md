# Maintaining content-outside-changes

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

- `__tests__/wiring/shared/test_outside_changes.py` wires a temporary profile that loads this module, the fixture module of `__fixtures__/wiring/shared/`, and a brand's agent module, on a temporary engine root with a temporary home, changes the wired folder between wirings, and lists every issue of each wiring.

## Generated files

None.

## Forms that others rely on

- **Read:** `outside_changes_claim` of `lib/forms/`, in the read phase, from the claims that any module hands in the hand phase.
- **Handed:** `orientation_report_part` of `lib/forms/`, a text part named `outside-changes`, in the read phase and only when a change is reported.
- The comparison reads the wiring's log that the baseline writes into each wired folder, with each file's path, its module, and its fingerprint.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. This module has no wiring for a brand: a module that writes files by itself in the wired folder hands its own claims.
