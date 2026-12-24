# Maintaining usage

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says. They sit in `__tests__/features/ledger/`, mirroring the feature:

- `test_collector.py`: the collector, the read state, the failure file, and an event collected through the usage settings file, on the fixture transcripts of `__fixtures__/features/ledger/`. `usage_test_case.py` holds the helpers the files share.
- `test_usage_state.py` (the lock) and `test_usage_settings.py` (the settings file).
- `scripts/`: each table of the usage report with its refusals, and the measure of one session.
- `wiring/shared/`: the starting flow that the usage settings file takes from the handed values.
- `wiring/<brand>/`: a temporary profile with this module and the brand's agent module: the issues, what the brand's settings receive, the settings file, and the collector and reports run through the entry script.

## Generated files

- The usage settings file in each wired folder, at the path that `features/ledger/usage_settings.py` names.
- In the module's data folder: each session's ledger and read states, in the session's folder, and the lock and the failure file of them all.

## Forms that others rely on

- The handed forms `transcript_reader` and `starting_flow`, which this module reads.
- The name of a session's folder, made and found through `lib/sessions/folders.py`.
- The session value `flow`, which labels each line of a session that selected a flow, read through `lib/sessions/flow.py`.
- The settings entry that each brand's wiring hands to that brand's settings file.
- The form of a ledger line (`docs/ledger.md`), which the reports and any outside reader rely on.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand. Reading an agent's event input stays in that brand's wiring.
