# Maintaining worker-limits

## Tests

Run each `test_*.py` file under `__tests__/` alone from the engine's root, with the time limit that the engine's `MAINTENANCE.md` names: `timeout <seconds> python3 -m unittest <path of the file>`.

- `__tests__/utils/limits/test_limits.py` tests the options, the rules of each limit, and each check over a settings file in a temporary folder, with the fixture transcript reader of `__fixtures__/utils/limits/`.
- The test of each brand's wiring wires a temporary profile that loads this module and that brand's agent module, in a temporary engine root and a temporary home, lists the issues of each wiring exactly, and runs the handed actions through the entry script of the temporary engine root on the fixture transcripts of that brand's `__fixtures__/wiring/<brand>/`.

## Generated files

The settings file of the limits in each wired folder, at the path that `utils/limits/limit_settings.py` names, written by the shared wiring. The scripts read it and nothing else does. The highest step of the soft token limit noted for each worker, in the session's folder of the state folder, written by the script `token-limit`.

## Forms that others rely on

- The handed form `transcript_reader`, which this module reads: a brand's wiring hands the place of its reader, with the functions that the engine's library names.
- The tiers' names of the engine's library, by which the option `tier_limits` names a tier, and by which a worker's type names its tier as its last part after a hyphen.
- The settings entry that each brand's wiring hands to that brand's settings file.

## The engine's maintenance

The engine's rules for module code, tests, and texts apply as they stand: the module form, no brand word outside `wiring/<brand>/`, and machine safety in every test. Reading an agent's event input stays in that brand's wiring.
