# Maintaining flows

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

- `__tests__/features/flows/test_validate.py` runs the validator on a fixture flow and on flows in a temporary folder.
- `__tests__/features/flows/scripts/` runs `select` and `current` on a temporary wired folder, which `flow_test_case.py` builds.
- `__tests__/features/flows/wiring/shared/test_flows_wiring.py` wires a temporary profile with fixture modules and a brand's agent module. It also amends each kind of text of a flow, since an amendment of a name that no text has is passed over with no issue.
- `__tests__/content/amendments/test_wrap_amendments.py` wires the two amendments onto a fixture skill.

## Generated files

- The copies of the documents, at `engine/documents/<module name>/flows/<flow>/` of the wired folder.
- The settings file `flows.json` in the module's folder of the wired folder, with the checked `starting_flow` and the names of the routed flows. `features/flows/flow_settings.py` holds its form, for the wiring and the scripts.
- The session's value `flow`, which the script `select` writes in the session's folder of the sessions folder.

## Forms that others rely on

- **Handed:** `skill`, `orientation_report_part`, `starting_flow`, and `status_line_part` (`docs/forms.md`).
- **Names of texts:** `<flow>--README`, `<flow>--<skill>`, and `<flow>--<document>`, which amendments of other modules target. The skill `flow-<flow>` gets the first as its `text_name`. The skill `flow-default` has no part that an amendment can change.
- **The session's value `flow`:** read and written through the library's `lib/sessions/flow.py`.
- **Amended here:** the part `Records` of the skills `wrap` and `idle-wrap`, which must stay marked as amendable.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand.
