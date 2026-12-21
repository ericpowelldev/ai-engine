# Maintaining session-usage

## Tests

Run each `test_*.py` file under `__tests__/` alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

- `__tests__/utils/ledger/test_ledger.py` tests the collector, the read state, the lock, the failure file, an event collected through the usage settings file, and the settings file itself, on the fixture transcripts of `__fixtures__/utils/ledger/` read by the fixture transcript reader there.
- `__tests__/utils/ledger/test_reports.py` tests each table of the usage report and its refusals, and the measure of one session, on a ledger collected from the same fixtures.
- `__tests__/utils/usage_line/test_usage_line.py` tests the rendering of the status line's part.
- The test of each brand's wiring wires a temporary profile that loads this module and that brand's agent module, in a temporary engine root and a temporary home, lists the issues of each wiring exactly, and runs the handed actions, the part's command, and the reports through the entry script of the temporary engine root on the fixture transcripts of that brand's `__fixtures__/wiring/<brand>/`.

## Generated files

- The usage settings file in each wired folder, at the path that `utils/ledger/usage_settings.py` names, written by the shared wiring. The scripts read it and nothing else does.
- The ledger, the read state, the lock, and the failure file, in the module's own folder of the profile's module data, written by the collector.

## Forms that others rely on

- The handed form `transcript_reader`, which this module reads: a brand's wiring hands the place of its reader, with the functions that the engine's library names. A brand's wiring may also call a function of its own brand's reader beyond those, to read a worker's type and launch.
- The handed form `status_line_part`, which this module hands: a status line module runs its command with the agent's status line input on standard input.
- The session value `flow`, which labels each line when a session keeps it.
- The settings entry that each brand's wiring hands to that brand's settings file.
- The form of a ledger line, which the reports read and any outside reader of the ledger relies on.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test. Reading an agent's event input and status line input stays in that brand's wiring.
