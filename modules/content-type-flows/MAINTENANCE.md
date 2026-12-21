# Maintaining content-type-flows

## Tests

Run each `test_*.py` file of the module alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

- `__tests__/test_wrap_amendment.py` wires a temporary profile with a fixture module that brings a procedure `wrap`, and checks the amendment's line in the wired text and the issues when the target or the module that handles amendments is absent.
- `__tests__/utils/flows/test_validate.py` runs the validator through the baseline's validator runner on the fixtures of `__fixtures__/utils/flows/` and on flow folders in a temporary folder.
- `__tests__/utils/flows/test_flow_scripts.py` runs the scripts `select` and `current`, with and without `--name` and with and without a default flow, against a temporary wired folder and its state folder.
- `__tests__/wiring/shared/test_flows_wiring.py` wires a temporary profile that loads this module, the fixture modules of `__fixtures__/wiring/shared/` and of `__fixtures__/wiring/<brand>/` (the flows module, whose flows hold the settings of that brand), and a brand's agent module, on a temporary engine root and a temporary home, and lists the issues that each wiring may have exactly.

## Generated files

None in the module. A wiring writes the documents of each flow into the wired folder at `documents/<module>/flows/<flow>/<file>`. The script `select` writes the session's value `flow` in the session's folder of the state folder, through the library's `sessions`. The wiring writes the settings file `flows.json` at `<entry name>/flows.json` of the wired folder, with the checked option `default_flow`; its form lives in `utils/flows/flow_settings.py`, which the scripts and the wiring both load. A script reads the entry name it was started under through `script_entry_name` of the baseline's `scripts/script_session.py`.

## Forms that others rely on

- **Handed, in the hand phase:** `procedure` for each flow and each guide started by name or by the architect, and `on_demand_piece` of the content-type `flows` for each guide that the agent loads by itself; the baseline collects them. `orientation_report_part`, a text part `flows` and a script part `flow` that names the script `current`. `status_line_part`, the part `flow`, whose command runs the script `current` with `--name`. Each is handed only while at least one flow is routed.
- **Read:** the routed content of `flows` in the hand phase, and the same content after the content steps in the write phase, for the documents.
- **The session's value `flow`:** the name of a flow, or `none` when the default behavior was chosen, read and written through the library's `sessions`.
- **The amendment `content/amendments/wrap.md`:** it amends the part `Records` of a procedure named `wrap`, which that procedure must keep marked as amendable.
- A brand's wiring reads a procedure's or a piece's `input` and its group of keys for that brand.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test. When the forms `procedure`, `on_demand_piece`, `orientation_report_part`, or `status_line_part` gain or lose a field, the hand connectors build them with that change.
