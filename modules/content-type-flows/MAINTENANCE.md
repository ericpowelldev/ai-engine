# Maintaining content-type-flows

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

- `__tests__/content/amendments/test_wrap.py` and `test_cold_wrap.py` wire a temporary profile with a fixture module that brings a procedure `wrap`, and checks the amendment's line in the wired text, and that the wiring has no issue when the target or the module that handles amendments is absent.
- `__tests__/utils/flows/test_validate.py` runs the validator through the baseline's validator runner on the fixtures of `__fixtures__/utils/flows/` and on flow folders in a temporary folder.
- `__tests__/utils/flows/test_select_flow.py` runs the script `select` against a temporary wired folder and its state folder, and each refusal of it. `test_current_flow.py` runs the script `current` (and `session_flow.py`, which it reads), with and without `--name` and with and without a default flow. `flow_test_case.py` holds the wired folder and the script runner that both use.
- `__tests__/wiring/shared/test_flows_wiring.py` wires a temporary profile that loads this module, the fixture modules of `__fixtures__/wiring/shared/` and of `__fixtures__/wiring/<brand>/` (the flows module, whose flows hold the settings of that brand), the stock module that handles the content-type `amendments`, for the amendment of one document of a flow, and a brand's agent module, on a temporary engine root and a temporary home, and lists the issues that each wiring may have exactly.

## Generated files

- A wiring writes the documents of each flow into the wired folder at `documents/<module key>/flows/<flow>/<file>`, and the settings file `flows.json` at `<module key>/flows.json` of the wired folder, with the checked option `default_flow`. The form of that file lives in `utils/flows/flow_settings.py`, which the scripts and the wiring both load. A script finds its module key through `script_module_key` of the baseline's `scripts/script_session.py`.
- The script `select` writes the session's value `flow` in the session's folder of the state folder, through the library's `sessions`.

## Forms that others rely on

- **Handed, in the hand phase:** `procedure` for each flow and each guide started by name or by the architect, and `on_demand_piece` of the content-type `flows` for each guide that the agent loads by itself; the baseline collects them. `orientation_report_part`, a text part `flows` and a script part `flow` that names the script `current`. `status_line_part`, the part `flow`, whose command runs the script `current` with `--name`. Each is handed only while at least one flow is routed.
- **Read:** the routed content of `flows` in the hand phase, and the same content after the content steps in the write phase, for the documents.
- **The names of a flow's texts in the content steps:** `<flow>--README` for the texts of the flow's procedure (its `text_name`), `<flow>--<guide>` for each guide, and `<flow>--<document>` for `start.md`, `end.md`, and each background document (the entry's field `documents`). The amendments of other modules target these names.
- **The session's value `flow`:** the name of a flow, read and written through the library's `sessions`, whose `flow.py` names the value and chooses between it and the default flow.
- **The amendments `content/amendments/wrap.md` and `content/amendments/cold-wrap.md`:** they amend the part `Records` of the procedures named `wrap` and `cold-wrap`, each of which must keep that part marked as amendable.
- A brand's wiring reads a procedure's or a piece's `input` and its group of keys for that brand.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test. When the forms `procedure`, `on_demand_piece`, `orientation_report_part`, or `status_line_part` gain or lose a field, the hand connectors build them with that change.
