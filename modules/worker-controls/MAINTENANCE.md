# Maintaining worker-controls

## Tests

Each test file runs alone, as the engine's `MAINTENANCE.md`, section *Tests*, says.

- `__tests__/utils/limits/test_limit_settings.py` tests the options and the settings file, `test_limit_rules.py` tests the rules of each limit, and `test_limit_checks.py` tests each check over a settings file in a temporary folder, with the fixture transcript reader of `__fixtures__/utils/limits/`. `limits_test_case.py` holds the helpers that they share.
- The test of each brand's wiring wires a temporary profile that loads this module, the fixture module of that brand's `__fixtures__/wiring/<brand>/`, which hands parts for a worker, and that brand's agent module, in a temporary engine root and a temporary home. It lists the issues of each wiring exactly, reads the written definition files and the always-on text, and runs the handed actions through the entry script of the temporary engine root on the fixture transcripts of that brand's `__fixtures__/wiring/<brand>/`.

## Generated files

- The definition file of each tier's worker and of the explorer, written in the wired folder by each brand's wiring.
- The settings file of the limits in each wired folder, at the path that `utils/limits/limit_settings.py` names, written by the shared wiring. The scripts read it and nothing else does.
- The highest step of the soft token limit noted for each worker, in the session's folder of the state folder, written by the script `token-limit`.

## Forms that others rely on

- The handed form `worker_part`, which this module reads: any module hands a part for a worker with its content-type.
- The handed form `always_on_text`, under which the guidance goes to a brand's wiring.
- The handed form `transcript_reader`, which this module reads: a brand's wiring hands the place of its reader, with the functions that the engine's library names.
- The tiers' names of the engine's library, by which this module's options and any other module's options name a tier, and by which a worker's type names its tier as its last part after a hyphen.
- The name of each worker's definition, which a brand's wiring states, and by which a session starts a worker.
- The settings entry that each brand's wiring hands to that brand's settings file.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test. The settings that name other modules' content-types belong in a profile's settings, never in this module's defaults. Reading an agent's event input stays in that brand's wiring.
